# Goals

## Primary goal

Build a biome and terrain lab where a new place can be described in words, turned into Minecraft generation, previewed quickly, and then flown through in spectator mode.

## Near-term goals

1. Initialize a multi-project repo with specs, docs, and a working harness.
2. Spin up pinned Minecraft with custom content, starting from a dedicated server.
3. Extract vanilla worldgen data so biome attributes can be read without launching the game.
4. Create a first custom landscape: hills slightly different from vanilla, plus a named biome so F3 proves the pack loaded.
5. Sweep several seeds and record what the landscape actually does.

## Later goals

- Rapid 3D preview of generated blocks, first as colored cubes, then with Minecraft textures.
- A biome explorer UI: vanilla attributes, custom drafts, climate placement, features, carvers.
- Client harness: launch straight into a lab world in spectator.
- Fabric mods for generation that datapacks cannot express.
- Distant Horizons (or an equivalent LOD path) so large generated regions can be reviewed.
- Underground and sky generation, not only surface color: caves, strata, floating shelves, 3D density.
- AI-assisted search: try parameter variants and many seeds, keep the ones that match the brief.

## Success for the first playable loop

- `./mc doctor` explains what the machine still needs.
- `./mc fetch` downloads the pinned server.
- A datapack loads in a fresh world.
- A spectator or server flythrough shows the custom biome id.
- A second seed can be generated without hand-editing server files.

## Non-goals for now

- A public modpack or CurseForge release.
- Reimplementing the full Minecraft client.
- Bit-perfect custom worldgen outside Minecraft before the preview has been checked against the server.
- Bedrock Edition.
