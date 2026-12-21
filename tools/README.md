# Tools

Shared helpers that are not a full project.

From the root, run `PYTHONPATH=projects/worldgen-preview/src python3 tools/check_twist.py dave-mod` after the seed-1 viewing area has been generated and saved. This reads the Overworld region files without moving the player or changing chunks. It checks the 1.2.0 trunk, branch and leaf constraints and exits nonzero on a failure or missing sample. See `AGENTS.md` for the chunk batches.

Planned:

- seed list runner
- screenshot contact sheet
- vanilla JSON diff after a version bump

The main entrypoint for now is `./mc`.
