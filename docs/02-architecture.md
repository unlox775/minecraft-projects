# Architecture

## Principle

Minecraft is the generator and the final viewer. Everything else exists to shorten the loop around it.

```
                 +------------------+
  idea/spec ---> | datapacks / mods |
                 +--------+---------+
                          |
                          v
                 +------------------+     +-------------------+
                 | mc-harness       | --> | instances/<name>  |
                 | fetch, pack,     |     | server world      |
                 | server, client   |     +---------+---------+
                 +--------+---------+               |
                          |                         v
                          |               +-------------------+
                          +-------------> | worldgen-preview  |
                          |               | height / blocks   |
                          v               +-------------------+
                 +------------------+
                 | biome-explorer   |
                 | attributes, draft|
                 +------------------+
```

## Why datapacks first

Current Java worldgen is data. Biomes, density functions, noise settings, material rules, features, and dimensions are JSON in a datapack. That path:

- needs no mod loader
- reloads by creating a new world
- is easy for an agent to edit
- runs on the vanilla dedicated server

Mods come in when we need new density function types, custom feature placers, new blocks, or tools that run inside the game.

## Harness isolation

Each experiment gets `instances/<name>/`:

- its own server files
- its own world
- a copy of the datapack built from `projects/datapacks/`
- a recorded seed and pack hash

The default Minecraft folder is left alone. Lab worlds stay disposable.

## Generation oracle

The dedicated server generates chunks with the real game code. Preview tools may approximate for speed, then must be compared to a server-generated region.

## Preview strategy

Do not start by rewriting Minecraft's density engine.

1. Generate a small region on the server (`forceload` or a later pregenerator).
2. Read Anvil region files.
3. Draw heightmaps, biome maps, and untextured blocks.
4. Add textures and a fly camera.
5. Only then consider a standalone density evaluator, and only if it matches the server.

## Client launch

The official macOS launcher is a poor CLI. `./mc client launch` uses Prism Launcher (`prismlauncher --launch`) with the pinned `26.4.1` instance and a logged-in account, then joins the lab server on loopback. Spectator review is a client feature.

## Performance on this Mac

- Apple M5, 10 cores, 24 GB unified memory
- Server generation: give the JVM several gigabytes, keep view distance modest, generate only the review region
- Preview: mesh only exposed faces, start with a few hundred chunks, use the GPU
- Seed sweeps: generate on the server in series or with a small worker pool, never open one client per seed

## Version pin

`config/lab.json` is the pin. The harness reads it. Specs name the same version. Upgrading Minecraft is a deliberate change: new pin, new extract, datapack migration, then preview check.
