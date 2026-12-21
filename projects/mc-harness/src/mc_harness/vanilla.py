from __future__ import annotations

import zipfile
from pathlib import Path

from .paths import vanilla_dir, version_cache


def _inner_server_jar(server_jar: Path, work: Path) -> Path:
    with zipfile.ZipFile(server_jar) as archive:
        names = archive.namelist()
        if "META-INF/versions.list" in names:
            listing = archive.read("META-INF/versions.list").decode("utf-8").strip()
            # format: hash <tab> id <tab> path. Bundler jars store the file under META-INF/versions/.
            listed = listing.splitlines()[-1].split()[-1]
            candidates = [
                listed,
                f"META-INF/versions/{listed}",
                f"META-INF/versions/{Path(listed).name}",
            ]
            inner_name = next((name for name in candidates if name in names), None)
            if inner_name is None:
                matches = [
                    name
                    for name in names
                    if name.startswith("META-INF/versions/") and name.endswith(".jar")
                ]
                if len(matches) == 1:
                    inner_name = matches[0]
            if inner_name is None:
                raise SystemExit(
                    f"Could not find inner server jar for {listed} in {server_jar}"
                )
            target = work / Path(inner_name).name
            target.write_bytes(archive.read(inner_name))
            return target
        # Older jars stored data in the outer archive.
        return server_jar


def extract_vanilla(version: str) -> Path:
    server_jar = version_cache(version) / "server.jar"
    if not server_jar.is_file():
        raise SystemExit("Server jar missing. Run ./mc fetch first.")

    dest = vanilla_dir(version)
    if dest.exists():
        for path in dest.rglob("*"):
            if path.is_file():
                path.unlink()
    dest.mkdir(parents=True, exist_ok=True)

    work = version_cache(version) / "extract-work"
    work.mkdir(parents=True, exist_ok=True)
    inner = _inner_server_jar(server_jar, work)

    extracted = 0
    with zipfile.ZipFile(inner) as archive:
        for name in archive.namelist():
            if name.startswith("data/") and not name.endswith("/"):
                target = dest / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(name))
                extracted += 1
            elif name == "version.json":
                (dest / "version.json").write_bytes(archive.read(name))

    biome_dir = dest / "data" / "minecraft" / "worldgen" / "biome"
    if not biome_dir.is_dir():
        raise SystemExit(
            f"Extracted {extracted} files, but vanilla biomes were not found in {inner}"
        )
    return dest
