import contextlib
import io
import json
import sqlite3
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import notes_repo as nr


class NotesRepoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()

    def test_init_scaffolds_layout_and_gitignore_idempotently(self):
        res = nr.init_repo(self.root, with_templates=True)
        self.assertTrue((self.root / "memory/kb/notes/incoming").is_dir())
        self.assertTrue((self.root / "memory/kb/notes/processed").is_dir())
        self.assertTrue((self.root / "memory/kb/documents/local").is_dir())
        self.assertTrue((self.root / "memory/kb/documents/cloud").is_dir())
        self.assertTrue((self.root / "build").is_dir())
        self.assertTrue((self.root / "Makefile").is_file())
        self.assertTrue((self.root / "AGENTS.md").is_file())
        self.assertTrue((self.root / "pyproject.toml").is_file())
        self.assertIn(self.root.name, (self.root / "pyproject.toml").read_text())
        gitignore = (self.root / ".gitignore").read_text()
        self.assertIn("/memory/kb/documents/", gitignore)
        self.assertIn("/build/", gitignore)
        self.assertIn("memory/kb/cloud-drives.json", res["cloud_config"])

        # Re-running init preserves existing Makefile and gitignore lines.
        (self.root / "Makefile").write_text("# custom\n")
        res2 = nr.init_repo(self.root, with_templates=True)
        self.assertEqual((self.root / "Makefile").read_text(), "# custom\n")
        self.assertEqual(res2["added_gitignore_entries"], [])
        self.assertEqual(res2["written_templates"], [])

    def test_migrate_docs_dry_run_and_apply_rewrites_links_and_git_untracks(self):
        nr.init_repo(self.root)
        subprocess.run(["git", "-C", str(self.root), "init"], check=True, capture_output=True)
        note_dir = self.root / "memory/kb/notes/2026/2026-12/2026-12-29"
        note_dir.mkdir(parents=True)
        pdf = note_dir / "11-31-05-guide.pdf"
        pdf.write_bytes(b"%PDF-1.7\nGuide\n%%EOF\n")
        note = note_dir / "11-31-05-guide.md"
        note.write_text(
            '---\ntitle: "Guide"\nurl: "https://example.com/guide.pdf"\ntopic: "docs"\ntags: ["pdf"]\n---\n\n'
            'See [Saved PDF](11-31-05-guide.pdf) and <a href="11-31-05-guide.pdf">link</a>.\n'
        )
        subprocess.run(["git", "-C", str(self.root), "add", str(pdf), str(note)], check=True, capture_output=True)

        dry = nr.migrate_documents(self.root, apply=False, git_untrack=True)
        self.assertFalse(dry["applied"])
        self.assertEqual(dry["planned_count"], 1)
        self.assertTrue(pdf.exists())

        applied = nr.migrate_documents(self.root, apply=True, git_untrack=True)
        self.assertTrue(applied["applied"])
        self.assertEqual(applied["planned_count"], 1)
        self.assertEqual(applied["links_rewritten"], 2)
        expected_pdf = self.root / "memory/kb/documents/local/2026/2026-12/2026-12-29/11-31-05-guide.pdf"
        self.assertFalse(pdf.exists())
        self.assertTrue(expected_pdf.is_file())
        rel_link = "../../../../documents/local/2026/2026-12/2026-12-29/11-31-05-guide.pdf"
        content = note.read_text()
        self.assertIn(f"[Saved PDF]({rel_link})", content)
        self.assertIn(f'href="{rel_link}"', content)
        tracked = subprocess.check_output(["git", "-C", str(self.root), "ls-files"], text=True)
        self.assertNotIn("11-31-05-guide.pdf", tracked)

    def test_index_and_search_notes_local_docs_and_rdf(self):
        nr.init_repo(self.root)
        note_dir = self.root / "memory/kb/notes/2026/2026-12/2026-12-29"
        doc_dir = self.root / "memory/kb/documents/local/2026/2026-12/2026-12-29"
        note_dir.mkdir(parents=True)
        doc_dir.mkdir(parents=True)

        odt_path = doc_dir / "architecture.odt"
        with zipfile.ZipFile(odt_path, "w") as zf:
            zf.writestr("mimetype", "application/vnd.oasis.opendocument.text")
            zf.writestr(
                "content.xml",
                '<office:document-content '
                'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
                'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
                '<text:p>Lakehouse <text:span>governance</text:span> ontology</text:p>'
                '</office:document-content>',
            )

        note_path = note_dir / "architecture.md"
        note_path.write_text(
            '---\ntitle: "Architecture Notes"\nurl: "https://example.com/arch"\ntopic: "Data"\ntags: ["ontology","lakehouse"]\n'
            'captured: "2026-12-29T10:00:00+01:00"\n---\n\n'
            'QLever and knowledge graph notes.\n'
            '[Saved OpenDocument](../../../../documents/local/2026/2026-12/2026-12-29/architecture.odt)\n'
        )

        idx1 = nr.build_index(self.root, rdf_path=Path("build/notes-graph.ttl"))
        self.assertEqual(idx1["notes_total"], 1)
        self.assertEqual(idx1["local_docs_total"], 1)
        self.assertGreaterEqual(idx1["rdf_triples"], 2)
        ttl = (self.root / "build/notes-graph.ttl").read_text()
        self.assertIn("Architecture Notes", ttl)
        self.assertIn("schema:associatedMedia", ttl)

        # Incremental rebuild reuses unchanged entries.
        idx2 = nr.build_index(self.root)
        self.assertEqual(idx2["notes_reused"], 1)
        self.assertEqual(idx2["local_docs_reused"], 1)

        with sqlite3.connect(self.root / "build/notes-index.sqlite") as db:
            res_notes = nr.search_local(db, "QLever", include_notes=True, include_docs=False)
            self.assertEqual(len(res_notes["notes"]), 1)
            self.assertEqual(res_notes["notes"][0]["title"], "Architecture Notes")

            res_docs = nr.search_local(db, "governance ontology", include_notes=False, include_docs=True)
            self.assertEqual(len(res_docs["local_docs"]), 1)
            self.assertEqual(res_docs["local_docs"][0]["note_path"], "memory/kb/notes/2026/2026-12/2026-12-29/architecture.md")

    def test_cloud_add_and_cloud_index_without_downloading_binaries(self):
        nr.init_repo(self.root)
        mount = self.root / "fake_cloud_mount"
        mount.mkdir()
        url = "https://drive.google.com/drive/folders/0BwKITpyjB9nJMTg4NjM5NjEtNGVlMS00MDJmLWJmYTUtOTdhOWY1ZDEyMjVm?resourcekey=0-53U_7MtJ02g0pJwbZRSq8Q&usp=drive_link"
        added = nr.cloud_add(self.root, drive_id="drive001", name="Development", url_or_id=url, mount_path=str(mount))
        self.assertEqual(added["entry"]["folder_id"], "0BwKITpyjB9nJMTg4NjM5NjEtNGVlMS00MDJmLWJmYTUtOTdhOWY1ZDEyMjVm")
        self.assertEqual(added["entry"]["url"], "https://drive.google.com/drive/folders/0BwKITpyjB9nJMTg4NjM5NjEtNGVlMS00MDJmLWJmYTUtOTdhOWY1ZDEyMjVm")
        self.assertNotIn("mount_path", added["entry"])
        self.assertNotIn("resourcekey", json.dumps(added["entry"]))
        shared_text = (self.root / "memory/kb/cloud-drives.json").read_text()
        self.assertNotIn("mount_path", shared_text)
        self.assertNotIn("fake_cloud_mount", shared_text)
        local_cfg = json.loads((self.root / "memory/kb/documents/cloud/local-drives.json").read_text())
        self.assertIn("fake_cloud_mount", local_cfg["drives"]["drive001"]["mount_path"])
        self.assertEqual(added["symlink"], "memory/kb/documents/cloud/drive001")
        self.assertTrue((self.root / "memory/kb/documents/cloud/drive001").is_symlink())

        # A collaborator can re-link a different local mount without altering shared cloud-drives.json.
        mount2 = self.root / "collaborator_mount"
        mount2.mkdir()
        relinked = nr.cloud_link(self.root, drive_id="drive001", mount_path=str(mount2))
        self.assertEqual(relinked["linked"][0]["symlink"], "memory/kb/documents/cloud/drive001")
        self.assertEqual((self.root / "memory/kb/documents/cloud/drive001").resolve(), mount2.resolve())
        self.assertEqual((self.root / "memory/kb/cloud-drives.json").read_text(), shared_text)

        pages = {
            "0BwKITpyjB9nJMTg4NjM5NjEtNGVlMS00MDJmLWJmYTUtOTdhOWY1ZDEyMjVm": {
                "files": [
                    {"id": "sub1", "name": "Semantic-layer", "mimeType": "application/vnd.google-apps.folder", "modifiedTime": "2026-10-04T07:42:15Z", "webViewLink": "https://drive.google.com/drive/folders/sub1"},
                    {"id": "doc1", "name": "Staff Notes", "mimeType": "application/vnd.google-apps.document", "size": "1024", "modifiedTime": "2026-10-05T08:00:00Z", "webViewLink": "https://docs.google.com/document/d/doc1"},
                ]
            },
            "sub1": {
                "files": [
                    {"id": "pdf1", "name": "Ontology.pdf", "mimeType": "application/pdf", "size": "500000", "modifiedTime": "2026-10-06T09:00:00Z", "webViewLink": "https://drive.google.com/file/d/pdf1"}
                ]
            },
        }

        def fake_gws(args):
            op = args[0]
            params = json.loads(args[args.index("--params") + 1])
            if op == "get":
                return json.dumps({"id": params["fileId"], "name": "Development"})
            if op == "list":
                q = params["q"]
                fid = q.split("'")[1]
                return json.dumps(pages[fid])
            if op == "export":
                return "Semantic layer architecture and metric definitions"
            raise AssertionError(f"Unexpected gws call: {args}")

        with patch.object(nr, "_gws_drive", side_effect=fake_gws):
            cidx = nr.cloud_index(self.root, drive_id="drive001", extract_google_docs=True)
        self.assertEqual(cidx["drives"][0]["indexed_items"], 3)

        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = nr.main(["--repo-root", str(self.root), "search", "--drive001", "Ontology"])
        self.assertEqual(rc, 0)
        res = json.loads(out.getvalue())
        self.assertEqual(len(res["local"]["cloud_docs"]), 1)
        self.assertEqual(res["local"]["cloud_docs"][0]["path"], "Semantic-layer/Ontology.pdf")

        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc2 = nr.main(["--repo-root", str(self.root), "search", "--drive001", "metric definitions"])
        self.assertEqual(rc2, 0)
        res2 = json.loads(out.getvalue())
        self.assertEqual(res2["local"]["cloud_docs"][0]["name"], "Staff Notes")

        # Singular/plural stemming & prefix matching: "metric" matches "metrics", "Ontolog" matches "Ontology".
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc3 = nr.main(["--repo-root", str(self.root), "search", "--drive001", "definition"])
        self.assertEqual(rc3, 0)
        res3 = json.loads(out.getvalue())
        self.assertEqual(res3["local"]["cloud_docs"][0]["name"], "Staff Notes")

    def test_search_wd_and_osm_via_qlever_http(self):
        def fake_http(url, accept="application/json", timeout=20):
            if "wikidata.org/w/api.php" in url:
                return {"search": [{"id": "Q108730896"}]}
            if "qlever.cs.uni-freiburg.de/api/wikidata" in url:
                return {"results": {"bindings": [
                    {"item": {"value": "http://www.wikidata.org/entity/Q108730896"},
                     "label": {"value": "QLever"},
                     "description": {"value": "SPARQL engine"}}
                ]}}
            if "qlever.cs.uni-freiburg.de/api/osm-planet" in url:
                return {"results": {"bindings": [
                    {"item": {"value": "https://www.openstreetmap.org/node/1"},
                     "name": {"value": "Decathlon Campus"},
                     "centroid": {"value": "POINT(3.14 50.63)"},
                     "shop": {"value": "sports"}}
                ]}}
            raise AssertionError(f"Unexpected URL: {url}")

        with patch.object(nr, "_http_get_json", side_effect=fake_http):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(nr.main(["--repo-root", str(self.root), "search", "--wd", "--osm", "QLever"]), 0)
            data = json.loads(out.getvalue())
            self.assertEqual(data["wikidata"]["results"][0]["label"], "QLever")
            self.assertEqual(data["osm"]["results"][0]["name"], "Decathlon Campus")

    def test_repo_add_link_and_federated_search_repo001(self):
        priv_repo = self.root / "priv"
        shared_repo = self.root / "shared"
        nr.init_repo(priv_repo)
        nr.init_repo(shared_repo)
        self.assertIn("/memory/kb/repos/", (priv_repo / ".gitignore").read_text())

        # Populate private and shared notes and index both.
        priv_note = priv_repo / "memory/kb/notes/2026/2026-12/2026-12-30/hr-review.md"
        priv_note.parent.mkdir(parents=True, exist_ok=True)
        priv_note.write_text('---\ntitle: "Private HR"\n---\n\nConfidential governance review.\n')
        nr.build_index(priv_repo)

        shared_note = shared_repo / "memory/kb/notes/2026/2026-12/2026-12-30/data-eng.md"
        shared_note.parent.mkdir(parents=True, exist_ok=True)
        shared_note.write_text('---\ntitle: "Data Engineering"\n---\n\nLakehouse pipelines, data engineering, and governance.\n')
        nr.build_index(shared_repo)

        added = nr.repo_add(
            priv_repo, repo_id="repo001", name="shared",
            url="https://github.com/example/shared", local_path=str(shared_repo),
        )
        self.assertEqual(added["symlink"], "memory/kb/repos/repo001")
        self.assertTrue((priv_repo / "memory/kb/repos/repo001").is_symlink())
        self.assertNotIn("local_path", (priv_repo / "memory/kb/repos.json").read_text())

        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = nr.main(["--repo-root", str(priv_repo), "search", "--repo001", "data engineering"])
        self.assertEqual(rc, 0)
        res = json.loads(out.getvalue())
        self.assertNotIn("local", res)
        self.assertEqual(res["repos"]["repo001"]["notes"][0]["title"], "Data Engineering")

        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc_all = nr.main(["--repo-root", str(priv_repo), "search", "--all", "governance"])
        self.assertEqual(rc_all, 0)
        res_all = json.loads(out.getvalue())
        self.assertEqual(len(res_all["local"]["notes"]), 1)
        self.assertEqual(len(res_all["repos"]["repo001"]["notes"]), 1)

        status = nr.repo_status(priv_repo)
        self.assertEqual(status["linked_repos"][0]["repo_id"], "repo001")
        self.assertTrue(status["linked_repos"][0]["index_exists"])
        self.assertEqual(status["linked_repos"][0]["notes"], 1)


if __name__ == "__main__":
    unittest.main()
