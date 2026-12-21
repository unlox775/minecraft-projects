# Minecraft lab: agent handoff

Run `./mc` from the workspace root (`/Users/dave/keepers/mirrors/dave/minecraft-projects`). Specs come before code. A review, screenshot, or documentation request does not authorize a restart or a world reset.

## How to work here

1. Read `README.md`, `docs/00-overview.md`, and `docs/03-challenges.md`.
2. Open the relevant `SPEC.md`. For Ridge Hills read `projects/mods/SPEC.md`, `projects/mods/dave-mod/SPEC.md`, `projects/mc-harness/SPEC.md`, and `specs/001-three-layer-biome.md`.
3. If the requested work is not in a spec, update the spec first.
4. Prefer datapacks for biomes, terrain, features, and dimensions.
5. Use the harness (`./mc`) for fetch, extract, pack, instance, and server commands.
6. Keep Minecraft jars, worlds, and launcher data out of git. Runtime lives in `.cache/` and `instances/`.
7. Check `config/lab.json` and `./mc doctor` (Minecraft 26.4.1, Java 25). Run `./mc fetch` if needed, then `./mc vanilla extract` before editing worldgen. Read the pinned `.cache/vanilla/26.4.1/data/minecraft/worldgen/` files again after upgrades.

## Facts that prevent wasted work

- Custom landscapes use the three-layer model in `specs/001-three-layer-biome.md`. Mesa is the reference: material rules for stripes, surface placement for red sand and terracotta, density for land shape.
- A biome JSON controls climate, colors, fog, carvers, features, and spawn attributes. Terrain shape comes from noise settings and density functions.
- `/reload` does not apply worldgen changes. Recreate the world or the dimension's chunks.
- Worldgen packs must be present before the world is first generated.
- 26.4 noise settings have no `default_block`. Solid blocks come from `material_rule`.
- 26.4 density interpolation uses `minecraft:upscale`, not `minecraft:interpolated`.
- Density math uses `left`/`right` and `input`, not `argument1`/`argument2`/`argument`.
- Biome mob spawning lives under environment attributes, not `spawners`.
- The dedicated server is the generation oracle. If the preview disagrees, trust Minecraft and record the discrepancy.

## Edit and build a Ridge Hills experiment

Work under `projects/mods/dave-mod/`. Keep `projects/datapacks/ridge-hills/` as the vanilla placement and surface reference. The Fabric mod adds features to `lab:ridge_hills` in the Overworld.

- **Shape:** `src/main/java/lab/davemod/RidgeTallOakFeature.java` owns `trunkPath`, `TwistingTrunk`, side shoots and `SupportedCanopy`. For unfamiliar 26.4.1 APIs, use `javap -classpath <mapped-jar> -p -c <class>` against Loom's `minecraft-merged-*.jar` under `.gradle/loom-cache/minecraftMaven/`, not an older tutorial.
- **Feature vs. placement:** under `src/main/resources/data/dave_mod/worldgen/`, `feature/ridge_tall_oak.json` selects `dave_mod:ridge_tall_oak`; it does not define the Java curve. `placed_feature/ridge_tall_oaks.json` controls attempts, rarity, heightmap, soil, biome and height filters. Check registration and biome injection in `ModWorldgen.java`. Do not edit vanilla oak.
- **Iterate:** record the seed, pose, build and before image. Change one requested variable at a time. Keep the other tree settings, jungle trees, mushrooms, arches, terrain and neighboring biomes fixed. Rebuild and compare from the same pose. A build swap alone needs no parameter changes or version bump.
- **Version:** bump `mod_version` in `gradle.properties` for a new build (normally the next patch). Keep `"version": "${version}"` in `src/main/resources/fabric.mod.json`; Gradle expands it during `processResources`. Check `build/resources/main/fabric.mod.json` and the jar's `fabric.mod.json` for the resolved version.
- **Build before downtime:** from the root run `(cd projects/mods/dave-mod && ./gradlew build)`. Use `build/libs/dave-mod-<version>.jar`, never `-sources.jar`. Confirm `mc_harness.fabric.dave_mod_jar()` selects that exact jar: it sorts filenames lexically, not by semantic version. Do not stop a working session for a failed build.
- **Overlap independent work:** capture the before view and prepare backups during the build. Stage Prism after client exit while the server boots. Run region analysis after the flush, alongside client launch. Finish scans before replacing the world again. If a new request supersedes a build, deploy only the final jar; label measurements by the version that actually generated the chunks.

