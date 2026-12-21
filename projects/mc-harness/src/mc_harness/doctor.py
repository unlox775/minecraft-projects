from __future__ import annotations

import os
import platform
import shutil
from pathlib import Path

from .java import find_java
from .paths import CACHE_DIR, INSTANCES_DIR, REPO_ROOT, load_config, vanilla_dir, version_cache


def _exists(path: str) -> bool:
    return Path(path).exists()


def run_doctor() -> int:
    config = load_config()
    version = config["minecraft_version"]
    java_major = int(config["java_major"])
    java_bin, java_note = find_java(java_major)

    rows = [
        ("repo", str(REPO_ROOT)),
        ("os", f"{platform.system()} {platform.release()} {platform.machine()}"),
        ("cpu", platform.processor() or "unknown"),
        ("python", platform.python_version()),
        ("pin", f"Minecraft {version}, Java {java_major}, pack {config['data_pack_format']}"),
        ("java", java_note),
        ("homebrew", shutil.which("brew") or "not found"),
        (
            "official launcher",
            "present" if _exists("/Applications/Minecraft.app") else "not installed",
        ),
        (
            "prism launcher",
            "present"
            if _exists("/Applications/Prism Launcher.app") or shutil.which("prismlauncher")
            else "not installed",
        ),
        (
            "server jar",
            "cached"
            if (version_cache(version) / "server.jar").is_file()
            else "missing — run ./mc fetch",
        ),
        (
            "vanilla extract",
            "present"
            if (vanilla_dir(version) / "data" / "minecraft" / "worldgen" / "biome").is_dir()
            else "missing — run ./mc vanilla extract",
        ),
        ("cache", str(CACHE_DIR)),
        ("instances", str(INSTANCES_DIR)),
    ]

    width = max(len(name) for name, _ in rows)
    print("Minecraft lab doctor")
    for name, value in rows:
        print(f"  {name:<{width}}  {value}")

    problems = 0
    if java_bin is None:
        problems += 1
        print("\nNext: brew install --cask temurin@25")
    if not _exists("/Applications/Minecraft.app") and not _exists(
        "/Applications/Prism Launcher.app"
    ):
        print("Next: install Minecraft Java or Prism before spectator review.")
        print("The dedicated server path does not need a client.")

    cores = os.cpu_count()
    if cores:
        print(f"\nCPU cores visible to Python: {cores}")
    return 1 if problems else 0
