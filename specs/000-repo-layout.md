# Spec 000: repository layout

Status: usable

## Purpose

Keep several Minecraft experiments in one repo without mixing runtime files, specs, and source.

## Layout contract

- Source and specs are committed.
- Downloaded Minecraft files live in `.cache/`.
- Worlds and server instances live in `instances/`.
- Each project has `README.md` and `SPEC.md`.
- Datapack sources are directories with `pack.mcmeta` at the pack root.
- Built datapack zips are artifacts, not source.
- The CLI entrypoint is `./mc`.

## Shared pin

All projects read `config/lab.json` unless a spec names an exception.

## Acceptance

- A new experiment can be added as `projects/datapacks/<name>/` without changing the harness.
- `git status` stays clean after fetch, extract, and server generation.
