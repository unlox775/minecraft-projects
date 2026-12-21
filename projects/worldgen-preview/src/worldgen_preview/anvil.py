from __future__ import annotations

import math
import struct
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from .nbt import load_nbt

AIR = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}

# Cube preview cannot draw crossed plant sprites. Treat these as air so the
# surface stays the walkable grass/dirt/stone Minecraft actually generated.
NON_SOLID = {
    "minecraft:short_grass",
    "minecraft:tall_grass",
    "minecraft:fern",
    "minecraft:large_fern",
    "minecraft:dead_bush",
    "minecraft:dandelion",
    "minecraft:poppy",
    "minecraft:blue_orchid",
    "minecraft:allium",
    "minecraft:azure_bluet",
    "minecraft:red_tulip",
    "minecraft:orange_tulip",
    "minecraft:white_tulip",
    "minecraft:pink_tulip",
    "minecraft:oxeye_daisy",
    "minecraft:cornflower",
    "minecraft:lily_of_the_valley",
    "minecraft:wither_rose",
    "minecraft:sunflower",
    "minecraft:lilac",
    "minecraft:rose_bush",
    "minecraft:peony",
    "minecraft:pink_petals",
    "minecraft:leaf_litter",
    "minecraft:wildflowers",
    "minecraft:bush",
    "minecraft:firefly_bush",
    "minecraft:sweet_berry_bush",
    "minecraft:sugar_cane",
    "minecraft:bamboo",
    "minecraft:bamboo_sapling",
    "minecraft:brown_mushroom",
    "minecraft:red_mushroom",
    "minecraft:crimson_fungus",
    "minecraft:warped_fungus",
    "minecraft:crimson_roots",
    "minecraft:warped_roots",
    "minecraft:nether_sprouts",
    "minecraft:hanging_roots",
    "minecraft:spore_blossom",
    "minecraft:glow_lichen",
    "minecraft:vine",
    "minecraft:cave_vines",
    "minecraft:cave_vines_plant",
    "minecraft:weeping_vines",
    "minecraft:weeping_vines_plant",
    "minecraft:twisting_vines",
    "minecraft:twisting_vines_plant",
    "minecraft:seagrass",
    "minecraft:tall_seagrass",
    "minecraft:kelp",
    "minecraft:kelp_plant",
    "minecraft:sea_pickle",
    "minecraft:lily_pad",
    "minecraft:snow",
    "minecraft:torch",
    "minecraft:wall_torch",
    "minecraft:rail",
    "minecraft:oak_sapling",
    "minecraft:birch_sapling",
    "minecraft:spruce_sapling",
    "minecraft:jungle_sapling",
    "minecraft:acacia_sapling",
    "minecraft:dark_oak_sapling",
    "minecraft:cherry_sapling",
    "minecraft:mangrove_propagule",
    "minecraft:azalea",
    "minecraft:flowering_azalea",
}


def is_preview_air(name: str) -> bool:
    if name in AIR or name in NON_SOLID:
        return True
    short = name.split(":", 1)[-1]
    return short.endswith("_sapling") or short.endswith("_tulip")


def palette_name(entry: object) -> str:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        # 26.4.1 block palettes mix plain ids, `{"": "minecraft:grass_block"}`,
        # and `{id, properties}` compounds. Missing the empty-key form turns
        # surface blocks into air and makes the preview disagree with Minecraft.
        name = entry.get("id") or entry.get("Name") or entry.get("")
        if name:
            return str(name)
    return "minecraft:air"


def unpack_indices(
    data: list[int] | None,
    palette_size: int,
    count: int = 4096,
    min_bits: int = 4,
) -> list[int]:
    if palette_size <= 1 or not data:
        return [0] * count
    bits = max(min_bits, (palette_size - 1).bit_length())
    per_long = 64 // bits
    mask = (1 << bits) - 1
    out: list[int] = []
    for word in data:
        unsigned = word & ((1 << 64) - 1)
        for slot in range(per_long):
            if len(out) >= count:
                return out
            out.append((unsigned >> (slot * bits)) & mask)
    if len(out) < count:
        out.extend([0] * (count - len(out)))
    return out


@dataclass
class Chunk:
    x: int
    z: int
    surface: dict[tuple[int, int], tuple[int, str]] = field(default_factory=dict)
    under: dict[tuple[int, int], str] = field(default_factory=dict)
    blocks: dict[tuple[int, int, int], str] = field(default_factory=dict)
    biome_cells: dict[tuple[int, int, int], str] = field(default_factory=dict)
    surface_biome: dict[tuple[int, int], str] = field(default_factory=dict)
    solid_above_220: int = 0
    max_solid_y: int = -999


def _decompress(compression: int, payload: bytes) -> bytes:
    if compression == 1:
        import gzip

        return gzip.decompress(payload)
    if compression == 2:
        return zlib.decompress(payload)
    if compression == 3:
        return payload
    raise ValueError(f"Unsupported chunk compression {compression}")


