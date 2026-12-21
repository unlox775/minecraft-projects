# ridge-hills

Status: Overworld biome is placed, preview matches Minecraft, and ground-level visual review passed on seed 1.

Pin: Minecraft 26.4.1, data pack format 129, Java 25.

## Brief

Place `lab:ridge_hills` in the Overworld beside plains and other biomes, like Mesa. Keep Overworld stone, dirt, and vanilla land shape for this simple biome test. Grass color is `#79c05a`. Features are empty so trees do not hide the ground.

The old studio dimension `lab:ridge_hills` is still in the pack. Overworld generation is verified; the studio files stay until that dimension is retired on purpose.

## Three-layer split

See [specs/001-three-layer-biome.md](../../../specs/001-three-layer-biome.md).

| Layer | This pack |
| --- | --- |
| 1. Surface material rules | Vanilla Overworld rules, plus `lab:ridge_hills` on the default grass floor and dirt under-floor. The custom id did not pick up that fallback on its own. |
| 2. Surface builder / block placement | Grass on dry floor, dirt under it, stone below. Same as vanilla plains. |
| 3. Density / land shape | Vanilla Overworld `final_density`. Earlier offset tweaks were hard to judge because the preview dropped 26.4.1 grass and dirt palette entries and drew stone cuts the server had not generated. |

The biome JSON is identity only: F3 name, grass color, empty features.

Placement is separate from those three layers. The Overworld multi-noise list keeps vanilla climate points and gives a temperate plains slice to `lab:ridge_hills`, so the biome can border plains.

Noise settings are dimension-wide. The Overworld uses `lab:ridge_hills` noise, currently a copy of vanilla Overworld density.

## Files

- `data/lab/worldgen/biome/ridge_hills.json` — named biome
- `data/lab/worldgen/noise_settings/ridge_hills.json` — copied Overworld noise with vanilla `final_density`
- `data/minecraft/dimension/overworld.json` — Overworld generator, ridge-hills noise, multi-noise placement
- `data/minecraft/tags/worldgen/biome/is_overworld.json` — marks the biome as Overworld
- `data/minecraft/worldgen/material_rule/overworld/biome_surface.json` — vanilla list plus ridge-hills grass
- `data/minecraft/worldgen/material_rule/overworld/under_biome_surface.json` — vanilla list plus ridge-hills dirt
- `data/lab/dimension/ridge_hills.json` — old studio dimension, kept until Overworld verification

## Density

```json
"final_density": "minecraft:overworld/final_density"
```

A later rolling-hills pass can sculpt land after this baseline stays visually true to Minecraft.

## Review

Headless, no client:

```bash
./mc review ridge-hills --pack projects/datapacks/ridge-hills --sample 1119,143
```

Images land in `renders/ridge-hills/latest/`.

In game, after joining the Overworld:

```
/locate biome lab:ridge_hills
```

On seed `1`, a large patch sits near `1119, 80, 143`. Stand there:

```
/tp @s 1119 80 143
```

F3 should show `lab:ridge_hills`. The live surface at that column is grass at Y=63, with dirt below.

The old studio teleport still works until that dimension is removed:

```
/execute in lab:ridge_hills run tp @s 0 120 0
```

## Seeds

- Seed `1`: first in-game look found floating sky columns from the old `0.22` ridge term.
- Seed `1` Overworld conversion: `/locate biome lab:ridge_hills` returns `[448, 84, 512]`. That locate patch is a thin strip. A biome scan found a larger patch around `1119, 143`.
- Seed `1` preview gap: 26.4.1 block palettes store many ids as `{"": "minecraft:grass_block"}`. The preview treated those as air, so ground shots showed stone cuts and floating blocks. After the parser fix, preview columns match the dedicated server.
- Seed `1` visual review: ground shots `ground-1119-143.png`, `ground-1147-110.png`, and `ground-1137-166.png` passed. Images: `renders/ridge-hills/latest/`. Verdict: `renders/ridge-hills/visual-review.md`.
