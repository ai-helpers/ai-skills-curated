# `chrome-tab-export`

Standalone public skill for exporting a signed-in Chrome tab to dated Markdown,
or preserving a PDF with a linked metadata note. The Python tool is bundled;
there is no dependency on a private notes repository.

## Install

```sh
npx skills add ai-helpers/ai-skills-curated --skill chrome-tab-export --global
```

Requires macOS, Google Chrome, Python 3.11+, and `uv`. Chrome Automation and
JavaScript from Apple Events must be enabled by the user.

## Use

Ask the agent: **"Export this open Chrome tab into my notes: URL."**
The agent resolves the installed skill directory and runs the bundled script
from your chosen notes working directory:

```sh
uv run --script /path/to/chrome-tab-export/scripts/chrome_tab_export.py \
  "https://arxiv.org/pdf/2111.10692" --notes-dir "/path/to/my-notes"
```

The default output root is `memory/kb/notes/` under the current directory.
`--topic` and `--tags` customize metadata. Existing files are preserved.
If the exact tab URL is absent, a GitHub `/blob/.../` directory URL may match
its `/tree/...` tab after an anonymous HEAD request verifies that exact GitHub
redirect. Duplicate matches remain errors, and no credentials or page content
are used for the redirect check.
PDF downloads do not reuse Chrome cookies and are limited to 50 MiB.
Google Drive files use the authenticated `gws` CLI account, which may differ
from the Chrome account. Shareable and canonical Drive URLs are accepted without
requiring an open tab. Downloadable PDFs are saved as `.pdf`, and Google Docs,
Sheets, and Slides as `.odt`, `.ods`, and `.odp`; each has a linked metadata
note. Drive's `canDownload` permission is required and resource-key links are
not supported. Google Workspace exports have the Drive API's 10 MB limit.
Keep confidential files out of unsuitable repositories even when downloadable.
For ordinary pages, the exporter first tries a public `.md` counterpart before
HTML extraction. Valid Markdown is retained directly, with `markdown_url` in the
note metadata; unsupported sites fall back to the captured HTML with a diagnostic.
The probe uses no browser cookies or redirects and is limited to eight seconds
and 2 MiB. Source YAML front matter is replaced by the note's metadata.
Not every documentation site supports `.md`. PDF and interactive site-specific
captures continue using their existing paths.
For QLever Wikidata, including shared-query URLs, the active query's name and
complete SPARQL are included from the site's saved tab state before the loaded
result rows. Rows not yet loaded by infinite scrolling are not captured.
Finish editing before exporting; if the active
query cannot be identified, the export fails instead of producing an incomplete
note. The rendered editor duplicate is omitted; intentional blank lines in the
query are preserved.

For deferred saving or batch processing, install [notes-queue](../notes-queue).
Its processor calls this exporter through `--open`, `--queue-id`, and `--json`;
it does not duplicate the browser implementation.

The commands do not perform Git operations. Commit both the Markdown and PDF
when publishing a PDF export. Keep private notes out of public repositories.

## Development

Run from this skill's directory with the exporter's dependencies available:

```sh
PYTHONPATH=scripts python3 -m unittest discover -s tests
```

Browser calls are mocked in unit tests; native Chrome capture must be exercised
on macOS.
