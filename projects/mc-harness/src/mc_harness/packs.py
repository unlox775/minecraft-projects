from __future__ import annotations

import zipfile
from pathlib import Path

from .paths import CACHE_DIR


def build_pack(pack_dir: Path) -> Path:
    pack_dir = pack_dir.resolve()
    meta = pack_dir / "pack.mcmeta"
    if not meta.is_file():
        raise SystemExit(f"{pack_dir} is missing pack.mcmeta")
    out_dir = CACHE_DIR / "packs"
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{pack_dir.name}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(pack_dir.rglob("*")):
            if path.is_file() and path.name != "README.md":
                archive.write(path, path.relative_to(pack_dir).as_posix())
    return zip_path
