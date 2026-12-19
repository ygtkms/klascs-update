#!/usr/bin/env python3
"""Rebuild manifest.json and version.txt from the files in files/.

Run this after copying a new release into files/. It lists every file, works
out its size and MD5, sorts the entries the way the existing manifest is
sorted, keeps the current hostname and writes the new version into both
manifest.json and version.txt. Then run verify_manifest.py and push.

Usage: python tools/make_manifest.py NEW_VERSION [repo_root]
       python tools/make_manifest.py --same-version [repo_root]

--same-version rewrites the entries but keeps the version, for fixing a stale
hash without bumping the release.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_manifest import FILES_DIR, VERSION_RE, md5_of, unsafe_name  # noqa: E402

DEFAULT_HOSTNAME = "https://raw.githubusercontent.com/ygtkms/klascs-update/main/files/"


def build(root: Path, version: str | None) -> dict:
    manifest_path = root / "manifest.json"
    old: dict = {}
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    if version is None:
        version = str(old.get("version", ""))
    if not VERSION_RE.match(version):
        raise SystemExit(f"version {version!r} is not a dotted number like 1.0.16")

    files_root = root / FILES_DIR
    if not files_root.is_dir():
        raise SystemExit(f"{files_root} does not exist")
    entries = []
    for path in files_root.rglob("*"):
        if not path.is_file():
            continue
        name = path.relative_to(files_root).as_posix()
        reason = unsafe_name(name)
        if reason:
            raise SystemExit(f"{name}: {reason}")
        entries.append({"filename": name, "hash": md5_of(path), "size": path.stat().st_size})
    if not entries:
        raise SystemExit(f"{files_root} is empty")
    entries.sort(key=lambda e: e["filename"].lower())

    return {"version": version, "hostname": old.get("hostname", DEFAULT_HOSTNAME), "files": entries}


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if argv else 2
    version = None if argv[0] == "--same-version" else argv[0]
    root = Path(argv[1] if len(argv) > 1 else ".").resolve()
    manifest = build(root, version)
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                                        encoding="utf-8", newline="\n")
    (root / "version.txt").write_text(manifest["version"] + "\n", encoding="utf-8", newline="\n")
    print(f"manifest.json: version {manifest['version']}, {len(manifest['files'])} files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
