from __future__ import annotations

import json
import math
import re
import shutil
import struct
import sys
import time
from pathlib import Path

from .instance import RCON_PASSWORD, RCON_PORT, enable_lab_rcon
from .packs import build_pack
from .paths import REPO_ROOT, instance_dir
from .rcon import RconClient
from .server import start_server, stop_server

PREVIEW_SRC = REPO_ROOT / "projects" / "worldgen-preview" / "src"
if str(PREVIEW_SRC) not in sys.path:
    sys.path.insert(0, str(PREVIEW_SRC))

from worldgen_preview.anvil import load_dimension_chunks  # noqa: E402
from worldgen_preview.render import (  # noqa: E402
    WorldView,
    contact_sheet,
    get_atlas,
    render_camera,
    render_ground_camera,
    render_biomemap,
    render_heightmap,
    write_image,
    write_stats,
)

DEFAULT_SAMPLES = [(-70, 60), (0, 0), (160, 160)]
# Vanilla forceload allows at most 256 chunks. A 120-block radius is a 16x16 chunk box.
LOAD_RADIUS = 120
GROUND_VIEW_DISTANCE = 200.0
AERIAL_VIEW_DISTANCE = 200.0


def _review_dimension(pack_dir: Path) -> tuple[str, str, Path]:
    overworld = pack_dir / "data" / "minecraft" / "dimension" / "overworld.json"
    if overworld.is_file():
        return "minecraft", "overworld", Path("world") / "dimensions" / "minecraft" / "overworld" / "region"
    matches = sorted(
        path
        for path in pack_dir.glob("data/*/dimension/*.json")
        if path.parent.parent.name != "minecraft"
    )
    if not matches:
        raise SystemExit(f"No studio dimension found in {pack_dir}")
    path = matches[0]
    namespace = path.parent.parent.name
    return namespace, path.stem, Path("world") / "dimensions" / namespace / path.stem / "region"


LOCATE_RE = re.compile(r"\[(-?\d+),\s*(?:~|-?\d+),\s*(-?\d+)\]")


def _locate_biome(rcon: RconClient, dim_id: str, biome_id: str) -> tuple[int, int] | None:
    reply = rcon.command(f"execute in {dim_id} run locate biome {biome_id}")
    print(reply or f"locate biome {biome_id}", flush=True)
    match = LOCATE_RE.search(reply or "")
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def _chunk_in_samples(chunk_x: int, chunk_z: int, samples: list[tuple[int, int]], radius: int) -> bool:
    min_x = chunk_x * 16
    min_z = chunk_z * 16
    max_x = min_x + 15
    max_z = min_z + 15
    for x, z in samples:
        if max_x >= x - radius and min_x <= x + radius and max_z >= z - radius and min_z <= z + radius:
            return True
    return False


SAMPLE_INSET = 28
GENTLE_RADIUS = 4
GENTLE_SPAN = 5


def _local_span(view: WorldView, x: int, z: int, radius: int = GENTLE_RADIUS) -> int | None:
    heights = []
    for dx in range(-radius, radius + 1):
        for dz in range(-radius, radius + 1):
            sample = view.height_at(x + dx, z + dz)
            if sample is None:
                return None
            heights.append(sample[0])
    return max(heights) - min(heights)


def _inset(view: WorldView, x: int, z: int, inset: int = SAMPLE_INSET) -> bool:
    return (
        view.min_x + inset <= x <= view.max_x - inset
        and view.min_z + inset <= z <= view.max_z - inset
    )


def _standable(view: WorldView, x: int, z: int, biome_id: str | None = None) -> tuple[int, str] | None:
    if not _inset(view, x, z):
        return None
    if biome_id is not None and view.surface_biome.get((x, z)) != biome_id:
        return None
    sample = view.height_at(x, z)
    if sample is None:
        return None
    y, block = sample
    if block not in {"minecraft:grass_block", "minecraft:dirt"}:
        return None
    if y < 62 or y > 80:
        return None
    span = _local_span(view, x, z)
    if span is None or span > GENTLE_SPAN:
        return None
    return sample


