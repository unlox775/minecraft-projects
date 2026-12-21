# Spec: datapacks

Status: skeletal

## Purpose

Hold worldgen experiments as version-pinned datapacks. This is the default authoring format for biomes, terrain, features, and studio dimensions.

Author against [specs/001-three-layer-biome.md](../../specs/001-three-layer-biome.md):

1. Surface material rules — stripe colors and palettes
2. Surface builder / block type placement — which block is put down
3. Density functions in noise settings — overall land shape

Mesa is the vanilla example that uses all three. Each pack README must say which layers it changes.

## Pack contract

Each pack directory contains:

- `pack.mcmeta` with `min_format` / `max_format` matching `config/lab.json`
- `README.md` with the brief, layers touched, seeds tried, and results
- `data/<namespace>/...`

Namespace for lab packs: `lab`, unless a pack README says otherwise.

## Studio dimension

Early experiments generate in a custom dimension so the vanilla Overworld stays intact:

- `data/lab/dimension/<name>.json`
- biome source `fixed` or a small multi-noise list
- noise settings copied from extracted vanilla, then edited

Teleport after join:

```
/execute in lab:<name> run tp @s 0 120 0
/gamemode spectator
```

## First packs

| Pack | Role |
| --- | --- |
| `smoke-test` | Proves the harness loaded a custom biome in a studio dimension. Vanilla terrain. |
| `ridge-hills` | Overworld biome `lab:ridge_hills`, placed in the Overworld multi-noise source beside plains and other biomes. Surface is vanilla grass and dirt. Density in this pack stays vanilla Overworld `final_density` so the vanilla instance can be checked against Minecraft. Fabric `dave-mod` overrides that density on `instances/dave-mod` only. The old studio dimension file stays until the Overworld version is verified. |
| `rolling-hills` | Later landscape pass: hills slightly different from vanilla, after ridge-hills is proven |

## Acceptance

- `./mc pack build` produces a zip Minecraft 26.4.1 will load
- A new world generated with the pack shows the custom biome id
- Pack README records at least one seed once the server can run
- After a density edit, `./mc review <instance> --pack <pack>` writes heightmap and camera PNGs from regenerated server chunks
- ridge-hills land is connected and walkable; it does not form floating sky columns
- ridge-hills ground-level review shots pass the visual bar in [specs/002-headless-review.md](../../specs/002-headless-review.md): a vision-capable agent looking at the pictures would call them a pleasant rolling-hills biome with natural grass, dirt, and stone. Surface heights for that vanilla-density pass sit in the walkable 62-80 range. The Fabric dave-mod world uses the taller terrain in [dave-mod/SPEC.md](../mods/dave-mod/SPEC.md).

## Overworld placement

`ridge-hills` overrides `data/minecraft/dimension/overworld.json` with an explicit multi-noise biome list. Vanilla climate points stay. A temperate plains slice becomes `lab:ridge_hills`, so the biome can border plains and neighboring biomes. Noise settings stay `lab:ridge_hills` so the existing density work still shapes the Overworld.

Find it in game:

```
/locate biome lab:ridge_hills
```

## Later

- Shared vanilla copies under a generated folder, never hand-edited in place
