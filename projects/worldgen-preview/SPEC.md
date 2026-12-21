# Spec: worldgen-preview

Status: usable for the headless review slice

## Purpose

See generated terrain faster than a full Minecraft launch. Speed is the goal. Fidelity is checked against the server.

## Loop

1. Server generates a bounded region for a seed and pack.
2. Preview reads the region files.
3. Viewer writes heightmaps and camera PNGs.
4. Camera views draw textured cubes. A later pass adds a fly camera.

The repeatable command is [specs/002-headless-review.md](../../specs/002-headless-review.md):

```bash
./mc review <instance> --pack projects/datapacks/<pack>
```

## In scope for the first usable slice

- Parse 26.4.1 Anvil region files from an instance world, including custom dimension folders and Overworld biome palettes. In 26.4.1 those palettes are stored per block, not as 4×4×4 cells, packed as `x + 16*z + 256*y`. Block palette entries may be a plain id string, a compound with an empty key `{"": "minecraft:grass_block"}`, or a compound with `id` and `properties`. A parsed surface block and biome must match the dedicated server. If a preview disagrees with Minecraft, Minecraft wins.
- Scan generated region files for a named biome without `/locate`. Enumerate biome ids per block, group contiguous surface columns of that biome into patches, and report each patch bounding box, column area, approximate width and length, and a center coordinate a player can teleport to. Default scan is a 2000-block radius around world spawn, expandable.
- Draw a top-down heightmap
- Draw a top-down biome map when chunk biome data is present. Attach a legend on the same PNG that labels every biome color shown on that map. Keep `lab:ridge_hills` as medium green RGB `(92, 168, 74)` / `#5CA84A`. Use at most four or five green-family colors on the map. Give the other biomes clearly different hues, such as tan for plains and olive-brown or gold for sunflower plains, so neighboring greens are easy to tell apart. This palette is preview-only and does not change worldgen.
- Draw oblique camera views at chosen XZ samples
- Draw ground-level camera views a few blocks above the surface, looking across the terrain
- Draw a live player-view PNG from an exact camera position and Minecraft yaw/pitch, using the same cube tracer and block textures. Save it as `renders/<instance>/latest/live-view.png`. This reads region files only and does not move the player.
- `./mc live-view` is the one-shot path: RCON Pos/Rotation, nearby chunks only, overwrite that PNG, and skip biome scans, archives, and extra files.
- Keep at least the top 32 blocks of each column so tree trunks stay attached to the ground
- Trace ground-level rays about 420 blocks, with fog only near the far edge of the loaded chunks
- Render visible blocks as 3D cubes with top and side faces, not flat heightfield pixels
- Load vanilla block textures from the local 26.4.1 client jar or Prism install. Never commit those assets.
- Map each block type to its real face textures: grass top, grass side plus overlay, dirt, stone, gravel, water, leaves, and any other blocks the surface rules place
- Treat non-solid plants and clutter (`short_grass`, flowers, `leaf_litter`, `pink_petals`, and similar) as air in the cube preview. Surface height is the top walkable solid block. Drawing those plants as stone cubes made the preview disagree with Minecraft.
- Tint grass top and grass-side overlay with the biome grass color
- Sample those textures onto cube faces in the voxel raycaster
- Cheap directional face shading only; no full lighting engine
- Write `stats.json` with surface elevations, a sky-solid count, texture source, and per-image render times
- Archive the previous `renders/<instance>/latest/` folder before a new pass overwrites it
- After each render, require a vision-capable agent to look at every ground-level PNG and write `visual-review.json`. Pixel counts and surface labels are not a visual pass.
- CLI through `./mc review`, `./mc visual-review`, `./mc scan-biomes`, and `./mc live-view`

## Later

- WebGL / wgpu fly camera
- Cave / slice views
- Multi-seed contact sheet
- Optional approximate density preview, only after it matches server chunks

## Non-goals for the first slice

- Replacing Minecraft lighting, fluids, or entity rendering
- Shipping Mojang assets in git
- Chunky path tracing as the inner loop

## Acceptance

- Given a generated ridge-hills world, the heightmap shows terrain from server chunks
- `./mc scan-biomes ridge-hills --biome lab:ridge_hills --radius 2000` reads region files, lists the largest patches with teleport centers, and does not call `/locate biome`
- Camera PNGs land in `renders/<instance>/latest/`
- `biome-map.png` shows the biome colors plus a legend naming each color
- Ground-level PNGs land beside the aerial cameras
- Ground-level shots show textured cube faces and volume, not a flat color wash
- A noted mismatch with in-game F3 / spectator is treated as a preview bug
- ridge-hills review passes only on the visual bar in [specs/002-headless-review.md](../../specs/002-headless-review.md): a human would call the ground-level shots a pleasant rolling-hills biome with natural surface blocks and color

## Technology lean

Python stdlib reads NBT and writes PNG. No extra renderer install. The dedicated server remains the generator.
