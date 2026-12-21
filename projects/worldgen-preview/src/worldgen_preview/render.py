from __future__ import annotations

import json
import math
from pathlib import Path

from .anvil import Chunk
from .font import draw_text, text_width
from .png import scale_nearest, write_png
from .textures import TextureAtlas, load_atlas, sample_block

GRASS = (92, 168, 74)
DIRT = (121, 85, 58)
STONE = (128, 128, 128)
WATER = (47, 92, 168)

BLOCK_COLORS = {
    "minecraft:grass_block": GRASS,
    "minecraft:dirt": DIRT,
    "minecraft:coarse_dirt": DIRT,
    "minecraft:rooted_dirt": DIRT,
    "minecraft:podzol": DIRT,
    "minecraft:stone": STONE,
    "minecraft:cobblestone": STONE,
    "minecraft:andesite": STONE,
    "minecraft:diorite": (168, 168, 168),
    "minecraft:granite": (150, 116, 98),
    "minecraft:deepslate": (80, 80, 84),
    "minecraft:water": WATER,
    "minecraft:sand": (214, 203, 146),
    "minecraft:gravel": (127, 124, 122),
    "minecraft:bedrock": (50, 50, 50),
    "minecraft:oak_leaves": (70, 110, 45),
    "minecraft:snow_block": (230, 236, 240),
    "minecraft:ice": (160, 190, 230),
}


def block_color(name: str) -> tuple[int, int, int]:
    if name in BLOCK_COLORS:
        return BLOCK_COLORS[name]
    if name.endswith("grass_block"):
        return GRASS
    if "water" in name:
        return WATER
    if "sand" in name:
        return (214, 203, 146)
    if "dirt" in name or "mud" in name or "podzol" in name:
        return DIRT
    if "deepslate" in name:
        return (80, 80, 84)
    if "ore" in name or "stone" in name or "andesite" in name:
        return STONE
    return STONE


def dither_color(color: tuple[int, int, int], x: int, z: int) -> tuple[int, int, int]:
    n = (x * 374761393 + z * 668265263) & 255
    delta = (n % 13) - 6
    return tuple(max(0, min(255, c + delta)) for c in color)


class WorldView:
    def __init__(self, chunks: list[Chunk]) -> None:
        self.surface: dict[tuple[int, int], tuple[int, str]] = {}
        self.under: dict[tuple[int, int], str] = {}
        self.blocks: dict[tuple[int, int, int], str] = {}
        self.surface_biome: dict[tuple[int, int], str] = {}
        self.min_x = self.min_z = 10**9
        self.max_x = self.max_z = -(10**9)
        solid_above_220 = 0
        for chunk in chunks:
            self.surface.update(chunk.surface)
            self.under.update(chunk.under)
            self.blocks.update(chunk.blocks)
            self.surface_biome.update(chunk.surface_biome)
            solid_above_220 += chunk.solid_above_220
            for x, z in chunk.surface:
                self.min_x = min(self.min_x, x)
                self.max_x = max(self.max_x, x)
                self.min_z = min(self.min_z, z)
                self.max_z = max(self.max_z, z)
        heights = [y for y, _ in self.surface.values()]
        biome_counts: dict[str, int] = {}
        for name in self.surface_biome.values():
            biome_counts[name] = biome_counts.get(name, 0) + 1
        self.stats = {
            "columns": len(heights),
            "surface_min": min(heights) if heights else None,
            "surface_max": max(heights) if heights else None,
            "surface_mean": (sum(heights) / len(heights)) if heights else None,
            "solid_above_220": solid_above_220,
            "biome_counts": dict(sorted(biome_counts.items(), key=lambda item: (-item[1], item[0]))),
            "bounds": {
                "min_x": None if not heights else self.min_x,
                "max_x": None if not heights else self.max_x,
                "min_z": None if not heights else self.min_z,
                "max_z": None if not heights else self.max_z,
            },
        }

    def height_at(self, x: int, z: int) -> tuple[int, str] | None:
        return self.surface.get((x, z))

    def block_at(self, x: int, y: int, z: int) -> str | None:
        return self.blocks.get((x, y, z))

    def material_at(self, x: int, z: int) -> str:
        sample = self.surface.get((x, z))
        if sample is None:
            return "minecraft:air"
        return sample[1]

    def biome_at(self, x: int, z: int) -> str | None:
        return self.surface_biome.get((x, z))


