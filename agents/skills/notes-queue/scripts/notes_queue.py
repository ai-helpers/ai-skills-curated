#!/usr/bin/env python3
"""Queue URLs anywhere and process them with the chrome-tab-export skill."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit


NOTES = Path("memory/kb/notes")


def resolve_docs_dir(notes, docs_dir=None):
    """Return the documents root for binary attachments, or None for sibling storage."""
    if docs_dir is not None:
        return Path(docs_dir)
    candidate = Path(notes).parent / "documents" / "local"
    if candidate.is_dir():
        return candidate
    return None


def write_json_once(path, data):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent) as temp:
        json.dump(data, temp, ensure_ascii=False, indent=2)
        temp.write("\n")
        temp.flush()
        os.fsync(temp.fileno())
        os.link(temp.name, path)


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
            raise ValueError("Do not queue URLs containing credentials or secret query parameters.")
    return url


def save(url, notes=NOTES):
    validate_url(url)
    entry = {
        "id": uuid.uuid4().hex,
        "url": url,
        "queued_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    incoming = notes / "incoming"
    incoming.mkdir(parents=True, exist_ok=True)
    path = incoming / f"{entry['id']}.json"
    write_json_once(path, entry)
    return path


def read_entry(path):
    with path.open(encoding="utf-8") as file:
        entry = json.load(file)
    if not isinstance(entry, dict) or set(entry) != {"id", "url", "queued_at"}:
        raise ValueError("Invalid queue entry fields.")
    if not isinstance(entry["id"], str) or not isinstance(entry["url"], str) or not isinstance(entry["queued_at"], str):
        raise ValueError("Invalid queue entry types.")
    if len(entry["id"]) != 32 or any(char not in "0123456789abcdef" for char in entry["id"]) or path.stem != entry["id"]:
        raise ValueError("Queue entry ID does not match its filename.")
    validate_url(entry["url"])
    if datetime.fromisoformat(entry["queued_at"]).utcoffset() is None:
        raise ValueError("Queue timestamp must include a timezone.")
    return entry


def _attachment_exists(note_path, extension, notes, docs_dir=None):
    if note_path.with_suffix(extension).is_file():
        return True
    resolved_notes = notes.resolve()
    resolved_docs = resolve_docs_dir(notes, docs_dir)
    allowed_roots = [resolved_notes, resolved_notes.parent]
    if resolved_docs is not None:
        allowed_roots.append(resolved_docs.resolve())
    content = note_path.read_text(encoding="utf-8")
    for match in re.finditer(r"\[[^\]]+\]\(([^)\s]+)\)", content):
        target = match.group(1)
        if not target.lower().endswith(extension):
            continue
        candidate = (note_path.parent / target).resolve()
        if any(candidate.is_relative_to(root) for root in allowed_roots) and candidate.is_file():
            return True
    return False


def existing_note(notes, entry, docs_dir=None):
    entry_id = entry["id"]
    matches = []
    for path in notes.glob("????/????-??/????-??-??/*.md"):
        with path.open(encoding="utf-8") as file:
            if file.readline().strip() != "---":
                continue
            fields = {}
            closed = False
            for line in file:
                if line.strip() == "---":
                    closed = True
                    break
                key, separator, value = line.partition(": ")
                if separator and key in ("url", "requested_url", "queue_id", "content_type"):
                    fields[key] = value.strip()
            if fields.get("queue_id") != json.dumps(entry_id):
                continue
            if not closed:
                raise RuntimeError(f"Cannot verify previously exported note: {path}")
        matches.append((path, fields))
    if len(matches) > 1:
        raise RuntimeError(f"Multiple notes exist for queue entry {entry_id}; resolve them manually.")
    if matches:
        path, fields = matches[0]
        source = fields.get("requested_url", fields.get("url", "null"))
        if json.loads(source) != entry["url"]:
            raise RuntimeError(f"Previously exported note does not match the queue entry: {path}")
        extensions = {
            "application/pdf": ".pdf",
            "application/vnd.oasis.opendocument.text": ".odt",
            "application/vnd.oasis.opendocument.spreadsheet": ".ods",
            "application/vnd.oasis.opendocument.presentation": ".odp",
        }
        content_type = json.loads(fields.get("content_type", "null"))
        extension = extensions.get(content_type)
        if extension and not _attachment_exists(path, extension, notes, docs_dir=docs_dir):
            raise RuntimeError(f"Previously exported attachment is missing: {path}")
        return path
    return None


def archive(entry, queue_path, note_path, notes):
    processed = notes / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    receipt = processed / queue_path.name
    payload = {"request": entry, "note": str(note_path.relative_to(notes))}
    try:
        write_json_once(receipt, payload)
    except FileExistsError:
        with receipt.open(encoding="utf-8") as file:
            if json.load(file) != payload:
                raise RuntimeError(f"Conflicting processed receipt: {receipt}")
    if read_entry(queue_path) != entry:
        raise RuntimeError(f"Queue entry changed during processing: {queue_path}")
    queue_path.unlink()


def export_entry(entry, notes, exporter, docs_dir=None):
    if not exporter.is_file():
        raise RuntimeError(f"Chrome exporter script is missing: {exporter}; install chrome-tab-export.")
    resolved_docs = resolve_docs_dir(notes, docs_dir)
    command = [
        "uv", "run", "--script", str(exporter.resolve()), entry["url"], "--open",
        "--notes-dir", str(notes.resolve()), "--queue-id", entry["id"], "--json",
    ]
    if resolved_docs is not None:
        command.extend(["--docs-dir", str(resolved_docs.resolve())])
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
    except FileNotFoundError as exc:
        raise RuntimeError("uv is required to process queued URLs.") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"Chrome export failed: {exc.stderr.strip()}") from exc
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Chrome exporter returned invalid JSON; the request remains queued.") from exc
    if not isinstance(data, dict) or set(data) != {"note"} or not isinstance(data["note"], str):
        raise RuntimeError("Chrome exporter returned invalid note data; the request remains queued.")
    path = Path(data["note"]).resolve()
    if not path.is_relative_to(notes.resolve()) or not path.is_file() or existing_note(notes, entry, docs_dir=resolved_docs) != path:
        raise RuntimeError("Cannot verify the exported note; the request remains queued.")
    return path


def process(notes=NOTES, exporter=None, docs_dir=None):
    import fcntl
    notes = notes.resolve()
    resolved_docs = resolve_docs_dir(notes, docs_dir)

    # Keep a process lock outside the repository so it is never committed.
    lock_name = hashlib.sha256(str(notes.resolve()).encode()).hexdigest()
    lock_path = Path(tempfile.gettempdir()) / f"ai-kb-notes-{lock_name}.lock"
    failures = 0
    with lock_path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("The notes queue is already being processed.") from exc
        entries = []
        for path in (notes / "incoming").glob("*.json"):
            try:
                entry = read_entry(path)
                entries.append((datetime.fromisoformat(entry["queued_at"]), entry["id"], path, entry))
            except (ValueError, OSError) as exc:
                failures += 1
                print(f"Failed {path}: {exc}", file=sys.stderr)
        if not entries and not failures:
            print("No queued notes.")
        for _, _, path, entry in sorted(entries):
            try:
                note_path = existing_note(notes, entry, docs_dir=resolved_docs)
                if note_path is None:
                    if exporter is None:
                        raise RuntimeError("An installed chrome-tab-export script is required to process URLs.")
                    note_path = export_entry(entry, notes, Path(exporter), docs_dir=resolved_docs)
                archive(entry, path, note_path, notes)
                print(f"Exported {entry['url']} -> {note_path}")
            except (ValueError, RuntimeError, OSError) as exc:
                failures += 1
                print(f"Failed {path}: {exc}", file=sys.stderr)
    return failures


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    save_parser = subparsers.add_parser("save", help="Queue a URL without opening or fetching it")
    save_parser.add_argument("url", nargs="?", default=os.environ.get("URL"))
    save_parser.add_argument("--notes-dir", type=Path, default=NOTES, help="Destination notes directory, relative to the working directory")
    process_parser = subparsers.add_parser("process", help="Export queued URLs using the front Chrome window")
    process_parser.add_argument("--notes-dir", type=Path, default=NOTES, help="Notes directory containing incoming requests")
    process_parser.add_argument("--docs-dir", type=Path, default=Path(os.environ["DOCS_DIR"]) if os.environ.get("DOCS_DIR") else None, help="Destination documents directory for binary attachments (defaults to <notes_dir>/../documents/local when present)")
    process_parser.add_argument("--exporter", type=Path, required=True, help="Installed chrome-tab-export/scripts/chrome_tab_export.py path")
    args = parser.parse_args(argv)
    try:
        if args.command == "save":
            if not args.url:
                parser.error("a URL is required")
            print(f"Queued {save(args.url, args.notes_dir)}")
        else:
            return 1 if process(args.notes_dir, args.exporter, docs_dir=args.docs_dir) else 0
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
