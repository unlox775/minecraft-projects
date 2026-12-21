# Spec 001: three-layer custom biome model

Status: usable

This is the permanent authoring model for custom landscapes in this lab. A player-facing "biome" is usually all three layers at once. A biome JSON alone is not a landscape.

Pinned reference: Minecraft **26.4.1**, data pack format **129**. Vanilla files cited below come from `./mc vanilla extract`.

## The three layers

| Layer | Lab name | 26.4.1 files | What it decides |
| --- | --- | --- | --- |
| 1 | Surface material rules | `worldgen/material_rule`, `material_rule` in noise settings | Stripe colors, band palettes, which material family a cut face shows |
| 2 | Surface builder / block type placement | Same `material_rule` tree, plus a few hardcoded `SurfaceSystem` extras | Which block sits on the floor, under the floor, on ceilings, underwater |
| 3 | Density functions in noise settings | `worldgen/noise_settings`, `worldgen/density_function`, `noise_router.final_density` | Overall land shape: where solid, air, caves, overhangs, and sea floor exist |

Work a brief in that order when the look is "Mesa-like". Work layer 3 first when the brief is about hills, cliffs, or a new silhouette.

## Mesa is the reference that uses all three

Vanilla Mesa is three biomes: `minecraft:badlands`, `minecraft:eroded_badlands`, `minecraft:wooded_badlands`. Together they show every layer.

### Layer 1 — surface material rules: red rock and stripe colors

Badlands color is not in the biome JSON. The overworld surface rule gates on those three biome ids, then runs `{ "type": "minecraft:bandlands" }` plus terracotta / orange terracotta choices.

Evidence in the extract:

- `data/minecraft/worldgen/material_rule/overworld/surface.json` — biome condition listing `minecraft:badlands`, `minecraft:eroded_badlands`, `minecraft:wooded_badlands`
- `{ "type": "minecraft:bandlands" }` — hardcoded Y-indexed stained-terracotta bands
- `minecraft:clay_bands_offset` — noise that shifts those bands
- High plateaus can show terracotta instead of red sand when `minecraft:surface` noise lands in certain bands

A custom biome id does **not** inherit Mesa stripes. Material rules match biome ids. A new id needs its own rule branch. In this 26.4.1 Overworld, `lab:ridge_hills` did not receive the default grass fallback until the pack added that branch.

`minecraft:bandlands` palette is baked into Java. Custom stripe colors are built by stacking `y_above` or noise conditions, each placing a chosen block.

### Layer 2 — surface builder / block type placement

Older Java used named surface builders (`badlands`, `eroded_badlands`, `wooded_badlands`). In 26.4.1 that job is the material-rule tree: which block is placed at each solid position after density has decided solid vs air.

Mesa placement in the same surface file:

- Floor, not underwater: `minecraft:red_sand`
- Ceiling: `minecraft:red_sandstone`
- Under floor / not deep water: `minecraft:white_terracotta` or `minecraft:orange_terracotta`
- Wooded badlands high floor: patches of `minecraft:coarse_dirt`, otherwise default grass

Eroded badlands hoodoos are still a surface-builder leftover. They are **not** density functions and **not** datapack JSON. `SurfaceSystem` reads hardcoded noises and stamps terracotta pillars:

- `minecraft:badlands_pillar`
- `minecraft:badlands_pillar_roof`
- `minecraft:badlands_surface`

Those noise files exist in the extract. No density function references them. A custom biome named something other than `minecraft:eroded_badlands` will not get vanilla hoodoos.

Iceberg pillars in frozen oceans are the same kind of hardcoded extra.

Layer 2 answers: "what block is this?" Layer 3 answers: "is there a block here at all?"

### Layer 3 — density functions in noise settings: overall land shape

Mesa's broad land — plateaus, canyons, the height of the table — comes from the same Overworld density router as plains. Climate then **places** the badlands biomes. Climate does not paint the terracotta and does not, by itself, carve the hoodoos.

Evidence:

- `data/minecraft/worldgen/noise_settings/overworld.json` — `noise_router.final_density` = `minecraft:overworld/final_density`
- `final_density > 0` → solid, then material rules replace the block
- `final_density <= 0` → air or aquifer fluid
- `minecraft:overworld/sloped_cheese`, `offset`, `factor`, `depth` — the hill / plateau math
- Noise router climate slots (`temperature`, `vegetation`, `continents`, `erosion`, `depth`, `ridges`) feed biome placement, not stripe color

To change Mesa-like **shape**, edit density / noise settings. To change Mesa-like **color**, edit material rules. To change Mesa-like **top blocks**, edit surface placement in that same rule tree.

## What the biome JSON still owns

`worldgen/biome` is identity and decoration, not the three layers above:

- temperature, downfall, precipitation
- water / grass / foliage colors
- sky, fog, music, particles (`attributes`)
- carvers, features, mob spawn attributes

Mesa biome files set heat, dry air, badlands music, dead bushes, and mineshaft tags. They do not contain the stripe table or the plateau density.

## Placement is a fourth concern, not a fourth terrain layer

A custom biome id appears only if a dimension `biome_source` places it. Studio dimensions use `fixed`. Overworld use needs a multi-noise list. `/fillbiome` paints identity onto already generated chunks and does not rerun density. `ridge-hills` is placed in the Overworld multi-noise source.

## Lab rule for new packs

Every datapack README names which of the three layers it changes.

| Pack | Layer 1 stripes | Layer 2 blocks | Layer 3 density | Named biome |
| --- | --- | --- | --- | --- |
| `smoke-test` | vanilla overworld | vanilla overworld | vanilla overworld | `lab:smoke` |
| `ridge-hills` | vanilla overworld | vanilla overworld | vanilla `final_density` in the datapack; Fabric dave-mod lifts only `lab:ridge_hills` | `lab:ridge_hills` |
| later Mesa-like pack | custom stripes | custom red rock placement | plateau / canyon density | new `lab:` ids |

The first real terrain attempt is `ridge-hills`: prove F3 shows the new biome id, prove the preview matches Minecraft, and prove ground shots look like walkable terrain. A later pack can move the silhouette with a density change.

A `final_density` tweak must leave vanilla Overworld's sky slide intact. Adding a large term after `minecraft:overworld/final_density` can turn sky air into solid columns, because that function only drives density to about `-0.05` above `y=240`. Hill offsets belong in a modest amplitude, inside a Y window around walkable ground, and must fade out before the sky slide.

## Acceptance

- Docs and specs describe these three layers with Mesa as the example
- A datapack can change layer 3 without rewriting layer 1 or 2
- F3 biome id is treated as identity proof, not as proof that shape or surface changed
