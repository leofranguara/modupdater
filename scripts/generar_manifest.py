#!/usr/bin/env python3
"""
Genera manifest.json automáticamente a partir de la carpeta files/, config-pack.json y reglas.json.
Se ejecuta de forma automática en GitHub Actions cada vez que un admin sube, edita o borra archivos.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
from pathlib import Path

SKIP_FILENAMES = {".gitkeep", ".ds_store", "thumbs.db", "desktop.ini"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def bump_patch_version(current_version: str) -> str:
    if not current_version:
        return "1.0.0"
    m = re.match(r"^(\d+(?:\.\d+)*?)\.(\d+)$", current_version.strip())
    if m:
        return f"{m.group(1)}.{int(m.group(2)) + 1}"
    if current_version.strip().isdigit():
        return str(int(current_version.strip()) + 1)
    return current_version.strip() + ".1"


def normalize_rel(p: str) -> str:
    return p.replace("\\", "/").lstrip("/")


def is_ignored(rel: str, ignore_exact: set, ignore_prefixes: list, ignore_globs: list) -> bool:
    rel_lower = rel.lower()
    if rel_lower in ignore_exact:
        return True
    for pref in ignore_prefixes:
        if rel_lower.startswith(pref):
            return True
    for pat in ignore_globs:
        if fnmatch.fnmatch(rel_lower, pat):
            return True
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--version", default="")
    parser.add_argument("--changelog", default="")
    args = parser.parse_args()

    repo = Path(args.repo_dir).resolve()
    files_dir = repo / "files"
    manifest_path = repo / "manifest.json"
    config_path = repo / "config-pack.json"
    rules_path = repo / "reglas.json"

    pack_cfg = {}
    if config_path.exists():
        pack_cfg = json.loads(config_path.read_text(encoding="utf-8"))

    pack_name = pack_cfg.get("pack_name", "Cobblemon Extremo 2.0.0")
    base_url = pack_cfg.get(
        "base_url",
        "https://raw.githubusercontent.com/leofranguara/modupdater/main/files/",
    )
    if base_url and not base_url.endswith("/"):
        base_url += "/"

    rules = {}
    if rules_path.exists():
        rules = json.loads(rules_path.read_text(encoding="utf-8"))

    create_only = {normalize_rel(p).lower() for p in rules.get("create_only", [])}
    ignore_exact = {normalize_rel(p).lower() for p in rules.get("ignore", [])}
    ignore_prefixes = [
        (normalize_rel(p).lower().rstrip("/") + "/") for p in rules.get("ignore_prefixes", [])
    ]
    ignore_globs = [normalize_rel(p).lower() for p in rules.get("ignore_globs", [])]
    external_files = rules.get("external_files", [])

    # Determinar versión
    version = args.version.strip()
    if not version:
        prev_version = ""
        if manifest_path.exists():
            try:
                prev_data = json.loads(manifest_path.read_text(encoding="utf-8"))
                prev_version = str(prev_data.get("version", ""))
            except Exception:
                prev_version = ""
        version = bump_patch_version(prev_version)

    entries = []
    seen_lower = set()

    if files_dir.exists():
        for root, dirs, filenames in os.walk(files_dir):
            dirs.sort()
            filenames.sort()
            for fname in filenames:
                if fname.lower() in SKIP_FILENAMES:
                    continue
                full_path = Path(root) / fname
                rel = normalize_rel(str(full_path.relative_to(files_dir)))
                if rel.lower().startswith(".actualizador_mod/"):
                    continue
                if is_ignored(rel, ignore_exact, ignore_prefixes, ignore_globs):
                    continue

                seen_lower.add(rel.lower())
                entries.append(
                    {
                        "path": rel,
                        "sha256": sha256_file(full_path),
                        "size": full_path.stat().st_size,
                        "mode": "create_only" if rel.lower() in create_only else "overwrite",
                    }
                )

    for ext in external_files:
        rel = normalize_rel(str(ext["path"]))
        if rel.lower() in seen_lower:
            continue
        if is_ignored(rel, ignore_exact, ignore_prefixes, ignore_globs):
            continue
        seen_lower.add(rel.lower())
        entries.append(
            {
                "path": rel,
                "sha256": str(ext["sha256"]).strip().lower(),
                "size": int(ext.get("size", 0)),
                "mode": str(ext.get("mode", "overwrite")),
                "url": str(ext["url"]).strip(),
            }
        )

    entries.sort(key=lambda e: e["path"].lower())

    changelog = args.changelog.strip()
    if "\n" in changelog:
        changelog = changelog.splitlines()[0].strip()

    manifest = {
        "pack_name": pack_name,
        "version": version,
        "changelog": changelog,
        "base_url": base_url,
        "files": entries,
    }

    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"manifest.json actualizado -> versión {version} ({len(entries)} archivos)")


if __name__ == "__main__":
    main()