def read_region(path: Path) -> list[Chunk]:
    data = path.read_bytes()
    chunks: list[Chunk] = []
    region_x, region_z = _region_coords(path)
    for index in range(1024):
        location = struct.unpack(">I", data[index * 4 : index * 4 + 4])[0]
        offset = location >> 8
        if offset == 0:
            continue
        base = offset * 4096
        length = struct.unpack(">I", data[base : base + 4])[0]
        compression = data[base + 4]
        payload = data[base + 5 : base + 4 + length]
        raw = _decompress(compression, payload)
        nbt = load_nbt(raw)
        local_x = index % 32
        local_z = index // 32
        chunk_x = region_x * 32 + local_x
        chunk_z = region_z * 32 + local_z
        chunks.append(_parse_chunk(nbt, chunk_x, chunk_z))
    return chunks


def _region_coords(path: Path) -> tuple[int, int]:
    parts = path.stem.split(".")
    return int(parts[1]), int(parts[2])


def _biome_entry_count(palette_size: int, data: list[int] | None) -> int:
    if palette_size <= 1 or not data:
        return 4096
    bits = max(1, (palette_size - 1).bit_length())
    entries = (len(data) * 64) // bits
    if entries >= 4096:
        return 4096
    return 64


def _decode_section_biomes(section: dict) -> tuple[list[str], list[int], int] | None:
    biome_data = section.get("biomes")
    if not biome_data:
        return None
    palette = [palette_name(entry) for entry in biome_data.get("palette") or ["minecraft:plains"]]
    data = biome_data.get("data")
    count = _biome_entry_count(len(palette), data)
    indices = unpack_indices(data, len(palette), count=count, min_bits=1)
    return palette, indices, count


def _biome_at(
    decoded: tuple[list[str], list[int], int] | None,
    local_x: int,
    local_y: int,
    local_z: int,
) -> str | None:
    if decoded is None:
        return None
    palette, indices, count = decoded
    if count >= 4096:
        # 26.4.1 stores one biome per block, packed as x + 16*z + 256*y.
        index = local_x + (local_z << 4) + (local_y << 8)
    else:
        index = (local_x >> 2) + ((local_z >> 2) << 2) + ((local_y >> 2) << 4)
    if index >= len(indices):
        return palette[0]
    palette_index = indices[index]
    if palette_index >= len(palette):
        return palette[0]
    return palette[palette_index]


