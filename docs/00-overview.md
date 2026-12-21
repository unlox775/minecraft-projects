# Overview

This repo is a lab, not a single mod. Several projects share one pinned Minecraft version, one harness, and one set of datapacks.

## Lifecycle

```
idea  ->  spec  ->  datapack or mod  ->  fast preview  ->  generate in Minecraft  ->  spectator flythrough
                 ^                                         |
                 +------------- seed sweep / notes --------+
```

The conversation loop is: describe a place, draft the worldgen, preview it, then confirm in-game.

## Folders

| Path | Role |
| --- | --- |
| `docs/` | Goals, architecture, challenges, workflow, versions, machine notes |
| `specs/` | Cross-project specs and the index of project specs |
| `projects/mc-harness/` | Fetch, launch, isolate, and inspect Minecraft |
| `projects/datapacks/` | Worldgen experiments as data packs |
| `projects/biome-explorer/` | Read biome attributes and draft new biomes |
| `projects/worldgen-preview/` | Rapid visualization outside the full client |
| `projects/mods/` | Fabric/NeoForge mods when data is not enough |
| `projects/distant-worlds/` | Large-world viewing, Distant Horizons, far terrain |
| `config/lab.json` | Pinned versions and lab defaults |
| `.cache/` | Downloaded jars and extracted vanilla data (gitignored) |
| `instances/` | Isolated servers and worlds (gitignored) |
| `./mc` | Harness CLI |

## Two ways to see a world

**Minecraft path.** The harness builds an instance, installs the pack, generates with a seed, and later launches a client into spectator. This is the truth.

**Preview path.** After generation, a local viewer reads blocks or heightmaps and draws them quickly. Early versions can be untextured cubes. Later versions use Minecraft block textures. The preview exists to save launch time. It does not replace the game.

## What "biome" means in this lab

Players say "biome" for a whole landscape: hills, caves, trees, fog, mobs. Minecraft splits that across several files. The permanent split is the three-layer model: surface material rules, surface builder / block placement, and density functions for land shape. Mesa is the reference that uses all three.

See [specs/001-three-layer-biome.md](../specs/001-three-layer-biome.md), [03-challenges.md](03-challenges.md), and [projects/datapacks/SPEC.md](../projects/datapacks/SPEC.md).
