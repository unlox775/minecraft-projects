# Versions

Pinned on 19 Dec 2026. Change `config/lab.json` and this file together.

## Game

| Item | Pin |
| --- | --- |
| Minecraft Java | 26.4.1 |
| Release date | 17 Dec 2026 |
| Protocol | 779 |
| Data version | 5141 |
| Data pack format | 129.0 |
| Resource pack format | 104.0 |
| Java | 25 |
| Server jar SHA-1 | `20079a472e74225dc17f924ae69eb7710b372f58` |
| Client jar SHA-1 | `c51ee711a01fe08367403248f57ab6be85b372ac` |

26.4.1 is a hotfix on 26.4 Deep Freeze. It is not protocol-compatible with 26.4 servers.

## Loaders (when mods start)

| Loader | 26.4.1 status on 19 Dec 2026 |
| --- | --- |
| Fabric Loader | 0.20.1, supported |
| Fabric API | 0.170.0+26.4.1 |
| NeoForge | 26.4.1.3-beta |
| Forge | 68.0.1, no recommended build |

Default mod path: Fabric.

## Viewing mods

| Mod | Notes |
| --- | --- |
| Distant Horizons | 3.4.1 lists 26.4. Confirm 26.4.1 before install. LOD viewer and distant generator. |
| Sodium / Iris | Optional client performance and shaders. Not required for the lab. |

## Datapack metadata for the pin

```json
{
  "pack": {
    "description": "Lab pack",
    "min_format": 129,
    "max_format": 129
  }
}
```

## Upgrade rule

A Minecraft upgrade is a project, not a casual bump:

1. Change the pin.
2. `./mc fetch` and `./mc vanilla extract`.
3. Diff worldgen JSON against the previous extract.
4. Migrate datapacks.
5. Recreate instances. Old worlds keep old chunks.
