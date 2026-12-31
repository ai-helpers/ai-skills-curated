---
name: chrome-tab-export
description: Export an open Chrome tab into a dated Markdown note, or save a PDF with a linked metadata note. Use when the user asks to capture a browser tab, export its loaded article or conversation, or preserve a PDF. For deferred URL saving or batch processing, compose with notes-queue.
license: MIT
compatibility: Browser capture requires macOS, Google Chrome, Python 3.11+, uv, and user-approved Automation access. Google Drive exports require the authenticated Google Workspace CLI (gws).
metadata:
  author: ai-helpers
  version: "1.0.0"
---

# Chrome tab export

Use the bundled [exporter](scripts/chrome_tab_export.py); no private repository
or project-specific Makefile is required.

## Boundaries and setup

For **save this URL for later**, use `notes-queue` instead. Do not fetch or open
a page merely to save its URL.

For **export this open tab now**, confirm the destination working directory.
The default is `memory/kb/notes/` beneath that directory; `--notes-dir` overrides
it. Locate this installed skill's directory, rather than assuming a global or
project-local installation. In the commands below, `CHROME_SKILL` denotes that
resolved directory; do not execute unresolved placeholders.

Capture requires the user's macOS laptop and configured Chrome. Ask the user to
enable **View > Developer > Allow JavaScript from Apple Events** and approve
macOS Automation when necessary. Use exactly one open tab with the requested
HTTP(S) URL, except for the verified GitHub redirect described below. Do not launch another browser profile, copy cookies, or bypass
permissions or host restrictions. If an exact match is absent, GitHub
`/blob/.../` directory URLs may use one uniquely matching `/tree/...` tab only
after an unauthenticated HEAD request verifies GitHub's exact redirect; no
page content or browser credentials are fetched by that check. If the current host cannot capture Chrome,
leave capture for the laptop; do not substitute an unauthenticated HTML fetch.
Google Drive file and Docs/Sheets/Slides URLs are a separate exception: they
use the authenticated `gws` account directly and do not require a matching
Chrome tab. Confirm the authenticated account is appropriate for the file.
Do not assume it is the same account as the browser.

Use the existing `uv` installation. Its script runner resolves the dependencies
declared in the exporter without changing the destination project's manifest.
Do not install dependencies globally.

## Export

Run from the confirmed destination working directory, passing the exact URL as
a single quoted argument:

```sh
uv run --script "$CHROME_SKILL/scripts/chrome_tab_export.py" \
  "https://example.com/article"
```

Optional flags are `--notes-dir "/path/to/notes"`, `--docs-dir "/path/to/documents/local"`, `--topic "Data engineering"`,
and `--tags "quality,metrics"`. Reject URLs containing credentials, tokens, or
other secrets before execution. Do not place sensitive URLs in Git.
When `--docs-dir` is specified (or when `<notes-dir>/../documents/local` already exists), binary attachments (`.pdf`, `.odt`, `.ods`, `.odp`) are stored in the parallel dated directory under that documents root (typically Git-ignored in `notes-repo` repositories) and linked by relative path from the Markdown note. Otherwise, attachments are saved beside the Markdown note.

HTML capture uses the loaded, signed-in tab, filters hidden material, and
preserves readable structure, links, tables, and available equations. Extraction
is best effort: unloaded content and inaccessible frames or shadow roots may
be missing. A missing or duplicate tab is an error, not permission to guess.
Before HTML extraction, the exporter probes the page path with `.md` appended
(before query parameters, without the fragment). If a Markdown document is
available, it preserves that text instead of converting HTML and records
`markdown_url` alongside the original page URL. Source YAML front matter is
omitted in favor of the note's metadata. The probe does not use browser cookies,
follow redirects, or change the tab; it has an eight-second timeout and 2 MiB
limit. Non-Markdown, failed, or invalid responses produce a diagnostic and fall
back to the captured page. This is a site-dependent feature, not a universal web
convention. PDF and site-specific interactive captures skip the probe.
For `wikidata.qlever.dev/wikidata` and its shared-query URLs, the exporter also
captures the active QLever query name and full SPARQL from that backend's saved
tab state, ahead of the loaded results. Result rows not loaded into the page
(for example, beyond an infinite-scroll batch) are not captured. Wait for editing
to finish before capture: QLever saves changes after a short debounce. If the
active query cannot be identified, export fails rather than omitting it.

PDF tabs, including arXiv `/pdf/` URLs, save the original `.pdf` in `--docs-dir` (or `<notes-dir>/../documents/local` if present, otherwise beside the note) and write a simple
Markdown note. The note contains the source URL, timezone-qualified capture
timestamp, topic, tags, and a relative PDF link. Downloads are limited to 50 MiB,
checked for a PDF header, and do **not** reuse browser cookies. Authentication
pages or download failures must remain errors. At extensionless URLs, native PDF
detection depends on Chrome exposing the document or viewer to JavaScript.

Google Drive PDFs are downloaded through `gws`; Google Docs, Sheets, and Slides
are exported respectively as `.odt`, `.ods`, and `.odp`. Each is stored in `--docs-dir` (or `<notes-dir>/../documents/local` if present, otherwise beside the note) and linked from
a Markdown note recording the supplied source URL.
`?usp=sharing` is accepted without requiring an exact Chrome tab URL. Drive
must report `canDownload`; denied or unsupported exports fail without writing a
note. Resource-key links are not supported. Never bypass Drive restrictions.
Drive API exports of Google Workspace formats are limited to 10 MB; PDF downloads
are limited to 50 MiB. A downloadable file is not necessarily suitable for
storage in a given repository: follow the user's confidentiality requirements.

Existing notes and attachments are never overwritten. Filenames include the
detected author or organization (such as LinkedIn post author/handle, GitHub
`owner/repo`, Substack/Medium author, or `arxiv`) whenever available, and
`author` is recorded in front matter when detected. Report the actual output
paths, including both files for a PDF; report incomplete or failed exports
plainly. Do not claim publication merely because local export succeeded.

## Composition with `notes-queue`

The queue skill calls this script with:

```sh
uv run --script "$CHROME_SKILL/scripts/chrome_tab_export.py" \
  "https://example.com/article" --open \
  --notes-dir "/path/to/notes" --queue-id "0123456789abcdef0123456789abcdef" \
  --json
```

`--open` deliberately opens a new tab in the front Chrome window and uses its
signed-in profile. Use it only for requested queue processing or when the user
explicitly wants a new tab opened. `--queue-id` records request identity in the
note; `--json` emits exactly `{"note": "/absolute/path/to/note.md"}` on success.
Errors go to stderr with a nonzero exit status. Do not archive queue entries
yourself; the queue skill verifies this result and manages receipts.

## Git publication

The exporter never pulls, commits, or pushes. Honor the user's requested Git
workflow separately. Inspect changes first and stage only this operation's
outputs; for PDFs include the `.pdf` and its `.md`. Preserve unrelated work.
Do not publish private notes to this public skills repository or any other
public repository without explicit authorization. Claim that a change reached
`main` only after a successful remote update.
