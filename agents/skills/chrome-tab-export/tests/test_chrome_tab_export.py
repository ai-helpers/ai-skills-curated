import json
import contextlib
import io
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from urllib.error import HTTPError, URLError
from datetime import datetime, timezone
from email.message import Message
from pathlib import Path
from unittest.mock import patch

import chrome_tab_export as export


HTML = """<!doctype html><html><head><title>Example</title>
<meta name="keywords" content="queues, metrics">
<meta property="article:section" content="Engineering"></head><body>
<article><h1>Example</h1><p>A useful article with enough content to extract.
It explains the topic in detail and includes <a href="/reference">a reference</a>
for readers who want more information about the subject.</p></article></body></html>"""


class TabExportTests(unittest.TestCase):
    def setUp(self):
        self.page = {"title": 'Example: "notes"', "url": "https://example.com/article", "html": HTML}
        self.captured = datetime(2026, 12, 20, 12, 30, tzinfo=timezone.utc)

    def test_extracts_content_and_metadata(self):
        note = export.make_note(self.page, self.captured, "Queues", "one, two")
        self.assertIn('title: "Example: \\"notes\\""', note)
        self.assertIn('url: "https://example.com/article"', note)
        self.assertIn('topic: "Queues"', note)
        self.assertIn('tags: ["one", "two"]', note)
        self.assertIn("useful article", note)
        self.assertIn("https://example.com/reference", note)

    def test_missing_metadata_uses_domain_and_empty_tags(self):
        page = {**self.page, "html": "<html><body><article><p>A readable page with sufficient text to represent the content of this example article for extraction.</p></article></body></html>"}
        note = export.make_note(page, self.captured)
        self.assertIn('topic: "example.com"', note)
        self.assertIn("tags: []", note)

    def test_drive_url_identity_ignores_tracking_without_matching_other_files(self):
        for url in ("https://drive.google.com/file/d/abc_123/view?usp=sharing",
                    "https://drive.google.com/file/d/abc_123/view",
                    "https://docs.google.com/document/d/abc_123/edit"):
            self.assertEqual(export.drive_file_id(url), "abc_123")
        for url in ("https://drive.google.com.evil.example/file/d/abc/view",
                    "https://drive.google.com/drive/folders/abc",
                    "http://drive.google.com/file/d/abc/view"):
            self.assertIsNone(export.drive_file_id(url))

    @patch.object(export, "gws_drive")
    def test_drive_pdf_and_opendocument_exports(self, gws):
        url = "https://drive.google.com/file/d/abc_123/view?usp=sharing"
        for source, (output, ext) in export.DRIVE_FORMATS.items():
            with self.subTest(source=source), tempfile.TemporaryDirectory() as temp:
                metadata = {"id": "abc_123", "name": "Example", "mimeType": source,
                            "size": "12", "capabilities": {"canDownload": True}}
                if ext == ".pdf":
                    data = b"%PDF-1.7\n%%EOF"
                else:
                    buffer = io.BytesIO()
                    with zipfile.ZipFile(buffer, "w") as archive:
                        archive.writestr("mimetype", output)
                    data = buffer.getvalue()
                def run(args, cwd=None):
                    if cwd is None:
                        return json.dumps(metadata)
                    self.assertEqual(args[0], "get" if ext == ".pdf" else "export")
                    (Path(cwd) / "download").write_bytes(data)
                    return ""
                gws.side_effect = run
                note = export.export_drive(url, self.captured, Path(temp), queue_id="test")
                self.assertEqual(note.with_suffix(ext).read_bytes(), data)
                self.assertIn(f'url: "{url}"', note.read_text())
                self.assertIn(f'content_type: "{output}"', note.read_text())
                self.assertIn(f"]({note.with_suffix(ext).name})", note.read_text())
                self.assertIn('queue_id: "test"', note.read_text())

    @patch.object(export, "gws_drive")
    def test_drive_restrictions_and_invalid_content_never_write_note(self, gws):
        url = "https://drive.google.com/file/d/abc/view"
        metadata = {"id": "abc", "name": "Example", "mimeType": "application/pdf",
                    "size": "100", "capabilities": {"canDownload": False}}
        with tempfile.TemporaryDirectory() as temp:
            gws.return_value = json.dumps(metadata)
            with self.assertRaisesRegex(RuntimeError, "does not permit"):
                export.export_drive(url, self.captured, Path(temp))
            self.assertEqual(gws.call_count, 1)
            metadata["capabilities"]["canDownload"] = True
            def invalid(args, cwd=None):
                if cwd is None:
                    return json.dumps(metadata)
                (Path(cwd) / "download").write_text("<html>login</html>")
                return ""
            gws.side_effect = invalid
            with self.assertRaisesRegex(RuntimeError, "valid PDF"):
                export.export_drive(url, self.captured, Path(temp))
            self.assertEqual(list(Path(temp).rglob("*.md")), [])

    @patch.object(export, "gws_drive")
    def test_drive_rejects_resource_keys_and_invalid_odf(self, gws):
        url = "https://docs.google.com/document/d/abc/edit"
        with self.assertRaisesRegex(RuntimeError, "resource key"):
            export.export_drive(url + "?resourcekey=secret", self.captured)
        gws.assert_not_called()
        metadata = {"id": "abc", "name": "Example",
                    "mimeType": "application/vnd.google-apps.document",
                    "capabilities": {"canDownload": True}}
        def wrong_format(args, cwd=None):
            if cwd is None:
                return json.dumps(metadata)
            with zipfile.ZipFile(Path(cwd) / "download", "w") as archive:
                archive.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet")
            return ""
        gws.side_effect = wrong_format
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(RuntimeError, "incorrect OpenDocument type"):
                export.export_drive(url, self.captured, Path(temp))
            self.assertEqual(list(Path(temp).rglob("*.md")), [])

    @patch.object(export, "fetch_tab")
    def test_unsupported_drive_url_never_falls_back_to_page_capture(self, fetch):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(export.main(["https://drive.google.com/drive/folders/abc"]), 1)
        fetch.assert_not_called()

    @patch.object(export, "build_opener")
    def test_prefers_native_markdown_without_html_conversion(self, opener):
        response = opener.return_value.open.return_value.__enter__.return_value
        response.headers = Message()
        response.headers["Content-Type"] = "text/markdown; charset=utf-8"
        response.read.return_value = b"---\ntitle: Source metadata\n---\n# Native documentation\n\n```sql\nSELECT 1;\n```\n"
        page = export.prefer_markdown({**self.page, "url": "https://example.com/docs/?lang=en#setup"})
        self.assertEqual(page["markdown_url"], "https://example.com/docs.md?lang=en")
        request = opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url, page["markdown_url"])
        self.assertEqual(opener.return_value.open.call_args.kwargs["timeout"], 8)
        with patch.object(export, "extract_content", side_effect=AssertionError("must not convert Markdown")):
            note = export.make_note(page, self.captured, "Docs", "native", queue_id="request")
        self.assertIn('url: "https://example.com/docs/?lang=en#setup"', note)
        self.assertIn('markdown_url: "https://example.com/docs.md?lang=en"', note)
        self.assertIn('queue_id: "request"', note)
        self.assertIn("# Native documentation\n\n```sql\nSELECT 1;\n```", note)
        self.assertNotIn("Source metadata", note)

    @patch.object(export, "build_opener")
    def test_markdown_probe_rejects_bad_responses_and_keeps_captured_page(self, opener):
        response = opener.return_value.open.return_value.__enter__.return_value
        cases = [
            ("text/html", b"<html><h1>Not found</h1></html>"),
            ("text/plain", b"<html><body>Log in</body></html>"),
            ("text/markdown", b"# Login\n<script>location='login'</script>"),
            ("text/markdown", b""),
            ("text/plain", b"Not found"),
            ("text/markdown", b"# Too large\n" + b"x" * (2 * 1024 * 1024)),
            ("text/markdown", b"# Invalid encoding\n\xff"),
        ]
        for media_type, body in cases:
            with self.subTest(media_type=media_type, body=body[:40]):
                response.headers = Message()
                response.headers["Content-Type"] = media_type
                response.read.return_value = body
                with contextlib.redirect_stderr(io.StringIO()) as errors:
                    self.assertIs(export.prefer_markdown(self.page), self.page)
                self.assertIn("using captured page", errors.getvalue())
        opener.return_value.open.side_effect = URLError("404 Not Found")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertIs(export.prefer_markdown(self.page), self.page)
        self.assertIsNone(export.NoMarkdownRedirects().redirect_request(
            None, None, 302, "Found", {}, "https://example.com/login"))

    @patch.object(export, "build_opener")
    def test_pdf_and_interactive_captures_do_not_probe_markdown(self, opener):
        for page in ({**self.page, "content_type": "application/pdf"},
                     {**self.page, "site_data": {"type": "qlever-wikidata"}}):
            self.assertIs(export.prefer_markdown(page), page)
        opener.assert_not_called()

    @patch.object(export, "fetch_tab")
    @patch.object(export, "build_opener")
    def test_command_writes_native_markdown_with_queue_identity(self, opener, fetch):
        fetch.return_value = self.page
        response = opener.return_value.open.return_value.__enter__.return_value
        response.headers = Message()
        response.headers["Content-Type"] = "text/plain; charset=utf-8"
        response.read.return_value = b"# Native page\n\nNative Markdown **formatting**.\n"
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()) as output:
            with patch.object(export, "extract_content", side_effect=AssertionError("HTML conversion called")):
                self.assertEqual(export.main([
                    self.page["url"], "--notes-dir", temp, "--json",
                    "--queue-id", "0123456789abcdef0123456789abcdef",
                ]), 0)
            note = Path(json.loads(output.getvalue())["note"]).read_text()
        self.assertIn('markdown_url: "https://example.com/article.md"', note)
        self.assertIn('queue_id: "0123456789abcdef0123456789abcdef"', note)
        self.assertIn("Native Markdown **formatting**.", note)

    def test_qlever_note_preserves_active_query_and_name(self):
        page = {
            **self.page, "url": "https://wikidata.qlever.dev/wikidata",
            "site_data": {"type": "qlever-wikidata", "name": "German cities with their German names",
                          "query": "SELECT ?name WHERE {\n  ?city rdfs:label ?name .\n}\n# ```"},
        }
        note = export.make_note(page, self.captured)
        self.assertIn("useful article", note)
        self.assertIn("## German cities with their German names", note)
        self.assertIn("````sparql\nSELECT ?name WHERE {\n", note)
        self.assertIn("# ```\n````", note)

    def test_qlever_missing_query_fails_without_writing_an_incomplete_note(self):
        for path in ("/wikidata", "/wikidata/", "/wikidata/zec2gF"):
            with self.subTest(path=path):
                page = {**self.page, "url": "https://wikidata.qlever.dev" + path}
                with self.assertRaisesRegex(RuntimeError, "QLever active query is unavailable"):
                    export.make_note(page, self.captured)

    def test_qlever_shared_url_exports_query_and_result_table(self):
        page = {
            **self.page, "url": "https://wikidata.qlever.dev/wikidata/zec2gF",
            "html": """<html><body><article>
            <div class="monaco-editor"><div>SELECT&nbsp;?name</div></div>
            <p>2,173 results</p><table>
            <tr><th>name</th><th>population</th></tr>
            <tr><td>Berlin</td><td>3700577</td></tr>
            </table></article></body></html>""",
            "site_data": {"type": "qlever-wikidata", "name": "German cities",
                          "query": "SELECT ?name WHERE {\n  ?city rdfs:label ?name .\n}"},
        }
        note = export.make_note(page, self.captured)
        self.assertIn("## German cities\n\n```sparql\nSELECT ?name WHERE {", note)
        self.assertIn("| Berlin | 3700577 |", note)
        self.assertLess(note.index("```sparql"), note.index("| Berlin"))
        self.assertEqual(note.count("SELECT"), 1)

    def test_qlever_similarly_named_path_is_not_special_cased(self):
        page = {**self.page, "url": "https://wikidata.qlever.dev/wikidatabase"}
        self.assertIn("useful article", export.make_note(page, self.captured))

    def test_qlever_omits_rendered_editor_duplicate_but_preserves_query_spacing(self):
        query = "SELECT ?name WHERE {\n\n  ?city rdfs:label ?name .\n}"
        page = {
            **self.page, "url": "https://wikidata.qlever.dev/wikidata",
            "html": """<html><body><article>
            <p>Query results explain the matching cities and their labels.</p>
            <div class="monaco-editor vs"><div>SELECT&nbsp;?name</div>
            <div>?city&nbsp;rdfs:label&nbsp;?name</div></div>
            </article></body></html>""",
            "site_data": {"type": "qlever-wikidata", "name": "Cities", "query": query},
        }
        note = export.make_note(page, self.captured)
        self.assertIn("Query results explain", note)
        self.assertEqual(note.count("SELECT"), 1)
        self.assertIn(f"```sparql\n{query}\n```", note)

    def test_other_sites_keep_monaco_editor_content(self):
        page = {**self.page, "html": """<html><body><article>
        <p>Editor contents form part of this article and should remain visible.</p>
        <div class="monaco-editor">An unrelated example in the editor.</div>
        </article></body></html>"""}
        self.assertIn("An unrelated example", export.make_note(page, self.captured))

    @unittest.skipUnless(shutil.which("node"), "Node.js is needed to exercise browser JavaScript")
    def test_qlever_capture_selects_only_active_wikidata_tab(self):
        harness = r"""
const capture = process.argv[1];
const scenario = process.argv[2];
const state = {backends: {
  wikidata: {activeTabId: "tab-2", tabs: [
    {id: "tab-1", name: "Other", content: "SELECT * {}"},
    {id: "tab-2", name: "German cities", content: "SELECT ?city\nWHERE {}"}
  ]},
  other: {activeTabId: "tab-3", tabs: [{id: "tab-3", name: "Private", content: "secret"}]}
}};
global.Node = {ELEMENT_NODE: 1, TEXT_NODE: 3};
global.CSS = {escape: value => value};
global.location = scenario === "other"
  ? {hostname: "example.com", pathname: "/wikidata", href: "https://example.com/wikidata"}
  : {hostname: "wikidata.qlever.dev",
     pathname: scenario === "shared" ? "/wikidata/zec2gF" :
       scenario === "other_path" ? "/wikidatabase" : "/wikidata",
     href: "https://wikidata.qlever.dev/wikidata"};
global.localStorage = {getItem: key => {
  if (scenario === "other" || scenario === "other_path") throw Error("Must not read storage on unrelated pages");
  return scenario === "missing" ? null : JSON.stringify(state);
}};
global.document = {contentType: "text/html", title: "Qlue-UI", head: null, body: null,
  querySelector: selector => selector === '#tabBar [data-tab-name="tab-2"]'
    ? {classList: {contains: name => name === "font-bold"}} : null};
console.log(eval(capture));
"""
        result = subprocess.run(["node", "-e", harness, export.CAPTURE_JS], text=True,
                                capture_output=True, check=True)
        data = json.loads(result.stdout)
        self.assertEqual(data["site_data"], {"type": "qlever-wikidata", "name": "German cities",
                                             "query": "SELECT ?city\nWHERE {}"})
        self.assertNotIn("secret", result.stdout)
        shared = subprocess.run(["node", "-e", harness, export.CAPTURE_JS, "shared"],
                                text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(shared.stdout)["site_data"], data["site_data"])
        for scenario in ("other", "other_path"):
            other = subprocess.run(["node", "-e", harness, export.CAPTURE_JS, scenario],
                                   text=True, capture_output=True, check=True)
            self.assertIsNone(json.loads(other.stdout)["site_data"])
        missing = subprocess.run(["node", "-e", harness, export.CAPTURE_JS, "missing"],
                                 text=True, capture_output=True)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("QLever active query is unavailable", missing.stderr)

    def test_preserves_mathml_latex_and_surrounding_text(self):
        page = {**self.page, "html": r'''<html><body><article><p>The core equation
        <math alttext="L = \lambda W"><mi>L</mi></math> describes a system
        with a queue. This sentence provides enough surrounding text to extract.</p>
        </article></body></html>'''}
        note = export.make_note(page, self.captured)
        self.assertIn(r"$L = \lambda W$", note)
        self.assertIn("describes a system", note)

    def test_preserves_hidden_mathml_from_live_wikipedia_dom(self):
        page = {**self.page, "html": r'''<html><body><article><p>The core equation is:</p>
        <dl><dd><span class="mwe-math-mathml-a11y" style="display: none">
        <math data-mw='{"body":{"extsrc":"L = \\lambda W"}}'><mi>L</mi></math>
        </span><mjx-container><svg></svg></mjx-container></dd></dl>
        <p>This equation describes a queueing system and is an important result.</p>
        </article></body></html>'''}
        self.assertIn(r"$L = \lambda W$", export.make_note(page, self.captured))

    def test_empty_extraction_never_writes(self):
        with patch.object(export.trafilatura, "extract", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "No readable page content"):
                export.make_note(self.page, self.captured)

    def test_hidden_payloads_do_not_replace_visible_article(self):
        page = {**self.page, "html": HTML.replace(
            "<article>",
            '<code style="DISPLAY: none !important">'
            + 'LinkedIn advertisement payload. ' * 100 + '</code>'
            + '<div hidden>Hidden advertisement</div><article>',
        )}
        note = export.make_note(page, self.captured)
        self.assertIn("useful article", note)
        self.assertNotIn("advertisement", note)

    def test_reader_body_preserves_structure_without_page_boilerplate(self):
        page = {**self.page, "url": "https://www.linkedin.com/pulse/example/", "html": """
        <html><body><!-- Live Chrome DOM comment -->
        <code style="display:none">Hidden LinkedIn ad configuration</code>
        <article><h1>Example</h1><p>Newsletter navigation and subscriber controls</p>
        <div data-scaffold-immersive-reader-content><div>
        <div class="reader-article-content reader-article-content--content-blocks">
        <h3>1. A quality rule</h3><p>Each order ID must be unique.</p>
        <ul><li>Test the rule automatically.</li></ul>
        <p><a href="/reference">Reference</a><img src="/slide.png" alt="Slide"></p>
        <pre><code>select count(*) from orders;</code></pre>
        <table><tr><th>Rule</th><th>Score</th></tr><tr><td>Unique</td><td>100</td></tr></table>
        <button>Share this article</button>
        </div></div></div></article><aside>Try Premium advertisement</aside>
        </body></html>"""}
        note = export.make_note(page, self.captured)
        self.assertIn("### 1. A quality rule", note)
        self.assertIn("Each order ID must be unique.", note)
        self.assertIn("* Test the rule automatically.", note)
        self.assertIn("[Reference](https://www.linkedin.com/reference)", note)
        self.assertIn("![Slide](https://www.linkedin.com/slide.png)", note)
        self.assertIn("select count(*) from orders;", note)
        self.assertIn("| Unique | 100 |", note)
        for noise in ("Hidden LinkedIn", "subscriber controls", "Try Premium", "Share this article"):
            self.assertNotIn(noise, note)

    def test_semantic_article_body_is_preserved(self):
        page = {**self.page, "html": """
        <html><body><div itemprop="articleBody"><h2>Short but meaningful</h2>
        <p>Keep this paragraph even on a noisy page.</p></div>
        <aside>Unrelated sidebar</aside></body></html>"""}
        note = export.make_note(page, self.captured)
        self.assertIn("## Short but meaningful", note)
        self.assertNotIn("Unrelated sidebar", note)

    def test_linkedin_messaging_thread_extracts_messages(self):
        page = {
            **self.page,
            "url": "https://www.linkedin.com/messaging/thread/2-example/",
            "html": """<html><body><div data-embedded-iframe="true"><main>
            <ul class="msg-s-message-list-content">
              <li class="msg-s-message-list__event">
                <time class="msg-s-message-list__time-heading">Dec 18</time>
                <span class="msg-s-message-group__name">Example Sender</span>
                <time class="msg-s-message-group__timestamp">11:22 PM</time>
                <p class="msg-s-event-listitem__body">Please read the <a href="https://example.com/docs">documentation</a>.</p>
              </li>
            </ul></main></div></body></html>""",
        }
        note = export.make_note(page, self.captured)
        self.assertIn("## Dec 18", note)
        self.assertIn("### **Example Sender** (11:22 PM)", note)
        self.assertIn("[documentation](https://example.com/docs)", note)

    def test_linkedin_missing_or_hidden_article_fails_instead_of_exporting_ads(self):
        for body in ("", '<div class="reader-article-content" hidden>Not loaded</div>'):
            with self.subTest(body=body):
                page = {**self.page, "url": "https://www.linkedin.com/pulse/example/",
                        "html": f"<html><body>{body}<p>Try Premium today.</p></body></html>"}
                with self.assertRaisesRegex(RuntimeError, "article body is missing"):
                    export.make_note(page, self.captured)

    def test_preserves_existing_export(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = export.write_note("first\n", self.page["title"], self.captured, root)
            second = export.write_note("second\n", self.page["title"], self.captured, root)
            self.assertEqual(first.relative_to(root).parts[:3], ("2026", "2026-12", "2026-12-20"))
            self.assertNotEqual(first, second)
            self.assertEqual(first.read_text(), "first\n")
            self.assertEqual(second.read_text(), "second\n")

    @patch.object(export.subprocess, "run")
    def test_capture_passes_exact_url_as_argument(self, run):
        run.return_value.stdout = json.dumps(self.page)
        self.assertEqual(export.fetch_tab(self.page["url"]), self.page)
        self.assertEqual(run.call_args.args[0][-4:], ["--", self.page["url"], export.CAPTURE_JS, ""])

    @patch.object(export.subprocess, "run")
    def test_queued_capture_uses_same_rendered_snapshot(self, run):
        run.return_value.stdout = json.dumps(self.page)
        self.assertEqual(export.open_and_fetch_tab(self.page["url"]), self.page)
        self.assertEqual(run.call_args.args[0][-5:], ["--", self.page["url"], "60", export.CAPTURE_JS, ""])

    @patch.object(export.subprocess, "run")
    def test_capture_fails_explicitly_for_missing_tab(self, run):
        run.side_effect = subprocess.CalledProcessError(1, "osascript", stderr="No open Chrome tab matches the exact URL.")
        with self.assertRaisesRegex(RuntimeError, "No open Chrome tab"):
            export.fetch_tab(self.page["url"])

    @patch.object(export.subprocess, "run")
    def test_capture_rejects_changed_url(self, run):
        run.return_value.stdout = json.dumps({**self.page, "url": "https://example.com/other"})
        with self.assertRaisesRegex(RuntimeError, "URL changed"):
            export.fetch_tab(self.page["url"])

    def test_github_directory_redirect_requires_verified_matching_location(self):
        url = "https://github.com/cloud-helpers/repo/blob/master/lxc/"
        target = "https://github.com/cloud-helpers/repo/tree/master/lxc"
        headers = Message()
        headers["Location"] = target
        response = HTTPError(url, 301, "Moved", headers, None)
        with patch.object(export, "build_opener") as opener:
            opener.return_value.open.side_effect = response
            self.assertEqual(export.github_directory_redirect(url), target)
            request = opener.return_value.open.call_args.args[0]
            self.assertEqual(request.get_method(), "HEAD")
            headers.replace_header("Location", "https://example.com/other")
            self.assertIsNone(export.github_directory_redirect(url))
            opener.reset_mock()
            self.assertIsNone(export.github_directory_redirect(url + "?token=secret"))
            self.assertIsNone(export.github_directory_redirect(url.replace("github.com", "github.com.example")))
            opener.assert_not_called()

    def test_github_redirect_is_used_only_after_missing_exact_tab(self):
        url = "https://github.com/cloud-helpers/repo/blob/master/lxc/"
        target = "https://github.com/cloud-helpers/repo/tree/master/lxc"
        page = {**self.page, "url": target}
        with patch.object(export, "capture_chrome", side_effect=[export.TabNotFoundError("missing"), page]) as capture, \
             patch.object(export, "github_directory_redirect", return_value=target):
            self.assertEqual(export.fetch_tab(url), page)
            self.assertEqual([call.args[1] for call in capture.call_args_list], [[url], [target]])
        with patch.object(export, "capture_chrome", return_value={**page, "url": url}), \
             patch.object(export, "github_directory_redirect") as redirect:
            export.fetch_tab(url)
            redirect.assert_not_called()
        with patch.object(export, "capture_chrome", side_effect=RuntimeError("Multiple Chrome tabs match")), \
             patch.object(export, "github_directory_redirect") as redirect:
            with self.assertRaisesRegex(RuntimeError, "Multiple Chrome tabs"):
                export.fetch_tab(url)
            redirect.assert_not_called()

    def test_github_redirect_missing_or_changed_tab_fails(self):
        url = "https://github.com/cloud-helpers/repo/blob/master/lxc/"
        target = "https://github.com/cloud-helpers/repo/tree/master/lxc"
        with patch.object(export, "github_directory_redirect", return_value=target), \
             patch.object(export, "capture_chrome", side_effect=[export.TabNotFoundError("missing"), export.TabNotFoundError("missing")]):
            with self.assertRaisesRegex(export.TabNotFoundError, "verified redirect"):
                export.fetch_tab(url)
        with patch.object(export, "github_directory_redirect", return_value=target), \
             patch.object(export, "capture_chrome", side_effect=[export.TabNotFoundError("missing"), self.page]):
            with self.assertRaisesRegex(RuntimeError, "URL changed"):
                export.fetch_tab(url)
        with patch.object(export, "github_directory_redirect", return_value=target), \
             patch.object(export, "capture_chrome", side_effect=[export.TabNotFoundError("missing"), RuntimeError("Multiple Chrome tabs match")]):
            with self.assertRaisesRegex(RuntimeError, "Multiple Chrome tabs"):
                export.fetch_tab(url)

    @patch.object(export.subprocess, "run")
    def test_native_pdf_capture_does_not_require_title_or_html(self, run):
        for url in ("https://arxiv.org/pdf/2111.10692", "https://example.com/paper.PDF?download=1"):
            with self.subTest(url=url):
                page = {"content_type": "application/pdf", "url": url, "title": ""}
                run.return_value.stdout = json.dumps(page)
                self.assertEqual(export.fetch_tab(url), page)
                self.assertEqual(json.loads(run.call_args.args[0][-1]), page)
                self.assertEqual(export.open_and_fetch_tab(url), page)

    @patch.object(export.subprocess, "run")
    def test_unloaded_html_still_fails(self, run):
        run.return_value.stdout = json.dumps({"title": "", "url": self.page["url"], "html": ""})
        with self.assertRaisesRegex(RuntimeError, "incomplete page data"):
            export.fetch_tab(self.page["url"])

    @patch.object(export.subprocess, "run")
    def test_pdf_detected_by_chrome_at_extensionless_url(self, run):
        page = {"content_type": "application/pdf", "url": "https://example.com/download?id=12", "title": ""}
        run.return_value.stdout = json.dumps(page)
        self.assertEqual(export.fetch_tab(page["url"]), page)
        self.assertEqual(run.call_args.args[0][-2:], [export.CAPTURE_JS, ""])

    @patch.object(export, "urlopen")
    def test_pdf_download_creates_linked_pair_with_metadata_and_preserves_exports(self, open_url):
        page = {"content_type": "application/pdf", "url": "https://arxiv.org/pdf/2111.10692", "title": ""}
        pdf = b"%PDF-1.7\nPDF contents\n%%EOF\n"
        response = open_url.return_value.__enter__.return_value
        response.geturl.return_value = "https://arxiv.org/pdf/2111.10692v2"
        response.read.return_value = pdf
        with tempfile.TemporaryDirectory() as temp:
            first = export.export_pdf(page, self.captured, Path(temp), "Papers", "graphs", queue_id="request")
            second = export.export_pdf(page, self.captured, Path(temp))
            self.assertNotEqual(first, second)
            for note in (first, second):
                self.assertEqual(note.with_suffix(".pdf").read_bytes(), pdf)
                self.assertIn(f"[Saved PDF]({note.with_suffix('.pdf').name})", note.read_text())
                self.assertIn('url: "https://arxiv.org/pdf/2111.10692v2"', note.read_text())
                self.assertIn('requested_url: "https://arxiv.org/pdf/2111.10692"', note.read_text())
                self.assertIn('captured: "2026-12-20T12:30:00+00:00"', note.read_text())
                self.assertIn('content_type: "application/pdf"', note.read_text())
            self.assertIn('topic: "Papers"', first.read_text())
            self.assertIn('tags: ["graphs"]', first.read_text())
            self.assertIn('queue_id: "request"', first.read_text())

    @patch.object(export, "urlopen")
    def test_invalid_and_failed_pdf_downloads_write_nothing(self, open_url):
        page = {"content_type": "application/pdf", "url": "https://example.com/paper.pdf", "title": ""}
        response = open_url.return_value.__enter__.return_value
        response.geturl.return_value = page["url"]
        for body, message in ((b"<html>Login</html>", "did not return a PDF"),
                              (b"%PDF-" + b"x" * (50 * 1024 * 1024), "50 MiB")):
            with self.subTest(message=message), tempfile.TemporaryDirectory() as temp:
                response.read.return_value = body
                with self.assertRaisesRegex(RuntimeError, message):
                    export.export_pdf(page, self.captured, Path(temp))
                self.assertEqual(list(Path(temp).iterdir()), [])
        with tempfile.TemporaryDirectory() as temp:
            open_url.side_effect = URLError("unavailable")
            with self.assertRaisesRegex(RuntimeError, "PDF download failed"):
                export.export_pdf(page, self.captured, Path(temp))
            self.assertEqual(list(Path(temp).iterdir()), [])

    def test_pdf_write_failure_does_not_leave_attachment(self):
        with tempfile.TemporaryDirectory() as temp:
            real_link = export.os.link

            def fail_note(source, destination):
                if Path(destination).suffix == ".md":
                    raise OSError("disk full")
                return real_link(source, destination)

            with patch.object(export.os, "link", side_effect=fail_note):
                with self.assertRaisesRegex(OSError, "disk full"):
                    export.write_note("Metadata", "Paper", self.captured, Path(temp), pdf=b"%PDF-")
            self.assertEqual(list(Path(temp).rglob("*.pdf")), [])
            self.assertEqual(list(Path(temp).rglob("*.md")), [])

    def test_existing_pdf_without_note_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory = root / "2026" / "2026-12" / "2026-12-20"
            directory.mkdir(parents=True)
            existing = directory / "12-30-00-paper.pdf"
            existing.write_bytes(b"existing export")
            note = export.write_note("Metadata", "Paper", self.captured, root, pdf=b"%PDF-new")
            self.assertEqual(note.name, "12-30-00-paper-2.md")
            self.assertEqual(existing.read_bytes(), b"existing export")
            self.assertEqual(note.with_suffix(".pdf").read_bytes(), b"%PDF-new")

    @patch.object(export, "fetch_tab")
    @patch.object(export, "export_pdf")
    def test_command_dispatches_pdf_without_html_extraction(self, save_pdf, fetch):
        page = {"content_type": "application/pdf", "url": "https://arxiv.org/pdf/2111.10692", "title": ""}
        fetch.return_value = page
        with patch.object(export, "make_note", side_effect=AssertionError("must not extract HTML")):
            self.assertEqual(export.main([page["url"], "--topic", "Papers"]), 0)
        self.assertEqual(save_pdf.call_args.args[0], page)
        self.assertEqual(save_pdf.call_args.kwargs["topic"], "Papers")

    @patch.object(export, "prefer_markdown", side_effect=lambda page: page)
    @patch.object(export, "open_and_fetch_tab")
    def test_json_cli_contract_records_queue_and_redirect(self, fetch, markdown):
        fetch.return_value = self.page
        entry_id = "0123456789abcdef0123456789abcdef"
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(export.main([
                "https://example.com/original", "--open", "--notes-dir", temp,
                "--queue-id", entry_id, "--json",
            ]), 0)
            result = json.loads(output.getvalue())
            self.assertEqual(set(result), {"note"})
            note = Path(result["note"])
            self.assertTrue(note.is_absolute())
            self.assertTrue(note.is_relative_to(Path(temp).resolve()))
            self.assertIn(f'queue_id: "{entry_id}"', note.read_text())
            self.assertIn('requested_url: "https://example.com/original"', note.read_text())
        fetch.assert_called_once_with("https://example.com/original")

    @patch.object(export, "urlopen")
    def test_pdf_download_with_separated_docs_dir_and_autodetect(self, open_url):
        page = {"content_type": "application/pdf", "url": "https://arxiv.org/pdf/2111.10692", "title": ""}
        pdf = b"%PDF-1.7\nPDF contents\n%%EOF\n"
        response = open_url.return_value.__enter__.return_value
        response.geturl.return_value = page["url"]
        response.read.return_value = pdf
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            notes = base / "kb" / "notes"
            docs = base / "kb" / "documents" / "local"
            docs.mkdir(parents=True)
            note = export.export_pdf(page, self.captured, notes)
            expected_pdf = docs / "2026" / "2026-12" / "2026-12-20" / note.with_suffix(".pdf").name
            self.assertTrue(expected_pdf.is_file())
            self.assertEqual(expected_pdf.read_bytes(), pdf)
            self.assertFalse(note.with_suffix(".pdf").exists())
            expected_rel = f"../../../../documents/local/2026/2026-12/2026-12-20/{expected_pdf.name}"
            self.assertIn(f"[Saved PDF]({expected_rel})", note.read_text())

            custom_docs = base / "custom-docs"
            second = export.export_pdf(page, self.captured, notes, docs_root=custom_docs)
            second_pdf = custom_docs / "2026" / "2026-12" / "2026-12-20" / second.with_suffix(".pdf").name
            self.assertTrue(second_pdf.is_file())
            self.assertNotEqual(note, second)

    @patch.object(export, "fetch_tab")
    def test_secret_urls_are_rejected_before_capture(self, fetch):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(export.main(["https://example.com/?access_token=example"]), 1)
        fetch.assert_not_called()

    def test_author_and_org_naming_for_linkedin_github_substack_and_medium(self):
        # 1. LinkedIn post with DOM author + slug topic
        li_page = {
            "title": "Post | LinkedIn",
            "url": "https://www.linkedin.com/posts/alexrashkov_ontosmith-an-ontology-first-knowledge-share-7542877281619451904-n-8W/",
            "author": "Alex Rashkov",
            "html": "<html><body><article><h2>Feed post</h2><p>OntoSmith builds governed graphs.</p></article></body></html>",
        }
        li_note = export.make_note(li_page, self.captured)
        self.assertIn('author: "Alex Rashkov"', li_note)
        li_slug = export.slugify(export.filename_title(li_note, li_page))
        self.assertTrue(li_slug.startswith("post-linkedin-alex-rashkov-ontosmith"))

        # 2. LinkedIn post without DOM author falls back to URL handle
        li_handle_page = {
            "title": "Post | LinkedIn",
            "url": "https://www.linkedin.com/posts/alindnbrg_knowledgegraphs-openstreetmap-sparql-share-7542930242483609600-d_pP/",
            "html": "<html><body><article><h2>Feed post</h2><p>OpenStreetMap can be queried as a knowledge graph.</p></article></body></html>",
        }
        li_h_note = export.make_note(li_handle_page, self.captured)
        li_h_slug = export.slugify(export.filename_title(li_h_note, li_handle_page))
        self.assertTrue(li_h_slug.startswith("post-linkedin-alindnbrg-knowledgegraphs-openstreetmap"))

        # 3. GitHub repo keeps owner/repo even when H1 omits owner
        gh_page = {
            "title": "google/langextract: Python library",
            "url": "https://github.com/google/langextract",
            "html": "<html><body><article><h1>LangExtract</h1><p>Extract structured information from unstructured text using LLMs.</p></article></body></html>",
        }
        gh_note = export.make_note(gh_page, self.captured)
        self.assertIn('author: "google"', gh_note)
        gh_slug = export.slugify(export.filename_title(gh_note, gh_page))
        self.assertTrue(gh_slug.startswith("google-langextract"))

        # 4. Substack includes publication/author upfront
        sub_page = {
            "title": "Ontology vs Taxonomy vs Knowledge Graph",
            "url": "https://chaiandai.substack.com/p/ontology-vs-taxonomy-vs-knowledge",
            "html": "<html><body><article><h1>Ontology vs Taxonomy vs Knowledge Graph</h1><p>Plain-English guide to ontologies and semantic layers.</p></article></body></html>",
        }
        sub_note = export.make_note(sub_page, self.captured)
        sub_slug = export.slugify(export.filename_title(sub_note, sub_page))
        self.assertTrue(sub_slug.startswith("chaiandai-ontology-vs-taxonomy"))

        # 5. Medium includes author upfront so long titles do not truncate author
        med_page = {
            "title": "DuckDB is threatening BigQuery, Snowflake, Databricks, and Redshift | by Vu Trinh | Medium",
            "url": "https://medium.com/@vutrinh274/duckdb-is-threatening-bigquery-f3ed330342c3",
            "author": "Vu Trinh",
            "html": "<html><body><article><h1>DuckDB is threatening BigQuery, Snowflake, Databricks, and Redshift</h1><p>Deep dive into analytical query engines.</p></article></body></html>",
        }
        med_note = export.make_note(med_page, self.captured)
        med_slug = export.slugify(export.filename_title(med_note, med_page))
        self.assertTrue(med_slug.startswith("vu-trinh-duckdb-is-threatening"))


if __name__ == "__main__":
    unittest.main()
