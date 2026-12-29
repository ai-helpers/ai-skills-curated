---
name: notes-queue
description: Save HTTP(S) URLs to a durable notes queue without fetching them, or process queued URLs with the chrome-tab-export skill on the user's macOS laptop. Use for save URL, queue URL, export URL for later, notes-queue, or batch note processing. Keeps failed requests pending and successful receipts retry-safe.
license: MIT
compatibility: Saving requires Python 3.11+ on any host. Processing requires macOS, Google Chrome, uv, the installed chrome-tab-export skill, and user-approved Automation access.
metadata:
  author: ai-helpers
  version: "1.0.0"
---

# Notes queue

Use the bundled [queue manager](scripts/notes_queue.py). Saving works without
third-party Python packages, Chrome, a private repository, or a project Makefile.
Browser processing composes with `chrome-tab-export`, which owns the exporter.

## Choose the operation and destination

**Save/queue/export URL for later** means append a queue entry without visiting,
fetching, summarizing, or inspecting the remote page. **Process the queue** means
open pending URLs in Chrome and export their accessible content. Do not silently
turn one operation into the other.

Confirm the notes working directory. The default is `memory/kb/notes/` beneath
the current directory; `--notes-dir` overrides it. Use the same root when saving,
syncing, and processing. Locate the installed skill directories rather than
assuming global or project-local paths. `QUEUE_SKILL` and `CHROME_SKILL` below
denote resolved installed directories; do not run unresolved placeholders.

## Save without fetching

Pass the exact HTTP(S) URL as a single quoted argument:

```sh
python3 "$QUEUE_SKILL/scripts/notes_queue.py" save \
  "https://example.com/article"
```

Add `--notes-dir "/path/to/notes"` to select another root. Do not queue credentials,
tokens, passwords, signed access URLs, or other secrets. Validation rejects
userinfo, whitespace, and common secret query parameter names; it cannot detect
every secret, so inspect the URL before execution.

Success creates a distinct `incoming/<id>.json` containing `id`, the original
`url`, and a timezone-qualified `queued_at`. Repeated saves do not overwrite
older entries. Report the returned path; do not claim the article was exported.

## Process on the laptop

Install `chrome-tab-export` alongside this skill. Run on the user's macOS laptop
with the intended signed-in Chrome window open, Chrome JavaScript from Apple
Events enabled, and macOS Automation approved. Respect permissions and host
restrictions; do not copy cookies or substitute another browser/profile. On a
cloud/Linux host, leave requests pending and explain that browser processing
must run on the configured laptop.

Sync published queue entries to the laptop using the user's Git workflow before
processing. The processor does not pull automatically. From the notes working
directory, run:

```sh
python3 "$QUEUE_SKILL/scripts/notes_queue.py" process \
  --exporter "$CHROME_SKILL/scripts/chrome_tab_export.py"
```

Use `--notes-dir` when the queue has a nondefault root, and `--docs-dir` (or `DOCS_DIR`) when binary attachments belong in a separate documents directory (auto-detected if `<notes-dir>/../documents/local` exists). The processor invokes the
exporter with `uv run --script`, opens URLs in new tabs in the front Chrome
window, and processes older requests first. Do not close user tabs automatically.

Success writes a dated Markdown note, and a linked `.pdf`, `.odt`, `.ods`, or
`.odp` when appropriate. Google Drive exports use the authenticated `gws`
account and do not open a Chrome tab; that account may differ from Chrome's.
The processor verifies the note's request identity, writes a receipt to
`processed/<id>.json`, then removes only the corresponding incoming entry.
Failures remain pending; one failure does not prevent other valid entries from
being attempted. Retries recover already-written notes instead of duplicating
them. A missing attachment or conflicting receipt is an error, not success.

Report exported notes and failures from actual command output. A nonzero exit
status means at least one request failed. Never delete failed entries, fabricate
receipts, or manually mark pending requests complete to make the batch look
successful. Preserve existing notes, PDF attachments, and processed receipts.

## Publish and compose

The queue tool never pulls, commits, or pushes. Honor the user's Git workflow
separately; inspect changes and stage only this operation's queue entries,
exported notes/attachments, receipts, and corresponding incoming-entry removals.
Do not stage unrelated work. For direct-to-main requests, preserve concurrent
remote changes and claim publication only after the push succeeds.

Notes, URLs, and receipts can reveal private information. Never publish them to
this public skills repository or another public repository without explicit
authorization. Public skill installation does not authorize public note storage.

For a one-off export of an **already open** tab, use `chrome-tab-export` directly.
Do not reimplement capture, HTML extraction, or PDF downloading in this skill.
