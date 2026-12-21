# Challenges

These are the problems that will waste time if they stay implicit.

## 1. A biome file does not make hills

The permanent model is [specs/001-three-layer-biome.md](../specs/001-three-layer-biome.md). Custom landscapes are three layers. Mesa is the vanilla reference that uses all three.

| Layer | What it is | Mesa example in 26.4.1 |
| --- | --- | --- |
| 1. Surface material rules | Stripe colors and red-rock palette | `material_rule/overworld/surface.json` gates on badlands ids and runs `minecraft:bandlands` |
| 2. Surface builder / block type placement | Which block is actually placed on floor, under floor, ceiling, water | Red sand on the floor, red sandstone on ceilings, terracotta underfoot. Old surface builders are gone; this is the material-rule tree. Eroded badlands hoodoos are still hardcoded in `SurfaceSystem` from `badlands_pillar` noises |
| 3. Density functions in noise settings | Overall land shape | Overworld `final_density` / `sloped_cheese` / offset splines. Climate places Mesa; it does not paint the stripes |

A biome JSON still matters: temperature, fog, features, carvers, spawn attributes. It does not sculpt hills and it does not draw Mesa stripes.

A request for "hills slightly different from vanilla" is layer 3. A request for "Mesa colors on a new biome id" is layers 1 and 2, because material rules match biome ids. A custom id does not inherit `minecraft:bandlands`.

Climate fields in the noise router (`temperature`, `vegetation`, `continents`, `erosion`, `depth`, `ridges`) place biomes. Ground shape is `final_density`.

## 2. Worldgen JSON moves every drop

This lab pins **26.4.1**. Copying 1.21 examples will fail. Known 26.3 / 26.4 breaks:

- `surface_rule` is now `material_rule`
- `default_block` is gone; the default fill is air
- `interpolated` is now `upscale`
- density `argument1` / `argument2` are now `left` / `right`
- unary density `argument` is now `input`
- biome `spawners` / `spawn_costs` moved into `minecraft:gameplay/natural_mob_spawns`
- sky and fog colors live in `attributes`, not the old `effects` fields
- multi-noise biome entries may not overlap on every parameter with the same offset

These were checked against the extracted 26.4.1 jar: 68 biome files, overworld noise settings with `material_rule` and no `default_block`, and `minecraft:upscale` in vanilla density data. Always diff against that extract.

## 3. Worldgen does not hot-reload

`/reload` updates functions and some data. It does not rebuild density functions or biome sources for existing chunks. The loop is: edit pack, new world or new instance, generate, look. The agent loop is `./mc review`, which regenerates and writes PNGs without a client.

## 4. The client is slow to start and needs an account

A full launch is the right final check and a poor inner loop. The harness therefore generates on a dedicated server first. Spectator flythrough still needs:

- a purchased Java Edition account
- a client install, assets, and Java 25
- a launcher path that can open a world or join `127.0.0.1`

This Mac currently has none of those installed.

## 5. Preview fidelity

A WebGL heightmap can look plausible and still be wrong: wrong sea level, missing caves, vanilla textures on custom blocks, climate colors that ignore material rules. The preview spec requires a comparison against server chunks before anyone trusts it.

## 6. Seeds hide bugs

One pretty spawn proves little. Hills that only appear inland, or a biome that never wins the climate contest, show up on other seeds. The lab needs cheap multi-seed generation and contact sheets, not only a single flythrough.

## 7. Custom biomes do not appear in the Overworld by themselves

Adding `lab:rolling_hills` does nothing until a biome source places it. Options:

- a custom dimension with a `fixed` biome source (best first studio)
- a rewritten Overworld multi-noise list (needed for "this biome in a real world"). `ridge-hills` uses this path.
- `/fillbiome` for a local paint test (does not test generation)

## 8. Distant Horizons is a viewer and a distant generator

Distant Horizons draws far terrain as LODs and can generate distant chunks at several detail levels. It is the right later tool for reviewing large worlds. It is not the authoring format for our biomes. Author in datapacks or mods, then view with DH on a version DH supports.

As of 19 Dec 2026, DH 3.4.1 lists Minecraft 26.4. Confirm 26.4.1 support before adding it to the client instance.

## 9. Legal and account boundaries

- Do not commit Minecraft jars, assets, or mappings dumps that Mojang does not allow us to redistribute. Download at runtime into `.cache/`.
- Dedicated servers require accepting the Minecraft EULA. The harness asks for `--accept-eula`.
- Lab servers bind to localhost and may use `online-mode=false` so a local client can join. That setting stays on loopback only.

## 10. This machine is not ready yet

At init:

- Apple M5, 10 cores, 24 GB RAM
- no Java runtime
- no Minecraft launcher, Prism, or `.minecraft` folder
- Homebrew is present
- Python 3.15, Node 22, and Rust are present

Install Java 25 before any server start. Install a client before spectator review.
