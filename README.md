# Minecraft Projects

A spec-driven lab for learning Minecraft generation, inventing biomes and terrain, and seeing the result quickly.

The first product is a **biome explorer**: describe a place, turn that description into worldgen data, inspect the attributes, and fly through the generated world. Speed of iteration is the constraint. Launching the full game is the source of truth. A lighter preview path exists so ideas can be checked before that launch.

This machine is an Apple M5 with 24 GB of memory. The lab is built to use that: isolated instances, pinned game versions, dedicated-server generation, and later a fast local preview.

## Start here

1. Read [docs/00-overview.md](docs/00-overview.md) for the map of the repo.
2. Read [docs/03-challenges.md](docs/03-challenges.md) and [specs/001-three-layer-biome.md](specs/001-three-layer-biome.md) before changing worldgen. Mesa is the reference: material rules, block placement, and density.
3. Run the harness doctor:

```bash
./mc doctor
```

This Mac currently has no Java runtime and no Minecraft install. The doctor reports that, and [projects/mc-harness/README.md](projects/mc-harness/README.md) lists the install steps. The pinned server jar and vanilla extract are already in `.cache/`.

## What to build, in order

| Order | Project | Why it is first |
| --- | --- | --- |
| 1 | [mc-harness](projects/mc-harness/SPEC.md) | Spin up a pinned Minecraft server or client with any custom datapack or, later, mods. |
| 2 | [datapacks](projects/datapacks/SPEC.md) | Author biomes and terrain as data. This is the fastest way to change generation. |
| 3 | [biome-explorer](projects/biome-explorer/SPEC.md) | Learn vanilla biome attributes and draft new biome ideas. |
| 4 | [worldgen-preview](projects/worldgen-preview/SPEC.md) | See blocks and height without waiting on a full client launch. |
| 5 | [mods](projects/mods/SPEC.md) | Java mods, once data packs are not enough. |
| 6 | [distant-worlds](projects/distant-worlds/SPEC.md) | Large view distances and Distant Horizons-style review of generated worlds. |

Specs live next to each project and in [specs/](specs/README.md). Implementation follows the spec. When the spec is wrong, change the spec first.

## Current pinned stack

- Minecraft Java **26.4.1** (Deep Freeze hotfix, 17 Dec 2026)
- Data pack format **129**, resource pack format **104**
- Java **25**
- Fabric is the preferred loader when a mod is required
- Distant Horizons is a later viewing tool, pinned to a game version it actually supports

Details: [docs/05-versions.md](docs/05-versions.md).

## Lab commands

```bash
./mc doctor
./mc fetch
./mc vanilla extract
./mc pack build projects/datapacks/smoke-test
./mc instance create smoke --pack projects/datapacks/smoke-test --seed 1 --accept-eula
./mc server start smoke
./mc server stop smoke
./mc review ridge-hills --pack projects/datapacks/ridge-hills
./mc live-view ridge-hills
./mc client launch ridge-hills
```

The dedicated server can generate a world with no Microsoft login. Flying through that world still needs a purchased Minecraft client.

## License

MIT. See [LICENSE](LICENSE). Minecraft itself is Mojang/Microsoft software and is downloaded at runtime, never committed here.
