# Spec-driven development

Specs are the product until a slice is ready to test.

## Where specs live

- `specs/` for repo-wide contracts
- `projects/<name>/SPEC.md` for each project
- `projects/datapacks/<pack>/README.md` for each experiment brief

## Spec shape

Each project spec includes:

1. Purpose
2. Users and loop
3. In scope / later
4. Interfaces (CLI, files, ports)
5. Data and version pin
6. Acceptance checks
7. Open questions

## Rules

- Change the spec before changing behavior.
- Acceptance checks are commands or observations, not vibes.
- If Minecraft disagrees with a preview, Minecraft wins and the spec records the gap.
- Experiments keep their brief next to the datapack so a later session can see intent.

## Status words

- `draft` — written, not built
- `skeletal` — folders and stubs exist
- `usable` — a person can run the acceptance checks
- `trusted` — checked against Minecraft on the pinned version
