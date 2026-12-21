from __future__ import annotations

import json

from .download import download, fetch_json, sha1_file, version_entry
from .paths import load_config, version_cache


def fetch_server(version: str | None = None) -> None:
    config = load_config()
    version = version or config["minecraft_version"]
    entry = version_entry(version)
    meta = fetch_json(entry["url"])
    server = meta["downloads"]["server"]
    dest_dir = version_cache(version)
    dest_dir.mkdir(parents=True, exist_ok=True)
    (dest_dir / "version.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf-8"
    )
    jar = dest_dir / "server.jar"
    if jar.is_file() and sha1_file(jar) == server["sha1"]:
        print(f"Server jar already cached: {jar}")
        return
    print(f"Downloading Minecraft {version} server ({server['size']} bytes)")
    download(server["url"], jar, expected_sha1=server["sha1"])
    print(f"Saved {jar}")
