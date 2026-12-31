#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "lxml>=6.2.1",
#   "markdownify>=1.2.4",
#   "trafilatura>=2.4.0",
#   "urllib3[socks]>=2.8.0,<3",
# ]
# ///
"""Export an open Chrome tab to Markdown, preserving PDFs as attachments."""

import argparse
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urljoin, urlparse, urlsplit, urlunsplit
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

import trafilatura
from lxml import html
from lxml.etree import ParserError
from markdownify import markdownify


CAPTURE_JS = r'''(() => {
    if (document.contentType === "application/pdf" ||
        (document.querySelector('embed[type="application/pdf"]') &&
         document.body && !document.body.innerText.trim())) {
        return JSON.stringify({
            title: document.title, url: location.href, content_type: "application/pdf"
        });
    }

    function isHidden(el) {
        if (!el || el.nodeType !== Node.ELEMENT_NODE) return false;
        if (el.hasAttribute("hidden")) return true;
        // Wikipedia's hidden MathML carries the accessible equation source.
        if (el.closest("math, .mwe-math-mathml-a11y") || el.querySelector("math")) {
            return false;
        }
        const win = (el.ownerDocument && el.ownerDocument.defaultView) || window;
        const style = win.getComputedStyle(el);
        return style.display === "none" || style.visibility === "hidden" ||
            style.visibility === "collapse";
    }

    const VOID_TAGS = new Set([
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"
    ]);

    function escapeAttr(val) {
        return String(val)
            .replace(/&/g, "&amp;")
            .replace(/"/g, "&quot;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
    }

    function escapeText(val) {
        return String(val)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
    }

    function serializeNode(node) {
        if (!node) return "";
        if (node.nodeType === Node.TEXT_NODE) {
            return escapeText(node.textContent);
        }
        if (node.nodeType !== Node.ELEMENT_NODE) return "";
        const tag = node.tagName.toLowerCase();
        if (tag === "script" || tag === "style" || tag === "noscript" || tag === "template") {
            return "";
        }
        if (isHidden(node)) return "";

        let attrs = "";
        for (const a of node.attributes) {
            attrs += ` ${a.name}="${escapeAttr(a.value)}"`;
        }
        if (VOID_TAGS.has(tag)) {
            return `<${tag}${attrs}>`;
        }

        let inner = "";
        if (tag === "iframe") {
            try {
                const doc = node.contentDocument;
                if (doc && doc.body) {
                    for (const child of doc.body.childNodes) {
                        inner += serializeNode(child);
                    }
                    if (inner.trim()) {
                        return `<div data-embedded-iframe="true"${attrs}>${inner}</div>`;
                    }
                }
            } catch (_err) {
                // Cross-origin iframe; leave empty placeholder.
            }
        }
        const sourceRoot = node.shadowRoot || node;
        for (const child of sourceRoot.childNodes) {
            inner += serializeNode(child);
        }
        return `<${tag}${attrs}>${inner}</${tag}>`;
    }

    const headClone = document.head ? document.head.cloneNode(true) : null;
    if (headClone) {
        headClone.querySelectorAll("script:not([type='application/ld+json']), style")
            .forEach(element => element.remove());
    }
    const headHTML = headClone ? headClone.outerHTML : "<head></head>";
    const bodyHTML = document.body ? serializeNode(document.body) : "<body></body>";
    let siteData = null;
    if (location.hostname === "wikidata.qlever.dev" &&
        (location.pathname === "/wikidata" || location.pathname.startsWith("/wikidata/"))) {
        let state;
        try {
            state = JSON.parse(localStorage.getItem("QLeverUI tabs"));
        } catch (_err) {
            throw new Error("Cannot read QLever query state; no note was written.");
        }
        const backend = state && state.backends && state.backends.wikidata;
        const active = backend && Array.isArray(backend.tabs) &&
            backend.tabs.find(tab => tab.id === backend.activeTabId);
        const activeElement = active && document.querySelector(
            `#tabBar [data-tab-name="${CSS.escape(active.id)}"]`
        );
        if (!active || typeof active.name !== "string" ||
            typeof active.content !== "string" || !active.content.trim() ||
            !activeElement || !activeElement.classList.contains("font-bold")) {
            throw new Error("QLever active query is unavailable; wait for it to load and retry.");
        }
        siteData = {type: "qlever-wikidata", name: active.name, query: active.content};
    }
    let detectedAuthor = "";
    if (typeof document.querySelector === "function") {
        const metaAuthor = document.querySelector('meta[name="author"], meta[property="article:author"]');
        if (metaAuthor && typeof metaAuthor.getAttribute === "function") {
            detectedAuthor = (metaAuthor.getAttribute("content") || "").trim();
        }
        if (!detectedAuthor && location.hostname && location.hostname.endsWith("linkedin.com")) {
            const actorSelectors = [
                '.update-components-actor__title span[dir="ltr"] span[aria-hidden="true"]',
                '.update-components-actor__title span[aria-hidden="true"]',
                '.update-components-actor__name',
                '.feed-shared-actor__name',
                '.reader-author-info__author-name',
            ];
            for (const sel of actorSelectors) {
                const el = document.querySelector(sel);
                if (el && el.textContent && el.textContent.trim()) {
                    detectedAuthor = el.textContent.trim().replace(/\s+/g, " ");
                    break;
                }
            }
        }
    }
    return JSON.stringify({
        title: document.title,
        url: location.href,
        html: `<html>${headHTML}${bodyHTML}</html>`,
        author: detectedAuthor,
        site_data: siteData
    });
})()'''

