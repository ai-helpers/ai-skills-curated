# `notes-queue`

Standalone public skill to save URLs without fetching and process them later
with the composable [chrome-tab-export](../chrome-tab-export) skill.
Queue entries, exported notes, and processed receipts are local files; no
private notes repository is required.

## Install

```sh
npx skills add ai-helpers/ai-skills-curated --skill notes-queue --global
# Also needed for browser processing:
npx skills add ai-helpers/ai-skills-curated --skill chrome-tab-export --global
```

## Save anywhere

Python 3.11+ is sufficient, with no third-party dependencies:

```sh
python3 /path/to/notes-queue/scripts/notes_queue.py save \
  "https://example.com/article" --notes-dir "/path/to/my-notes"
```

Nothing fetches or opens the page. A new `incoming/<id>.json` records its URL and
queue timestamp. Do not save URLs containing secrets.

## Process on macOS

Open Chrome in the intended signed-in profile and approve its Automation
requirements. With `uv` installed, run:

```sh
python3 /path/to/notes-queue/scripts/notes_queue.py process \
  --notes-dir "/path/to/my-notes" \
  --exporter /path/to/chrome-tab-export/scripts/chrome_tab_export.py
```

The default notes root is `memory/kb/notes/` under the current directory, not the
skill installation directory. Processing opens new Chrome tabs. Success writes
dated notes and any PDF or OpenDocument attachments, records a `processed/` receipt, and removes
only the matching incoming request. Failed requests remain in `incoming/`.
PDFs requiring browser cookies may fail because downloads do not reuse them.

No command pulls, commits, or pushes. Use your chosen Git workflow separately
and preserve private storage for private notes.

## Development

Run from this skill's directory:

```sh
PYTHONPATH=scripts python3 -m unittest discover -s tests
```

The tests require only the Python standard library.
