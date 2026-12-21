# Spec 002: headless review loop

Status: usable

The agent must be able to change a datapack, regenerate the review world, and look at the result without a Minecraft client and without asking the human to run commands or reconnect.

Pinned reference: Minecraft **26.4.1**. The dedicated server is the generation oracle. Preview images are a view of those server chunks.

## Why this loop exists

A full client launch is the right final check and a poor inner loop. Worldgen does not apply on `/reload`. Density edits need new chunks. The human may already be in-game; the loop still has to produce pictures the human can open from disk.

## Chosen approach

1. Rebuild the datapack.
2. Reset the instance world so the new pack is present before generation.
3. Start the dedicated server.
4. Load the review chunks with RCON `forceload`. Studio packs still use their custom dimension. `ridge-hills` reviews the Overworld: `/locate biome lab:ridge_hills`, then load chunks around that point. Vanilla forceload allows at most 256 chunks, so the review box stays inside that cap. If a neighboring-biome border is inside the loaded area, sample that border too.
5. Flush the world.
6. Read Anvil region files. Studio dimensions use `world/dimensions/<namespace>/<dimension>/region/`. The Overworld uses `world/dimensions/minecraft/overworld/region/`.
7. If `renders/<instance>/latest/` already has images, move that folder to a dated archive such as `renders/<instance>/2026-12-19-plateau/` before writing the new pass. Do not clobber an earlier pass.
8. Write PNG heightmaps, camera views, and a stats JSON into `renders/<instance>/latest/`.
9. Draw visible blocks as 3D cubes with top and side faces. Load vanilla block textures from the local client jar, map each block type to those textures, and sample them onto the faces. Tint grass with the biome grass color. Keep cheap directional face shading.
10. After the images exist, a vision-capable review agent opens every ground-level PNG and judges it as a picture of ground a player would walk on. The review is not passing until that agent writes `visual-review.json`.

Chunky can path-trace a world headlessly, but it is not installed here, needs a scene setup and Minecraft textures, and is slow for a density tweak. A standalone noise sampler would skip aquifers, material rules, and the vanilla density router. This loop draws the blocks Minecraft actually wrote.

## Command

From the repo root:

```bash
./mc review ridge-hills --pack projects/datapacks/ridge-hills
```

Equivalent script:

```bash
./review ridge-hills --pack projects/datapacks/ridge-hills
```

Optional:

```bash
./mc review ridge-hills --pack projects/datapacks/ridge-hills --sample 0,0 --sample -72,60 --sample 160,160
```

## Outputs

`renders/<instance>/latest/` contains the current pass. Earlier passes stay in dated sibling folders.

`latest/` contains:

- `heightmap.png` — top-down surface of the loaded chunks
- `biome-map.png` — top-down biome ids for the loaded chunks, when biome data is present. Read 26.4.1 biomes per block, packed as `x + 16*z + 256*y`, so the map matches `/locate biome` and F3. The same PNG includes a legend that labels each biome color shown on the map. Ridge Hills stays medium green. The map uses at most four or five greens; other biomes use distinct non-green hues.
- `camera-<x>-<z>.png` — oblique aerial view at each sample XZ
- `ground-<x>-<z>.png` — near-surface view: camera a few blocks above the local surface, looking horizontally across the terrain. Samples stay inset from the loaded chunk edge, stand on gentle grass in the walkable 62-80 band, and face open ground rather than a cliff face or the unloaded border.
- `contact-sheet.png` — heightmap plus cameras
- `stats.json` — surface min/max/mean, solid count above y=220, pack, seed, dimension, texture source, per-image render times
- `visual-review-request.json` — list of ground-level images that still need a picture judgment
- `visual-review.json` — written only after a vision-capable agent has looked at those images

The human can open that folder in Finder. Aerial views alone are not enough to call a landscape rolling hills.

## Visual review agent

After each render, a vision-capable agent that is not scoring pixels, block counts, or surface labels must open every `ground-*.png` and judge it the way a player standing in the world would.

The agent writes `visual-review.json` with one judgment per ground image: shape, surface, cube volume, slopes, horizon, and pass or fail. A shot fails if it reads as a plateau, stepped blocks, floating cubes, a flat horizon, missing grass tops or dirt sides, or an invisible biome blend.

`./mc review` must not report a pass unless `visual-review.json` exists and every ground shot passed. Counts of loaded chunks, `solid_above_220 = 0`, or a finished pipeline are not a visual pass.

## Visual pass bar

A review **passes** only when a human looking at the ground-level and near-surface PNGs would describe the place as a distinct, pleasant rolling-hills biome.

All of these must be true in the images:

- The silhouette reads as smooth rolling hills with visible relief: rises, dips, and a horizon that is not a flat line.
- The view is land a walker could stand on. Open ocean, flat seafloor, and a water horizon fail.
- Vertical cliffs, floating shelves, and extruded columns fail.
- Surface blocks read as a normal biome: grass on top, dirt under the grass, stone in cuts. Bare stone sheets and missing soil fail.
- Color reads as natural ground cover. A flat tan wash across the whole view fails.
- Technical success is not a pass. Loaded chunks, a finished pipeline, `solid_above_220 = 0`, or "not ocean" do not pass.

The vision-capable review agent must open each ground-level PNG and write a plain-language judgment of shape, surface, cube volume, slopes, and horizon. Counts of loaded chunks are not a substitute for that judgment. Do not mark the biome done unless that judgment says it passes.

## Rules

- Lab RCON binds to loopback only.
- The server generates. The renderer does not invent terrain.
- A density change always rebuilds chunks. Old region files are not reused.
- If a preview disagrees with Minecraft, Minecraft wins. A known 26.4.1 gap was block palette entries stored as `{"": "minecraft:grass_block"}`; treating those as air made ground shots show stone cuts and floating blocks that the server did not generate. Non-solid plants must not be drawn as stone cubes.
- This loop does not replace a later spectator flythrough.

## Acceptance

- `./mc review ridge-hills --pack projects/datapacks/ridge-hills` writes the files above with no client running
- `stats.json` reports the reviewed dimension id
- A ridge-hills Overworld review records a located `lab:ridge_hills` coordinate and, when the sampler finds one, a neighboring-biome border
- After the ridge-hills density fix, loaded land stays at walkable elevations and `solid_above_220` is near zero
- Ground-level renders around the review samples show the terrain silhouette from a few blocks above the surface, with the view reaching the loaded chunk edge instead of fading out near 96 blocks
- The visual pass bar above is met in those ground-level images
- A new review archives the previous `latest/` folder before writing
- `visual-review.json` is present and passing before the review is reported as a pass