CHROME_SCRIPT = r'''
on run argv
    set targetURL to item 1 of argv
    set captureJS to item 2 of argv
    set pdfData to item 3 of argv
    set matches to {}
    tell application "Google Chrome"
        repeat with browserWindow in every window
            repeat with browserTab in every tab of browserWindow
                considering case
                    if (URL of browserTab) is targetURL then
                        set end of matches to browserTab
                    end if
                end considering
            end repeat
        end repeat
        if (count of matches) is 0 then error "No open Chrome tab matches the exact URL."
        if (count of matches) is greater than 1 then error "Multiple Chrome tabs match the URL; close duplicates before exporting."
        if pdfData is not "" then return pdfData
        if targetURL starts with "https://wikidata.qlever.dev/wikidata" then delay 1
        return execute (item 1 of matches) javascript captureJS
    end tell
end run
'''

OPEN_CHROME_SCRIPT = r'''
on run argv
    set targetURL to item 1 of argv
    set waitSeconds to (item 2 of argv) as integer
    set captureJS to item 3 of argv
    set pdfData to item 4 of argv
    tell application "Google Chrome"
        if (count of windows) is 0 then error "Open a Chrome window in the desired signed-in profile first."
        set browserTab to make new tab at end of tabs of front window with properties {URL:targetURL}
        set lastError to "Page did not finish loading."
        repeat waitSeconds times
            delay 1
            try
                set currentURL to URL of browserTab
                if currentURL is not "about:blank" then
                    if pdfData is not "" then return pdfData
                    if (execute browserTab javascript "document.readyState") is "complete" then
                        delay 2
                        return execute browserTab javascript captureJS
                    end if
                end if
            on error messageText number errorNumber
                if errorNumber is 12 then error messageText number errorNumber
                set lastError to messageText
            end try
        end repeat
        error "Timed out waiting for the page: " & lastError
    end tell
end run
'''


def is_pdf_url(url):
    parsed = urlparse(url)
    path = unquote(parsed.path).lower()
    return path.endswith(".pdf") or (
        parsed.hostname in {"arxiv.org", "www.arxiv.org", "export.arxiv.org"}
        and path.startswith("/pdf/")
    )


class TabNotFoundError(RuntimeError):
    pass