def _parse_chunk(nbt: dict, chunk_x: int, chunk_z: int, include_biomes: bool = True) -> Chunk:
    chunk = Chunk(x=chunk_x, z=chunk_z)
    columns: dict[tuple[int, int], dict[int, str]] = {}
    section_biomes: dict[int, tuple[list[str], list[int], int] | None] = {}
    for section in nbt.get("sections") or []:
        section_y = int(section["Y"])
        base_y = section_y * 16
        if include_biomes:
            decoded = _decode_section_biomes(section)
            section_biomes[section_y] = decoded
            if decoded is not None:
                palette, indices, count = decoded
                if count < 4096:
                    for i, palette_index in enumerate(indices):
                        biome_name = palette[palette_index] if palette_index < len(palette) else palette[0]
                        bx = i & 3
                        bz = (i >> 2) & 3
                        by = i >> 4
                        chunk.biome_cells[(chunk_x * 4 + bx, (base_y // 4) + by, chunk_z * 4 + bz)] = biome_name
        states = section.get("block_states")
        if not states:
            continue
        palette = [palette_name(entry) for entry in states.get("palette") or ["minecraft:air"]]
        if palette and all(is_preview_air(name) for name in palette):
            continue
        indices = unpack_indices(states.get("data"), len(palette))
        solid = [not is_preview_air(name) for name in palette]
        for i, palette_index in enumerate(indices):
            if palette_index >= len(palette) or not solid[palette_index]:
                continue
            name = palette[palette_index]
            x = i & 15
            z = (i >> 4) & 15
            y = base_y + (i >> 8)
            world_x = chunk_x * 16 + x
            world_z = chunk_z * 16 + z
            if y > chunk.max_solid_y:
                chunk.max_solid_y = y
            if y > 220:
                chunk.solid_above_220 += 1
            columns.setdefault((world_x, world_z), {})[y] = name
    for key, blocks in columns.items():
        top = max(blocks)
        chunk.surface[key] = (top, blocks[top])
        chunk.under[key] = blocks.get(top - 1, blocks[top])
        if include_biomes:
            local_x = key[0] - chunk_x * 16
            local_z = key[1] - chunk_z * 16
            section_y = top >> 4
            biome = _biome_at(section_biomes.get(section_y), local_x, top - (section_y << 4), local_z)
            if biome is None:
                biome = chunk.biome_cells.get((key[0] // 4, top // 4, key[1] // 4))
            if biome:
                chunk.surface_biome[key] = biome
                chunk.biome_cells[(key[0], top, key[1])] = biome
        min_keep = top - 32
        for y, name in blocks.items():
            if y >= min_keep:
                chunk.blocks[(key[0], y, key[1])] = name
    return chunk


def load_dimension_chunks(region_dir: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    if not region_dir.is_dir():
        return chunks
    for path in sorted(region_dir.glob("r.*.*.mca")):
        chunks.extend(read_region(path))
    return chunks


def _parse_chunk_job(payload: tuple[dict, int, int, bool]) -> Chunk:
    nbt, chunk_x, chunk_z, include_biomes = payload
    return _parse_chunk(nbt, chunk_x, chunk_z, include_biomes=include_biomes)


def load_nearby_chunks(
    region_dir: Path,
    x: float,
    z: float,
    radius_blocks: float,
    include_biomes: bool = False,
) -> list[Chunk]:
    """Load only chunks whose columns can appear inside radius_blocks of x,z."""
    chunks: list[Chunk] = []
    if not region_dir.is_dir():
        return chunks
    chunk_radius = max(1, int(radius_blocks) // 16 + 1)
    center_x = math.floor(x) // 16
    center_z = math.floor(z) // 16
    needed = {
        (center_x + dx, center_z + dz)
        for dx in range(-chunk_radius, chunk_radius + 1)
        for dz in range(-chunk_radius, chunk_radius + 1)
    }
    regions = {(cx // 32, cz // 32) for cx, cz in needed}
    jobs: list[tuple[dict, int, int, bool]] = []
    for rx, rz in sorted(regions):
        path = region_dir / f"r.{rx}.{rz}.mca"
        if not path.is_file():
            continue
        for chunk_x, chunk_z, nbt in iter_region_nbts(path, needed=needed):
            jobs.append((nbt, chunk_x, chunk_z, include_biomes))
    if len(jobs) < 32:
        return [_parse_chunk_job(job) for job in jobs]
    from concurrent.futures import ThreadPoolExecutor

    workers = min(8, max(2, (len(jobs) // 64) + 1))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(_parse_chunk_job, jobs))


def iter_region_nbts(path: Path, needed: set[tuple[int, int]] | None = None):
    data = path.read_bytes()
    region_x, region_z = _region_coords(path)
    for index in range(1024):
        location = struct.unpack(">I", data[index * 4 : index * 4 + 4])[0]
        offset = location >> 8
        if offset == 0:
            continue
        local_x = index % 32
        local_z = index // 32
        chunk_x = region_x * 32 + local_x
        chunk_z = region_z * 32 + local_z
        if needed is not None and (chunk_x, chunk_z) not in needed:
            continue
        base = offset * 4096
        length = struct.unpack(">I", data[base : base + 4])[0]
        compression = data[base + 4]
        payload = data[base + 5 : base + 4 + length]
        raw = _decompress(compression, payload)
        nbt = load_nbt(raw)
        yield chunk_x, chunk_z, nbt


def unpack_heightmap(data: list[int] | None, height: int = 384) -> list[int]:
    if not data:
        return [0] * 256
    bits = max(1, height.bit_length())
    return unpack_indices(data, palette_size=1 << bits, count=256, min_bits=bits)


def surface_y_from_heightmap(stored: int, min_y: int = -64) -> int:
    # WORLD_SURFACE stores the first available Y, encoded as y - min_y.
    return stored + min_y - 1


def read_chunk_surface_biomes(
    nbt: dict,
    chunk_x: int,
    chunk_z: int,
    min_y: int = -64,
    height: int = 384,
) -> tuple[dict[tuple[int, int], tuple[int, str]], int]:
    """Return surface (y, biome) per column and the number of biome cells in the chunk."""
    heightmap = unpack_heightmap((nbt.get("Heightmaps") or {}).get("WORLD_SURFACE"), height=height)
    section_biomes: dict[int, tuple[list[str], list[int], int] | None] = {}
    biome_cells = 0
    for section in nbt.get("sections") or []:
        decoded = _decode_section_biomes(section)
        section_biomes[int(section["Y"])] = decoded
        if decoded is not None:
            biome_cells += decoded[2]
    surface: dict[tuple[int, int], tuple[int, str]] = {}
    for local_z in range(16):
        for local_x in range(16):
            stored = heightmap[local_x + (local_z << 4)]
            top = surface_y_from_heightmap(stored, min_y=min_y)
            section_y = top >> 4
            biome = _biome_at(section_biomes.get(section_y), local_x, top - (section_y << 4), local_z)
            if biome is None:
                continue
            surface[(chunk_x * 16 + local_x, chunk_z * 16 + local_z)] = (top, biome)
    return surface, biome_cells


def count_chunk_biomes(nbt: dict) -> dict[str, int]:
    counts: dict[str, int] = {}
    for section in nbt.get("sections") or []:
        decoded = _decode_section_biomes(section)
        if decoded is None:
            continue
        palette, indices, count = decoded
        freq = [0] * len(palette)
        for palette_index in indices[:count]:
            if 0 <= palette_index < len(palette):
                freq[palette_index] += 1
            else:
                freq[0] += 1
        for name, n in zip(palette, freq):
            counts[name] = counts.get(name, 0) + n
    return counts
