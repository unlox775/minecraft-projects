from __future__ import annotations

import gzip
import json
import struct
import sys
import time
from pathlib import Path

from .instance import RCON_PASSWORD, RCON_PORT
from .paths import REPO_ROOT, instance_dir
from .rcon import RconClient

PREVIEW_SRC = REPO_ROOT / "projects" / "worldgen-preview" / "src"
if str(PREVIEW_SRC) not in sys.path:
    sys.path.insert(0, str(PREVIEW_SRC))

from worldgen_preview.biome_scan import (  # noqa: E402
    analyze_biome_placement,
    connected_patches,
    scan_surface_biomes,
)
from worldgen_preview.nbt import load_nbt  # noqa: E402

OVERWORLD_REGION = Path("world") / "dimensions" / "minecraft" / "overworld" / "region"
FORCELOAD_CHUNKS = 16


def _present_chunks(region_dir: Path) -> set[tuple[int, int]]:
    present: set[tuple[int, int]] = set()
    if not region_dir.is_dir():
        return present
    for path in region_dir.glob("r.*.*.mca"):
        data = path.read_bytes()
        if len(data) < 4096:
            continue
        region_x, region_z = (int(part) for part in path.stem.split(".")[1:3])
        for index in range(1024):
            location = struct.unpack(">I", data[index * 4 : index * 4 + 4])[0]
            if location >> 8:
                present.add((region_x * 32 + (index % 32), region_z * 32 + (index // 32)))
    return present


def read_spawn(world_dir: Path) -> tuple[int, int, int]:
    raw = gzip.decompress((world_dir / "level.dat").read_bytes())
    nbt = load_nbt(raw)
    data = nbt.get("Data", nbt)
    spawn = data.get("spawn") or {}
    pos = spawn.get("pos") or [data.get("SpawnX", 0), data.get("SpawnY", 80), data.get("SpawnZ", 0)]
    return int(pos[0]), int(pos[1]), int(pos[2])


def _chunk_box(spawn_x: int, spawn_z: int, radius: int) -> tuple[int, int, int, int, int, int, int, int]:
    min_x = spawn_x - radius
    max_x = spawn_x + radius
    min_z = spawn_z - radius
    max_z = spawn_z + radius
    return min_x, max_x, min_z, max_z, min_x // 16, max_x // 16, min_z // 16, max_z // 16


def generate_missing_chunks(
    rcon: RconClient,
    region_dir: Path,
    min_cx: int,
    max_cx: int,
    min_cz: int,
    max_cz: int,
) -> int:
    present = _present_chunks(region_dir)
    generated = 0
    tiles = 0
    for tile_cx in range(min_cx, max_cx + 1, FORCELOAD_CHUNKS):
        for tile_cz in range(min_cz, max_cz + 1, FORCELOAD_CHUNKS):
            tile_max_cx = min(tile_cx + FORCELOAD_CHUNKS - 1, max_cx)
            tile_max_cz = min(tile_cz + FORCELOAD_CHUNKS - 1, max_cz)
            wanted = {
                (cx, cz)
                for cx in range(tile_cx, tile_max_cx + 1)
                for cz in range(tile_cz, tile_max_cz + 1)
            }
            missing = wanted - present
            if not missing:
                continue
            x0, z0 = tile_cx * 16, tile_cz * 16
            x1, z1 = tile_max_cx * 16 + 15, tile_max_cz * 16 + 15
            rcon.command(f"forceload add {x0} {z0} {x1} {z1}")
            deadline = time.time() + 180
            started = time.time()
            flushed = False
            while time.time() < deadline:
                present = _present_chunks(region_dir)
                if wanted <= present:
                    break
                if not flushed and time.time() - started > 20:
                    rcon.command("save-all flush")
                    flushed = True
                time.sleep(0.5)
            else:
                rcon.command(f"forceload remove {x0} {z0} {x1} {z1}")
                raise SystemExit(f"Timed out generating chunks {tile_cx},{tile_cz} to {tile_max_cx},{tile_max_cz}")
            rcon.command(f"forceload remove {x0} {z0} {x1} {z1}")
            generated += len(missing)
            tiles += 1
            if tiles % 20 == 0:
                rcon.command("save-all flush")
                present = _present_chunks(region_dir)
                print(f"Generated {generated} missing chunks across {tiles} tiles", flush=True)
            time.sleep(0.05)
    if tiles:
        rcon.command("save-all flush")
    return generated


def scan_instance(
    name: str,
    biome: str,
    radius: int = 2000,
    generate: bool = True,
    pack: Path | None = None,
    top: int = 15,
    host: str = "127.0.0.1",
    port: int = RCON_PORT,
    password: str = RCON_PASSWORD,
) -> dict:
    dest = instance_dir(name)
    if not dest.is_dir():
        raise SystemExit(f"Unknown instance: {name}")
    world_dir = dest / "world"
    region_dir = dest / OVERWORLD_REGION
    spawn_x, spawn_y, spawn_z = read_spawn(world_dir)
    min_x, max_x, min_z, max_z, min_cx, max_cx, min_cz, max_cz = _chunk_box(spawn_x, spawn_z, radius)
    generated = 0
    with RconClient(host, port, password, timeout=120.0) as rcon:
        rcon.command("save-all flush")
        if generate:
            generated = generate_missing_chunks(rcon, region_dir, min_cx, max_cx, min_cz, max_cz)
            rcon.command("save-all flush")
    surface, biome_blocks, chunks = scan_surface_biomes(region_dir, min_x, max_x, min_z, max_z)
    patches = connected_patches(surface, biome)
    pack_dir = pack or (REPO_ROOT / "projects" / "datapacks" / "ridge-hills")
    placement = analyze_biome_placement(pack_dir, biome) if pack_dir.is_dir() else {}
    report = {
        "instance": name,
        "biome": biome,
        "spawn": {"x": spawn_x, "y": spawn_y, "z": spawn_z},
        "radius": radius,
        "scan_box": {"min_x": min_x, "max_x": max_x, "min_z": min_z, "max_z": max_z},
        "generated_chunks": generated,
        "scanned_chunks": chunks,
        "surface_columns": len(surface),
        "biome_blocks": biome_blocks.get(biome, 0),
        "surface_columns_in_biome": sum(1 for _y, name in surface.values() if name == biome),
        "patch_count": len(patches),
        "patches": [patch.as_dict() for patch in patches[:top]],
        "largest": patches[0].as_dict() if patches else None,
        "placement": placement,
        "used_locate": False,
    }
    out = REPO_ROOT / "renders" / name / "biome-scan.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"Wrote {out}")
    if patches:
        best = patches[0]
        print(
            f"Largest {biome} patch: area {best.area} center /tp @s {best.center_x} {best.center_y + 1} {best.center_z}"
        )
    return report