### Tall oak tuning controls (1.2.0 baseline)

- **Frequency vs. count:** `SIDE_SHOOT_CHANCE` is a per-tree roll, not tree density. For example, a 4× trial from 15% is 60%, not four branches. At 100%, `planShoots` requests 1 or 2 plus independent 45% and 25% extra shoots, capped at 4. `placeTrunk` currently rejects an empty tuft plan: lowering chance alone thins the forest. To allow branchless oaks, distinguish a skipped roll from a blocked placement. Measure both the fraction of trees with shoots and the count distribution.
- **Length vs. spread:** `SIDE_SHOOT_MIN_LENGTH` / `SIDE_SHOOT_MAX_LENGTH` are inclusive (4–12 horizontal logs). Keep seed + origin deterministic, use actual bent-trunk anchors and check available space before writing. A tip gets three leaves or a tuft with radius up to `floor(0.75 × crown radius)`. The main blob uses height 5, offset 0, uniform radius 4–6. Measure isolated crowns around the **tip**, excluding side tufts; more leaves need not mean visibly wider crowns.
- **Curve vs. height:** about a third of paths use matched sine/cosine rates for a helix; different rates give looser bends. `trunkPath` follows the curve one cardinal step at a time, moving away from each horizontal run's start with two rises between runs. Keep the one-block margin inside the 3×3 chunk area for neighbor updates. Tune total path length separately from vertical height.

## Restart and restore an authorized Fabric run

Use `./mc server status dave-mod` and `instances/dave-mod/lab-instance.json` to confirm the target. Fabric uses `127.0.0.1:25566`, RCON `25576`, seed `1`. Leave vanilla `ridge-hills` on `25565` / `25575` alone. Dave2's in-game name is `unlox775`; the Prism instance is `26.4.1`.

1. **Choose the pose before capture.** The shared file is `projects/mc-harness/player-state.json` (local, ignored). For the saved Ridge Hills view at **1083, 105, 165**, `player-state.example.json` beside it contains Overworld XYZ `1083.438305934937 105.23850743334692 165.10189142279134`, yaw `138.86502`, pitch `25.499939`. Use that template if the requested view is no longer in the live file. Do not round or swap yaw and pitch. For “where I am now,” use the live pose instead.
2. **Protect both views.** Create a unique backup directory under `instances/dave-mod/` outside `world/`. Copy the requested state to `requested-pose.json` there **before** running `./mc client capture dave-mod`. Save the fresh capture separately as `last-live-pose.json` if the player moved. The pair under `before-twist-1.2.0/` is a local example; never reuse that directory for a new backup. Confirm the capture belongs to `dave-mod` and `unlox775`; an offline player may leave a stale file.
3. **Stop in order:** `./mc client stop dave-mod`, then `./mc server stop dave-mod`. Both can overwrite the shared state. Preserve the final live capture, then put the requested pose back in `player-state.json` with the matching `instance`, `player`, `dimension` (`minecraft:overworld`), `x`, `y`, `z`, `yaw`, `pitch`, `gamemode` (`3`) and `gamemode_name` (`spectator`). Verify before launch; a missing or mismatched file falls back to a different ridge stand.
4. **Swap while stopped.** Move the old `world/` and old `dave-mod-*.jar` into the backup. Keep Fabric API and the server configuration. Copy only the selected mod jar into `instances/dave-mod/mods/`. For an unchanged pack, copy the backed-up `world/datapacks/` into a fresh `world/`, not the old chunks. Confirm `ridge-hills.zip` and `zz-ridge-terrain.zip` are present before first boot. If rebuilding those packs, use `./mc pack build projects/datapacks/ridge-hills` and `mc_harness.fabric.install_ridge_terrain_override(world_dir)` for the override.
5. **Start:** archive `logs/harness-console.log` while stopped if it contains an old `Done`, then run `./mc server start dave-mod`. Verify the current boot in `instances/dave-mod/logs/latest.log`: expected `dave_mod` version, terrain mask, `Done` and RCON listening. Check `seed`, `datapack list enabled` and `davemod` via RCON. `davemod` confirms registration, not the version.
6. **Regenerate before joining.** Load the viewing area in small batches as below and wait for `save-all flush`. Check for watchdog, unsafe terrain read or out-of-range write errors. Do not run a second generation job against the same instance.
7. **Launch:** `./mc client launch dave-mod` installs the Fabric client mods, quits stale Prism, rewrites the window settings, joins the server, waits for the player and restores spectator before teleporting. Always specify `dave-mod`: bare `launch` defaults to vanilla. Do not pass `--no-visit` for a restore. Launching while the player is already online can overwrite the intended pose.
8. **Verify:** check the client and server logs for the same build. Read `data get entity unlox775 Pos`, `Rotation`, `playerGameType` and `abilities.flying` via RCON. Compare against the saved values; expect `3` and `1b`. For a manual retry after join, issue `gamemode spectator unlox775` then `tp unlox775 <x> <y> <z> <yaw> <pitch>`. Do not restore an airborne player in non-flying creative mode.