def capture_chrome(script, args, timeout=None):
    # Chrome's native PDF viewer may not expose a usable JavaScript document.
    pdf_data = (
        json.dumps({"content_type": "application/pdf", "url": args[0], "title": ""})
        if is_pdf_url(args[0]) else ""
    )
    try:
        result = subprocess.run(
            ["osascript", "-e", script, "--", *args, CAPTURE_JS, pdf_data],
            capture_output=True,
            text=True,
            check=True,
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("osascript is required; tab export is supported on macOS.") from exc
    except subprocess.CalledProcessError as exc:
        if script == CHROME_SCRIPT and "No open Chrome tab matches the exact URL." in exc.stderr:
            raise TabNotFoundError(
                "No open Chrome tab matches the exact URL."
            ) from exc
        raise RuntimeError(
            f"Chrome tab capture failed: {exc.stderr.strip()}. "
            "Check macOS Automation permissions and Chrome's "
            "View > Developer > Allow JavaScript from Apple Events setting."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Chrome did not complete the capture before the timeout.") from exc
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Chrome did not return valid page data.") from exc
    pdf = isinstance(data, dict) and data.get("content_type") == "application/pdf"
    required = ("url",) if pdf else ("title", "url", "html")
    if not isinstance(data, dict) or not all(
        isinstance(data.get(key), str) and data[key].strip()
        for key in required
    ):
        raise RuntimeError("Chrome returned incomplete page data; ensure the tab is loaded.")
    return data


def github_directory_redirect(url):
    """Verify GitHub's blob-to-tree directory redirect without fetching content."""
    parsed = urlsplit(url)
    parts = parsed.path.split("/")
    if (parsed.scheme != "https" or parsed.netloc != "github.com"
            or parsed.query or parsed.fragment or not parsed.path.endswith("/")
            or len(parts) < 7 or parts[3] != "blob"):
        return None
    expected_path = "/".join(parts[:3] + ["tree"] + parts[4:]).rstrip("/")
    expected = urlunsplit(("https", "github.com", expected_path, "", ""))
    request = Request(url, method="HEAD", headers={"User-Agent": "chrome-tab-export/1.0"})
    try:
        with build_opener(NoMarkdownRedirects()).open(request, timeout=8):
            return None
    except HTTPError as exc:
        if exc.code not in (301, 302, 303, 307, 308):
            return None
        location = exc.headers.get("Location", "")
        return expected if urljoin(url, location) == expected else None
    except (URLError, OSError):
        return None


def fetch_tab(url):
    try:
        data = capture_chrome(CHROME_SCRIPT, [url])
        selected_url = url
    except TabNotFoundError as original:
        selected_url = github_directory_redirect(url)
        if not selected_url:
            raise original
        try:
            data = capture_chrome(CHROME_SCRIPT, [selected_url])
        except TabNotFoundError as exc:
            raise TabNotFoundError(
                f"No open Chrome tab matches the requested URL or GitHub's "
                f"verified redirect: {selected_url}"
            ) from exc
    if data["url"] != selected_url:
        raise RuntimeError("The tab URL changed during capture; retry with its current URL.")
    return data


def open_and_fetch_tab(url, timeout=60):
    data = capture_chrome(OPEN_CHROME_SCRIPT, [url, str(timeout)], timeout=timeout + 30)
    parsed = urlparse(data["url"])
    login_parts = {"login", "log-in", "signin", "sign-in", "authenticate", "auth"}
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise RuntimeError("Chrome did not reach an HTTP(S) page; the request remains queued.")
    if (login_parts.intersection(part.lower().split(".")[0] for part in parsed.path.split("/"))
            or parsed.hostname.lower().startswith(("login.", "signin.", "accounts."))):
        raise RuntimeError(f"Chrome reached a sign-in page ({data['url']}); the request remains queued.")
    return data


def slugify(title):
    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")[:80].rstrip("-") or "tab"


def validate_url(url):
    try:
        parsed = urlsplit(url)
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or any(char.isspace() or ord(char) < 32 for char in url)
        ):
            raise ValueError
        parsed.port
    except ValueError as exc:
        raise ValueError("URL must be a valid HTTP(S) URL without credentials or whitespace.") from exc
    for key, _ in parse_qsl(parsed.query, keep_blank_values=True):
        normalized = key.lower().replace("-", "_")
        if any(secret in normalized for secret in ("token", "password", "passwd", "secret", "signature", "api_key", "apikey")):
            raise ValueError("Do not export URLs containing credentials or secret query parameters.")
    return url


GITHUB_RESERVED_OWNERS = {
    "about", "apps", "collections", "enterprise", "events", "explore", "features",
    "issues", "login", "marketplace", "notifications", "orgs", "pricing", "pulls",
    "search", "settings", "signup", "sponsors", "topics", "trending", "users",
}


def _github_owner_repo(url):
    parsed = urlsplit(url)
    if (parsed.hostname or "").casefold() not in {"github.com", "www.github.com"}:
        return None
    parts = [unquote(part) for part in parsed.path.strip("/").split("/") if part]
    if len(parts) >= 2 and parts[0].casefold() not in GITHUB_RESERVED_OWNERS:
        return parts[0], parts[1]
    return None


def _clean_linkedin_handle(handle):
    cleaned = re.sub(r"-[0-9a-f]{5,}$", "", handle.strip(), flags=re.I)
    cleaned = re.sub(r"-[0-9]{2,}[a-z0-9]*$", "", cleaned, flags=re.I)
    return cleaned.replace("_", "-").strip("-") or handle


def _detect_author_or_org(page, metadata=None, content=""):
    """Extract person or organization name/handle from DOM, metadata, or URL."""
    site_data = page.get("site_data")
    candidates = [
        site_data.get("author") if isinstance(site_data, dict) else "",
        page.get("author", ""),
        (metadata.author or "") if metadata else "",
    ]
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.strip():
            first = candidate.split(";")[0].strip()
            if first and not first.startswith(("http://", "https://")) and len(first.split()) <= 6:
                return first

    parsed = urlsplit(page["url"])
    host = (parsed.hostname or "").casefold()
    path = parsed.path

    gh = _github_owner_repo(page["url"])
    if gh:
        return gh[0]

    # Parse "| by Author | Medium" from page title before URL handle fallbacks.
    title_str = page.get("title", "")
    m_by = re.search(r"\|\s*by\s+([^|]+?)\s*(?:\||$)", title_str, re.I)
    if m_by and len(m_by.group(1).split()) <= 5:
        return m_by.group(1).strip()

    if host in {"linkedin.com", "www.linkedin.com"}:
        m = re.match(r"^/posts/([^_/]+)_", path)
        if m:
            return _clean_linkedin_handle(m.group(1))

    if host.endswith(".substack.com"):
        sub = host.split(".")[0]
        if sub and sub != "www":
            return sub

    if host == "medium.com" or host.endswith(".medium.com"):
        if host != "medium.com":
            sub = host.split(".")[0]
            if sub and sub != "www":
                return sub
        m_med = re.match(r"^/@([^/]+)", path)
        if m_med:
            return m_med.group(1).lstrip("@").replace("_", "-")

    if host in {"patreon.com", "www.patreon.com"}:
        parts = [p for p in path.strip("/").split("/") if p]
        if parts and parts[0] not in {"posts", "join", "login"}:
            return parts[0]

    if host in {"arxiv.org", "www.arxiv.org", "export.arxiv.org"}:
        return "arXiv"

    return ""


def _linkedin_topic_summary(url, content):
    parsed = urlsplit(url)
    m = re.match(r"^/posts/[^_]+_(.+?)-(?:share|activity)-[0-9]+", parsed.path)
    if m:
        raw_words = [w for w in m.group(1).split("-") if w]
        if raw_words:
            return " ".join(raw_words[:6])
    for line in content.splitlines():
        cleaned = line.strip()
        if not cleaned or cleaned.startswith("#"):
            if cleaned.startswith("## Feed post"):
                continue
            if cleaned.startswith("#") and not cleaned.startswith("# "):
                continue
        if "reposted this" in cleaned or cleaned.startswith(("http://", "https://", "![", "[GitHub")):
            continue
        cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
        cleaned = re.sub(r"[*_`#]", "", cleaned).strip()
        words = re.findall(r"[A-Za-z0-9][A-Za-z0-9.+_-]*", cleaned)
        if len(words) >= 2:
            return " ".join(words[:7])
    return ""


def filename_title(note, page):
    parts = note.split("---\n", 2)
    frontmatter_block = parts[1] if len(parts) >= 3 else ""
    content = parts[-1]
    author = ""
    for line in frontmatter_block.splitlines():
        if line.startswith("author: "):
            try:
                author = json.loads(line.split(": ", 1)[1])
            except ValueError:
                pass
            break
    if not author:
        author = _detect_author_or_org(page, content=content)

    parsed = urlsplit(page["url"])
    host = (parsed.hostname or "").casefold()

    # LinkedIn feed/post pages have generic "Post | LinkedIn" titles.
    if host in {"linkedin.com", "www.linkedin.com"} and (
        parsed.path.startswith(("/posts/", "/feed/update/"))
        or page.get("title", "").strip().casefold() == "post | linkedin"
    ):
        topic_summary = _linkedin_topic_summary(page["url"], content)
        tokens = ["post-linkedin"]
        if author:
            tokens.append(author)
        if topic_summary:
            tokens.append(topic_summary)
        return " ".join(tokens)

    match = re.search(r"^#\s+(.+?)\s*#*\s*$", content, re.MULTILINE)
    base = ""
    if match:
        heading = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", match.group(1))
        heading = re.sub(r"[*_`]", "", heading).strip()
        if heading:
            base = heading

    title = page["title"].strip()
    if not base:
        labels = host.split(".")
        site = labels[1] if len(labels) > 1 and labels[0] == "www" else labels[0]
        if title.casefold() in {host, site, "untitled"}:
            path = unquote(parsed.path).rstrip("/").rsplit("/", 1)[-1]
            path = re.sub(r"-[a-fA-F0-9]{10,}$", "", path)
            base = path or title
        else:
            base = title

    gh = _github_owner_repo(page["url"])
    if gh:
        owner, repo = gh
        prefix_slug = slugify(f"{owner}-{repo}")
        base_slug = slugify(base)
        if not base_slug.startswith(prefix_slug):
            return f"{owner}/{repo} {base}"
        return base

    if author and len(author.split()) <= 5:
        author_slug = slugify(author)
        base_slug = slugify(base)
        if author_slug and author_slug not in base_slug[:60]:
            return f"{author} - {base}"

    return base


class NoMarkdownRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def prefer_markdown(page):
    """Try a public Markdown counterpart without changing the captured tab."""
    if page.get("content_type") == "application/pdf" or page.get("site_data"):
        return page
    parsed = urlsplit(validate_url(page["url"]))
    path = parsed.path.rstrip("/")
    if not path:
        return page
    candidate = urlunsplit((parsed.scheme, parsed.netloc,
                           path if path.endswith(".md") else path + ".md",
                           parsed.query, ""))
    limit = 2 * 1024 * 1024
    try:
        request = Request(candidate, headers={"Accept": "text/markdown, text/plain;q=0.9",
                                              "User-Agent": "chrome-tab-export/1.0"})
        with build_opener(NoMarkdownRedirects()).open(request, timeout=8) as response:
            media_type = response.headers.get_content_type()
            if media_type not in {"text/markdown", "text/x-markdown", "text/plain"}:
                raise ValueError(f"response type is {media_type}, not Markdown")
            body = response.read(limit + 1)
            if len(body) > limit:
                raise ValueError("Markdown exceeds the 2 MiB limit")
            content = body.decode(response.headers.get_content_charset() or "utf-8-sig")
        if (not content.strip()
                or re.search(r"<!doctype\s+html|<\s*(?:html|head|body|script)(?:\s|>)", content, re.I)):
            raise ValueError("empty or HTML response")
        # Source front matter must not become a second metadata block in the note.
        content = re.sub(r"\A---\r?\n.*?\r?\n---(?:\r?\n|$)", "", content, count=1, flags=re.S)
        if not re.search(r"^#\s+\S", content, re.M):
            raise ValueError("response has no Markdown document heading")
    except (URLError, OSError, ValueError, LookupError) as exc:
        print(f"Markdown counterpart unavailable ({exc}); using captured page.", file=sys.stderr)
        return page
    return {**page, "markdown": content, "markdown_url": candidate}


def preserve_math(source):
    tree = html.fromstring(source)
    for math in tree.xpath("//math"):
        latex = math.get("alttext", "").strip()
        if not latex:
            annotations = math.xpath('.//annotation[@encoding="application/x-tex"]')
            if annotations:
                latex = annotations[0].text_content().strip()
        if not latex and math.get("data-mw"):
            try:
                latex = json.loads(math.get("data-mw", "")).get("body", {}).get("extsrc", "").strip()
            except (ValueError, AttributeError):
                pass
        text = f"${latex}$" if latex else math.text_content().strip()
        replacement = html.Element("span")
        replacement.text = text
        target = math
        parent = math.getparent()
        if parent is not None and "mwe-math-mathml-a11y" in parent.get("class", "").split():
            target = parent
        replacement.tail = target.tail
        target.getparent().replace(target, replacement)
    return html.tostring(tree, encoding="unicode")


def extract_content(source, url, allow_empty=False, exclude_monaco=False):
    tree = html.fromstring(preserve_math(source))
    tree.make_links_absolute(url, resolve_base_href=True)
    if exclude_monaco:
        for editor in tree.xpath('//*[contains(concat(" ", normalize-space(@class), " "), " monaco-editor ")]'):
            editor.drop_tree()
    for element in list(tree.iterdescendants()):
        style = element.get("style") or ""
        if (element.tag in {"script", "style", "noscript", "template"}
                or "hidden" in element.attrib
                or re.search(r"(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*(?:hidden|collapse))\s*(?:!important\s*)?(?:;|$)", style, re.I)):
            element.drop_tree()

    bodies = []
    for selector in (
        '//*[contains(concat(" ", normalize-space(@class), " "), " reader-article-content ")]',
        '//*[@itemprop and contains(concat(" ", normalize-space(@itemprop), " "), " articleBody ")]',
        '//*[@data-scaffold-immersive-reader-content]',
    ):
        bodies = tree.xpath(selector)
        if bodies:
            break
    if bodies:
        body = bodies[0]
        for control in body.xpath(".//button | .//input | .//nav | .//aside"):
            control.drop_tree()
        content = markdownify(
            html.tostring(body, encoding="unicode"),
            heading_style="ATX",
        )
    elif (
        urlparse(url).hostname in {"linkedin.com", "www.linkedin.com"}
        and urlparse(url).path.startswith("/messaging/")
    ):
        content = extract_linkedin_messaging(tree)
    elif urlparse(url).hostname in {"linkedin.com", "www.linkedin.com"} and urlparse(url).path.startswith("/pulse/"):
        raise RuntimeError(
            "The LinkedIn article body is missing; wait for the article to load "
            "and expand it in Chrome before retrying. No note was written."
        )
    else:
        content = trafilatura.extract(
            html.tostring(tree, encoding="unicode"),
            url=url,
            output_format="markdown",
            include_comments=False,
            include_links=True,
            include_images=True,
            include_tables=True,
            include_formatting=True,
            favor_recall=True,
        )
    if not content or not content.strip():
        if allow_empty:
            return ""
        raise RuntimeError("No readable page content was extracted; no note was written.")
    return content


def extract_linkedin_messaging(tree):
    """Extract readable messages from a rendered LinkedIn Messaging thread."""
    lists = tree.xpath('//*[contains(concat(" ", normalize-space(@class), " "), " msg-s-message-list-content ")]')
    if not lists:
        raise RuntimeError(
            "The LinkedIn messaging thread is missing; wait for the conversation to load "
            "in Chrome before retrying. No note was written."
        )
    parts = []
    last_sender = ""
    last_time = ""
    for event in lists[0].xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " msg-s-message-list__event ")]'):
        heading_nodes = event.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " msg-s-message-list__time-heading ")]')
        if heading_nodes:
            heading = " ".join(heading_nodes[0].text_content().split())
            if heading:
                parts.append(f"## {heading}")
                last_sender = ""
                last_time = ""

        sender_nodes = event.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " msg-s-message-group__name ")]')
        time_nodes = event.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " msg-s-message-group__timestamp ")]')
        sender = " ".join(sender_nodes[0].text_content().split()) if sender_nodes else last_sender
        ts = " ".join(time_nodes[0].text_content().split()) if time_nodes else last_time
        if sender_nodes or time_nodes:
            header = f"**{sender or 'Unknown'}**"
            if ts:
                header += f" ({ts})"
            parts.append(f"### {header}")
            last_sender = sender
            last_time = ts

        for body in event.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " msg-s-event-listitem__body ")]'):
            for noise in body.xpath(".//button | .//input | .//*[contains(concat(' ', normalize-space(@class), ' '), ' visually-hidden ')]"):
                noise.drop_tree()
            rendered = markdownify(html.tostring(body, encoding="unicode"), heading_style="ATX").strip()
            if rendered:
                parts.append(rendered)
    return "\n\n".join(parts)


