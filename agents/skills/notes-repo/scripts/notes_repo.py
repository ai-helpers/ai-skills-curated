#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pypdf>=5.0.0",
# ]
# ///
"""Manage a Markdown-first notes repository: init, doc migration, cloud drives, indexing, and search."""

import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit


DEFAULT_NOTES_DIR = Path("memory/kb/notes")
DEFAULT_DOCS_DIR = Path("memory/kb/documents")
DEFAULT_REPOS_DIR = Path("memory/kb/repos")
DEFAULT_CLOUD_CONFIG = Path("memory/kb/cloud-drives.json")
DEFAULT_LOCAL_CLOUD_CONFIG = Path("memory/kb/documents/cloud/local-drives.json")
DEFAULT_REPOS_CONFIG = Path("memory/kb/repos.json")
DEFAULT_LOCAL_REPOS_CONFIG = Path("memory/kb/repos/local-repos.json")
DEFAULT_DB_PATH = Path("build/notes-index.sqlite")
DEFAULT_BINARY_EXTENSIONS = (".pdf", ".odt", ".ods", ".odp", ".docx", ".xlsx", ".pptx", ".epub")
ODF_EXTENSIONS = {".odt", ".ods", ".odp"}
QLEVER_WIKIDATA_ENDPOINT = "https://qlever.cs.uni-freiburg.de/api/wikidata"
QLEVER_OSM_ENDPOINT = "https://qlever.cs.uni-freiburg.de/api/osm-planet"
WIKIDATA_API_ENDPOINT = "https://www.wikidata.org/w/api.php"
GITIGNORE_ENTRIES = (
    "__pycache__/",
    "*.py[cod]",
    "*$py.class",
    ".DS_Store",
    ".venv/",
    "/build/",
    "/memory/kb/documents/",
    "/memory/kb/repos/",
    "/memory/kb/notes/evernote/html/",
)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY,
    path TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    topic TEXT NOT NULL,
    tags TEXT NOT NULL,
    captured TEXT NOT NULL,
    source_kind TEXT NOT NULL,
    doc_links TEXT NOT NULL,
    text TEXT NOT NULL,
    mtime_ns INTEGER NOT NULL,
    size_bytes INTEGER NOT NULL,
    content_sha256 TEXT NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
    title, topic, tags, path, text,
    content='notes', content_rowid='id', tokenize='porter unicode61'
);
CREATE TABLE IF NOT EXISTS local_docs (
    id INTEGER PRIMARY KEY,
    path TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    extension TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    mtime_ns INTEGER NOT NULL,
    note_path TEXT NOT NULL,
    text TEXT NOT NULL,
    content_sha256 TEXT NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS local_docs_fts USING fts5(
    name, path, text,
    content='local_docs', content_rowid='id', tokenize='porter unicode61'
);
CREATE TABLE IF NOT EXISTS cloud_drives (
    drive_id TEXT PRIMARY KEY,
    provider TEXT NOT NULL,
    name TEXT NOT NULL,
    folder_id TEXT NOT NULL,
    mode TEXT NOT NULL,
    mount_path TEXT NOT NULL,
    indexed_at TEXT NOT NULL,
    item_count INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS cloud_docs (
    id INTEGER PRIMARY KEY,
    drive_id TEXT NOT NULL,
    file_id TEXT NOT NULL,
    path TEXT NOT NULL,
    name TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    modified_time TEXT NOT NULL,
    web_view_link TEXT NOT NULL,
    text TEXT NOT NULL,
    UNIQUE(drive_id, file_id)
);
CREATE VIRTUAL TABLE IF NOT EXISTS cloud_docs_fts USING fts5(
    name, path, mime_type, text,
    content='cloud_docs', content_rowid='id', tokenize='porter unicode61'
);
"""


def sha256_bytes(data: bytes) -> str:
    """Return hex SHA-256 digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    """Return hex SHA-256 digest of a file streamed in chunks."""
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def atomic_write_text(path: Path, text: str) -> None:
    """Write text atomically to path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def ensure_gitignore(repo_root: Path) -> list[str]:
    """Append missing standard ignore lines to .gitignore idempotently."""
    gitignore = repo_root / ".gitignore"
    existing = gitignore.read_text(encoding="utf-8").splitlines() if gitignore.exists() else []
    existing_set = {line.strip() for line in existing}
    added = [entry for entry in GITIGNORE_ENTRIES if entry not in existing_set]
    if added or not gitignore.exists():
        lines = existing + added
        atomic_write_text(gitignore, "\n".join(lines).rstrip() + "\n")
    return added


def init_repo(
    repo_root: Path,
    notes_dir: Path = DEFAULT_NOTES_DIR,
    docs_dir: Path = DEFAULT_DOCS_DIR,
    cloud_config: Path = DEFAULT_CLOUD_CONFIG,
    with_templates: bool = False,
    force: bool = False,
) -> dict:
    """Initialize directory layout, .gitignore, cloud config, and optional templates."""
    repo_root = repo_root.resolve()
    created_dirs = []
    for rel in (
        notes_dir / "incoming",
        notes_dir / "processed",
        docs_dir / "local",
        docs_dir / "cloud",
        DEFAULT_REPOS_DIR,
        Path("build"),
    ):
        target = repo_root / rel
        if not target.exists():
            target.mkdir(parents=True, exist_ok=True)
            created_dirs.append(str(rel))

    added_ignores = ensure_gitignore(repo_root)

    config_path = repo_root / cloud_config
    if not config_path.exists():
        atomic_write_text(config_path, json.dumps({"schema_version": 1, "drives": []}, indent=2) + "\n")

    written_templates = []
    if with_templates:
        assets_dir = Path(__file__).resolve().parent.parent / "assets"
        mapping = {
            "Makefile.template": repo_root / "Makefile",
            "AGENTS.md.template": repo_root / "AGENTS.md",
            "pyproject.toml.template": repo_root / "pyproject.toml",
            "local-skill-notes-repo.md": repo_root / ".agents" / "skills" / "notes-repo" / "SKILL.md",
            "local-skill-chrome-tab-export.md": repo_root / ".agents" / "skills" / "chrome-tab-export" / "SKILL.md",
            "local-skill-notes-queue.md": repo_root / ".agents" / "skills" / "notes-queue" / "SKILL.md",
        }
        repo_slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", repo_root.name).strip("-") or "notes-repo"
        for src_name, dest in mapping.items():
            src = assets_dir / src_name
            if src.is_file() and (force or not dest.exists()):
                rendered = src.read_text(encoding="utf-8").replace("__REPO_NAME__", repo_slug)
                atomic_write_text(dest, rendered)
                written_templates.append(str(dest.relative_to(repo_root)))

    return {
        "repo_root": str(repo_root),
        "created_dirs": created_dirs,
        "added_gitignore_entries": added_ignores,
        "cloud_config": str(cloud_config),
        "written_templates": written_templates,
    }


def _iter_notes_files(notes_root: Path):
    """Yield markdown files inside notes_root, excluding queue metadata and evernote/html."""
    for dirpath, dirnames, filenames in os.walk(notes_root):
        current = Path(dirpath)
        rel = current.relative_to(notes_root)
        dirnames[:] = [
            d for d in sorted(dirnames)
            if d not in {".git", "__pycache__", "incoming", "processed"}
            and not (rel == Path("evernote") and d == "html")
        ]
        for filename in sorted(filenames):
            if filename.endswith(".md"):
                yield current / filename


def _git_tracked_set(repo_root: Path) -> set[Path]:
    """Return resolved paths currently tracked by Git in repo_root."""
    try:
        output = subprocess.check_output(
            ["git", "-C", str(repo_root), "ls-files", "-z"],
            stderr=subprocess.DEVNULL,
        )
    except (FileNotFoundError, subprocess.CalledProcessError):
        return set()
    tracked = set()
    for item in output.split(b"\0"):
        if item:
            tracked.add((repo_root / item.decode("utf-8", errors="replace")).resolve())
    return tracked


def _rewrite_markdown_links(note_path: Path, replacements: dict[Path, Path]) -> int:
    """Rewrite Markdown/HTML links in note_path that resolve to moved files."""
    text = note_path.read_text(encoding="utf-8")
    count = 0

    def resolve_and_replace(raw_target: str) -> str | None:
        nonlocal count
        parsed = urlsplit(raw_target)
        if parsed.scheme or parsed.netloc or not parsed.path:
            return None
        target_rel = unquote(parsed.path)
        resolved = (note_path.parent / target_rel).resolve()
        new_dest = replacements.get(resolved)
        if new_dest is None:
            return None
        new_rel = Path(os.path.relpath(new_dest, start=note_path.parent)).as_posix()
        if parsed.fragment:
            new_rel = f"{new_rel}#{parsed.fragment}"
        count += 1
        return new_rel

    def md_sub(match: re.Match) -> str:
        prefix, target, suffix = match.group(1), match.group(2), match.group(3)
        replaced = resolve_and_replace(target)
        return f"{prefix}{replaced}{suffix}" if replaced is not None else match.group(0)

    def html_sub(match: re.Match) -> str:
        prefix, target, suffix = match.group(1), match.group(2), match.group(3)
        replaced = resolve_and_replace(target)
        return f"{prefix}{replaced}{suffix}" if replaced is not None else match.group(0)

    updated = re.sub(r"(\[[^\]]*\]\()([^)\s]+)(\))", md_sub, text)
    updated = re.sub(r'(\bhref\s*=\s*["\'])([^"\']+)(["\'])', html_sub, updated)
    if updated != text:
        atomic_write_text(note_path, updated)
    return count


def migrate_documents(
    repo_root: Path,
    notes_dir: Path = DEFAULT_NOTES_DIR,
    docs_local_dir: Path = DEFAULT_DOCS_DIR / "local",
    extensions: tuple[str, ...] = DEFAULT_BINARY_EXTENSIONS,
    apply: bool = False,
    git_untrack: bool = False,
) -> dict:
    """Move binary documents from notes_dir to docs_local_dir and update Markdown links."""
    repo_root = repo_root.resolve()
    notes_root = (repo_root / notes_dir).resolve()
    docs_root = (repo_root / docs_local_dir).resolve()
    ext_set = {ext.lower() for ext in extensions}

    if not notes_root.is_dir():
        raise FileNotFoundError(f"Notes directory not found: {notes_root}")

    tracked = _git_tracked_set(repo_root)
    planned_moves = []
    replacements: dict[Path, Path] = {}
    conflicts = []

    for dirpath, dirnames, filenames in os.walk(notes_root):
        current = Path(dirpath)
        rel_dir = current.relative_to(notes_root)
        dirnames[:] = [
            d for d in sorted(dirnames)
            if d not in {".git", "__pycache__", "incoming", "processed"}
            and not (rel_dir == Path("evernote") and d == "html")
        ]
        for filename in sorted(filenames):
            src = (current / filename).resolve()
            if src.suffix.lower() not in ext_set:
                continue
            rel = src.relative_to(notes_root)
            dst = (docs_root / rel).resolve()
            action = "move"
            if dst.exists():
                if sha256_file(src) == sha256_file(dst):
                    action = "deduplicate"
                else:
                    conflicts.append({"source": str(src), "destination": str(dst)})
                    continue
            planned_moves.append({
                "source": str(src.relative_to(repo_root)),
                "destination": str(dst.relative_to(repo_root)),
                "action": action,
                "git_tracked": src in tracked,
            })
            replacements[src] = dst

    if conflicts:
        raise RuntimeError(f"Destination conflicts found: {conflicts}")

    updated_notes = []
    links_rewritten = 0
    untracked_files = []

    if apply:
        docs_root.mkdir(parents=True, exist_ok=True)
        for item in planned_moves:
            src = (repo_root / item["source"]).resolve()
            dst = (repo_root / item["destination"]).resolve()
            dst.parent.mkdir(parents=True, exist_ok=True)
            if item["action"] == "deduplicate":
                src.unlink()
            else:
                shutil.move(str(src), str(dst))
            if git_untrack and item["git_tracked"]:
                subprocess.run(
                    ["git", "-C", str(repo_root), "rm", "--cached", "--ignore-unmatch", "--", item["source"]],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                untracked_files.append(item["source"])

        if replacements:
            for md_path in _iter_notes_files(notes_root):
                rewritten = _rewrite_markdown_links(md_path, replacements)
                if rewritten:
                    links_rewritten += rewritten
                    updated_notes.append(str(md_path.relative_to(repo_root)))

    return {
        "applied": apply,
        "planned_count": len(planned_moves),
        "moves": planned_moves,
        "links_rewritten": links_rewritten,
        "updated_notes": updated_notes,
        "git_untracked": untracked_files,
    }


def parse_drive_folder_url(url_or_id: str) -> tuple[str, str]:
    """Extract (folder_id, resource_key) from a Google Drive folder URL or raw ID."""
    candidate = url_or_id.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{10,}", candidate):
        return candidate, ""
    parsed = urlsplit(candidate)
    if parsed.scheme not in ("http", "https") or parsed.hostname not in {"drive.google.com", "www.drive.google.com"}:
        raise ValueError(f"Unsupported Google Drive folder URL or ID: {url_or_id}")
    match = re.search(r"/folders/([A-Za-z0-9_-]+)", parsed.path)
    if not match:
        raise ValueError(f"Could not find folder ID in Google Drive URL: {url_or_id}")
    resource_key = ""
    for key, value in parse_qsl(parsed.query, keep_blank_values=True):
        if key.lower() == "resourcekey":
            resource_key = value
            break
    return match.group(1), resource_key


def load_cloud_config(path: Path) -> dict:
    """Load cloud-drives.json, returning an empty registry if missing."""
    if not path.exists():
        return {"schema_version": 1, "drives": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("drives"), list):
        raise ValueError(f"Invalid cloud config: {path}")
    return data


def load_local_cloud_config(path: Path) -> dict:
    """Load per-machine Git-ignored cloud drive overrides (e.g. mount_path)."""
    if not path.exists():
        return {"schema_version": 1, "drives": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("drives"), dict):
        raise ValueError(f"Invalid local cloud config: {path}")
    return data


def load_merged_cloud_config(
    repo_root: Path,
    cloud_config: Path = DEFAULT_CLOUD_CONFIG,
    local_cloud_config: Path = DEFAULT_LOCAL_CLOUD_CONFIG,
) -> dict:
    """Merge shared cloud-drives.json with local-only mount settings from local-drives.json."""
    shared = load_cloud_config(repo_root / cloud_config)
    local = load_local_cloud_config(repo_root / local_cloud_config)
    local_drives = local.get("drives", {})
    merged = []
    for drive in shared["drives"]:
        did = drive.get("drive_id", "")
        override = local_drives.get(did, {})
        combined = {**drive}
        if isinstance(override, dict) and override.get("mount_path"):
            combined["mount_path"] = override["mount_path"]
        merged.append(combined)
    return {"schema_version": shared.get("schema_version", 1), "drives": merged}


def _portable_mount_path(mount_path: str) -> tuple[str, Path]:
    expanded = Path(mount_path).expanduser().resolve()
    home = Path.home().resolve()
    portable = (
        f"~/{expanded.relative_to(home).as_posix()}"
        if expanded.is_relative_to(home)
        else str(expanded)
    )
    return portable, expanded


def _ensure_cloud_symlink(repo_root: Path, docs_dir: Path, drive_id: str, expanded_mount: Path) -> str | None:
    if not expanded_mount.exists():
        return None
    cloud_dir = repo_root / docs_dir / "cloud"
    cloud_dir.mkdir(parents=True, exist_ok=True)
    link = cloud_dir / drive_id
    if link.is_symlink() or link.exists():
        if link.is_symlink() and link.resolve() != expanded_mount:
            link.unlink()
            link.symlink_to(expanded_mount)
    else:
        link.symlink_to(expanded_mount)
    return str(link.relative_to(repo_root))


def _discover_cloudstorage_mount(drive: dict) -> Path | None:
    """Best-effort discovery under ~/Library/CloudStorage for shared Google Drive/OneDrive folders."""
    cloud_storage = Path.home() / "Library" / "CloudStorage"
    name = drive.get("name", "")
    provider = drive.get("provider", "")
    if not cloud_storage.is_dir() or not name:
        return None
    prefix = "GoogleDrive-" if provider == "gdrive" else "OneDrive-" if provider == "onedrive" else ""
    candidates = []
    for root in sorted(cloud_storage.iterdir()):
        if not root.is_dir() or (prefix and not root.name.startswith(prefix)):
            continue
        for sub in (root / name, root / "My Drive" / name, root / "Shared drives" / name):
            if sub.is_dir():
                candidates.append(sub)
    return candidates[0] if len(candidates) == 1 else None


def cloud_link(
    repo_root: Path,
    drive_id: str | None = None,
    mount_path: str = "",
    cloud_config: Path = DEFAULT_CLOUD_CONFIG,
    local_cloud_config: Path = DEFAULT_LOCAL_CLOUD_CONFIG,
    docs_dir: Path = DEFAULT_DOCS_DIR,
    create_symlink: bool = True,
) -> dict:
    """Bind per-user mount_path in local-drives.json and symlink without modifying shared cloud-drives.json."""
    repo_root = repo_root.resolve()
    shared = load_cloud_config(repo_root / cloud_config)
    targets = [d for d in shared["drives"] if drive_id is None or d["drive_id"] == drive_id]
    if drive_id and not targets:
        raise ValueError(f"Drive {drive_id!r} is not registered in {cloud_config}.")
    if mount_path and len(targets) != 1:
        raise ValueError("Specify --drive-id when passing --mount-path.")

    local_path = repo_root / local_cloud_config
    local_cfg = load_local_cloud_config(local_path)
    linked = []
    for drive in targets:
        did = drive["drive_id"]
        if mount_path:
            portable, expanded = _portable_mount_path(mount_path)
        else:
            discovered = _discover_cloudstorage_mount(drive)
            if discovered is None:
                continue
            portable, expanded = _portable_mount_path(str(discovered))
        local_cfg["drives"][did] = {"mount_path": portable}
        symlink = _ensure_cloud_symlink(repo_root, docs_dir, did, expanded) if create_symlink else None
        linked.append({"drive_id": did, "mount_path": portable, "symlink": symlink})

    atomic_write_text(local_path, json.dumps(local_cfg, indent=2, ensure_ascii=False) + "\n")
    return {"local_config": str(local_cloud_config), "linked": linked}


def cloud_add(
    repo_root: Path,
    drive_id: str,
    name: str,
    provider: str = "gdrive",
    url_or_id: str = "",
    mount_path: str = "",
    mode: str = "cloud-only",
    cloud_config: Path = DEFAULT_CLOUD_CONFIG,
    local_cloud_config: Path = DEFAULT_LOCAL_CLOUD_CONFIG,
    docs_dir: Path = DEFAULT_DOCS_DIR,
    create_symlink: bool = True,
) -> dict:
    """Register shared drive metadata in cloud-drives.json and local mount_path in local-drives.json."""
    if not re.fullmatch(r"drive[0-9]{3,}", drive_id):
        raise ValueError("drive_id must match driveNNN (e.g. drive001).")
    if provider not in {"gdrive", "onedrive", "local"}:
        raise ValueError("provider must be gdrive, onedrive, or local.")
    if mode not in {"cloud-only", "local-mirror"}:
        raise ValueError("mode must be cloud-only or local-mirror.")

    folder_id = ""
    shared_url = ""
    if provider == "gdrive":
        if not url_or_id:
            raise ValueError("--url or folder ID is required for gdrive.")
        folder_id, _ = parse_drive_folder_url(url_or_id)
        shared_url = f"https://drive.google.com/drive/folders/{folder_id}"

    repo_root = repo_root.resolve()
    config_path = repo_root / cloud_config
    cfg = load_cloud_config(config_path)

    entry = {
        "drive_id": drive_id,
        "provider": provider,
        "name": name,
        "folder_id": folder_id,
        "url": shared_url,
        "mode": mode,
    }
    drives = [d for d in cfg["drives"] if d.get("drive_id") != drive_id]
    drives.append(entry)
    drives.sort(key=lambda d: d["drive_id"])
    cfg["drives"] = drives
    atomic_write_text(config_path, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")

    local_entry = None
    symlink_path = None
    if mount_path:
        link_res = cloud_link(
            repo_root, drive_id=drive_id, mount_path=mount_path,
            cloud_config=cloud_config, local_cloud_config=local_cloud_config,
            docs_dir=docs_dir, create_symlink=create_symlink,
        )
        if link_res["linked"]:
            local_entry = link_res["linked"][0]
            symlink_path = local_entry["symlink"]

    return {"entry": entry, "local": local_entry, "symlink": symlink_path}


def _load_repos_registry(path: Path) -> dict:
    if not path.exists():
        return {"schema_version": 1, "repos": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("repos"), list):
        raise ValueError(f"Invalid repos config: {path}")
    return data


def _load_local_repos_config(path: Path) -> dict:
    if not path.exists():
        return {"schema_version": 1, "repos": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("repos"), dict):
        raise ValueError(f"Invalid local repos config: {path}")
    return data


def _ensure_repo_symlink(repo_root: Path, repos_dir: Path, repo_id: str, expanded_path: Path) -> str | None:
    if not expanded_path.is_dir():
        return None
    target_dir = repo_root / repos_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    link = target_dir / repo_id
    if link.is_symlink() or link.exists():
        if link.is_symlink() and link.resolve() != expanded_path:
            link.unlink()
            link.symlink_to(expanded_path)
    else:
        link.symlink_to(expanded_path)
    return str(link.relative_to(repo_root))


def load_merged_repos_config(
    repo_root: Path,
    repos_config: Path = DEFAULT_REPOS_CONFIG,
    local_repos_config: Path = DEFAULT_LOCAL_REPOS_CONFIG,
    repos_dir: Path = DEFAULT_REPOS_DIR,
) -> list[dict]:
    """Merge shared repos.json, local-repos.json, and any direct memory/kb/repos/repoNNN symlinks."""
    shared = _load_repos_registry(repo_root / repos_config)
    local = _load_local_repos_config(repo_root / local_repos_config).get("repos", {})
    by_id: dict[str, dict] = {}
    for entry in shared["repos"]:
        rid = entry.get("repo_id", "")
        if not rid:
            continue
        combined = {**entry}
        override = local.get(rid, {})
        if isinstance(override, dict) and override.get("local_path"):
            combined["local_path"] = override["local_path"]
        link = repo_root / repos_dir / rid
        if link.is_dir():
            combined["symlink"] = str(repos_dir / rid)
            combined.setdefault("local_path", str(link.resolve()))
        by_id[rid] = combined

    dir_root = repo_root / repos_dir
    if dir_root.is_dir():
        for child in sorted(dir_root.iterdir()):
            if re.fullmatch(r"repo[0-9]{3,}", child.name) and child.is_dir() and child.name not in by_id:
                by_id[child.name] = {
                    "repo_id": child.name,
                    "name": child.resolve().name,
                    "url": "",
                    "local_path": str(child.resolve()),
                    "symlink": str(repos_dir / child.name),
                }
    return [by_id[k] for k in sorted(by_id)]


def repo_link(
    repo_root: Path,
    repo_id: str | None = None,
    local_path: str = "",
    repos_config: Path = DEFAULT_REPOS_CONFIG,
    local_repos_config: Path = DEFAULT_LOCAL_REPOS_CONFIG,
    repos_dir: Path = DEFAULT_REPOS_DIR,
) -> dict:
    """Bind per-machine local_path in Git-ignored local-repos.json and symlink memory/kb/repos/repoNNN."""
    repo_root = repo_root.resolve()
    shared = _load_repos_registry(repo_root / repos_config)
    targets = [r for r in shared["repos"] if repo_id is None or r["repo_id"] == repo_id]
    if repo_id and not targets:
        if local_path:
            targets = [{"repo_id": repo_id, "name": Path(local_path).expanduser().name}]
        else:
            raise ValueError(f"Repo {repo_id!r} is not registered in {repos_config}.")
    if local_path and len(targets) != 1:
        raise ValueError("Specify --repo-id when passing --local-path.")

    local_cfg_path = repo_root / local_repos_config
    local_cfg = _load_local_repos_config(local_cfg_path)
    linked = []
    for entry in targets:
        rid = entry["repo_id"]
        if local_path:
            portable, expanded = _portable_mount_path(local_path)
        else:
            candidate = repo_root.parent / entry.get("name", "")
            if not candidate.is_dir():
                continue
            portable, expanded = _portable_mount_path(str(candidate))
        local_cfg["repos"][rid] = {"local_path": portable}
        symlink = _ensure_repo_symlink(repo_root, repos_dir, rid, expanded)
        linked.append({"repo_id": rid, "local_path": portable, "symlink": symlink})

    atomic_write_text(local_cfg_path, json.dumps(local_cfg, indent=2, ensure_ascii=False) + "\n")
    return {"local_config": str(local_repos_config), "linked": linked}


def repo_add(
    repo_root: Path,
    repo_id: str,
    name: str,
    url: str = "",
    local_path: str = "",
    repos_config: Path = DEFAULT_REPOS_CONFIG,
    local_repos_config: Path = DEFAULT_LOCAL_REPOS_CONFIG,
    repos_dir: Path = DEFAULT_REPOS_DIR,
) -> dict:
    """Register shared repo metadata in repos.json and local symlink/path in local-repos.json."""
    if not re.fullmatch(r"repo[0-9]{3,}", repo_id):
        raise ValueError("repo_id must match repoNNN (e.g. repo001).")
    repo_root = repo_root.resolve()
    cfg_path = repo_root / repos_config
    cfg = _load_repos_registry(cfg_path)
    entry = {"repo_id": repo_id, "name": name, "url": url}
    repos = [r for r in cfg["repos"] if r.get("repo_id") != repo_id]
    repos.append(entry)
    repos.sort(key=lambda r: r["repo_id"])
    cfg["repos"] = repos
    atomic_write_text(cfg_path, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")

    linked = None
    symlink = None
    if local_path:
        res = repo_link(
            repo_root, repo_id=repo_id, local_path=local_path,
            repos_config=repos_config, local_repos_config=local_repos_config,
            repos_dir=repos_dir,
        )
        if res["linked"]:
            linked = res["linked"][0]
            symlink = linked["symlink"]
    return {"entry": entry, "local": linked, "symlink": symlink}


def _gws_drive(args: list[str]) -> str:
    """Invoke gws drive files subcommand."""
    try:
        res = subprocess.run(
            ["gws", "drive", "files", *args],
            capture_output=True, text=True, timeout=60, check=True,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("Google Workspace CLI (gws) is required for Drive indexing.") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"gws drive command failed: {exc.stderr.strip() or exc.stdout.strip()}") from exc
    return res.stdout


def _walk_gdrive_folder(
    root_folder_id: str,
    max_items: int = 10000,
    max_depth: int = 12,
    extract_google_docs: bool = False,
    batch_size: int = 25,
) -> list[dict]:
    """Recursively list files inside a Google Drive folder via batched gws calls without downloading binaries."""
    # Verify root folder visibility first; Drive files.list returns empty [] instead of 404 for inaccessible folders.
    _gws_drive([
        "get", "--params",
        json.dumps({"fileId": root_folder_id, "supportsAllDrives": True, "fields": "id,name"}),
    ])
    items: list[dict] = []
    # Map folder_id -> (relative_prefix, depth)
    queue: list[tuple[str, str, int]] = [(root_folder_id, "", 0)]
    seen_folders = {root_folder_id}

    while queue and len(items) < max_items:
        batch = queue[:batch_size]
        del queue[:batch_size]
        prefix_by_parent = {fid: (prefix, depth) for fid, prefix, depth in batch}
        if len(batch) == 1:
            q_clause = f"'{batch[0][0]}' in parents and trashed = false"
        else:
            ors = " or ".join(f"'{fid}' in parents" for fid, _, _ in batch)
            q_clause = f"({ors}) and trashed = false"

        page_token = None
        while len(items) < max_items:
            params = {
                "q": q_clause,
                "supportsAllDrives": True,
                "includeItemsFromAllDrives": True,
                "pageSize": min(1000, max_items - len(items)),
                "fields": "nextPageToken,files(id,name,mimeType,size,modifiedTime,webViewLink,parents)",
            }
            if page_token:
                params["pageToken"] = page_token
            payload = json.loads(_gws_drive(["list", "--params", json.dumps(params)]))
            for f in payload.get("files", []):
                name = f.get("name", "")
                parents = f.get("parents") or []
                parent_id = next((p for p in parents if p in prefix_by_parent), batch[0][0])
                prefix, depth = prefix_by_parent[parent_id]
                rel_path = f"{prefix}/{name}" if prefix else name
                mime = f.get("mimeType", "")
                if mime == "application/vnd.google-apps.folder":
                    if depth + 1 <= max_depth and f["id"] not in seen_folders:
                        seen_folders.add(f["id"])
                        queue.append((f["id"], rel_path, depth + 1))
                    items.append({
                        "file_id": f["id"],
                        "path": rel_path,
                        "name": name,
                        "mime_type": mime,
                        "size_bytes": 0,
                        "modified_time": f.get("modifiedTime", ""),
                        "web_view_link": f.get("webViewLink", ""),
                        "text": "",
                    })
                    continue

                extracted_text = ""
                if extract_google_docs and mime == "application/vnd.google-apps.document":
                    try:
                        extracted_text = _gws_drive([
                            "export",
                            "--params",
                            json.dumps({"fileId": f["id"], "mimeType": "text/plain"}),
                        ])[:100_000]
                    except RuntimeError:
                        extracted_text = ""
                size_raw = f.get("size", "0")
                size_bytes = int(size_raw) if isinstance(size_raw, str) and size_raw.isdigit() else 0
                items.append({
                    "file_id": f["id"],
                    "path": rel_path,
                    "name": name,
                    "mime_type": mime,
                    "size_bytes": size_bytes,
                    "modified_time": f.get("modifiedTime", ""),
                    "web_view_link": f.get("webViewLink", ""),
                    "text": extracted_text,
                })
                if len(items) >= max_items:
                    break
            page_token = payload.get("nextPageToken")
            if not page_token:
                break
    return items


def _is_dataless_cloud_file(path: Path) -> bool:
    """Detect macOS File Provider / iCloud / CloudStorage dataless placeholders without hydrating them."""
    try:
        st = path.lstat()
    except OSError:
        return True
    if st.st_size > 0 and getattr(st, "st_blocks", 1) == 0:
        return True
    flags = getattr(st, "st_flags", 0)
    # UF_COMPRESSED / SF_DATALESS (0x40000000 on macOS)
    return bool(flags & 0x40000000)


def _walk_local_mount(
    mount_root: Path,
    max_items: int = 10000,
    max_depth: int = 12,
    read_cloud_files: bool = False,
) -> list[dict]:
    """Walk a mounted cloud folder (OneDrive / Drive) safely without hydrating dataless placeholders."""
    items: list[dict] = []
    for dirpath, dirnames, filenames in os.walk(mount_root):
        current = Path(dirpath)
        rel_dir = current.relative_to(mount_root)
        depth = 0 if rel_dir == Path(".") else len(rel_dir.parts)
        if depth >= max_depth:
            dirnames[:] = []
        else:
            dirnames[:] = [d for d in sorted(dirnames) if not d.startswith(".")]
        for d in dirnames:
            d_rel = (rel_dir / d).as_posix() if rel_dir != Path(".") else d
            items.append({
                "file_id": d_rel,
                "path": d_rel,
                "name": d,
                "mime_type": "inode/directory",
                "size_bytes": 0,
                "modified_time": "",
                "web_view_link": "",
                "text": "",
            })
            if len(items) >= max_items:
                return items
        for filename in sorted(filenames):
            if filename.startswith("."):
                continue
            full = current / filename
            rel = full.relative_to(mount_root).as_posix()
            try:
                st = full.lstat()
            except OSError:
                continue
            text = ""
            if read_cloud_files and not _is_dataless_cloud_file(full):
                if full.suffix.lower() in {".md", ".txt"} and st.st_size <= 512_000:
                    text = full.read_text(encoding="utf-8", errors="replace")
            items.append({
                "file_id": rel,
                "path": rel,
                "name": filename,
                "mime_type": f"file/{full.suffix.lstrip('.').lower() or 'unknown'}",
                "size_bytes": st.st_size,
                "modified_time": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(timespec="seconds"),
                "web_view_link": "",
                "text": text,
            })
            if len(items) >= max_items:
                return items
    return items


def _ensure_schema(db: sqlite3.Connection) -> None:
    """Create schema tables if missing."""
    db.executescript(SCHEMA_SQL)


def cloud_index(
    repo_root: Path,
    drive_id: str | None = None,
    cloud_config: Path = DEFAULT_CLOUD_CONFIG,
    local_cloud_config: Path = DEFAULT_LOCAL_CLOUD_CONFIG,
    db_path: Path = DEFAULT_DB_PATH,
    max_items: int = 10000,
    max_depth: int = 12,
    extract_google_docs: bool = False,
    read_cloud_files: bool = False,
    prefer_mount: bool = False,
) -> dict:
    """Index one or all registered driveNNN sources into SQLite FTS5."""
    repo_root = repo_root.resolve()
    cfg = load_merged_cloud_config(repo_root, cloud_config, local_cloud_config)
    targets = [d for d in cfg["drives"] if drive_id is None or d["drive_id"] == drive_id]
    if drive_id and not targets:
        raise ValueError(f"Drive {drive_id!r} is not registered in {cloud_config}.")

    target_db = repo_root / db_path
    target_db.parent.mkdir(parents=True, exist_ok=True)
    results = []
    with sqlite3.connect(target_db) as db:
        _ensure_schema(db)
        for drive in targets:
            did = drive["drive_id"]
            provider = drive["provider"]
            mount = Path(drive["mount_path"]).expanduser() if drive.get("mount_path") else None
            if provider == "gdrive" and not (prefer_mount and mount is not None and mount.is_dir()):
                try:
                    items = _walk_gdrive_folder(
                        drive["folder_id"],
                        max_items=max_items,
                        max_depth=max_depth,
                        extract_google_docs=extract_google_docs,
                    )
                except RuntimeError:
                    if mount is not None and mount.is_dir():
                        print(
                            f"Note: {did} ({drive['name']}) is not accessible via current gws account; indexing local mount {mount}.",
                            file=sys.stderr,
                        )
                        items = _walk_local_mount(
                            mount, max_items=max_items, max_depth=max_depth,
                            read_cloud_files=read_cloud_files,
                        )
                    else:
                        raise
            else:
                if mount is None or not mount.is_dir():
                    raise RuntimeError(f"Mount path missing for {did}: {mount}")
                items = _walk_local_mount(
                    mount, max_items=max_items, max_depth=max_depth,
                    read_cloud_files=read_cloud_files,
                )
            print(f"Indexed {did} ({drive['name']}): {len(items)} items.", file=sys.stderr)

            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            db.execute("DELETE FROM cloud_docs WHERE drive_id = ?", (did,))
            db.executemany(
                """INSERT INTO cloud_docs
                   (drive_id, file_id, path, name, mime_type, size_bytes, modified_time, web_view_link, text)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (
                        did, item["file_id"], item["path"], item["name"],
                        item["mime_type"], item["size_bytes"], item["modified_time"],
                        item["web_view_link"], item["text"],
                    )
                    for item in items
                ],
            )
            db.execute(
                """INSERT INTO cloud_drives(drive_id, provider, name, folder_id, mode, mount_path, indexed_at, item_count)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(drive_id) DO UPDATE SET
                     provider=excluded.provider, name=excluded.name, folder_id=excluded.folder_id,
                     mode=excluded.mode, mount_path=excluded.mount_path,
                     indexed_at=excluded.indexed_at, item_count=excluded.item_count""",
                (
                    did, provider, drive["name"], drive.get("folder_id", ""),
                    drive["mode"], drive.get("mount_path", ""), now, len(items),
                ),
            )
            results.append({"drive_id": did, "indexed_items": len(items), "indexed_at": now})
        if results:
            db.execute("INSERT INTO cloud_docs_fts(cloud_docs_fts) VALUES('rebuild')")
        db.commit()
    return {"db": str(db_path), "drives": results}


