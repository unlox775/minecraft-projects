from __future__ import annotations

import hashlib
import json
import math
import pickle
import re
import sys
import time
from pathlib import Path

from .instance import RCON_PASSWORD, RCON_PORT
from .paths import CACHE_DIR, INSTANCES_DIR, REPO_ROOT, instance_dir
from .rcon import RconClient, RconError

PREVIEW_SRC = REPO_ROOT / "projects" / "worldgen-preview" / "src"
if str(PREVIEW_SRC) not in sys.path:
    sys.path.insert(0, str(PREVIEW_SRC))

from worldgen_preview.anvil import load_nearby_chunks  # noqa: E402
from worldgen_preview.render import WorldView, render_player_view, write_image  # noqa: E402

DEFAULT_INSTANCE = "ridge-hills"
DEFAULT_PLAYER = "unlox775"
VIEW_DISTANCE = 160.0
NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")
DIMENSION_RE = re.compile(r"(minecraft:[a-z0-9_]+|[a-z0-9_.-]+:[a-z0-9_./-]+)")


def _numbers(text: str) -> list[float]:
    return [float(item) for item in NUMBER_RE.findall(text or "")]


def _instance_meta(name: str) -> dict:
    path = instance_dir(name) / "lab-instance.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _instance_for_rcon_port(port: int, fallback: str) -> str:
    for meta_path in INSTANCES_DIR.glob("*/lab-instance.json"):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if "rcon_port" in meta and int(meta["rcon_port"]) == int(port):
            return str(meta.get("name") or meta_path.parent.name)
    return fallback


def _region_dir(instance: str, dimension: str) -> Path:
    namespace, _, name = dimension.partition(":")
    if not name:
        namespace, name = "minecraft", dimension
    return instance_dir(instance) / "world" / "dimensions" / namespace / name / "region"


def _region_stamp(region_dir: Path, x: float, z: float) -> str:
    chunk_radius = max(1, int(VIEW_DISTANCE) // 16 + 1)
    center_x = math.floor(x) // 16
    center_z = math.floor(z) // 16
    regions = {
        ((center_x + dx) // 32, (center_z + dz) // 32)
        for dx in range(-chunk_radius, chunk_radius + 1)
        for dz in range(-chunk_radius, chunk_radius + 1)
    }
    digest = hashlib.sha1()
    for rx, rz in sorted(regions):
        path = region_dir / f"r.{rx}.{rz}.mca"
        digest.update(path.name.encode())
        if path.is_file():
            digest.update(path.read_bytes())
    return digest.hexdigest()


def _cache_path(world_instance: str, x: float, z: float) -> Path:
    return CACHE_DIR / "live-view" / world_instance / f"{int(x) // 16}_{int(z) // 16}_{int(VIEW_DISTANCE)}.pkl"


def _load_cached_chunks(world_instance: str, region_dir: Path, x: float, z: float):
    path = _cache_path(world_instance, x, z)
    if not path.is_file():
        return None
    payload = pickle.loads(path.read_bytes())
    if payload.get("stamp") != _region_stamp(region_dir, x, z):
        return None
    return payload.get("chunks")


def _store_cached_chunks(world_instance: str, region_dir: Path, x: float, z: float, chunks) -> None:
    path = _cache_path(world_instance, x, z)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps({"stamp": _region_stamp(region_dir, x, z), "chunks": chunks}, protocol=pickle.HIGHEST_PROTOCOL))


def capture_live_view(
    instance: str = DEFAULT_INSTANCE,
    player: str = DEFAULT_PLAYER,
    host: str = "127.0.0.1",
    port: int = RCON_PORT,
    password: str = RCON_PASSWORD,
) -> Path:
    started = time.perf_counter()
    meta = _instance_meta(instance)
    if port == RCON_PORT and meta.get("rcon_port"):
        port = int(meta["rcon_port"])
    world_instance = _instance_for_rcon_port(port, instance)

    t0 = time.perf_counter()
    with RconClient(host, port, password, timeout=8.0) as rcon:
        pos_text = rcon.command(f"data get entity {player} Pos")
        rot_text = rcon.command(f"data get entity {player} Rotation")
        dim_text = rcon.command(f"data get entity {player} Dimension")
    rcon_s = time.perf_counter() - t0
    pos = _numbers(pos_text)
    rot = _numbers(rot_text)
    if len(pos) < 3 or len(rot) < 2:
        raise SystemExit(f"Could not read {player} pose from RCON: {pos_text!r} {rot_text!r}")
    x, y, z = pos[-3:]
    yaw, pitch = rot[-2:]
    dim_match = DIMENSION_RE.search(dim_text or "")
    dimension = dim_match.group(1) if dim_match else "minecraft:overworld"
    region_dir = _region_dir(world_instance, dimension)

    t0 = time.perf_counter()
    chunks = _load_cached_chunks(world_instance, region_dir, x, z)
    cache_hit = chunks is not None
    if chunks is None:
        chunks = load_nearby_chunks(region_dir, x, z, VIEW_DISTANCE, include_biomes=False)
        _store_cached_chunks(world_instance, region_dir, x, z, chunks)
    load_s = time.perf_counter() - t0
    if not chunks:
        raise SystemExit(f"No region chunks near {x:.1f},{z:.1f} in {region_dir}")

    t0 = time.perf_counter()
    view = WorldView(chunks)
    image = render_player_view(view, x, y, z, yaw, pitch, max_dist=VIEW_DISTANCE)
    render_s = time.perf_counter() - t0

    out = REPO_ROOT / "renders" / instance / "latest" / "live-view.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    write_image(out, image)
    write_s = time.perf_counter() - t0
    elapsed = time.perf_counter() - started
    print(
        f"{player} {x:.3f} {y:.3f} {z:.3f} yaw {yaw:.3f} pitch {pitch:.3f} "
        f"{dimension} chunks {len(chunks)} {elapsed:.2f}s"
    )
    print(
        f"world {world_instance} rcon {rcon_s:.3f}s load {load_s:.2f}s"
        f"{' cache' if cache_hit else ''} render {render_s:.2f}s write {write_s:.3f}s"
    )
    print(out)
    return out


def live_view_command(
    instance: str = DEFAULT_INSTANCE,
    player: str = DEFAULT_PLAYER,
    host: str = "127.0.0.1",
    port: int = RCON_PORT,
    password: str = RCON_PASSWORD,
) -> int:
    try:
        capture_live_view(instance, player=player, host=host, port=port, password=password)
    except RconError as exc:
        raise SystemExit(str(exc)) from exc
    return 0
