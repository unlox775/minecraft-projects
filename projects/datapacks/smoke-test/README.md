# smoke-test

Proves that a lab datapack loads and that a custom biome can be entered.

## Brief

A studio dimension `lab:studio` using vanilla Overworld noise and a fixed biome `lab:smoke`. The biome uses a loud grass color so it is obvious in-game. Terrain stays vanilla on purpose: this pack tests the harness, not hills.

## Layers

Three-layer model: [specs/001-three-layer-biome.md](../../../specs/001-three-layer-biome.md)

| Layer | This pack |
| --- | --- |
| 1. Surface material rules | Vanilla Overworld |
| 2. Surface builder / block placement | Vanilla Overworld |
| 3. Density / land shape | Vanilla Overworld |

Also: dimension + fixed biome source, custom biome colors. Terrain stays vanilla on purpose.

## Review

```
/execute in lab:studio run tp @s 0 120 0
/gamemode spectator
```

F3 should show `lab:smoke`.

## Seeds

None yet. Record them after the first server boot.