def _parse_frontmatter(raw: str, fallback_title: str) -> tuple[dict, str]:
    """Fast frontmatter parser supporting JSON/YAML-scalar lines without heavy YAML overhead."""
    if not raw.startswith("---\n") and not raw.startswith("---\r\n"):
        return {"title": fallback_title}, raw
    lines = raw.splitlines()
    end = None
    for idx in range(1, min(len(lines), 80)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        return {"title": fallback_title}, raw

    fields: dict = {}
    for line in lines[1:end]:
        key, sep, val = line.partition(":")
        if not sep:
            continue
        k = key.strip()
        v = val.strip()
        if k not in {"title", "url", "source_url", "topic", "notebook", "tags", "captured", "created"}:
            continue
        if v.startswith(("\"", "[", "{")):
            try:
                fields[k] = json.loads(v)
                continue
            except json.JSONDecodeError:
                pass
        fields[k] = v.strip("\"'")

    body = "\n".join(lines[end + 1:])
    if not fields.get("title"):
        fields["title"] = fallback_title
    return fields, body


def _extract_pdf_text(path: Path) -> str:
    """Extract text from a PDF using pypdf when available."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return ""
    try:
        reader = PdfReader(str(path))
        parts = []
        for page in reader.pages[:200]:
            text = page.extract_text() or ""
            if text:
                parts.append(text)
        return "\n".join(parts)[:500_000]
    except Exception:
        return ""


def _extract_odf_text(path: Path) -> str:
    """Extract plain text from OpenDocument (.odt/.ods/.odp) XML without external dependencies."""
    try:
        with zipfile.ZipFile(path) as archive:
            if "content.xml" not in archive.namelist():
                return ""
            root = ET.fromstring(archive.read("content.xml"))
            texts = [part.strip() for part in root.itertext() if part and part.strip()]
            return " ".join(texts)[:500_000]
    except Exception:
        return ""


def _extract_document_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".pdf":
        return _extract_pdf_text(path)
    if ext in ODF_EXTENSIONS:
        return _extract_odf_text(path)
    return ""


def _escape_turtle_literal(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )


def export_rdf_turtle(db: sqlite3.Connection, output_path: Path) -> int:
    """Export indexed notes, local docs, and cloud drives to RDF Turtle for QLever."""
    lines = [
        "@prefix kb: <urn:notes-repo:> .",
        "@prefix dcterms: <http://purl.org/dc/terms/> .",
        "@prefix schema: <https://schema.org/> .",
        "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
        "",
    ]
    triples = 0
    for row in db.execute(
        "SELECT path, title, url, topic, tags, captured, doc_links FROM notes ORDER BY path"
    ):
        path, title, url, topic, tags_json, captured, doc_links_json = row
        subj = f"<urn:notes-repo:note:{urllib.parse.quote(path, safe='/')}>"
        lines.append(f'{subj} a schema:DigitalDocument ;')
        lines.append(f'  dcterms:title "{_escape_turtle_literal(title)}" ;')
        if url:
            lines.append(f'  schema:url "{_escape_turtle_literal(url)}" ;')
        if topic:
            lines.append(f'  schema:about "{_escape_turtle_literal(topic)}" ;')
        if captured:
            lines.append(f'  dcterms:created "{_escape_turtle_literal(captured)}" ;')
        for tag in json.loads(tags_json or "[]"):
            lines.append(f'  schema:keywords "{_escape_turtle_literal(str(tag))}" ;')
        for doc_rel in json.loads(doc_links_json or "[]"):
            doc_uri = f"<urn:notes-repo:doc:{urllib.parse.quote(doc_rel, safe='/')}>"
            lines.append(f"  schema:associatedMedia {doc_uri} ;")
        lines[-1] = lines[-1].rstrip(" ;") + " ."
        lines.append("")
        triples += 1

    for row in db.execute("SELECT path, name, extension, size_bytes FROM local_docs ORDER BY path"):
        path, name, ext, size_bytes = row
        subj = f"<urn:notes-repo:doc:{urllib.parse.quote(path, safe='/')}>"
        lines.append(f"{subj} a schema:MediaObject ;")
        lines.append(f'  schema:name "{_escape_turtle_literal(name)}" ;')
        lines.append(f'  schema:encodingFormat "{_escape_turtle_literal(ext.lstrip("."))}" ;')
        lines.append(f'  schema:contentSize "{size_bytes}"^^xsd:integer .')
        lines.append("")
        triples += 1

    atomic_write_text(output_path, "\n".join(lines))
    return triples


def build_index(
    repo_root: Path,
    notes_dir: Path = DEFAULT_NOTES_DIR,
    docs_dir: Path = DEFAULT_DOCS_DIR,
    db_path: Path = DEFAULT_DB_PATH,
    rdf_path: Path | None = None,
) -> dict:
    """Build or incrementally update the SQLite FTS5 index for local notes and local docs."""
    repo_root = repo_root.resolve()
    notes_root = (repo_root / notes_dir).resolve()
    docs_local_root = (repo_root / docs_dir / "local").resolve()
    target_db = (repo_root / db_path).resolve()
    target_db.parent.mkdir(parents=True, exist_ok=True)

    if not notes_root.is_dir():
        raise FileNotFoundError(f"Notes directory not found: {notes_root}")

    doc_to_note: dict[str, str] = {}
    notes_updated = 0
    notes_reused = 0
    docs_updated = 0
    docs_reused = 0

    with sqlite3.connect(target_db) as db:
        _ensure_schema(db)
        existing_notes = {
            row[0]: (row[1], row[2], row[3])
            for row in db.execute("SELECT path, mtime_ns, size_bytes, doc_links FROM notes")
        }
        seen_notes = set()
        to_upsert_notes = []

        for md_path in _iter_notes_files(notes_root):
            rel = md_path.relative_to(repo_root).as_posix()
            seen_notes.add(rel)
            st = md_path.stat()
            prev = existing_notes.get(rel)
            if prev and prev[0] == st.st_mtime_ns and prev[1] == st.st_size:
                notes_reused += 1
                for doc_rel in json.loads(prev[2] or "[]"):
                    doc_to_note.setdefault(doc_rel, rel)
                continue

            raw_bytes = md_path.read_bytes()
            raw_text = raw_bytes.decode("utf-8", errors="replace")
            fields, body = _parse_frontmatter(raw_text, md_path.stem)
            title = str(fields.get("title") or md_path.stem)
            url = str(fields.get("url") or fields.get("source_url") or "")
            topic = str(fields.get("topic") or fields.get("notebook") or "")
            tags_raw = fields.get("tags") or []
            tags_list = tags_raw if isinstance(tags_raw, list) else [t.strip() for t in str(tags_raw).split(",") if t.strip()]
            captured = str(fields.get("captured") or fields.get("created") or "")
            source_kind = "evernote" if "/evernote/" in f"/{rel}" else "note"

            linked_docs = []
            for match in re.finditer(r"\[[^\]]*\]\(([^)\s]+)\)", body):
                target = match.group(1)
                if urlsplit(target).scheme:
                    continue
                resolved = (md_path.parent / unquote(target)).resolve()
                if resolved.is_relative_to(repo_root) and resolved.suffix.lower() in DEFAULT_BINARY_EXTENSIONS:
                    doc_rel = resolved.relative_to(repo_root).as_posix()
                    linked_docs.append(doc_rel)
                    doc_to_note.setdefault(doc_rel, rel)

            to_upsert_notes.append((
                rel, title, url, topic, json.dumps(tags_list, ensure_ascii=False),
                captured, source_kind, json.dumps(linked_docs, ensure_ascii=False),
                body[:500_000], st.st_mtime_ns, st.st_size, sha256_bytes(raw_bytes),
            ))
            notes_updated += 1

        stale_notes = set(existing_notes) - seen_notes
        if stale_notes:
            db.executemany("DELETE FROM notes WHERE path = ?", [(p,) for p in stale_notes])
        if to_upsert_notes:
            db.executemany(
                """INSERT INTO notes
                   (path, title, url, topic, tags, captured, source_kind, doc_links, text, mtime_ns, size_bytes, content_sha256)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(path) DO UPDATE SET
                     title=excluded.title, url=excluded.url, topic=excluded.topic, tags=excluded.tags,
                     captured=excluded.captured, source_kind=excluded.source_kind, doc_links=excluded.doc_links,
                     text=excluded.text, mtime_ns=excluded.mtime_ns, size_bytes=excluded.size_bytes,
                     content_sha256=excluded.content_sha256""",
                to_upsert_notes,
            )
        if stale_notes or to_upsert_notes:
            db.execute("INSERT INTO notes_fts(notes_fts) VALUES('rebuild')")

        existing_docs = {
            row[0]: (row[1], row[2], row[3])
            for row in db.execute("SELECT path, mtime_ns, size_bytes, note_path FROM local_docs")
        }
        seen_docs = set()
        to_upsert_docs = []

        if docs_local_root.is_dir():
            for dirpath, dirnames, filenames in os.walk(docs_local_root):
                dirnames[:] = [d for d in sorted(dirnames) if not d.startswith(".")]
                current = Path(dirpath)
                for filename in sorted(filenames):
                    if filename.startswith("."):
                        continue
                    doc_path = current / filename
                    rel = doc_path.relative_to(repo_root).as_posix()
                    seen_docs.add(rel)
                    st = doc_path.stat()
                    linked_note = doc_to_note.get(rel, "")
                    prev = existing_docs.get(rel)
                    if prev and prev[0] == st.st_mtime_ns and prev[1] == st.st_size and prev[2] == linked_note:
                        docs_reused += 1
                        continue
                    extracted = _extract_document_text(doc_path)
                    to_upsert_docs.append((
                        rel, filename, doc_path.suffix.lower(), st.st_size,
                        st.st_mtime_ns, linked_note, extracted, sha256_file(doc_path),
                    ))
                    docs_updated += 1

        stale_docs = set(existing_docs) - seen_docs
        if stale_docs:
            db.executemany("DELETE FROM local_docs WHERE path = ?", [(p,) for p in stale_docs])
        if to_upsert_docs:
            db.executemany(
                """INSERT INTO local_docs
                   (path, name, extension, size_bytes, mtime_ns, note_path, text, content_sha256)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(path) DO UPDATE SET
                     name=excluded.name, extension=excluded.extension, size_bytes=excluded.size_bytes,
                     mtime_ns=excluded.mtime_ns, note_path=excluded.note_path, text=excluded.text,
                     content_sha256=excluded.content_sha256""",
                to_upsert_docs,
            )
        if stale_docs or to_upsert_docs:
            db.execute("INSERT INTO local_docs_fts(local_docs_fts) VALUES('rebuild')")

        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        note_total = db.execute("SELECT count(*) FROM notes").fetchone()[0]
        doc_total = db.execute("SELECT count(*) FROM local_docs").fetchone()[0]
        db.executemany(
            "INSERT OR REPLACE INTO metadata(key, value) VALUES (?, ?)",
            [
                ("schema_version", "1"),
                ("built_at", now),
                ("note_count", str(note_total)),
                ("local_doc_count", str(doc_total)),
            ],
        )
        rdf_triples = None
        if rdf_path is not None:
            rdf_triples = export_rdf_turtle(db, (repo_root / rdf_path).resolve())
        db.commit()

    return {
        "db": str(db_path),
        "built_at": now,
        "notes_total": note_total,
        "notes_updated": notes_updated,
        "notes_reused": notes_reused,
        "local_docs_total": doc_total,
        "local_docs_updated": docs_updated,
        "local_docs_reused": docs_reused,
        "rdf_path": str(rdf_path) if rdf_path else None,
        "rdf_triples": rdf_triples,
    }


def _fts_query(query: str) -> str:
    """Turn arbitrary user search terms into safe SQLite FTS5 prefix/stemmed tokens."""
    raw_tokens = re.findall(r"[^\s\"']+", query.strip())
    tokens = [tok for tok in raw_tokens if re.search(r"\w", tok)] or raw_tokens
    if not tokens:
        raise ValueError("Search query must not be empty.")
    escaped = []
    for tok in tokens:
        clean = tok.replace('"', '""')
        escaped.append(f'"{clean}"*')
    return " ".join(escaped)


def _looks_like_sparql(query: str) -> bool:
    return bool(re.match(r"^\s*(?:PREFIX|BASE|SELECT|ASK|CONSTRUCT|DESCRIBE)\b", query, re.IGNORECASE))


def _http_get_json(url: str, accept: str = "application/json", timeout: int = 20) -> dict:
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "notes-repo/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(f"HTTP query failed ({url.split('?')[0]}): {exc}") from exc


def search_qlever_wikidata(query: str, limit: int = 10, force_sparql: bool = False) -> dict:
    """Query QLever Wikidata endpoint via raw SPARQL or entity-search + SPARQL enrichment."""
    if force_sparql or _looks_like_sparql(query):
        url = f"{QLEVER_WIKIDATA_ENDPOINT}?{urllib.parse.urlencode({'query': query})}"
        data = _http_get_json(url, accept="application/sparql-results+json")
        rows = data.get("results", {}).get("bindings", [])[:limit]
        return {"source": "qlever-wikidata", "mode": "sparql", "results": rows}

    qids = []
    try:
        search_url = f"{WIKIDATA_API_ENDPOINT}?{urllib.parse.urlencode({'action': 'wbsearchentities', 'format': 'json', 'language': 'en', 'limit': limit, 'search': query})}"
        wb = _http_get_json(search_url)
        qids = [item["id"] for item in wb.get("search", []) if re.fullmatch(r"Q[0-9]+", item.get("id", ""))]
    except RuntimeError:
        qids = []

    if qids:
        values = " ".join(f"wd:{qid}" for qid in qids)
        sparql = (
            "PREFIX wd: <http://www.wikidata.org/entity/>\n"
            "PREFIX wdt: <http://www.wikidata.org/prop/direct/>\n"
            "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
            "PREFIX schema: <http://schema.org/>\n"
            "SELECT ?item ?label ?description ?website WHERE {\n"
            f"  VALUES ?item {{ {values} }}\n"
            '  OPTIONAL { ?item rdfs:label ?label . FILTER(LANG(?label) = "en") }\n'
            '  OPTIONAL { ?item schema:description ?description . FILTER(LANG(?description) = "en") }\n'
            "  OPTIONAL { ?item wdt:P856 ?website }\n"
            f"}} LIMIT {limit}"
        )
    else:
        safe = query.replace("\\", "\\\\").replace('"', '\\"')
        sparql = (
            "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
            "PREFIX schema: <http://schema.org/>\n"
            "SELECT ?item ?label ?description WHERE {\n"
            "  ?item rdfs:label ?label .\n"
            f'  FILTER(LANG(?label) = "en" && STRSTARTS(LCASE(?label), LCASE("{safe}")))\n'
            '  OPTIONAL { ?item schema:description ?description . FILTER(LANG(?description) = "en") }\n'
            f"}} LIMIT {limit}"
        )
    url = f"{QLEVER_WIKIDATA_ENDPOINT}?{urllib.parse.urlencode({'query': sparql})}"
    data = _http_get_json(url, accept="application/sparql-results+json")
    rows = []
    for binding in data.get("results", {}).get("bindings", [])[:limit]:
        rows.append({
            "uri": binding.get("item", {}).get("value", ""),
            "label": binding.get("label", {}).get("value", ""),
            "description": binding.get("description", {}).get("value", ""),
            "website": binding.get("website", {}).get("value", ""),
        })
    return {"source": "qlever-wikidata", "mode": "keyword", "results": rows}


def search_qlever_osm(query: str, limit: int = 10, force_sparql: bool = False) -> dict:
    """Query QLever OpenStreetMap endpoint via raw SPARQL or osmkey:name lookup."""
    if force_sparql or _looks_like_sparql(query):
        url = f"{QLEVER_OSM_ENDPOINT}?{urllib.parse.urlencode({'query': query})}"
        data = _http_get_json(url, accept="application/sparql-results+json")
        rows = data.get("results", {}).get("bindings", [])[:limit]
        return {"source": "qlever-osm", "mode": "sparql", "results": rows}

    safe = query.replace("\\", "\\\\").replace('"', '\\"')
    sparql = (
        "PREFIX osmkey: <https://www.openstreetmap.org/wiki/Key:>\n"
        "PREFIX geo: <http://www.opengis.net/ont/geosparql#>\n"
        "SELECT ?item ?name ?centroid ?amenity ?shop ?place WHERE {\n"
        "  ?item osmkey:name ?name .\n"
        f'  FILTER(CONTAINS(LCASE(?name), LCASE("{safe}")))\n'
        "  OPTIONAL { ?item geo:hasCentroid/geo:asWKT ?centroid }\n"
        "  OPTIONAL { ?item osmkey:amenity ?amenity }\n"
        "  OPTIONAL { ?item osmkey:shop ?shop }\n"
        "  OPTIONAL { ?item osmkey:place ?place }\n"
        f"}} LIMIT {limit}"
    )
    url = f"{QLEVER_OSM_ENDPOINT}?{urllib.parse.urlencode({'query': sparql})}"
    data = _http_get_json(url, accept="application/sparql-results+json")
    rows = []
    for binding in data.get("results", {}).get("bindings", [])[:limit]:
        rows.append({
            "uri": binding.get("item", {}).get("value", ""),
            "name": binding.get("name", {}).get("value", ""),
            "centroid": binding.get("centroid", {}).get("value", ""),
            "kind": (
                binding.get("amenity", {}).get("value")
                or binding.get("shop", {}).get("value")
                or binding.get("place", {}).get("value")
                or ""
            ),
        })
    return {"source": "qlever-osm", "mode": "keyword", "results": rows}


def search_local(
    db: sqlite3.Connection,
    query: str,
    include_notes: bool = True,
    include_docs: bool = True,
    drive_ids: list[str] | None = None,
    limit: int = 10,
) -> dict:
    """Execute bounded FTS5 search against notes, local_docs, and/or cloud_docs."""
    fts = _fts_query(query)
    out: dict = {"query": query}

    if include_notes:
        rows = db.execute(
            """SELECT n.path, n.title, n.url, n.topic, n.tags, n.captured, n.doc_links,
                      snippet(notes_fts, 4, '[', ']', '...', 18) AS snippet,
                      bm25(notes_fts) AS rank
               FROM notes_fts
               JOIN notes n ON n.id = notes_fts.rowid
               WHERE notes_fts MATCH ?
               ORDER BY rank
               LIMIT ?""",
            (fts, limit),
        ).fetchall()
        out["notes"] = [
            {
                "path": r[0], "title": r[1], "url": r[2], "topic": r[3],
                "tags": json.loads(r[4] or "[]"), "captured": r[5],
                "doc_links": json.loads(r[6] or "[]"), "snippet": r[7],
            }
            for r in rows
        ]

    if include_docs:
        rows = db.execute(
            """SELECT d.path, d.name, d.extension, d.size_bytes, d.note_path,
                      snippet(local_docs_fts, 2, '[', ']', '...', 18) AS snippet,
                      bm25(local_docs_fts) AS rank
               FROM local_docs_fts
               JOIN local_docs d ON d.id = local_docs_fts.rowid
               WHERE local_docs_fts MATCH ?
               ORDER BY rank
               LIMIT ?""",
            (fts, limit),
        ).fetchall()
        out["local_docs"] = [
            {
                "path": r[0], "name": r[1], "extension": r[2],
                "size_bytes": r[3], "note_path": r[4], "snippet": r[5],
            }
            for r in rows
        ]

    if drive_ids:
        placeholders = ",".join("?" for _ in drive_ids)
        rows = db.execute(
            f"""SELECT c.drive_id, c.path, c.name, c.mime_type, c.size_bytes, c.modified_time, c.web_view_link,
                       snippet(cloud_docs_fts, 3, '[', ']', '...', 18) AS snippet,
                       bm25(cloud_docs_fts) AS rank
                FROM cloud_docs_fts
                JOIN cloud_docs c ON c.id = cloud_docs_fts.rowid
                WHERE cloud_docs_fts MATCH ? AND c.drive_id IN ({placeholders})
                ORDER BY rank
                LIMIT ?""",
            (fts, *drive_ids, limit),
        ).fetchall()
        out["cloud_docs"] = [
            {
                "drive_id": r[0], "path": r[1], "name": r[2], "mime_type": r[3],
                "size_bytes": r[4], "modified_time": r[5], "web_view_link": r[6],
                "snippet": r[7],
            }
            for r in rows
        ]

    return out


def search_linked_repo(
    repo_root: Path,
    repo_id: str,
    query: str,
    limit: int = 10,
) -> dict:
    """Search a linked sibling notes repository's build/notes-index.sqlite read-only."""
    repos = {r["repo_id"]: r for r in load_merged_repos_config(repo_root)}
    entry = repos.get(repo_id)
    if entry is None:
        raise ValueError(f"Linked repo {repo_id!r} is not configured or symlinked under {DEFAULT_REPOS_DIR}.")

    symlink_dir = repo_root / DEFAULT_REPOS_DIR / repo_id
    target_dir = symlink_dir.resolve() if symlink_dir.is_dir() else (
        Path(entry["local_path"]).expanduser().resolve() if entry.get("local_path") else None
    )
    if target_dir is None or not target_dir.is_dir():
        raise FileNotFoundError(f"Linked repo directory not found for {repo_id}; run repo-link.")
    db_file = target_dir / DEFAULT_DB_PATH
    if not db_file.is_file():
        raise FileNotFoundError(
            f"Index database missing in linked repo {repo_id} ({db_file}); run 'notes_repo.py index' there first."
        )
    uri = f"file:{urllib.parse.quote(str(db_file), safe='/')}?mode=ro"
    with contextlib.closing(sqlite3.connect(uri, uri=True)) as remote_db:
        res = search_local(remote_db, query, include_notes=True, include_docs=True, limit=limit)
    return {
        "repo_id": repo_id,
        "name": entry.get("name", target_dir.name),
        "url": entry.get("url", ""),
        **res,
    }


def repo_status(
    repo_root: Path,
    db_path: Path = DEFAULT_DB_PATH,
    cloud_config: Path = DEFAULT_CLOUD_CONFIG,
    local_cloud_config: Path = DEFAULT_LOCAL_CLOUD_CONFIG,
) -> dict:
    """Return index metadata, corpus counts, registered cloud drives, and linked repos."""
    repo_root = repo_root.resolve()
    cfg = load_merged_cloud_config(repo_root, cloud_config, local_cloud_config)
    linked_repos = []
    for r in load_merged_repos_config(repo_root):
        info = {**r, "index_exists": False}
        symlink_dir = repo_root / DEFAULT_REPOS_DIR / r["repo_id"]
        target_dir = symlink_dir.resolve() if symlink_dir.is_dir() else (
            Path(r["local_path"]).expanduser().resolve() if r.get("local_path") else None
        )
        if target_dir is not None and (target_dir / DEFAULT_DB_PATH).is_file():
            info["index_exists"] = True
            uri = f"file:{urllib.parse.quote(str(target_dir / DEFAULT_DB_PATH), safe='/')}?mode=ro"
            with contextlib.closing(sqlite3.connect(uri, uri=True)) as rdb:
                info["notes"] = rdb.execute("SELECT count(*) FROM notes").fetchone()[0]
                info["local_docs"] = rdb.execute("SELECT count(*) FROM local_docs").fetchone()[0]
        linked_repos.append(info)

    target_db = repo_root / db_path
    if not target_db.is_file():
        return {
            "index_exists": False, "db": str(db_path),
            "registered_drives": cfg["drives"], "linked_repos": linked_repos,
        }
    with sqlite3.connect(target_db) as db:
        _ensure_schema(db)
        meta = dict(db.execute("SELECT key, value FROM metadata").fetchall())
        drives = [
            {
                "drive_id": r[0], "provider": r[1], "name": r[2],
                "mode": r[3], "indexed_at": r[4], "item_count": r[5],
            }
            for r in db.execute(
                "SELECT drive_id, provider, name, mode, indexed_at, item_count FROM cloud_drives ORDER BY drive_id"
            ).fetchall()
        ]
        note_count = db.execute("SELECT count(*) FROM notes").fetchone()[0]
        doc_count = db.execute("SELECT count(*) FROM local_docs").fetchone()[0]
    return {
        "index_exists": True,
        "db": str(db_path),
        "metadata": meta,
        "notes": note_count,
        "local_docs": doc_count,
        "indexed_drives": drives,
        "registered_drives": cfg["drives"],
        "linked_repos": linked_repos,
    }


def _extract_dynamic_flags(argv: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Extract --driveNNN and --repoNNN flags so search: --drive001 / --repo001 work naturally."""
    drives = []
    repos = []
    remaining = []
    for token in argv:
        if re.fullmatch(r"--drive[0-9]{3,}", token):
            drives.append(token[2:])
        elif re.fullmatch(r"--repo[0-9]{3,}", token):
            repos.append(token[2:])
        else:
            remaining.append(token)
    return drives, repos, remaining


def bounded_limit(value: str) -> int:
    num = int(value)
    if not 1 <= num <= 50:
        raise argparse.ArgumentTypeError("limit must be between 1 and 50")
    return num


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    dynamic_drives, dynamic_repos, cleaned_argv = _extract_dynamic_flags(raw_argv)

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."), help="Notes repository root")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize notes repository directories and templates")
    p_init.add_argument("--with-templates", action="store_true")
    p_init.add_argument("--force", action="store_true")

    p_mig = sub.add_parser("migrate-docs", help="Move binary docs from notes/ to documents/local/ and update links")
    p_mig.add_argument("--apply", action="store_true", help="Perform moves and link updates (default is dry-run)")
    p_mig.add_argument("--git-untrack", action="store_true", help="Run git rm --cached on moved tracked binaries")

    p_cadd = sub.add_parser("cloud-add", help="Register a driveNNN cloud folder")
    p_cadd.add_argument("--drive-id", required=True, help="Identifier like drive001")
    p_cadd.add_argument("--name", required=True, help="Human-readable folder label")
    p_cadd.add_argument("--provider", default="gdrive", choices=("gdrive", "onedrive", "local"))
    p_cadd.add_argument("--url", default="", help="Google Drive folder URL or folder ID")
    p_cadd.add_argument("--mount-path", default="", help="Optional local CloudStorage mount path (stored in local-drives.json)")
    p_cadd.add_argument("--mode", default="cloud-only", choices=("cloud-only", "local-mirror"))
    p_cadd.add_argument("--no-symlink", action="store_true")

    p_clink = sub.add_parser("cloud-link", help="Bind local mount_path in Git-ignored local-drives.json and symlink driveNNN")
    p_clink.add_argument("--drive-id", default=None, help="Drive ID like drive001 (omit to auto-discover all)")
    p_clink.add_argument("--mount-path", default="", help="Local CloudStorage mount path (auto-discovered if omitted)")
    p_clink.add_argument("--no-symlink", action="store_true")

    p_radd = sub.add_parser("repo-add", help="Register a linked sibling notes repository (repoNNN)")
    p_radd.add_argument("--repo-id", required=True, help="Identifier like repo001")
    p_radd.add_argument("--name", required=True, help="Human-readable repository name")
    p_radd.add_argument("--url", default="", help="Shared Git repository URL")
    p_radd.add_argument("--local-path", default="", help="Local clone path (stored in local-repos.json and symlinked)")

    p_rlink = sub.add_parser("repo-link", help="Bind local_path in Git-ignored local-repos.json and symlink repoNNN")
    p_rlink.add_argument("--repo-id", default=None, help="Repo ID like repo001 (omit to auto-discover sibling dirs)")
    p_rlink.add_argument("--local-path", default="", help="Local clone path")

    p_cidx = sub.add_parser("cloud-index", help="Index one or all registered cloud drives into SQLite")
    p_cidx.add_argument("--drive-id", default=None)
    p_cidx.add_argument("--max-items", type=int, default=10000)
    p_cidx.add_argument("--max-depth", type=int, default=12)
    p_cidx.add_argument("--extract-google-docs", action="store_true")
    p_cidx.add_argument("--read-cloud-files", action="store_true")
    p_cidx.add_argument("--prefer-mount", action="store_true")

    p_idx = sub.add_parser("index", help="Build or incrementally update build/notes-index.sqlite")
    p_idx.add_argument("--rdf", type=Path, default=None, help="Optional RDF Turtle output path")

    p_status = sub.add_parser("status", help="Show index and cloud drive status")

    p_search = sub.add_parser("search", help="Search local notes, local docs, cloud drives, linked repos, Wikidata (--wd), or OSM (--osm)")
    p_search.add_argument("query", nargs="+", help="Search terms or SPARQL query")
    p_search.add_argument("--notes", action="store_true", help="Include local Markdown notes")
    p_search.add_argument("--docs", action="store_true", help="Include local binary documents")
    p_search.add_argument("--drive", action="append", default=[], help="Include cloud drive ID (e.g. drive001)")
    p_search.add_argument("--repo", action="append", default=[], help="Include linked repo ID (e.g. repo001)")
    p_search.add_argument("--all", action="store_true", help="Search local notes, local docs, all cloud drives, and all linked repos")
    p_search.add_argument("--wd", action="store_true", help="Query QLever Wikidata")
    p_search.add_argument("--osm", action="store_true", help="Query QLever OpenStreetMap")
    p_search.add_argument("--sparql", action="store_true", help="Treat --wd/--osm query as raw SPARQL")
    p_search.add_argument("--limit", type=bounded_limit, default=10)

    args = parser.parse_args(cleaned_argv)
    root = args.repo_root.resolve()

    try:
        if args.command == "init":
            result = init_repo(root, with_templates=args.with_templates, force=args.force)
        elif args.command == "migrate-docs":
            result = migrate_documents(root, apply=args.apply, git_untrack=args.git_untrack)
        elif args.command == "cloud-add":
            result = cloud_add(
                root, drive_id=args.drive_id, name=args.name, provider=args.provider,
                url_or_id=args.url, mount_path=args.mount_path, mode=args.mode,
                create_symlink=not args.no_symlink,
            )
        elif args.command == "cloud-link":
            result = cloud_link(
                root, drive_id=args.drive_id, mount_path=args.mount_path,
                create_symlink=not args.no_symlink,
            )
        elif args.command == "repo-add":
            result = repo_add(
                root, repo_id=args.repo_id, name=args.name,
                url=args.url, local_path=args.local_path,
            )
        elif args.command == "repo-link":
            result = repo_link(root, repo_id=args.repo_id, local_path=args.local_path)
        elif args.command == "cloud-index":
            result = cloud_index(
                root, drive_id=args.drive_id, max_items=args.max_items,
                max_depth=args.max_depth, extract_google_docs=args.extract_google_docs,
                read_cloud_files=args.read_cloud_files, prefer_mount=args.prefer_mount,
            )
        elif args.command == "index":
            result = build_index(root, rdf_path=args.rdf)
        elif args.command == "status":
            result = repo_status(root)
        else:
            query_text = " ".join(args.query).strip()
            selected_drives = list(dict.fromkeys([*dynamic_drives, *args.drive]))
            selected_repos = list(dict.fromkeys([*dynamic_repos, *args.repo]))
            explicit_local = args.notes or args.docs or bool(selected_drives) or args.all
            external = args.wd or args.osm
            result = {"query": query_text}
            if args.all:
                selected_repos = list(dict.fromkeys([
                    *selected_repos, *(r["repo_id"] for r in load_merged_repos_config(root)),
                ]))
            if (not external and not selected_repos) or explicit_local:
                db_file = root / DEFAULT_DB_PATH
                if not db_file.is_file():
                    raise FileNotFoundError(
                        f"Index database not found at {db_file}; run 'notes_repo.py index' first."
                    )
                with sqlite3.connect(db_file) as db:
                    _ensure_schema(db)
                    if args.all:
                        selected_drives = [
                            r[0] for r in db.execute("SELECT drive_id FROM cloud_drives ORDER BY drive_id")
                        ]
                        inc_notes, inc_docs = True, True
                    elif explicit_local:
                        inc_notes, inc_docs = args.notes, args.docs
                    else:
                        inc_notes, inc_docs = True, True
                    result["local"] = search_local(
                        db, query_text, include_notes=inc_notes, include_docs=inc_docs,
                        drive_ids=selected_drives, limit=args.limit,
                    )
            if selected_repos:
                result["repos"] = {
                    rid: search_linked_repo(root, rid, query_text, limit=args.limit)
                    for rid in selected_repos
                }
            if args.wd:
                result["wikidata"] = search_qlever_wikidata(query_text, limit=args.limit, force_sparql=args.sparql)
            if args.osm:
                result["osm"] = search_qlever_osm(query_text, limit=args.limit, force_sparql=args.sparql)

        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, RuntimeError, FileNotFoundError, OSError, sqlite3.Error, subprocess.CalledProcessError) as exc:
        print(f"notes-repo: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
