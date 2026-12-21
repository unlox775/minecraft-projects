# rolling-hills

Status: draft

## Brief

A landscape of hills slightly different from regular Minecraft: still readable as Overworld country, with a different rhythm. Longer, softer rises in some places, shorter choppier folds in others. Keep vanilla-like ground cover so the silhouette is the thing under test.

This is a terrain experiment first and a biome experiment second. The first density-only slice is [ridge-hills](../ridge-hills/README.md). See [specs/001-three-layer-biome.md](../../../specs/001-three-layer-biome.md).

## Layers to change

1. Copy extracted `minecraft:overworld` noise settings into `lab:rolling_hills`.
2. Adjust density / noise scales that control hill frequency and amplitude. Do not start from a blank router.
3. Add biome `lab:rolling_hills` so F3 names the studio.
4. Keep a fixed biome source in dimension `lab:rolling_hills` for the first look.
5. After the silhouette works, try placing the biome into a multi-noise Overworld.

## Out of scope for the first slice

- New blocks
- Custom trees
- Distant Horizons
- Matching vanilla caves exactly

## Review

- Spectator flyover of spawn and a few thousand blocks out
- Compare against a vanilla world with the same seed
- Repeat on seeds `1`, `2`, and one random seed

## Seeds

None yet.