def resolve_docs_dir(notes_root, docs_root=None):
    """Resolve the documents directory for binary attachments, or None for sibling storage."""
    if docs_root is not None:
        return Path(docs_root)
    candidate = Path(notes_root).parent / "documents" / "local"
    if candidate.is_dir():
        return candidate
    return None


def make_note(page, captured, topic="", tags="", source_url="", queue_id="", separated_docs=False):
    pdf = page.get("content_type") == "application/pdf"
    attachment_type = page.get("attachment_type")
    metadata = None if pdf or attachment_type else trafilatura.extract_metadata(page["html"], default_url=page["url"])
    site_data = page.get("site_data")
    if pdf:
        content = (
            "Original PDF saved in the local documents directory; no text extraction was performed."
            if separated_docs
            else "Original PDF saved alongside this note; no text extraction was performed."
        )
    elif attachment_type:
        content = (
            "OpenDocument export saved in the local documents directory; no text extraction was performed."
            if separated_docs
            else "OpenDocument export saved alongside this note; no text extraction was performed."
        )
    elif "markdown" in page:
        content = page["markdown"]
    elif (urlparse(page["url"]).hostname == "wikidata.qlever.dev"
          and (urlparse(page["url"]).path == "/wikidata"
               or urlparse(page["url"]).path.startswith("/wikidata/"))):
        if (not isinstance(site_data, dict) or site_data.get("type") != "qlever-wikidata"
                or not isinstance(site_data.get("name"), str) or not site_data["name"].strip()
                or not isinstance(site_data.get("query"), str) or not site_data["query"].strip()):
            raise RuntimeError("QLever active query is unavailable; no note was written.")
        name = site_data["name"].replace("\n", " ").replace("\r", " ").strip()
        query = site_data["query"]
        longest_fence = max((len(match) for match in re.findall(r"`+", query)), default=0)
        fence = "`" * max(3, longest_fence + 1)
        query_section = f"## {name}\n\n{fence}sparql\n{query.rstrip()}\n{fence}"
        content = extract_content(page["html"], page["url"], allow_empty=True, exclude_monaco=True)
        content = "\n\n".join(part for part in (query_section, content) if part)
    else:
        content = extract_content(page["html"], page["url"])
    categories = (metadata.categories or []) if metadata else []
    detected_tags = (metadata.tags or []) if metadata else []
    tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()] if tags else detected_tags
    chosen_topic = topic.strip() or (categories[0] if categories else "") or urlparse(page["url"]).hostname
    author = _detect_author_or_org(page, metadata=metadata, content=content)
    # JSON values are valid YAML and safely quote titles, URLs, and tags.
    fields = {
        "title": page["title"],
        "url": page["url"],
        "topic": chosen_topic,
        "tags": tag_list,
        "captured": captured.isoformat(timespec="seconds"),
    }
    if author:
        fields["author"] = author
    if source_url and source_url != page["url"]:
        fields["requested_url"] = source_url
    if queue_id:
        fields["queue_id"] = queue_id
    if pdf:
        fields["content_type"] = "application/pdf"
    elif attachment_type:
        fields["content_type"] = attachment_type
    if "markdown_url" in page:
        fields["markdown_url"] = page["markdown_url"]
    frontmatter = "\n".join(f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in fields.items())
    return f"---\n{frontmatter}\n---\n\n{content.strip()}\n"


