from __future__ import annotations

import json
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

from .anvil import count_chunk_biomes, iter_region_nbts, read_chunk_surface_biomes


@dataclass
class BiomePatch:
    biome: str
    area: int
    min_x: int
    max_x: int
    min_z: int
    max_z: int
    center_x: int
    center_y: int
    center_z: int
    width: int
    depth: int
    thickness: float

    def as_dict(self) -> dict:
        return {
            "biome": self.biome,
            "area": self.area,
            "bbox": {
                "min_x": self.min_x,
                "max_x": self.max_x,
                "min_z": self.min_z,
                "max_z": self.max_z,
            },
            "width": self.width,
            "depth": self.depth,
            "thickness": self.thickness,
            "center": {"x": self.center_x, "y": self.center_y, "z": self.center_z},
        }


def scan_surface_biomes(
    region_dir: Path,
    min_x: int,
    max_x: int,
    min_z: int,
    max_z: int,
) -> tuple[dict[tuple[int, int], tuple[int, str]], dict[str, int], int]:
    surface: dict[tuple[int, int], tuple[int, str]] = {}
    biome_blocks: dict[str, int] = defaultdict(int)
    chunks = 0
    if not region_dir.is_dir():
        return surface, {}, 0
    min_cx, max_cx = min_x // 16, max_x // 16
    min_cz, max_cz = min_z // 16, max_z // 16
    for path in sorted(region_dir.glob("r.*.*.mca")):
        for chunk_x, chunk_z, nbt in iter_region_nbts(path):
            if chunk_x < min_cx or chunk_x > max_cx or chunk_z < min_cz or chunk_z > max_cz:
                continue
            chunks += 1
            columns, _ = read_chunk_surface_biomes(nbt, chunk_x, chunk_z)
            for (x, z), sample in columns.items():
                if min_x <= x <= max_x and min_z <= z <= max_z:
                    surface[(x, z)] = sample
            for name, count in count_chunk_biomes(nbt).items():
                biome_blocks[name] += count
            if chunks % 2000 == 0:
                print(f"Scanned {chunks} chunks", flush=True)
    return surface, dict(biome_blocks), chunks


def connected_patches(
    surface: dict[tuple[int, int], tuple[int, str]],
    biome: str,
) -> list[BiomePatch]:
    remaining = {xz for xz, (_y, name) in surface.items() if name == biome}
    patches: list[BiomePatch] = []
    while remaining:
        start = remaining.pop()
        queue = deque([start])
        cells = [start]
        while queue:
            x, z = queue.popleft()
            for nx, nz in ((x - 1, z), (x + 1, z), (x, z - 1), (x, z + 1)):
                if (nx, nz) in remaining:
                    remaining.remove((nx, nz))
                    queue.append((nx, nz))
                    cells.append((nx, nz))
        xs = [x for x, _z in cells]
        zs = [z for _x, z in cells]
        min_x, max_x = min(xs), max(xs)
        min_z, max_z = min(zs), max(zs)
        width = max_x - min_x + 1
        depth = max_z - min_z + 1
        area = len(cells)
        thickness = round(area / max(width, depth), 2)
        cx = sum(xs) / area
        cz = sum(zs) / area
        center_x, center_z = min(cells, key=lambda xz: (xz[0] - cx) ** 2 + (xz[1] - cz) ** 2)
        center_y = surface[(center_x, center_z)][0]
        patches.append(
            BiomePatch(
                biome=biome,
                area=area,
                min_x=min_x,
                max_x=max_x,
                min_z=min_z,
                max_z=max_z,
                center_x=center_x,
                center_y=center_y,
                center_z=center_z,
                width=width,
                depth=depth,
                thickness=thickness,
            )
        )
    patches.sort(key=lambda patch: (-patch.area, patch.min_x, patch.min_z))
    return patches


def _interval(value: object) -> tuple[float, float]:
    if isinstance(value, list):
        return float(value[0]), float(value[1])
    number = float(value)
    return number, number


def analyze_biome_placement(pack_dir: Path, biome_id: str) -> dict:
    biome_path = None
    namespace, name = biome_id.split(":", 1)
    candidate = pack_dir / "data" / namespace / "worldgen" / "biome" / f"{name}.json"
    if candidate.is_file():
        biome_path = candidate
    biome_json = json.loads(biome_path.read_text(encoding="utf-8")) if biome_path else {}
    dimension_path = pack_dir / "data" / "minecraft" / "dimension" / "overworld.json"
    placement = {
        "biome_json": str(biome_path) if biome_path else None,
        "biome_json_has_climate_placement": False,
        "density_places_biomes": False,
        "carvers_place_biomes": False,
        "notes": [],
    }
    if biome_json:
        placement_keys = {"continentalness", "erosion", "weirdness", "depth", "humidity"}
        placement["biome_json_has_climate_placement"] = bool(placement_keys & set(biome_json))
        placement["biome_temperature"] = biome_json.get("temperature")
        placement["carvers"] = biome_json.get("carvers")
        placement["notes"].append(
            "Biome JSON sets identity, weather temperature, carvers, and features. Overworld placement comes from the dimension multi-noise list."
        )
    if not dimension_path.is_file():
        placement["notes"].append(f"No Overworld dimension override at {dimension_path}")
        return placement
    dimension = json.loads(dimension_path.read_text(encoding="utf-8"))
    generator = dimension.get("generator") or {}
    placement["noise_settings"] = generator.get("settings")
    entries = ((generator.get("biome_source") or {}).get("biomes")) or []
    target = [entry for entry in entries if entry.get("biome") == biome_id]
    plains = [entry for entry in entries if entry.get("biome") == "minecraft:plains"]
    forest = [entry for entry in entries if entry.get("biome") == "minecraft:forest"]
    placement["multi_noise_entries"] = len(entries)
    placement["target_points"] = len(target)
    placement["remaining_plains_points"] = len(plains)
    placement["forest_points"] = len(forest)
    axes = ["temperature", "humidity", "continentalness", "erosion", "weirdness", "depth"]
    placement["target_ranges"] = {}
    for axis in axes:
        if not target:
            continue
        lows = [_interval(entry["parameters"][axis])[0] for entry in target]
        highs = [_interval(entry["parameters"][axis])[1] for entry in target]
        placement["target_ranges"][axis] = [min(lows), max(highs)]
    if target:
        weird = placement["target_ranges"].get("weirdness")
        humid = placement["target_ranges"].get("humidity")
        placement["notes"].append(
            f"{biome_id} is placed by {len(target)} multi-noise points converted from vanilla plains, with {len(plains)} plains points left in place."
        )
        if weird:
            placement["notes"].append(
                f"Target weirdness spans {weird[0]} to {weird[1]}, so the slice keeps one side of the weirdness field."
            )
        if humid:
            placement["notes"].append(
                f"Target humidity spans {humid[0]} to {humid[1]}, which overlaps the forest-adjacent plains band."
            )
        placement["notes"].append(
            "Noise settings and carvers shape terrain and caves. They do not choose which biome id a column receives."
        )
        placement["notes"].append(
            "Thin strips appear when a small set of climate points sits on the border between remaining plains and forest, so each Voronoi cell is a narrow band."
        )
    return placement