_ATLAS: TextureAtlas | None = None


def get_atlas() -> TextureAtlas:
    global _ATLAS
    if _ATLAS is None:
        biome = Path(__file__).resolve().parents[4] / "projects" / "datapacks" / "ridge-hills" / "data" / "lab" / "worldgen" / "biome" / "ridge_hills.json"
        _ATLAS = load_atlas(biome_path=biome if biome.is_file() else None)
    return _ATLAS


def render_heightmap(view: WorldView) -> tuple[int, int, bytes]:
    if not view.surface:
        return 16, 16, bytes([20, 20, 30] * 256)
    width = view.max_x - view.min_x + 1
    height = view.max_z - view.min_z + 1
    rgb = bytearray(width * height * 3)
    ymin = view.stats["surface_min"] or 0
    ymax = view.stats["surface_max"] or 1
    span = max(1, ymax - ymin)
    atlas = get_atlas()
    for z in range(view.min_z, view.max_z + 1):
        for x in range(view.min_x, view.max_x + 1):
            sample = view.height_at(x, z)
            i = ((z - view.min_z) * width + (x - view.min_x)) * 3
            if sample is None:
                rgb[i : i + 3] = bytes((18, 22, 32))
                continue
            y, name = sample
            base = sample_block(atlas, name, (0, 1, 0), x + 0.5, y + 1.0, z + 0.5, x, y, z, 1.0)
            shade = 0.55 + 0.45 * ((y - ymin) / span)
            neighbor = view.height_at(x - 1, z)
            if neighbor is not None:
                shade *= 0.82 + 0.18 * max(-1.0, min(1.0, (y - neighbor[0]) / 8))
            rgb[i : i + 3] = bytes(max(0, min(255, int(c * shade))) for c in base)
    return scale_nearest(bytes(rgb), width, height, 2)


BIOME_COLORS = {
    "lab:ridge_hills": (92, 168, 74),
    "minecraft:forest": (50, 110, 45),
    "minecraft:plains": (196, 168, 112),
    "minecraft:sunflower_plains": (184, 132, 52),
    "minecraft:meadow": (168, 112, 196),
    "minecraft:flower_forest": (132, 149, 168),
    "minecraft:cherry_grove": (178, 73, 99),
    "minecraft:river": (50, 90, 180),
    "minecraft:ocean": (40, 70, 150),
}