def write_note(note, title, captured, root=Path("memory/kb/notes"), pdf=None, attachment_data=None, extension=None, docs_root=None):
    if pdf is not None:
        if attachment_data is not None or extension is not None:
            raise ValueError("Specify only one attachment.")
        attachment_data, extension = pdf, ".pdf"
    if (attachment_data is None) != (extension is None) or (extension is not None and extension not in {".pdf", ".odt", ".ods", ".odp"}):
        raise ValueError("Invalid attachment or extension.")
    date_parts = Path(captured.strftime("%Y")) / captured.strftime("%Y-%m") / captured.strftime("%Y-%m-%d")
    directory = Path(root) / date_parts
    directory.mkdir(parents=True, exist_ok=True)
    resolved_docs = resolve_docs_dir(root, docs_root)
    attachment_dir = (resolved_docs / date_parts) if (attachment_data is not None and resolved_docs is not None) else directory
    if attachment_data is not None:
        attachment_dir.mkdir(parents=True, exist_ok=True)
    stem = f'{captured.strftime("%H-%M-%S")}-{slugify(title)}'
    for number in range(1, 10000):
        suffix = "" if number == 1 else f"-{number}"
        path = directory / f"{stem}{suffix}.md"
        attachment = (attachment_dir / f"{stem}{suffix}{extension}") if extension else None
        if path.exists() or (attachment is not None and attachment.exists()):
            continue
        link_target = Path(os.path.relpath(attachment, start=directory)).as_posix() if attachment is not None else None
        if attachment is not None:
            with tempfile.TemporaryDirectory(dir=attachment_dir) as doc_temp:
                temporary_doc = Path(doc_temp) / ("document" + extension)
                with temporary_doc.open("wb") as file:
                    file.write(attachment_data)
                    file.flush()
                    os.fsync(file.fileno())
                try:
                    os.link(temporary_doc, attachment)
                except FileExistsError:
                    continue
        try:
            with tempfile.TemporaryDirectory(dir=directory) as note_temp:
                temporary_note = Path(note_temp) / "note.md"
                with temporary_note.open("w", encoding="utf-8") as file:
                    label = "PDF" if extension == ".pdf" else "OpenDocument"
                    file.write(note + (f"\n[Saved {label}]({link_target})\n" if link_target else ""))
                    file.flush()
                    os.fsync(file.fileno())
                os.link(temporary_note, path)
                return path
        except FileExistsError:
            if attachment is not None and attachment.exists():
                attachment.unlink()
            continue
        except OSError:
            if attachment is not None and attachment.exists():
                attachment.unlink()
            raise
    raise RuntimeError("Could not find an unused note filename.")


