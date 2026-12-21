from __future__ import annotations

import json
import subprocess
import zipfile
from pathlib import Path

from .download import download
from .java import find_java
from .paths import CACHE_DIR, REPO_ROOT, load_config

FABRIC_LOADER = "0.20.1"
FABRIC_INSTALLER = "1.1.2"
FABRIC_API = "0.170.0+26.4.1"
INSTALLER_URL = (
    "https://maven.fabricmc.net/net/fabricmc/fabric-installer/"
    f"{FABRIC_INSTALLER}/fabric-installer-{FABRIC_INSTALLER}.jar"
)
FABRIC_API_URL = (
    "https://cdn.modrinth.com/data/P7dR8mSH/versions/ePTbzLyF/"
    "fabric-api-0.170.0%2B26.4.1.jar"
)


def installer_jar() -> Path:
    dest = CACHE_DIR / "fabric" / f"fabric-installer-{FABRIC_INSTALLER}.jar"
    if not dest.is_file():
        download(INSTALLER_URL, dest)
    return dest


def fabric_api_jar() -> Path:
    dest = CACHE_DIR / "fabric" / f"fabric-api-{FABRIC_API}.jar"
    if not dest.is_file():
        download(FABRIC_API_URL, dest)
    return dest


def install_fabric_server(dest: Path) -> None:
    config = load_config()
    java_bin, java_note = find_java(int(config["java_major"]))
    if java_bin is None:
        raise SystemExit(java_note + "\nInstall with: brew install --cask temurin@25")
    installer = installer_jar()
    proc = subprocess.run(
        [
            java_bin,
            "-jar",
            str(installer),
            "server",
            "-dir",
            str(dest),
            "-mcversion",
            str(config["minecraft_version"]),
            "-loader",
            FABRIC_LOADER,
            "-downloadMinecraft",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise SystemExit(
            "Fabric installer failed:\n" + (proc.stdout or "") + (proc.stderr or "")
        )
    launch = dest / "fabric-server-launch.jar"
    if not launch.is_file():
        raise SystemExit(f"Fabric installer did not write {launch}")
    mods = dest / "mods"
    mods.mkdir(parents=True, exist_ok=True)
    api_dest = mods / fabric_api_jar().name
    api_dest.write_bytes(fabric_api_jar().read_bytes())


PRISM_INSTANCE_DIR = (
    Path.home() / "Library" / "Application Support" / "PrismLauncher" / "instances" / "26.4.1"
)


def dave_mod_jar() -> Path:
    libs = REPO_ROOT / "projects" / "mods" / "dave-mod" / "build" / "libs"
    built = sorted(
        path for path in libs.glob("dave-mod-*.jar") if not path.name.endswith("-sources.jar")
    )
    if built:
        return built[-1]
    installed = sorted((REPO_ROOT / "instances" / "dave-mod" / "mods").glob("dave-mod-*.jar"))
    if installed:
        return installed[-1]
    raise SystemExit("dave-mod jar is missing. Build projects/mods/dave-mod first.")


def install_ridge_terrain_override(world_dir: Path) -> Path:
    datapacks = world_dir / "datapacks"
    datapacks.mkdir(parents=True, exist_ok=True)
    dest = datapacks / "zz-ridge-terrain.zip"
    meta = REPO_ROOT / "projects" / "mods" / "dave-mod" / "src" / "main" / "resources" / "dave_mod_terrain" / "pack.mcmeta"
    noise = (
        REPO_ROOT
        / "projects"
        / "mods"
        / "dave-mod"
        / "src"
        / "main"
        / "resources"
        / "data"
        / "lab"
        / "worldgen"
        / "noise_settings"
        / "ridge_hills.json"
    )
    if not meta.is_file() or not noise.is_file():
        raise SystemExit("dave-mod ridge terrain override files are missing")
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.write(meta, "pack.mcmeta")
        archive.write(noise, "data/lab/worldgen/noise_settings/ridge_hills.json")
    return dest


def install_prism_fabric_client() -> Path:
    if not PRISM_INSTANCE_DIR.is_dir():
        raise SystemExit(f"Prism instance 26.4.1 is missing at {PRISM_INSTANCE_DIR}")
    pack_path = PRISM_INSTANCE_DIR / "mmc-pack.json"
    pack = {
        "components": [
            {
                "uid": "net.minecraft",
                "version": "26.4.1",
                "important": True,
            },
            {
                "uid": "net.fabricmc.intermediary",
                "version": "26.4.1",
            },
            {
                "uid": "net.fabricmc.fabric-loader",
                "version": FABRIC_LOADER,
            },
        ],
        "formatVersion": 1,
    }
    pack_path.write_text(json.dumps(pack, indent=4) + "\n", encoding="utf-8")
    mods = PRISM_INSTANCE_DIR / "minecraft" / "mods"
    mods.mkdir(parents=True, exist_ok=True)
    for stale in mods.glob("dave-mod-*.jar"):
        stale.unlink()
    api_src = fabric_api_jar()
    (mods / api_src.name).write_bytes(api_src.read_bytes())
    mod_src = dave_mod_jar()
    (mods / mod_src.name).write_bytes(mod_src.read_bytes())
    return mods
