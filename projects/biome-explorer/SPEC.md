# Spec: biome-explorer

Status: draft

## Purpose

Learn what a biome actually is in the pinned version, then draft new biome ideas with the surrounding generation layers visible.

The explorer must present the three-layer model in [specs/001-three-layer-biome.md](../../specs/001-three-layer-biome.md). Mesa (`minecraft:badlands`, `minecraft:eroded_badlands`, `minecraft:wooded_badlands`) is the teaching example:

1. Surface material rules — `bandlands` stripes and terracotta palette
2. Surface builder / block type placement — red sand, red sandstone, terracotta underfoot; eroded hoodoos are hardcoded
3. Density functions in noise settings — Overworld land shape; climate places Mesa, density sculpts the table land

`show minecraft:badlands` is incomplete if it prints only the biome JSON.

## Users

- A person reading vanilla attributes
- An agent turning a prose brief into a datapack draft

## Loop

1. Extract vanilla data with the harness.
2. List biomes and open one: climate, colors, attributes, carvers, features by step.
3. Show the three layers that biome depends on: material rules that mention it, block placement those rules perform, density / noise settings that shape the land, plus features and climate placement.
4. Accept a prose brief and emit a first datapack guess plus a list of assumptions, tagged by layer.
5. Hand the pack to the harness / preview.

## In scope for the first usable slice

- CLI that reads `.cache/vanilla/<version>/`
- `list`, `show <id>`, and `features <id>`
- A markdown dump of one biome for notes
- `draft` that writes a studio pack from a brief, starting from a vanilla template

## Later

- Local web UI
- Side-by-side vanilla vs draft
- Climate-parameter visualization
- Seed contact sheets from the preview project

## Acceptance

- After `./mc vanilla extract`, `show minecraft:plains` prints temperature, colors, carvers, and feature counts per step
- `show minecraft:badlands` also points at the Mesa material rules, red-sand placement, and Overworld density, not only the biome JSON
- A draft pack builds with `./mc pack build`

## Open questions

- CLI first vs a small local web app. CLI is enough to start.
