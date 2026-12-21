# mc-harness

CLI for pinned Minecraft: doctor, download, extract vanilla data, build datapacks, and run isolated servers.

Spec: [SPEC.md](SPEC.md)

## Prerequisites

This Mac needs Java 25 before a server can start:

```bash
brew install --cask temurin@25
./mc doctor
```

## Commands

From the repo root:

```bash
./mc doctor
./mc fetch
./mc vanilla extract
./mc pack build projects/datapacks/smoke-test
./mc instance create smoke --pack projects/datapacks/smoke-test --seed 1 --accept-eula
./mc instance create dave-mod --fabric --port 25566 --rcon-port 25576 --seed 1 --accept-eula
./mc server start smoke
./mc server status smoke
./mc server logs smoke
./mc server stop smoke
./mc review ridge-hills --pack projects/datapacks/ridge-hills
./mc scan-biomes ridge-hills --biome lab:ridge_hills --radius 2000
./mc live-view ridge-hills
./mc live-view dave-mod
./mc client launch ridge-hills
./mc client capture dave-mod
./mc client stop dave-mod
```

`instance create` writes `eula=true` only when `--accept-eula` is present. That accepts the [Minecraft EULA](https://aka.ms/MinecraftEULA).

## What works before a client exists

The dedicated server can load datapacks and generate a world. Use logs to confirm the pack. `./mc client launch ridge-hills` starts Prism 26.4.1 at 2352×1570, joins the lab server, and teleports `unlox775` to the ridge-hills stand. For a Fabric lab instance, the same command first installs Fabric Loader 0.20.1, Fabric API 0.170.0+26.4.1, and dave-mod into the Prism instance. Before a client stop or server stop, the harness saves position, facing, and game mode to `projects/mc-harness/player-state.json`. The next launch restores that saved spot in spectator. If a restore uses creative, flight is enabled immediately.

## Layout

- `src/mc_harness/` — Python stdlib CLI
- Repo root `./mc` — entrypoint