def _distant_relief(view: WorldView, x: int, z: int, radius: int = 28) -> int:
    heights = []
    for dx in range(-radius, radius + 1, 2):
        for dz in range(-radius, radius + 1, 2):
            sample = view.height_at(x + dx, z + dz)
            if sample is not None:
                heights.append(sample[0])
    if not heights:
        return 0
    return max(heights) - min(heights)


def _ground_yaw(view: WorldView, x: int, z: int) -> float:
    origin = view.height_at(x, z)
    origin_y = origin[0] if origin else 70
    best = (None, 20.0)
    for yaw in range(0, 360, 15):
        rad = math.radians(yaw)
        dx = math.sin(rad)
        dz = math.cos(rad)
        score = 0.0
        blocked = False
        for dist in range(4, 49, 4):
            sx = int(round(x + dx * dist))
            sz = int(round(z + dz * dist))
            if not (view.min_x <= sx <= view.max_x and view.min_z <= sz <= view.max_z):
                blocked = True
                break
            sample = view.height_at(sx, sz)
            if sample is None:
                blocked = True
                break
            rise = sample[0] - origin_y
            if dist <= 16 and rise >= 4:
                blocked = True
                break
            if sample[1] == "minecraft:water" and dist <= 24:
                score -= 3
            score += max(0, 5 - abs(rise))
            if 20 <= dist <= 48 and 2 <= rise <= 10:
                score += 2
        if blocked:
            continue
        if best[0] is None or score > best[0]:
            best = (score, float(yaw))
    return best[1]


def _interior_sample(view: WorldView, biome_id: str) -> tuple[int, int] | None:
    best = None
    for (x, z), name in view.surface_biome.items():
        if name != biome_id:
            continue
        sample = _standable(view, x, z, biome_id)
        if sample is None:
            continue
        y, block = sample
        relief = _distant_relief(view, x, z)
        rank = (
            1 if block == "minecraft:grass_block" else 0,
            -abs(relief - 12),
            -abs(y - 70),
        )
        if best is None or rank > best[0]:
            best = (rank, x, z)
    if best is None:
        return None
    return best[1], best[2]


def _border_sample(view: WorldView, biome_id: str) -> tuple[int, int] | None:
    best = None
    water = {"minecraft:river", "minecraft:ocean", "minecraft:deep_ocean", "minecraft:frozen_river"}
    for (x, z), name in view.surface_biome.items():
        if name != biome_id:
            continue
        sample = _standable(view, x, z, biome_id)
        if sample is None:
            continue
        y, block = sample
        for nx, nz in ((x - 1, z), (x + 1, z), (x, z - 1), (x, z + 1)):
            other = view.surface_biome.get((nx, nz))
            if not other or other == biome_id:
                continue
            neighbor = view.height_at(nx, nz)
            if neighbor is None or neighbor[1] not in {"minecraft:grass_block", "minecraft:dirt"}:
                continue
            relief = _distant_relief(view, x, z)
            rank = (
                0 if other in water else 1,
                1 if block == "minecraft:grass_block" else 0,
                -abs(relief - 12),
                -abs(y - 70),
            )
            if best is None or rank > best[0]:
                best = (rank, x, z)
            break
    if best is None:
        return None
    return best[1], best[2]


def _reset_world(dest: Path, pack_zip: Path) -> None:
    world = dest / "world"
    if world.exists():
        shutil.rmtree(world)
    datapacks = world / "datapacks"
    datapacks.mkdir(parents=True)
    shutil.copy2(pack_zip, datapacks / pack_zip.name)