DRIVE_FORMATS = {
    "application/pdf": ("application/pdf", ".pdf"),
    "application/vnd.google-apps.document": ("application/vnd.oasis.opendocument.text", ".odt"),
    "application/vnd.google-apps.spreadsheet": ("application/vnd.oasis.opendocument.spreadsheet", ".ods"),
    "application/vnd.google-apps.presentation": ("application/vnd.oasis.opendocument.presentation", ".odp"),
}


def drive_file_id(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https":
        return None
    patterns = {
        "drive.google.com": r"/file/d/([A-Za-z0-9_-]+)(?:/view)?/?",
        "docs.google.com": r"/(?:document|spreadsheets|presentation)/d/([A-Za-z0-9_-]+)(?:/(?:edit|view))?/?",
    }
    match = re.fullmatch(patterns.get(parsed.hostname or "", r"(?!)"), parsed.path)
    return match.group(1) if match else None


def gws_drive(args, cwd=None):
    try:
        result = subprocess.run(["gws", "drive", "files", *args], cwd=cwd,
                                capture_output=True, text=True, timeout=120, check=True)
    except FileNotFoundError as exc:
        raise RuntimeError("Google Workspace CLI (gws) is required for Drive exports.") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"Google Drive request failed: {exc.stderr.strip() or exc.stdout.strip()}") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Google Drive request timed out.") from exc
    return result.stdout