`projects/mc-harness/src/mc_harness/player_state.py` records the actual mode but deliberately restores spectator, even from a creative capture. For custom RCON checks parse numbers **after** `entity data:` or `unlox775` contributes a false `775`. Use `playerGameType` to query mode, not `gamemode unlox775`.

### Measure and persist the Prism window on macOS

Measure the running **game**, not the launcher or stale `instance.cfg`. Match the PID from `pgrep -f org.prismlauncher.EntryPoint` to the visible Java window:

```bash
swift -e 'import Cocoa
let windows = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] ?? []
for w in windows where w[kCGWindowOwnerName as String] as? String == "java" && w[kCGWindowLayer as String] as? Int == 0 {
    print(w[kCGWindowOwnerPID as String]!, w[kCGWindowBounds as String]!)
}'
```

The saved target is **2352 × 1570**. A decorated window here measures 2352 × 1598 including the title bar; do not persist the frame height or assume every Mac adds 28. For a requested size change, `CLIENT_WIN_WIDTH` and `CLIENT_WIN_HEIGHT` in `projects/mc-harness/src/mc_harness/client.py` control future launches. `restart_prism_launcher_for_settings()` must finish before `apply_prism_window_size()` or Prism can write its cached 854 × 480 back on exit.

Under `~/Library/Application Support/PrismLauncher/`, verify `MinecraftWinWidth`, `MinecraftWinHeight` and `LaunchMaximized=false` in both `prismlauncher.cfg` and `instances/26.4.1/instance.cfg`, plus `OverrideWindow=true` in the instance. After launch, remeasure and check `instances/26.4.1/minecraft/logs/latest.log` for the mod version and port `25566`.

### Batch generation and geometry checks

For validation without interrupting play, use `./mc instance create <test-name> --fabric --pack projects/datapacks/ridge-hills --seed 1 --port <free-port> --rcon-port <free-rcon-port> --accept-eula` only with EULA approval. Install the same mod jar and terrain override before starting. Use that instance's own RCON port and stop only the test instance when finished.

For an authorized regeneration, this example uses the harness RCON client from the root. The 224 chunks cover X 960–1215, Z 0–223. `forceload` takes **block** coordinates. Start near the camera; a single 224-chunk command can exceed the 60-second server watchdog even with a longer RCON timeout.

```bash
PYTHONPATH=projects/mc-harness/src python3 - <<'PY'
from mc_harness.instance import RCON_PASSWORD
from mc_harness.rcon import RconClient
with RconClient("127.0.0.1", 25576, RCON_PASSWORD, timeout=90) as r:  # use the target instance's port
    for z in (128, 192, 64, 0):
        for x in (1024, 1088, 960, 1152):
            print(r.command(f"forceload add {x} {z} {x+63} {min(z+63, 223)}"), flush=True)
    print(r.command("save-all flush"))
PY
```

