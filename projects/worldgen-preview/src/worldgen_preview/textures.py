from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass
from pathlib import Path

from .png import read_png

GRASS_TINT = (0x79, 0xC0, 0x5A)
WATER_TINT = (0x3F, 0x76, 0xE4)

FACE_UP = (0, 1, 0)
FACE_DOWN = (0, -1, 0)

NEEDED_TEXTURES = (
    "grass_block_top",
    "grass_block_side",
    "grass_block_side_overlay",
    "dirt",
    "stone",
    "gravel",
    "sand",
    "sandstone",
    "sandstone_top",
    "sandstone_bottom",
    "water_still",
    "bedrock",
    "clay",
    "coarse_dirt",
    "andesite",
    "diorite",
    "granite",
    "deepslate",
    "deepslate_top",
    "podzol_top",
    "podzol_side",
    "snow",
    "ice",
    "mud",
    "oak_leaves",
    "birch_leaves",
    "spruce_leaves",
    "jungle_leaves",
    "acacia_leaves",
    "dark_oak_leaves",
    "cherry_leaves",
    "mangrove_leaves",
    "azalea_leaves",
    "flowering_azalea_leaves",
    "oak_log",
    "oak_log_top",
    "birch_log",
    "birch_log_top",
    "cherry_log",
    "cherry_log_top",
)


@dataclass(frozen=True)
class Texture:
    width: int
    height: int
    rgba: bytes

    def sample(self, u: float, v: float) -> tuple[int, int, int, int]:
        frame_h = self.width if self.height > self.width else self.height
        x = min(self.width - 1, max(0, int(u * self.width)))
        y = min(frame_h - 1, max(0, int(v * frame_h)))
        i = (y * self.width + x) * 4
        return self.rgba[i], self.rgba[i + 1], self.rgba[i + 2], self.rgba[i + 3]


@dataclass
class TextureAtlas:
    source: str
    textures: dict[str, Texture]
    grass_tint: tuple[int, int, int] = GRASS_TINT
    water_tint: tuple[int, int, int] = WATER_TINT


def find_client_jar(version: str = "26.4.1") -> Path:
    home = Path.home()
    candidates = [
        home
        / "Library/Application Support/PrismLauncher/libraries/com/mojang/minecraft"
        / version
        / f"minecraft-{version}-client.jar",
        home / "Library/Application Support/minecraft/versions" / version / f"{version}.jar",
        home / ".minecraft/versions" / version / f"{version}.jar",
    ]
    prism_versions = home / "Library/Application Support/PrismLauncher/versions" / version
    if prism_versions.is_dir():
        candidates.extend(sorted(prism_versions.glob("*.jar")))
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError(
        "Could not find a Minecraft client jar with block textures. "
        f"Looked for Prism/official {version} client jars."
    )


def _repo_root() -> Path:
    here = Path(__file__).resolve()
    for candidate in [here, *here.parents]:
        if (candidate / "config" / "lab.json").is_file():
            return candidate
    raise SystemExit("Could not find the minecraft-projects repo root.")


def extract_block_textures(version: str = "26.4.1") -> tuple[Path, Path]:
    jar = find_client_jar(version)
    dest = _repo_root() / ".cache" / "minecraft" / version / "block-textures"
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(jar) as archive:
        names = set(archive.namelist())
        for texture in NEEDED_TEXTURES:
            member = f"assets/minecraft/textures/block/{texture}.png"
            if member not in names:
                continue
            target = dest / f"{texture}.png"
            if not target.is_file() or target.stat().st_size == 0:
                target.write_bytes(archive.read(member))
    return dest, jar


def load_atlas(version: str = "26.4.1", biome_path: Path | None = None) -> TextureAtlas:
    dest, jar = extract_block_textures(version)
    textures: dict[str, Texture] = {}
    for path in sorted(dest.glob("*.png")):
        width, height, rgba = read_png(path.read_bytes())
        textures[path.stem] = Texture(width, height, rgba)
    missing = [name for name in ("grass_block_top", "grass_block_side", "dirt", "stone") if name not in textures]
    if missing:
        raise FileNotFoundError(f"Missing required block textures {missing} from {jar}")
    grass_tint = GRASS_TINT
    water_tint = WATER_TINT
    if biome_path and biome_path.is_file():
        biome = json.loads(biome_path.read_text(encoding="utf-8"))
        effects = biome.get("effects") or {}
        grass_tint = _parse_hex(effects.get("grass_color"), GRASS_TINT)
        water_tint = _parse_hex(effects.get("water_color"), WATER_TINT)
    return TextureAtlas(source=str(jar), textures=textures, grass_tint=grass_tint, water_tint=water_tint)


