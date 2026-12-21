# Spec: distant-worlds

Status: draft

## Purpose

Review large generated regions: far terrain, long flyovers, and later Distant Horizons LOD. This project is about seeing scale. Authoring stays in datapacks and mods.

## Why Distant Horizons is here

Distant Horizons raises view distance with LODs and can generate distant terrain at several detail levels, including a biomes step. That is useful after a landscape exists. It does not replace density functions or biome JSON.

## In scope later

- Confirm DH support for the pinned Minecraft version
- A client instance with DH, modest vanilla render distance, large LOD distance
- Notes on SURFACE vs FEATURES vs full chunk generation
- Flyover checklist for rolling hills and later 3D biomes

## Out of scope now

- Depending on DH for the first harness
- Using DH LOD color as proof that custom generation is correct

## Acceptance

- A generated lab world can be opened with far terrain visible
- Custom biome ids still match F3 at close range
