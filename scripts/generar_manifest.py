#!/usr/bin/env python3
"""
Genera manifest.json automáticamente combinando:
  1) Todos los archivos en files/ (subidos por web <25MB o GitHub Desktop <95MB)
  2) Todos los archivos adjuntos en GitHub Releases (hasta 2 GB por archivo desde la web!)
  3) Archivos externos en reglas.json (por ejemplo enlaces directos de Modrinth CDN)

Se ejecuta automáticamente en GitHub Actions al editar files/ o al editar un Release.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

SKIP_FILENAMES = {".gitkeep", ".ds_store", "thumbs.db", "desktop.ini"}

RELEASE_DESCRIPTIONS = {
    "mods-grandes": (
        "### Carpeta: `mods/` (para mods de más de 25 MB, hasta 2 GB)\n\n"
        "**Cómo añadir un mod grande desde el navegador:**\n"
        "1. Pulsa el icono del **lápiz (Edit)** arriba a la derecha.\n"
        "2. Arrastra el archivo `.jar` en la caja de archivos adjuntos.\n"
        "3. Pulsa el botón verde **Update release**.\n\n"
        "**Cómo quitar un mod:** pulsa **Edit**, haz clic en la **X** junto al `.jar` y pulsa **Update release**.\n\n"
        "*(GitHub actualizará `manifest.json` automáticamente en ~15 segundos).*"
    ),
    "resourcepacks-grandes": (
        "### Carpeta: `resourcepacks/` (para paquetes de recursos de más de 25 MB, hasta 2 GB)\n\n"
        "Pulsa **Edit** arriba a la derecha, arrastra el `.zip` y pulsa **Update release**.\n"
        "GitHub actualizará `manifest.json` automáticamente en ~15 segundos."
    ),
    "multimedia-grande": (
        "### Carpeta: `multimedia/` (para videos, imágenes u otros archivos grandes hasta 2 GB)\n\n"
        "Pulsa **Edit** arriba a la derecha, arrastra tus archivos y pulsa **Update release**.\n"
        "GitHub actualizará `manifest.json` automáticamente en ~15 segundos."
    ),
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def sha256_url(url: str, token: str = "") -> str:
    headers = {"User-Agent": "ActualizadorMod-ManifestBot/1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    h = hashlib.sha256()
    with urllib.request.urlopen(req, timeout=300) as resp:
        while True:
            chunk = resp.read(131072)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def github_api(method: str, url: str, token: str = "", payload=None):
    headers = {
        "User-Agent": "ActualizadorMod-ManifestBot/1.0",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def ensure_default_releases(github_repo: str, auto_create_tags: list, token: str):
    if not github_repo or not auto_create_tags or not token:
        return
    existing_tags = set()
    try:
        releases = github_api(
            "GET",
            f"https://api.github.com/repos/{github_repo}/releases?per_page=100",
            token=token,
        )
        for rel in releases:
            if rel.get("tag_name"):
                existing_tags.add(rel["tag_name"])
    except Exception as e:
        print(f"Aviso: no se pudieron consultar releases existentes: {e}")
        return

    for tag in auto_create_tags:
        if tag in existing_tags:
            continue
        body = RELEASE_DESCRIPTIONS.get(
            tag,
            f"Archivos grandes para la carpeta `{tag}` (hasta 2 GB por archivo).",
        )
        try:
            github_api(
                "POST",
                f"https://api.github.com/repos/{github_repo}/releases",
                token=token,
                payload={
                    "tag_name": tag,
                    "target_commitish": "main",
                    "name": tag,
                    "body": body,
                    "draft": False,
                    "prerelease": False,
                },
            )
            print(f"Release creado automáticamente: {tag}")
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            print(f"Aviso creando release '{tag}' (HTTP {e.code}): {err_body}")


def fetch_release_entries(
    github_repo: str,
    release_folders: dict,
    token: str,
    prev_by_url: dict,
    create_only: set,
    ignore_exact: set,
    ignore_prefixes: list,
    ignore_globs: list,
) -> list:
    if not github_repo or not release_folders:
        return []
    try:
        releases = github_api(
            "GET",
            f"https://api.github.com/repos/{github_repo}/releases?per_page=100",
            token=token,
        )
    except Exception as e:
        print(f"Aviso: no se pudieron leer los GitHub Releases de {github_repo}: {e}")
        return []

    folder_map_lower = {k.lower(): v.strip("/") for k, v in release_folders.items()}
    result = []

    for rel in releases:
        if rel.get("draft"):
            continue
        tag = str(rel.get("tag_name", "")).strip()
        target_folder = folder_map_lower.get(tag.lower())
        if not target_folder:
            continue

        for asset in rel.get("assets", []):
            if asset.get("state") != "uploaded":
                continue
            raw_name = str(asset.get("label") or asset.get("name") or "").strip()
            raw_name = raw_name.replace("\\", "/").split("/")[-1]
            if not raw_name or raw_name.lower() in SKIP_FILENAMES:
                continue

            rel_path = normalize_rel(f"{target_folder}/{raw_name}")
            if is_ignored(rel_path, ignore_exact, ignore_prefixes, ignore_globs):
                continue

            download_url = str(asset.get("browser_download_url", "")).strip()
            size = int(asset.get("size", 0))
            if not download_url:
                continue

            # 1) Usar digest nativo de GitHub Releases API si está disponible (instantáneo)
            sha256 = ""
            digest = str(asset.get("digest") or "").strip().lower()
            if digest.startswith("sha256:") and len(digest) == 71:
                sha256 = digest[7:]

            # 2) Reutilizar hash del manifest previo si coincide exactamente URL + tamaño
            if not sha256:
                cached = prev_by_url.get((download_url, size))
                if cached:
                    sha256 = cached

            # 3) Calcular descargando el asset si es nuevo y sin digest
            if not sha256:
                print(f"Calculando SHA-256 del asset de Release: {rel_path} ({size} bytes)...")
                sha256 = sha256_url(download_url, token=token)

            result.append(
                {
                    "path": rel_path,
                    "sha256": sha256,
                    "size": size,
                    "mode": "create_only" if rel_path.lower() in create_only else "overwrite",
                    "url": download_url,
                }
            )
    return result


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
    parser.add_argument("--ensure-releases", action="store_true")
    args = parser.parse_args()

    repo = Path(args.repo_dir).resolve()
    files_dir = repo / "files"
    manifest_path = repo / "manifest.json"
    config_path = repo / "config-pack.json"
    rules_path = repo / "reglas.json"

    token = os.environ.get("GITHUB_TOKEN", "").strip()

    pack_cfg = {}
    if config_path.exists():
        pack_cfg = json.loads(config_path.read_text(encoding="utf-8"))

    pack_name = pack_cfg.get("pack_name", "Cobblemon Extremo 2.0.0")
    github_repo = pack_cfg.get("github_repo", os.environ.get("GITHUB_REPOSITORY", "")).strip()
    base_url = pack_cfg.get(
        "base_url",
        "https://raw.githubusercontent.com/leofranguara/modupdater/main/files/",
    )
    if base_url and not base_url.endswith("/"):
        base_url += "/"
    release_folders = pack_cfg.get("release_folders", {})
    auto_create_releases = pack_cfg.get("auto_create_releases", [])

    if args.ensure_releases:
        ensure_default_releases(github_repo, auto_create_releases, token)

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

    prev_data = {}
    prev_version = ""
    prev_by_url = {}
    if manifest_path.exists():
        try:
            prev_data = json.loads(manifest_path.read_text(encoding="utf-8"))
            prev_version = str(prev_data.get("version", ""))
            for item in prev_data.get("files", []):
                if item.get("url") and item.get("sha256"):
                    prev_by_url[(str(item["url"]), int(item.get("size", 0)))] = str(item["sha256"])
        except Exception:
            prev_data = {}

    entries = []
    seen_lower = set()

    # 1) Archivos dentro de files/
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

    # 2) Archivos grandes subidos en GitHub Releases (mods-grandes, resourcepacks-grandes, multimedia-grande, etc.)
    release_entries = fetch_release_entries(
        github_repo=github_repo,
        release_folders=release_folders,
        token=token,
        prev_by_url=prev_by_url,
        create_only=create_only,
        ignore_exact=ignore_exact,
        ignore_prefixes=ignore_prefixes,
        ignore_globs=ignore_globs,
    )
    for rel_entry in release_entries:
        if rel_entry["path"].lower() in seen_lower:
            continue
        seen_lower.add(rel_entry["path"].lower())
        entries.append(rel_entry)

    # 3) Archivos externos en reglas.json (Modrinth CDN, etc.)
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

    # Si no cambió ningún archivo ni metadato del pack y no se forzó versión, no subir versión en vano
    if (
        not args.version.strip()
        and prev_data
        and prev_data.get("files") == entries
        and prev_data.get("pack_name") == pack_name
        and prev_data.get("base_url") == base_url
    ):
        print(f"Sin cambios en los archivos del modpack (se mantiene versión {prev_version}, {len(entries)} archivos).")
        return

    version = args.version.strip() or bump_patch_version(prev_version)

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
    print(f"manifest.json actualizado -> versión {version} ({len(entries)} archivos, {len(release_entries)} desde Releases)")


if __name__ == "__main__":
    main()
