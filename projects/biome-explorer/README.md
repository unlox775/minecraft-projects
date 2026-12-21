# biome-explorer

Read vanilla biome attributes and draft new biome packs.

Spec: [SPEC.md](SPEC.md)

Not built yet. Vanilla 26.4.1 data is already extracted on this machine:

```bash
./mc fetch
./mc vanilla extract
```

Then open `.cache/vanilla/26.4.1/data/minecraft/worldgen/biome/`. There are 68 biome files. Start with `plains.json`, then study Mesa with the [three-layer model](../../specs/001-three-layer-biome.md): `badlands.json` plus `material_rule/overworld/surface.json` plus overworld density.