def export_drive(url, captured, root=Path("memory/kb/notes"), topic="", tags="", queue_id="", docs_root=None):
    file_id = drive_file_id(validate_url(url))
    if not file_id:
        raise ValueError("Unsupported Google Drive file URL.")
    if any(key.lower() == "resourcekey" for key, _ in parse_qsl(urlsplit(url).query)):
        raise RuntimeError("Drive links requiring a resource key are not supported; no note was written.")
    try:
        metadata = json.loads(gws_drive(["get", "--params", json.dumps({
            "fileId": file_id, "supportsAllDrives": True,
            "fields": "id,name,mimeType,size,capabilities(canDownload)"
        })]))
    except json.JSONDecodeError as exc:
        raise RuntimeError("Google Drive returned invalid file metadata.") from exc
    if not isinstance(metadata, dict) or metadata.get("id") != file_id:
        raise RuntimeError("Google Drive returned mismatched file metadata.")
    if not isinstance(metadata.get("capabilities"), dict) or metadata["capabilities"].get("canDownload") is not True:
        raise RuntimeError("Google Drive does not permit downloading this file.")
    source_type = metadata.get("mimeType")
    if source_type not in DRIVE_FORMATS:
        raise RuntimeError(f"Unsupported Google Drive file type: {source_type}.")
    output_type, extension = DRIVE_FORMATS[source_type]
    name = metadata.get("name")
    if not isinstance(name, str) or not name.strip():
        raise RuntimeError("Google Drive did not return a file name.")
    limit = 50 * 1024 * 1024
    if source_type == "application/pdf":
        size = metadata.get("size")
        if not isinstance(size, str) or not size.isdigit() or int(size) > limit:
            raise RuntimeError("Google Drive PDF size is missing or exceeds 50 MiB.")
    with tempfile.TemporaryDirectory() as temp:
        params = {"fileId": file_id}
        if extension == ".pdf":
            params.update({"alt": "media", "supportsAllDrives": True})
            operation = "get"
        else:
            params["mimeType"] = output_type
            operation = "export"
        gws_drive([operation, "--params", json.dumps(params), "-o", "download"], cwd=temp)
        path = Path(temp) / "download"
        if not path.is_file() or path.stat().st_size > limit:
            raise RuntimeError("Google Drive download is missing or exceeds 50 MiB.")
        data = path.read_bytes()
    if extension == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise RuntimeError("Google Drive did not return a valid PDF.")
    else:
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                info = archive.getinfo("mimetype")
                valid = info.file_size < 128 and archive.read(info) == output_type.encode("ascii")
        except (zipfile.BadZipFile, KeyError, OSError) as exc:
            raise RuntimeError("Google Drive did not return a valid OpenDocument file.") from exc
        if not valid:
            raise RuntimeError("Google Drive returned an incorrect OpenDocument type.")
    page = {"url": url, "title": name, "attachment_type": output_type}
    if extension == ".pdf":
        page["content_type"] = output_type
    separated_docs = resolve_docs_dir(root, docs_root) is not None
    note = make_note(page, captured, topic, tags, queue_id=queue_id, separated_docs=separated_docs)
    return write_note(note, name, captured, root, attachment_data=data, extension=extension, docs_root=docs_root)


