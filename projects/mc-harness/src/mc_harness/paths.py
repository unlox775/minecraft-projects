from __future__ import annotations

import json
from pathlib import Path


def find_repo_root(start: Path | None = None) -> Path:
    here = (start or Path(__file__)).resolve()
    for candidate in [here, *here.parents]:
        if (candidate / "config" / "lab.json").is_file() and (candidate / "mc").exists():
            return candidate
    raise SystemExit("Could not find the minecraft-projects repo root.")


REPO_ROOT = find_repo_root()
CONFIG_PATH = REPO_ROOT / "config" / "lab.json"
CACHE_DIR = REPO_ROOT / ".cache"
INSTANCES_DIR = REPO_ROOT / "instances"


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def version_cache(version: str) -> Path:
    return CACHE_DIR / "minecraft" / version


def vanilla_dir(version: str) -> Path:
    return CACHE_DIR / "vanilla" / version


def instance_dir(name: str) -> Path:
    return INSTANCES_DIR / name
