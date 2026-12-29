import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import notes_queue as queue


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.notes = self.root / "notes"
        self.exporter = self.root / "chrome_tab_export.py"
        self.exporter.write_text("# Test placeholder; never executed.\n")
        self.url = "https://example.com/article"

    def exported_note(self, entry, pdf=False):
        directory = self.notes / "2026" / "2026-12" / "2026-12-28"
        directory.mkdir(parents=True, exist_ok=True)
        note = directory / f"article-{entry['id']}.md"
        fields = {"url": entry["url"], "queue_id": entry["id"]}
        if pdf:
            fields["content_type"] = "application/pdf"
            note.with_suffix(".pdf").write_bytes(b"%PDF-1.7\n%%EOF\n")
        note.write_text("---\n" + "\n".join(
            f"{key}: {json.dumps(value)}" for key, value in fields.items()
        ) + "\n---\n\nArticle.\n")
        return note

    def complete_export(self, command, **kwargs):
        entry_id = command[command.index("--queue-id") + 1]
        entry = queue.read_entry(self.notes / "incoming" / f"{entry_id}.json")
        note = self.exported_note(entry)
        return subprocess.CompletedProcess(command, 0, json.dumps({"note": str(note)}), "")

    def test_save_is_dependency_free_and_uses_working_directory(self):
        command = [sys.executable, str(Path(queue.__file__).resolve()), "save", self.url]
        subprocess.run(command, cwd=self.root, check=True, capture_output=True, text=True)
        entries = list((self.root / "memory/kb/notes/incoming").glob("*.json"))
        self.assertEqual(len(entries), 1)
        entry = queue.read_entry(entries[0])
        self.assertEqual(entry["url"], self.url)
        self.assertIsNotNone(datetime.fromisoformat(entry["queued_at"]).utcoffset())

    def test_repeat_saves_preserve_entries_and_reject_secret_urls(self):
        first = queue.save(self.url, self.notes)
        second = queue.save(self.url, self.notes)
        self.assertNotEqual(first, second)
        for url in ("file:///tmp/example", "https://user:password@example.com",
                    "https://example.com/?access_token=example", "https://example.com/a\nb"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                queue.save(url, self.notes)
        self.assertEqual(len(list((self.notes / "incoming").glob("*.json"))), 2)

    def test_process_uses_exporter_cli_and_archives_verified_note(self):
        pending = queue.save(self.url, self.notes)
        with patch.object(queue.subprocess, "run", side_effect=self.complete_export) as run:
            self.assertEqual(queue.process(self.notes, self.exporter), 0)
        command = run.call_args.args[0]
        self.assertEqual(command[:4], ["uv", "run", "--script", str(self.exporter.resolve())])
        self.assertIn("--open", command)
        self.assertIn("--json", command)
        self.assertEqual(command[command.index("--notes-dir") + 1], str(self.notes.resolve()))
        self.assertFalse(pending.exists())
        receipt = json.loads((self.notes / "processed" / pending.name).read_text())
        self.assertTrue((self.notes / receipt["note"]).is_file())

    def test_failure_keeps_request_and_other_entries_continue(self):
        failed = queue.save(self.url, self.notes)
        good = queue.save("https://example.com/other", self.notes)

        def run(command, **kwargs):
            if command[4] == self.url:
                raise subprocess.CalledProcessError(1, command, stderr="Login required")
            return self.complete_export(command)

        with patch.object(queue.subprocess, "run", side_effect=run), \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(queue.process(self.notes, self.exporter), 1)
        self.assertTrue(failed.exists())
        self.assertFalse(good.exists())
        self.assertTrue((self.notes / "processed" / good.name).exists())

    def test_recovers_after_receipt_failure_without_browser_or_duplicate_note(self):
        pending = queue.save(self.url, self.notes)
        with patch.object(queue.subprocess, "run", side_effect=self.complete_export), \
             patch.object(queue, "archive", side_effect=OSError("interrupted")), \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(queue.process(self.notes, self.exporter), 1)
        with patch.object(queue.subprocess, "run", side_effect=AssertionError("must not reopen")):
            self.assertEqual(queue.process(self.notes, self.exporter), 0)
        self.assertFalse(pending.exists())
        self.assertEqual(len(list(self.notes.rglob("*.md"))), 1)

    def test_existing_pdf_requires_attachment_before_archiving(self):
        pending = queue.save("https://example.com/paper.pdf", self.notes)
        note = self.exported_note(queue.read_entry(pending), pdf=True)
        note.with_suffix(".pdf").unlink()
        with patch.object(queue.subprocess, "run", side_effect=AssertionError("must not overwrite")), \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(queue.process(self.notes, self.exporter), 1)
        self.assertTrue(pending.exists())
        self.assertFalse((self.notes / "processed").exists())
        note.with_suffix(".pdf").write_bytes(b"%PDF-1.7\n%%EOF\n")
        self.assertEqual(queue.process(self.notes, self.exporter), 0)

    def test_existing_opendocument_requires_attachment_before_archiving(self):
        for mime, extension in (
            ("application/vnd.oasis.opendocument.text", ".odt"),
            ("application/vnd.oasis.opendocument.spreadsheet", ".ods"),
            ("application/vnd.oasis.opendocument.presentation", ".odp"),
        ):
            with self.subTest(extension=extension):
                pending = queue.save(self.url, self.notes)
                note = self.exported_note(queue.read_entry(pending))
                note.write_text(note.read_text().replace('---\n\nArticle.',
                    f'content_type: "{mime}"\n---\n\nArticle.'))
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(queue.process(self.notes, self.exporter), 1)
                self.assertTrue(pending.exists())
                note.with_suffix(extension).write_bytes(b"attachment")
                self.assertEqual(queue.process(self.notes, self.exporter), 0)

    def test_separated_docs_dir_attachment_verification_and_forwarding(self):
        docs = self.root / "documents" / "local"
        docs.mkdir(parents=True)
        pending = queue.save("https://example.com/paper.pdf", self.notes)
        entry = queue.read_entry(pending)

        def export_to_docs(command, **kwargs):
            self.assertEqual(command[command.index("--docs-dir") + 1], str(docs.resolve()))
            note_dir = self.notes / "2026" / "2026-12" / "2026-12-28"
            doc_dir = docs / "2026" / "2026-12" / "2026-12-28"
            note_dir.mkdir(parents=True, exist_ok=True)
            doc_dir.mkdir(parents=True, exist_ok=True)
            pdf = doc_dir / "paper.pdf"
            pdf.write_bytes(b"%PDF-1.7\n%%EOF\n")
            note = note_dir / "paper.md"
            note.write_text(
                f'---\nurl: "{entry["url"]}"\nqueue_id: "{entry["id"]}"\n'
                'content_type: "application/pdf"\n---\n\n'
                '[Saved PDF](../../../../documents/local/2026/2026-12/2026-12-28/paper.pdf)\n'
            )
            return subprocess.CompletedProcess(command, 0, json.dumps({"note": str(note)}), "")

        with patch.object(queue.subprocess, "run", side_effect=export_to_docs):
            self.assertEqual(queue.process(self.notes, self.exporter), 0)
        self.assertFalse(pending.exists())

        pending2 = queue.save("https://example.com/paper2.pdf", self.notes)
        entry2 = queue.read_entry(pending2)
        note_dir = self.notes / "2026" / "2026-12" / "2026-12-28"
        note2 = note_dir / "paper2.md"
        note2.write_text(
            f'---\nurl: "{entry2["url"]}"\nqueue_id: "{entry2["id"]}"\n'
            'content_type: "application/pdf"\n---\n\n'
            '[Saved PDF](../../../../documents/local/2026/2026-12/2026-12-28/missing.pdf)\n'
        )
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(queue.process(self.notes, self.exporter), 1)
        self.assertTrue(pending2.exists())

    def test_invalid_or_outside_exporter_output_does_not_archive(self):
        pending = queue.save(self.url, self.notes)
        for output in ("not JSON", '{"note": 12}', json.dumps({"note": str(self.exporter)})):
            with self.subTest(output=output), \
                 patch.object(queue.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, output, "")), \
                 contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(queue.process(self.notes, self.exporter), 1)
            self.assertTrue(pending.exists())
        self.assertFalse((self.notes / "processed").exists())

    def test_mismatched_note_identity_is_not_archived(self):
        pending = queue.save(self.url, self.notes)
        entry = queue.read_entry(pending)
        note = self.exported_note({**entry, "url": "https://example.com/different"})
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(queue.process(self.notes, self.exporter), 1)
        self.assertTrue(pending.exists())
        self.assertTrue(note.exists())

    def test_processes_oldest_first_and_preserves_invalid_entries(self):
        newer = queue.save("https://example.com/newer", self.notes)
        older = queue.save("https://example.com/older", self.notes)
        for path, day in ((newer, 28), (older, 27)):
            entry = queue.read_entry(path)
            entry["queued_at"] = datetime(2026, 12, day, tzinfo=timezone.utc).isoformat()
            path.write_text(json.dumps(entry))
        invalid = newer.parent / "broken.json"
        invalid.write_text("{")
        with patch.object(queue.subprocess, "run", side_effect=self.complete_export) as run, \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(queue.process(self.notes, self.exporter), 1)
        self.assertEqual([call.args[0][4] for call in run.call_args_list],
                         ["https://example.com/older", "https://example.com/newer"])
        self.assertTrue(invalid.exists())

    def test_missing_uv_and_conflicting_receipt_are_explicit_failures(self):
        pending = queue.save(self.url, self.notes)
        with patch.object(queue.subprocess, "run", side_effect=FileNotFoundError("uv")), \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(queue.process(self.notes, self.exporter), 1)
        entry = queue.read_entry(pending)
        self.exported_note(entry)
        processed = self.notes / "processed"
        processed.mkdir()
        receipt = processed / pending.name
        receipt.write_text('{"unexpected": true}')
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(queue.process(self.notes, self.exporter), 1)
        self.assertTrue(pending.exists())
        self.assertEqual(receipt.read_text(), '{"unexpected": true}')


if __name__ == "__main__":
    unittest.main()