def export_pdf(page, captured, root=Path("memory/kb/notes"), topic="", tags="", source_url="", queue_id="", docs_root=None):
    url = validate_url(page["url"])
    try:
        with urlopen(Request(url, headers={"User-Agent": "ai-kb-da-notes/0.1"}), timeout=60) as response:
            final_url = validate_url(response.geturl())
            pdf = response.read(50 * 1024 * 1024 + 1)
    except URLError as exc:
        raise RuntimeError(f"PDF download failed: {exc}; no note was written.") from exc
    if len(pdf) > 50 * 1024 * 1024:
        raise RuntimeError("PDF exceeds the 50 MiB download limit; no note was written.")
    if not pdf.startswith(b"%PDF-"):
        raise RuntimeError("Download did not return a PDF (possibly a sign-in page); no note was written.")
    title = page.get("title", "").strip() or unquote(urlparse(final_url).path).rstrip("/").rsplit("/", 1)[-1] or "PDF"
    downloaded = {**page, "url": final_url, "title": title, "content_type": "application/pdf"}
    separated_docs = resolve_docs_dir(root, docs_root) is not None
    note = make_note(downloaded, captured, topic, tags, source_url or url, queue_id, separated_docs=separated_docs)
    note_title = filename_title(note, downloaded)
    return write_note(note, note_title, captured, root, pdf=pdf, docs_root=docs_root)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", default=os.environ.get("TAB"), help="Exact URL of an open Chrome tab (or TAB environment variable)")
    parser.add_argument("--topic", default=os.environ.get("TOPIC", ""), help="Override the detected topic")
    parser.add_argument("--tags", default=os.environ.get("TAGS", ""), help="Comma-separated tags")
    parser.add_argument("--notes-dir", type=Path, default=Path("memory/kb/notes"), help="Destination notes directory, relative to the working directory")
    parser.add_argument("--docs-dir", type=Path, default=Path(os.environ["DOCS_DIR"]) if os.environ.get("DOCS_DIR") else None, help="Destination documents directory for binary attachments (defaults to <notes_dir>/../documents/local when present)")
    parser.add_argument("--open", action="store_true", help="Open a new tab in the front Chrome window instead of selecting an existing tab")
    parser.add_argument("--queue-id", default="", help="Queue entry ID for retry-safe processing")
    parser.add_argument("--json", action="store_true", help="Print a JSON object with the absolute note path on success")
    args = parser.parse_args(argv)
    if not args.url or urlparse(args.url).scheme not in ("http", "https") or not urlparse(args.url).hostname:
        parser.error("an exact HTTP(S) tab URL is required")
    if args.queue_id and not re.fullmatch(r"[a-f0-9]{32}", args.queue_id):
        parser.error("--queue-id must contain 32 lowercase hexadecimal characters")
    try:
        validate_url(args.url)
        if drive_file_id(args.url):
            path = export_drive(args.url, datetime.now().astimezone(), args.notes_dir,
                                topic=args.topic, tags=args.tags, queue_id=args.queue_id, docs_root=args.docs_dir)
            print(json.dumps({"note": str(path.resolve())}) if args.json else f"Note exported to {path}")
            return 0
        parsed = urlsplit(args.url)
        if (parsed.hostname == "drive.google.com"
                or parsed.hostname == "docs.google.com" and parsed.path.startswith(("/document/", "/spreadsheets/", "/presentation/"))):
            raise RuntimeError("Unsupported Google Drive URL; no note was written.")
        page = open_and_fetch_tab(args.url) if args.open else fetch_tab(args.url)
        validate_url(page["url"])
        page = prefer_markdown(page)
        captured = datetime.now().astimezone()
        if page.get("content_type") == "application/pdf":
            path = export_pdf(page, captured, args.notes_dir, topic=args.topic, tags=args.tags, source_url=args.url, queue_id=args.queue_id, docs_root=args.docs_dir)
        else:
            note = make_note(page, captured, args.topic, args.tags, source_url=args.url, queue_id=args.queue_id)
            title = filename_title(note, page)
            path = write_note(note, title, captured, args.notes_dir)
    except (ValueError, RuntimeError, OSError, ParserError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"note": str(path.resolve())}) if args.json else f"Note exported to {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
