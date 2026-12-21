# worldgen-preview

Headless view of server-generated worlds: heightmaps and textured cube camera PNGs from Anvil region files. Block textures come from the local 26.4.1 client jar and stay in `.cache/`.

Spec: [SPEC.md](SPEC.md)

The agent loop is [specs/002-headless-review.md](../../specs/002-headless-review.md):

```bash
./mc review ridge-hills --pack projects/datapacks/ridge-hills
```

Images are written to `renders/<instance>/latest/`.

Scan generated chunks for biome patches, without `/locate`:

```bash
./mc scan-biomes ridge-hills --biome lab:ridge_hills --radius 2000
./mc live-view ridge-hills
```