def _parse_hex(value: object, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    if not isinstance(value, str) or not value.startswith("#") or len(value) != 7:
        return fallback
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)


def _tint(rgb: tuple[int, int, int], tint: tuple[int, int, int]) -> tuple[int, int, int]:
    return tuple(c * t // 255 for c, t in zip(rgb, tint))


def _shade(rgb: tuple[int, int, int], shade: float) -> tuple[int, int, int]:
    return tuple(max(0, min(255, int(c * shade))) for c in rgb)


def face_uv(face: tuple[int, int, int], hit_x: float, hit_y: float, hit_z: float, bx: int, by: int, bz: int) -> tuple[float, float]:
    fx = hit_x - bx
    fy = hit_y - by
    fz = hit_z - bz
    if face[1] != 0:
        return fx, fz
    if face[0] != 0:
        u = fz if face[0] > 0 else 1.0 - fz
        return u, 1.0 - fy
    u = 1.0 - fx if face[2] > 0 else fx
    return u, 1.0 - fy


def sample_block(
    atlas: TextureAtlas,
    name: str,
    face: tuple[int, int, int],
    hit_x: float,
    hit_y: float,
    hit_z: float,
    bx: int,
    by: int,
    bz: int,
    shade: float,
) -> tuple[int, int, int]:
    u, v = face_uv(face, hit_x, hit_y, hit_z, bx, by, bz)
    short = name.split(":", 1)[-1]
    if short == "grass_block":
        if face == FACE_UP:
            tex = atlas.textures["grass_block_top"]
            r, g, b, _a = tex.sample(u, v)
            return _shade(_tint((r, g, b), atlas.grass_tint), shade)
        if face == FACE_DOWN:
            return _shade(_rgb(atlas.textures["dirt"].sample(u, v)), shade)
        base = _rgb(atlas.textures["grass_block_side"].sample(u, v))
        overlay = atlas.textures.get("grass_block_side_overlay")
        if overlay is not None:
            or_, og, ob, oa = overlay.sample(u, v)
            if oa:
                tinted = _tint((or_, og, ob), atlas.grass_tint)
                alpha = oa / 255
                base = tuple(int(base[i] * (1 - alpha) + tinted[i] * alpha) for i in range(3))
        return _shade(base, shade)
    if short == "water":
        tex = atlas.textures.get("water_still")
        if tex is None:
            return _shade(atlas.water_tint, shade)
        r, g, b, _a = tex.sample(u, v)
        return _shade(_tint((r, g, b), atlas.water_tint), shade)
    if short == "sandstone":
        key = "sandstone_top" if face == FACE_UP else "sandstone_bottom" if face == FACE_DOWN else "sandstone"
        tex = atlas.textures.get(key) or atlas.textures.get("sandstone")
        if tex:
            return _shade(_rgb(tex.sample(u, v)), shade)
    if short == "deepslate":
        key = "deepslate_top" if face[1] != 0 else "deepslate"
        tex = atlas.textures.get(key) or atlas.textures.get("deepslate")
        if tex:
            return _shade(_rgb(tex.sample(u, v)), shade)
    if short == "podzol":
        key = "podzol_top" if face == FACE_UP else "dirt" if face == FACE_DOWN else "podzol_side"
        tex = atlas.textures.get(key) or atlas.textures.get("dirt")
        if tex:
            return _shade(_rgb(tex.sample(u, v)), shade)
    if short.endswith("_leaves"):
        tex = atlas.textures.get(short)
        if tex is not None:
            r, g, b, a = tex.sample(u, v)
            if a < 16:
                return _shade((70, 110, 45), shade)
            if short != "cherry_leaves":
                r, g, b = _tint((r, g, b), (0x59, 0xAE, 0x30))
            return _shade((r, g, b), shade)
    if short.endswith("_log") or short.endswith("_wood"):
        key = f"{short}_top" if face[1] != 0 else short
        tex = atlas.textures.get(key) or atlas.textures.get(short) or atlas.textures.get("oak_log")
        if tex is not None:
            return _shade(_rgb(tex.sample(u, v)), shade)
    tex = atlas.textures.get(short)
    if tex is None and short.endswith("_ore"):
        tex = atlas.textures.get("stone")
    if tex is None:
        tex = atlas.textures.get("stone")
    if tex is None:
        return _shade((128, 128, 128), shade)
    return _shade(_rgb(tex.sample(u, v)), shade)


def _rgb(sample: tuple[int, int, int, int]) -> tuple[int, int, int]:
    return sample[0], sample[1], sample[2]