def _wait_for_regions(region_dir: Path, timeout: float = 180.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if region_dir.is_dir() and any(region_dir.glob("r.*.*.mca")):
            return
        time.sleep(0.5)
    raise SystemExit(f"Timed out waiting for generated regions in {region_dir}")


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


def _count_region_chunks(region_dir: Path) -> int:
    return len(_present_chunks(region_dir))


def _expected_chunk_set(samples: list[tuple[int, int]], radius: int) -> set[tuple[int, int]]:
    chunks: set[tuple[int, int]] = set()
    for x, z in samples:
        min_cx = (x - radius) // 16
        max_cx = (x + radius) // 16
        min_cz = (z - radius) // 16
        max_cz = (z + radius) // 16
        for cx in range(min_cx, max_cx + 1):
            for cz in range(min_cz, max_cz + 1):
                chunks.add((cx, cz))
    return chunks


def _expected_chunks(samples: list[tuple[int, int]], radius: int) -> int:
    return len(_expected_chunk_set(samples, radius))


def _wait_for_chunk_count(region_dir: Path, expected: set[tuple[int, int]] | int, timeout: float = 360.0) -> int:
    wanted = expected if isinstance(expected, set) else None
    target = len(wanted) if wanted is not None else int(expected)
    deadline = time.time() + timeout
    last = -1
    stable = 0
    while time.time() < deadline:
        present = _present_chunks(region_dir)
        have = len(wanted & present) if wanted is not None else len(present)
        print(f"Generated chunks: {have}/{target}", flush=True)
        if have >= target:
            return have
        if have == last and have > 0:
            stable += 1
            if stable >= 8 and have >= int(target * 0.95):
                return have
        else:
            stable = 0
        last = have
        time.sleep(2)
    raise SystemExit(
        f"Timed out waiting for {target} generated chunks in {region_dir}; have {have}"
    )


def review_instance(name: str, pack: Path, samples: list[tuple[int, int]] | None = None) -> Path:
    dest = instance_dir(name)
    if not dest.is_dir():
        raise SystemExit(f"Unknown instance: {name}")
    pack = pack.resolve()
    namespace, dimension, region_rel = _review_dimension(pack)
    overworld_biome = dimension == "overworld"
    samples = samples or ([] if overworld_biome else DEFAULT_SAMPLES)

    stop_server(name)
    zip_path = build_pack(pack)
    _reset_world(dest, zip_path)
    enable_lab_rcon(dest)
    start_server(name)

    dim_id = f"{namespace}:{dimension}"
    located = None
    with RconClient("127.0.0.1", RCON_PORT, RCON_PASSWORD, timeout=120.0) as rcon:
        if overworld_biome and not samples:
            located = _locate_biome(rcon, dim_id, "lab:ridge_hills")
            if located is None:
                raise SystemExit("Could not locate lab:ridge_hills in the Overworld")
            samples = [located]
        rcon.command(f"execute in {dim_id} run forceload remove all")
        for x, z in samples:
            command = (
                f"execute in {dim_id} run forceload add "
                f"{x - LOAD_RADIUS} {z - LOAD_RADIUS} {x + LOAD_RADIUS} {z + LOAD_RADIUS}"
            )
            print(rcon.command(command) or command, flush=True)

    expected_set = _expected_chunk_set(samples, LOAD_RADIUS)
    expected_chunks = len(expected_set)
    region_dir = dest / region_rel
    _wait_for_regions(region_dir)
    deadline = time.time() + 360
    while time.time() < deadline:
        with RconClient("127.0.0.1", RCON_PORT, RCON_PASSWORD, timeout=120.0) as rcon:
            rcon.command("save-all flush")
        if expected_set <= _present_chunks(region_dir):
            break
        time.sleep(2)
    else:
        _wait_for_chunk_count(region_dir, expected_set, timeout=1)
    _wait_for_chunk_count(region_dir, expected_set, timeout=30)

    chunks = [
        chunk
        for chunk in load_dimension_chunks(region_dir)
        if _chunk_in_samples(chunk.x, chunk.z, samples, LOAD_RADIUS)
    ]
    if not chunks:
        raise SystemExit(f"No chunks parsed from {region_dir}")
    view = WorldView(chunks)
    border = _border_sample(view, "lab:ridge_hills") if overworld_biome else None
    interior = _interior_sample(view, "lab:ridge_hills") if overworld_biome else None
    if interior and interior not in samples:
        samples.append(interior)
    if border and border not in samples:
        samples.append(border)
    atlas = get_atlas()

    out = REPO_ROOT / "renders" / name / "latest"
    if out.exists() and any(out.iterdir()):
        stamp = time.strftime("%Y-%m-%d-%H%M%S")
        archive = REPO_ROOT / "renders" / name / stamp
        if archive.exists():
            archive = REPO_ROOT / "renders" / name / f"{stamp}-prev"
        shutil.move(str(out), str(archive))
        print(f"Archived previous renders to {archive}", flush=True)
    out.mkdir(parents=True, exist_ok=True)

    images = []
    render_times: dict[str, float] = {}
    t0 = time.perf_counter()
    heightmap = render_heightmap(view)
    render_times["heightmap"] = round(time.perf_counter() - t0, 3)
    write_image(out / "heightmap.png", heightmap)
    images.append(heightmap)
    if view.surface_biome:
        biomemap = render_biomemap(view)
        write_image(out / "biome-map.png", biomemap)
        images.append(biomemap)
    for x, z in samples:
        t0 = time.perf_counter()
        image = render_camera(view, float(x), float(z), max_dist=AERIAL_VIEW_DISTANCE)
        render_times[f"camera-{x}-{z}"] = round(time.perf_counter() - t0, 3)
        path = out / f"camera-{x}-{z}.png"
        write_image(path, image)
        images.append(image)
        yaw = _ground_yaw(view, x, z)
        t0 = time.perf_counter()
        ground = render_ground_camera(
            view, float(x), float(z), max_dist=GROUND_VIEW_DISTANCE, yaw_deg=yaw
        )
        render_times[f"ground-{x}-{z}"] = round(time.perf_counter() - t0, 3)
        ground_path = out / f"ground-{x}-{z}.png"
        write_image(ground_path, ground)
        images.append(ground)
        print(
            f"Rendered camera-{x}-{z} in {render_times[f'camera-{x}-{z}']}s, ground-{x}-{z} yaw {yaw:.0f} in {render_times[f'ground-{x}-{z}']}s",
            flush=True,
        )
    write_image(out / "contact-sheet.png", contact_sheet(images))

    meta = {}
    meta_path = dest / "lab-instance.json"
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    stats = {
        "instance": name,
        "dimension": dim_id,
        "seed": meta.get("seed"),
        "pack": str(pack),
        "samples": [{"x": x, "z": z} for x, z in samples],
        "located_biome": {"id": "lab:ridge_hills", "x": located[0], "z": located[1]} if located else None,
        "border_sample": {"x": border[0], "z": border[1]} if border else None,
        "chunks": len(chunks),
        "expected_chunks": expected_chunks,
        "load_radius_blocks": LOAD_RADIUS,
        "ground_view_distance": GROUND_VIEW_DISTANCE,
        **view.stats,
        "render_times_s": render_times,
        "texture_source": atlas.source,
        "renders": str(out),
    }
    write_stats(out / "stats.json", stats)
    ground_images = sorted(path.name for path in out.glob("ground-*.png"))
    request = {
        "instance": name,
        "images": ground_images,
        "pass_bar": "A human looking at each ground PNG would call it pleasant walkable rolling hills with grass, dirt, and stone.",
    }
    (out / "visual-review-request.json").write_text(json.dumps(request, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, indent=2))
    print(f"Review images: {out}")
    print("Visual review pending: a vision-capable agent must write visual-review.json")
    return out


def visual_review_status(name: str) -> int:
    path = REPO_ROOT / "renders" / name / "latest" / "visual-review.json"
    if not path.is_file():
        print(f"Visual review missing: {path}")
        print("A vision-capable agent must look at every ground-*.png and write that file.")
        return 1
    payload = json.loads(path.read_text(encoding="utf-8"))
    overall = str(payload.get("overall", "")).lower()
    shots = payload.get("shots") or []
    failed = [shot.get("image") for shot in shots if str(shot.get("verdict", "")).lower() != "pass"]
    if overall != "pass" or failed or not shots:
        print(f"Visual review FAIL: {path}")
        if failed:
            print("Failed shots:", ", ".join(str(item) for item in failed))
        return 1
    print(f"Visual review PASS: {path}")
    return 0
