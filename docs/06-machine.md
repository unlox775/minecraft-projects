# Machine

Recorded at repo init, 19 Dec 2026.

| Item | Value |
| --- | --- |
| Host | Apple M5 (`arm64`, `T8142`) |
| Cores | 10 (4 performance + 6 efficiency) |
| Memory | 24 GB |
| OS | Darwin 27.2.0 |
| Homebrew | `/opt/homebrew` |
| Python | 3.15.2 |
| Node | 22.15.0 |
| Rust | 1.89.0 |
| Java | not installed |
| Minecraft launcher | not installed |
| Prism Launcher | not installed |
| `.minecraft` | not present |

## Install later

```bash
brew install --cask temurin@25
```

Then confirm:

```bash
/usr/libexec/java_home -V
./mc doctor
```

For spectator review, install Minecraft Java Edition and sign in once with the official launcher, or install Prism Launcher:

```bash
brew install --cask prismlauncher
```

The harness can download the dedicated server without a client. Flying through the world needs the game.

## Suggested JVM sizes

- Dedicated server: `-Xms2G -Xmx4G` to start. Raise if pregenerating large regions.
- Client: start with the launcher default, then raise if Distant Horizons is added.

Leave headroom for the preview process and the editor. 24 GB is enough for server + client + preview if the preview stays bounded.

## Already done on this machine

- `./mc fetch` downloaded the 26.4.1 server jar into `.cache/`
- `./mc vanilla extract` unpacked vanilla data, including 68 biomes
- instance `smoke` was created with the smoke-test datapack

Java 25 is still missing, so the server has not been started.