def _biome_color(name: str) -> tuple[int, int, int]:
    if name in BIOME_COLORS:
        return BIOME_COLORS[name]
    h = 0
    for ch in name:
        h = (h * 33 + ord(ch)) & 0xFFFFFFFF
    color = (60 + h % 140, 60 + (h // 140) % 140, 60 + (h // 19600) % 140)
    red, green, blue = color
    if green > red + 16 and green > blue + 16:
        return (red, blue, green)
    return color


def _fill_rect(
    rgb: bytearray,
    width: int,
    height: int,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    color: tuple[int, int, int],
) -> None:
    pixel = bytes(color)
    for y in range(max(0, y0), min(height, y1)):
        row = y * width
        for x in range(max(0, x0), min(width, x1)):
            i = (row + x) * 3
            rgb[i : i + 3] = pixel


def _legend_biomes(view: WorldView) -> list[str]:
    counts: dict[str, int] = {}
    for name in view.surface_biome.values():
        counts[name] = counts.get(name, 0) + 1
    return [name for name, _count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]


def _attach_biome_legend(
    map_image: tuple[int, int, bytes],
    biomes: list[str],
) -> tuple[int, int, bytes]:
    map_w, map_h, map_rgb = map_image
    scale = 2
    pad = 12
    swatch = 16
    row_h = 22
    title = "biomes"
    labels = biomes or ["none"]
    text_w = max(text_width(title, scale), max(text_width(label, scale) for label in labels))
    legend_w = pad + swatch + 8 + text_w + pad
    legend_h = pad + 18 + len(labels) * row_h + pad
    out_w = map_w + legend_w
    out_h = max(map_h, legend_h)
    out = bytearray(bytes((18, 22, 32)) * out_w * out_h)
    for y in range(map_h):
        src = y * map_w * 3
        dest = y * out_w * 3
        out[dest : dest + map_w * 3] = map_rgb[src : src + map_w * 3]
    draw_text(out, out_w, out_h, map_w + pad, pad, title, (230, 234, 240), scale)
    for index, name in enumerate(labels):
        y = pad + 22 + index * row_h
        color = _biome_color(name) if name != "none" else (18, 22, 32)
        _fill_rect(out, out_w, out_h, map_w + pad, y, map_w + pad + swatch, y + swatch, color)
        draw_text(out, out_w, out_h, map_w + pad + swatch + 8, y + 1, name, (230, 234, 240), scale)
    return out_w, out_h, bytes(out)


def render_biomemap(view: WorldView) -> tuple[int, int, bytes]:
    if not view.surface:
        return 16, 16, bytes([20, 20, 30] * 256)
    width = view.max_x - view.min_x + 1
    height = view.max_z - view.min_z + 1
    rgb = bytearray(width * height * 3)
    for z in range(view.min_z, view.max_z + 1):
        for x in range(view.min_x, view.max_x + 1):
            i = ((z - view.min_z) * width + (x - view.min_x)) * 3
            name = view.biome_at(x, z)
            rgb[i : i + 3] = bytes(_biome_color(name) if name else (18, 22, 32))
    return _attach_biome_legend(scale_nearest(bytes(rgb), width, height, 2), _legend_biomes(view))


def render_camera(
    view: WorldView,
    cam_x: float,
    cam_z: float,
    width: int = 640,
    height: int = 360,
    eye_offset: float = 18.0,
    pitch_deg: float = -18.0,
    yaw_deg: float = 35.0,
    max_dist: float = 96.0,
) -> tuple[int, int, bytes]:
    ground = view.height_at(int(cam_x), int(cam_z))
    ground_y = ground[0] if ground else 72
    cam_y = ground_y + eye_offset
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    forward = (
        math.sin(yaw) * math.cos(pitch),
        math.sin(pitch),
        math.cos(yaw) * math.cos(pitch),
    )
    right = (math.cos(yaw), 0.0, -math.sin(yaw))
    up = (
        -math.sin(yaw) * math.sin(pitch),
        math.cos(pitch),
        -math.cos(yaw) * math.sin(pitch),
    )
    rgb = bytearray(width * height * 3)
    fov = math.radians(70.0)
    aspect = width / height
    tan = math.tan(fov / 2)
    blocks = view.blocks
    atlas = get_atlas()
    for py in range(height):
        ndc_y = 1.0 - 2.0 * (py + 0.5) / height
        for px in range(width):
            ndc_x = 2.0 * (px + 0.5) / width - 1.0
            dx = forward[0] + right[0] * ndc_x * tan * aspect + up[0] * ndc_y * tan
            dy = forward[1] + right[1] * ndc_x * tan * aspect + up[1] * ndc_y * tan
            dz = forward[2] + right[2] * ndc_x * tan * aspect + up[2] * ndc_y * tan
            length = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
            color = _trace_cubes(
                blocks,
                atlas,
                cam_x,
                cam_y,
                cam_z,
                dx / length,
                dy / length,
                dz / length,
                max_dist=max_dist,
                sky_ceiling=(view.stats.get("surface_max") or 320) + 8,
            )
            i = (py * width + px) * 3
            rgb[i : i + 3] = bytes(color)
    return width, height, bytes(rgb)


def render_ground_camera(
    view: WorldView,
    cam_x: float,
    cam_z: float,
    width: int = 640,
    height: int = 360,
    max_dist: float = 420.0,
    yaw_deg: float = 20.0,
) -> tuple[int, int, bytes]:
    return render_camera(
        view,
        cam_x,
        cam_z,
        width=width,
        height=height,
        eye_offset=3.5,
        pitch_deg=-6.0,
        yaw_deg=yaw_deg,
        max_dist=max_dist,
    )


def render_player_view(
    view: WorldView,
    cam_x: float,
    cam_y: float,
    cam_z: float,
    yaw_deg: float,
    pitch_deg: float,
    width: int = 640,
    height: int = 360,
    max_dist: float = 160.0,
    eye_height: float = 1.62,
) -> tuple[int, int, bytes]:
    """Render from a Minecraft player pose. Yaw 0 looks south; positive pitch looks down."""
    eye_y = cam_y + eye_height
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    forward = (
        -math.sin(yaw) * math.cos(pitch),
        -math.sin(pitch),
        math.cos(yaw) * math.cos(pitch),
    )
    right = (
        forward[1] * 0.0 - forward[2] * 1.0,
        forward[2] * 0.0 - forward[0] * 0.0,
        forward[0] * 1.0 - forward[1] * 0.0,
    )
    right_len = math.sqrt(right[0] ** 2 + right[1] ** 2 + right[2] ** 2)
    if right_len < 1e-6:
        right = (1.0, 0.0, 0.0)
    else:
        right = (right[0] / right_len, right[1] / right_len, right[2] / right_len)
    up = (
        right[1] * forward[2] - right[2] * forward[1],
        right[2] * forward[0] - right[0] * forward[2],
        right[0] * forward[1] - right[1] * forward[0],
    )
    rgb = bytearray(width * height * 3)
    fov = math.radians(70.0)
    aspect = width / height
    tan = math.tan(fov / 2)
    blocks = view.blocks
    atlas = get_atlas()
    for py in range(height):
        ndc_y = 1.0 - 2.0 * (py + 0.5) / height
        for px in range(width):
            ndc_x = 2.0 * (px + 0.5) / width - 1.0
            dx = forward[0] + right[0] * ndc_x * tan * aspect + up[0] * ndc_y * tan
            dy = forward[1] + right[1] * ndc_x * tan * aspect + up[1] * ndc_y * tan
            dz = forward[2] + right[2] * ndc_x * tan * aspect + up[2] * ndc_y * tan
            length = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
            color = _trace_cubes(
                blocks,
                atlas,
                cam_x,
                eye_y,
                cam_z,
                dx / length,
                dy / length,
                dz / length,
                max_dist=max_dist,
                sky_ceiling=(view.stats.get("surface_max") or 320) + 8,
            )
            i = (py * width + px) * 3
            rgb[i : i + 3] = bytes(color)
    return width, height, bytes(rgb)


FACE_SHADE = {
    (0, 1, 0): 1.00,
    (0, -1, 0): 0.48,
    (0, 0, 1): 0.86,
    (0, 0, -1): 0.68,
    (1, 0, 0): 0.78,
    (-1, 0, 0): 0.72,
}


def _sky(dy: float) -> tuple[int, int, int]:
    sky_t = max(0.0, min(1.0, (dy + 0.15) / 0.9))
    return (
        int(120 + 80 * sky_t),
        int(160 + 50 * sky_t),
        int(210 + 30 * sky_t),
    )


def _trace_cubes(
    blocks: dict[tuple[int, int, int], str],
    atlas: TextureAtlas,
    ox: float,
    oy: float,
    oz: float,
    dx: float,
    dy: float,
    dz: float,
    max_dist: float = 96.0,
    sky_ceiling: float = 328.0,
) -> tuple[int, int, int]:
    sky = _sky(dy)
    fog_start = max_dist * 0.72
    max_steps = int(max_dist) + 32
    x = math.floor(ox)
    y = math.floor(oy)
    z = math.floor(oz)
    step_x = 1 if dx >= 0 else -1
    step_y = 1 if dy >= 0 else -1
    step_z = 1 if dz >= 0 else -1
    t_delta_x = abs(1.0 / dx) if dx != 0 else 1e30
    t_delta_y = abs(1.0 / dy) if dy != 0 else 1e30
    t_delta_z = abs(1.0 / dz) if dz != 0 else 1e30
    t_max_x = ((x + (1 if step_x > 0 else 0)) - ox) / dx if dx != 0 else 1e30
    t_max_y = ((y + (1 if step_y > 0 else 0)) - oy) / dy if dy != 0 else 1e30
    t_max_z = ((z + (1 if step_z > 0 else 0)) - oz) / dz if dz != 0 else 1e30
    face = (0, 1, 0)
    t = 0.0
    for _ in range(max_steps):
        name = blocks.get((x, y, z))
        if name is not None:
            hit_x = ox + dx * t
            hit_y = oy + dy * t
            hit_z = oz + dz * t
            shade = FACE_SHADE.get(face, 0.8)
            color = sample_block(atlas, name, face, hit_x, hit_y, hit_z, x, y, z, shade)
            if t <= fog_start:
                fog = 0.0
            else:
                fog = min(1.0, (t - fog_start) / max(1.0, max_dist - fog_start))
            return tuple(int(color[i] * (1 - fog) + sky[i] * fog) for i in range(3))
        if t_max_x < t_max_y:
            if t_max_x < t_max_z:
                x += step_x
                t = t_max_x
                t_max_x += t_delta_x
                face = (-step_x, 0, 0)
            else:
                z += step_z
                t = t_max_z
                t_max_z += t_delta_z
                face = (0, 0, -step_z)
        else:
            if t_max_y < t_max_z:
                y += step_y
                t = t_max_y
                t_max_y += t_delta_y
                face = (0, -step_y, 0)
            else:
                z += step_z
                t = t_max_z
                t_max_z += t_delta_z
                face = (0, 0, -step_z)
        if t > max_dist or y < -64 or y > sky_ceiling:
            break
    return sky


def write_image(path: Path, image: tuple[int, int, bytes]) -> None:
    width, height, rgb = image
    write_png(path, width, height, rgb)


def contact_sheet(images: list[tuple[int, int, bytes]], thumb_w: int = 320) -> tuple[int, int, bytes]:
    thumbs: list[tuple[int, int, bytes]] = []
    for width, height, rgb in images:
        scale = thumb_w / width
        out_w = thumb_w
        out_h = max(1, int(height * scale))
        out = bytearray(out_w * out_h * 3)
        for y in range(out_h):
            src_y = min(height - 1, int(y / scale))
            for x in range(out_w):
                src_x = min(width - 1, int(x / scale))
                si = (src_y * width + src_x) * 3
                di = (y * out_w + x) * 3
                out[di : di + 3] = rgb[si : si + 3]
        thumbs.append((out_w, out_h, bytes(out)))
    cols = 2
    rows = (len(thumbs) + cols - 1) // cols
    cell_h = max(thumb[1] for thumb in thumbs)
    sheet_w = cols * thumb_w
    sheet_h = rows * cell_h
    sheet = bytearray(bytes((16, 18, 24)) * sheet_w * sheet_h)
    for index, (width, height, rgb) in enumerate(thumbs):
        col = index % cols
        row = index // cols
        ox = col * thumb_w
        oy = row * cell_h
        for y in range(height):
            dest = ((oy + y) * sheet_w + ox) * 3
            src = y * width * 3
            sheet[dest : dest + width * 3] = rgb[src : src + width * 3]
    return sheet_w, sheet_h, bytes(sheet)


def write_stats(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
