"""Read-only check of the seed-1 Ridge Hills viewing area after save-all flush."""

import argparse
from collections import Counter, deque
from pathlib import Path

from worldgen_preview.anvil import iter_region_nbts, palette_name, unpack_indices

CORE = {(x, z) for x in range(60, 76) for z in range(14)}


def neighbors(pos):
    x, y, z = pos
    return ((x+1, y, z), (x-1, y, z), (x, y+1, z), (x, y-1, z), (x, y, z+1), (x, y, z-1))


def in_core(pos):
    return (pos[0] // 16, pos[2] // 16) in CORE


def read_trees(region):
    # Include neighboring trees and leaves across the edges of the sample.
    needed = {(x, z) for x in range(56, 80) for z in range(-4, 18)}
    logs, leaves, wood, foliage = {}, {}, set(), set()
    for rx, rz in sorted({(x // 32, z // 32) for x, z in needed}):
        path = region / f"r.{rx}.{rz}.mca"
        if not path.exists():
            continue
        for cx, cz, chunk in iter_region_nbts(path, needed):
            needed.discard((cx, cz))
            for section in chunk.get("sections", []):
                states = section.get("block_states", {})
                palette = states.get("palette", [])
                trees = {}
                for index, block in enumerate(palette):
                    name = palette_name(block)
                    if name.endswith(("_log", "_wood", "_leaves")):
                        props = block.get("properties", {}) if isinstance(block, dict) else {}
                        trees[index] = name, props
                if not trees:
                    continue
                for i, index in enumerate(unpack_indices(states.get("data"), len(palette))):
                    if index not in trees:
                        continue
                    pos = (cx*16 + (i & 15), section["Y"]*16 + (i >> 8), cz*16 + ((i >> 4) & 15))
                    name, props = trees[index]
                    (foliage if name.endswith("_leaves") else wood).add(pos)
                    if name == "minecraft:oak_log":
                        logs[pos] = props.get("axis", "y")
                    elif name == "minecraft:oak_leaves":
                        leaves[pos] = int(props.get("distance", 7))
    if needed & CORE:
        raise SystemExit(f"Missing {len(needed & CORE)} viewing chunks. Generate and flush first.")
    return logs, leaves, wood, foliage


def check_trunks(logs, leaves):
    # In a valid tree the lowest and highest logs are unique. The only path
    # between them is the trunk; every other connected log belongs to a shoot.
    seen = set()
    counts = Counter()
    for root in sorted(logs, key=lambda p: p[1]):
        if root in seen:
            continue
        parent = {root: None}
        queue = deque([root])
        while queue:
            pos = queue.popleft()
            for n in neighbors(pos):
                if n in logs and n not in parent:
                    parent[n] = pos
                    queue.append(n)
        seen.update(parent)
        top = max(parent, key=lambda p: p[1])
        height = top[1] - root[1] + 1
        if height < 30 or not in_core(root):
            continue
        edges = sum(n in parent for pos in parent for n in neighbors(pos)) // 2
        if edges != len(parent) - 1:
            raise SystemExit(f"{root}: extra face contact or filled elbow")
        trunk = set()
        pos = top
        while pos is not None:
            trunk.add(pos)
            prev = parent[pos]
            if prev is not None and prev[1] > pos[1]:
                raise SystemExit(f"{root}: downward trunk step at {pos}")
            pos = prev
        if not 32 <= height <= 48 or len(trunk) != 2 * height:
            raise SystemExit(f"{root}: {len(trunk)} trunk logs over {height} levels")
        shoots = Counter()
        tips = {top}
        for pos, prev in parent.items():
            if prev is None:
                continue
            axis = next(axis for axis, a, b in zip("xyz", pos, prev) if a != b)
            if logs[pos] != axis:
                raise SystemExit(f"{root}: incorrect log axis at {pos}")
            if pos not in trunk:
                base = prev
                while base not in trunk:
                    base = parent[base]
                if pos[1] != base[1] or (pos[0] != base[0] and pos[2] != base[2]):
                    raise SystemExit(f"{root}: shoot turned at {pos}")
                shoots[base] += 1
                if sum(n in parent for n in neighbors(pos)) == 1:
                    tips.add(pos)
        if not 1 <= len(shoots) <= 4 or any(not 4 <= length <= 12 for length in shoots.values()):
            raise SystemExit(f"{root}: invalid shoot lengths {list(shoots.values())}")
        if len(tips) != len(shoots) + 1 or any(not any(n in leaves for n in neighbors(t)) for t in tips):
            raise SystemExit(f"{root}: forked shoot or bare tip")
        counts[len(shoots)] += 1
    if not counts:
        raise SystemExit("No tall oak trunks found")
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instance", help="Instance name under instances/, e.g. dave-mod")
    args = parser.parse_args()
    region = Path("instances") / args.instance / "world/dimensions/minecraft/overworld/region"
    logs, leaves, wood, foliage = read_trees(region)
    counts = check_trunks(logs, leaves)
    # Vanilla support can cross leaf species. Check actual reachability as
    # well as the stored distance, which can look valid at a partial chunk edge.
    reached = wood.copy()
    frontier = wood
    for _ in range(6):
        frontier = {n for pos in frontier for n in neighbors(pos) if n in foliage and n not in reached}
        reached.update(frontier)
    core_leaves = {p for p in leaves if in_core(p)}
    bad = [p for p in core_leaves if p not in reached or not 1 <= leaves[p] <= 6]
    if bad or not core_leaves:
        raise SystemExit(f"{len(bad)} unsupported of {len(core_leaves)} oak leaves; examples: {bad[:3]}")
    shoots = sum(count * trees for count, trees in counts.items())
    print(f"{sum(counts.values())} tall oaks, {shoots} shoots, {len(core_leaves)} supported oak leaves")
    print("Trees by shoot count:", dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