- If RCON stalls during a batch, check `./mc server logs dave-mod --lines 40` and `./mc server status dave-mod` before retrying. A busy generation command can block other RCON calls. A watchdog shutdown requires a restart, not another flush against a dead server.
- Run `(cd projects/mods/dave-mod && ./gradlew test --tests '*RidgeTallOakFeatureTest')`. It checks 17,000 paths across all heights. The optional local `.cache/trunk-check.gradle` and `.cache/trunk-tests/` run the standalone check with `./gradlew -I ../../../.cache/trunk-check.gradle checkPaths` from the mod directory. Cache files are disposable; use `src/test/java/lab/davemod/RidgeTallOakFeatureTest.java` as the reference. Standalone tests need `SharedConstants.tryDetectVersion()` and `Bootstrap.bootStrap()` before accessing registries.
- Count root-to-tip logs **excluding shoots**: 64–96 logs for 32–48 levels. Each step must be exactly one face up or sideways. Reject repeated blocks, downward moves, diagonal gaps and any face contact with a nonconsecutive trunk log, including filled 2×2 corners.
- After the flush run `PYTHONPATH=projects/worldgen-preview/src python3 tools/check_twist.py dave-mod` (substitute the test instance when appropriate). This is the maintained version of `.cache/check_twist.py`. It reads raw `world/dimensions/minecraft/overworld/region/*.mca`, not the preview's shallow surface slice. It requires the full viewing area and checks nonzero tree counts, trunk length, 1–4 attached shoots of 4–12 logs, no cycles and no bare tips.
- Handle omitted palette properties (oak log axis defaults to `y`, leaf distance to `7`). Flood outward from logs through face-adjacent leaves. Every crown and tuft leaf must reach wood in at most six steps; distance 7 is unsupported. If a failure is on a chunk edge, load the neighboring chunks and flush again before deciding it is real.

## Capture the view and review it

- `./mc client capture dave-mod` saves **pose only**, not a PNG. For a real screenshot, launch the harness client, wait for terrain to render and press **F2** (Fn+F2 if needed) in Minecraft. Look in `~/Library/Application Support/PrismLauncher/instances/26.4.1/minecraft/screenshots/`. Keep screenshots out of git.
- `./mc live-view dave-mod --player unlox775` renders the current RCON camera from saved chunks to `renders/dave-mod/latest/live-view.png`. It does not move the player, generate chunks or capture the actual game window. Copy the image before the next run overwrites it. Use `./mc live-view ridge-hills --port 25576` only when explicitly targeting the legacy `renders/ridge-hills/latest/` output with the Fabric camera.
- For a headless review on a disposable instance, `./mc review <instance> --pack projects/datapacks/ridge-hills` regenerates the world. Never run it just to inspect existing PNGs. Open the actual images. Stats, filenames and block counts are not visual judgments.

### Idle project workers

These are on-demand, read-only vision reviewers, not running services. Resume one if available or give a vision-capable general-purpose worker the corresponding brief (Gemini 4 Argon High was used). Attach the actual PNGs from the relevant `renders/<instance>/latest/` run. Ask for a verdict and visible reasons per filename; do not let reviewers edit files or change terrain.

- **Vision review existing PNGs:** inspect every existing ground, camera, heightmap, biome map and contact-sheet image. Label non-ground views and report whether any ground shot passes.
- **Gemini walk-the-ground review:** give a second, player-height assessment of the set. Look for believable grass tops, dirt sides, solid cubes, slopes and a natural horizon. Flag floating blocks, implausible plateaus or broken transitions. Return Markdown per image and whether any ground shot passes.
- **Gemini ground visual review:** inspect every `ground-*.png` closely. Ordinary voxel terraces and water beside walkable grass are fine. Reject voids, bare stone sheets, broken walls or a camera inside terrain. Overall PASS requires **every** ground shot to pass.

For a formal pass, follow `visual-review-request.json` in that run's `latest/` directory. Record the reviewer, `overall` and a `shots` entry with `image`, `verdict` and visual reasoning for every requested image in `visual-review.json`. Run `./mc visual-review <instance>` to check the result. See `renders/ridge-hills/visual-review.md` for an example, not evidence about a new build.
