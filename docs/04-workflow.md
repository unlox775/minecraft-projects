# Workflow

## Spec-driven loop

1. Write or update the spec.
2. Implement the smallest slice that the spec can test.
3. Run the harness or preview check named in the spec.
4. Record what the world actually did, including seed.
5. Change the spec if the goal moved.

## New biome or landscape idea

1. Write the brief in plain language: silhouette, ground, plants, sky, underground, climate.
2. Split the brief into the three layers in [specs/001-three-layer-biome.md](../specs/001-three-layer-biome.md): material rules, block placement, density / land shape. Use Mesa as the checklist when the brief mentions color bands, surface blocks, or silhouette.
3. Start from extracted vanilla files, not from memory.
4. Put the experiment in `projects/datapacks/<name>/`.
5. Build and generate:

```bash
./mc pack build projects/datapacks/<name>
./mc instance create <name> --pack projects/datapacks/<name> --seed 1 --accept-eula
./mc server start <name>
```

6. Run `./mc review <instance> --pack projects/datapacks/<name>` and read the PNGs in `renders/<instance>/latest/`. When a client exists, join spectator and fly as the final check.
7. Repeat with more seeds.
8. Keep notes in the datapack README: what changed, which seeds, what failed.

## Vanilla study loop

```bash
./mc fetch
./mc vanilla extract
```

Then read `.cache/vanilla/26.4.1/data/minecraft/worldgen/`. The biome explorer will wrap this. Until that UI exists, the JSON is the explorer.

## Client review loop (after the client harness exists)

1. Generate or reuse a server world, or create a matching singleplayer instance.
2. Launch into the world.
3. Spectator, F3 biome id, fly surface and caves.
4. Capture screenshots into the experiment notes. Screenshots stay out of git unless they are small fixtures.

## Agent loop

When asked to "make a biome that feels like X":

1. Restate X as layer-by-layer generation choices.
2. Edit the datapack.
3. Generate at least two seeds if the server can run.
4. Report what is still unverified (no Java, no client, preview not built).
