# Spec: mc-harness

Status: usable for the server path; client launch joins the lab server

## Purpose

Start Minecraft from this repo with custom content, without hand-editing launcher folders. The harness is the first build because every later project needs a pinned, disposable game.

## Loop

```
doctor -> fetch -> extract vanilla -> build pack -> create instance -> start server -> inspect
                                                                      -> launch client spectator
```

## In scope now

- `./mc doctor` — machine, Java 25, cache, client launchers
- `./mc fetch` — download the pinned server jar from Mojang and check SHA-1
- `./mc vanilla extract` — unpack vanilla data from the server jar
- `./mc pack build <dir>` — zip a datapack with `pack.mcmeta` at the root
- `./mc instance create` — isolated server dir, seed, datapack installed before first boot
- `./mc server start|stop|status|logs`
- `./mc review <instance> --pack <dir>` — rebuild pack, regenerate world, forceload studio chunks, archive the previous `latest/` renders, write new preview PNGs, and leave the pass pending until a vision-capable agent writes `visual-review.json`
- `./mc visual-review <instance>` — report whether the current preview has a passing picture judgment; refuse a pass when that file is missing
- `./mc scan-biomes <instance> --biome <id>` — flush the running lab server, optionally generate missing chunks in a radius around spawn, read Overworld region files, and rank contiguous patches of that biome. Default radius is 2000 blocks. This scan does not use `/locate biome`.
- `./mc live-view [instance]` — one-shot live camera. Query lab RCON for the player's Pos and Rotation, load only nearby region chunks already on disk, render with Minecraft yaw/pitch, and overwrite `renders/<instance>/latest/live-view.png`. Default instance is `ridge-hills` and default player is `unlox775`. The RCON port defaults to that instance's `lab-instance.json` port when present. Chunk files come from the instance that owns the RCON port, so a Fabric camera is not rendered from the vanilla ridge-hills world. Parsed nearby chunks are cached under `.cache/live-view/` until those region files change. This command does not move the player, flush, generate chunks, archive `latest/`, or write stats.
- `./mc client launch [instance]` — launch the pinned Minecraft client through Prism instance `26.4.1`, join the lab server on loopback, wait for `unlox775`, and restore the saved position and facing from `projects/mc-harness/player-state.json`. Restore always sets spectator before the teleport so the player does not fall. If a restore ever uses creative, enable flight immediately after the game-mode change. If that file is missing, teleport to the ridge-hills stand `1119 80 143` in spectator. Start the named server first if it is stopped. Default instance is `ridge-hills`. If the lab instance is Fabric, install Fabric Loader 0.20.1, Fabric API 0.170.0+26.4.1, and the current `dave-mod` jar into that Prism instance before launch. Do not use the official Fabric installer; this Mac has Prism, not the official launcher. Before each launch, quit any running Prism Launcher process, then write the Prism instance window override and the global Prism window size so the 26.4.1 client opens at 2352×1570, the size saved from the live game window. The quit forces Prism to drop stale in-memory 854×480 defaults; the harness then rewrites 2352×1570 after Prism exits so a shutdown save cannot restore the small size.
- Quick iteration runs independent steps together. As soon as a file path and parameter change is known, start that edit immediately instead of waiting for the full analysis pass. Spec reads can overlap with file writes. The Gradle build can start as soon as the last required source write lands. A mod rebuild can overlap with staging the server restart and client launch config. While the Fabric server boots, stage Prism client mods. Chunk regeneration can overlap with staging the RCON teleport. After restore, live-view can run immediately. Dependent steps still wait: the server must be up before join, and the player must be online before teleport.
- Before a client shutdown or server stop, capture `unlox775` Pos, Rotation, Dimension, and game mode over RCON and write `projects/mc-harness/player-state.json`. The next `./mc client launch` restores that exact position and facing, and puts the player in spectator. If a restore uses creative, flight is enabled immediately. If no saved state exists, the ridge-hills stand remains the fallback.
- EULA gate: refuse to write `eula.txt` unless `--accept-eula` is passed
- Bind lab servers to `127.0.0.1`
- Lab RCON on loopback for forceload and save-all

## Later

- Client fetch: version JSON, libraries, assets
- `--quickPlaySingleplayer` / join a singleplayer world
- Fabric installer and mod jars in an instance. First slice is in scope: `./mc instance create <name> --fabric --port <port> --rcon-port <port> --accept-eula` installs Fabric Loader 0.20.1 for the pin on a new instance, and `./mc server start` launches `fabric-server-launch.jar` when that file is present. Ridge-hills stays a vanilla datapack server.
- Seed sweep: create N instances or reset one world across seeds
- Console helper for `/locate biome` and `/gamemode spectator`

## Interfaces

CLI: `./mc <command>`

Runtime:

- `.cache/minecraft/<version>/server.jar`
- `.cache/vanilla/<version>/` extracted data
- `instances/<name>/` server working directory
- `instances/<name>/world/datapacks/*.zip`

Config: `config/lab.json`

## Acceptance

1. `./mc doctor` runs on this Mac and reports missing Java without crashing.
2. After Java 25 is installed, `./mc fetch` stores a SHA-1-matching server jar.
3. `./mc vanilla extract` produces `worldgen/biome` JSON for the pin.
4. `smoke-test` can be installed into a fresh instance.
5. With Java 25 and `--accept-eula`, the server reaches `Done` and logs the datapack.
6. Runtime files do not appear in `git status`.
7. `./mc scan-biomes ridge-hills --biome lab:ridge_hills --radius 2000` prints patch centers from region files on a generated seed-1 world.

## Open questions

- Whether lab singleplayer worlds should live in `instances/` or a dedicated game dir.
