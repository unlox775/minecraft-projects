from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
USER_AGENT = "minecraft-projects-lab/0.1"


def fetch_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request) as response:
        return json.load(response)


def sha1_file(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, dest: Path, expected_sha1: str | None = None) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request) as response, tmp.open("wb") as handle:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            handle.write(chunk)
    if expected_sha1:
        actual = sha1_file(tmp)
        if actual != expected_sha1:
            tmp.unlink(missing_ok=True)
            raise SystemExit(f"SHA-1 mismatch for {dest.name}: {actual} != {expected_sha1}")
    tmp.replace(dest)
    return dest


def version_entry(version: str) -> dict:
    manifest = fetch_json(MANIFEST_URL)
    for entry in manifest["versions"]:
        if entry["id"] == version:
            return entry
    raise SystemExit(f"Minecraft version {version} was not in the Mojang manifest")
