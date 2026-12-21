# Spec: dave-mod

Status: ridge-hills twisting tall oaks with side shoots, other vegetation, hill arches, and taller terrain, dave-mod 1.2.0

## Purpose

Move lab experiments from datapack JSON toward Fabric code without throwing away the ridge-hills datapack. This slice adds trees, mushroom patches, arch-like hill openings, and a biome-local terrain lift to `lab:ridge_hills` on the Fabric server.

Project path: `projects/mods/dave-mod/`
Mod id: `dave_mod`
Package: `lab.davemod`

## Goals

- Custom block mechanics. The first block is `dave_mod:marker`, a stone-like cube that proves registry, item, and loot data load.
- Ridge-hills vegetation. Trees mix three variants in `lab:ridge_hills`: tall oak, jungle trees, and giant brown/red mushroom trees. Tall oak is a copy of vanilla oak. Vanilla `minecraft:oak` stays unchanged. The tall oak trunk is 8 times the vanilla oak trunk: `base_height` 32, `height_rand_a` 16, `height_rand_b` 0, so trunks run 32 to 48 blocks instead of 4 to 6. The canopy stays a blob of oak leaves on top of that trunk. Blob height is 5 and offset stays 0. Radius is a uniform 4 to 6, wider than the first tall-oak pass of 2 to 4, so the canopy spreads farther and holds at least twice the vanilla oak leaf count. Tall oak uses its own placed feature `dave_mod:ridge_tall_oaks` with the same noise, rarity, substrate, and height band as the old ridge oak placement. The old `dave_mod:ridge_oak_trees` feature is no longer added to the biome. Jungle trees and giant mushrooms keep the same substrate, height band, and sparse noise/rarity pattern. Brown and red mushroom patches stay at count 40 and 30. The grass and dirt surface builder stays unchanged.
- Tall oak side shoots. JSON tree placers cannot grow a sideways branch, so tall oak is a Java feature `dave_mod:ridge_tall_oak`. It still places the same 32 to 48 trunk and radius 4 to 6 canopy, then adds side shoots. The base shoot roll is 100 percent, so every tall oak gets at least one shoot. Seed-deterministic variance then adds more shoots: every tree gets one or two, and a fair number get three or four. The choice is hashed from the world seed and the tree origin, so seed `1` always grows the same shoots. Each shoot is a horizontal oak-log branch from a random trunk height below the main canopy, 4 to 12 blocks long, in a random cardinal direction. The branch ends in an oak-leaf tuft from 3 leaves up to about three-quarters of the main canopy radius. Leaves keep vanilla distance values from the side logs, and any leaf farther than distance 6 is not placed, so the tuft does not decay.
- Twisting trunks. A height roll of 32–48 gives exactly twice that many logs along the bent trunk (64–96 including the root, excluding shoots). Seed and origin choose winding curves or, about one third of the time, a helix. Each trunk is a single path of unit steps up or along one cardinal axis. No diagonal gaps, doubled corners, or contact between nonconsecutive trunk logs. Reject obstructed paths before writing. Anchor shoots to the actual path and the blob canopy to its tip. Only place crown and tuft leaves connected to wood by at most six face steps, without clearing neighboring trees.
- Hill arches. A Java feature `dave_mod:ridge_arch` carves a short opening through a hillside so a player can walk under the ridge, similar to a natural hole under a hill. Placement uses count 12 with no rarity filter, heightmap `OCEAN_FLOOR_WG` so tree canopy does not lift the origin, and a height band of 56 to 176 so arches still appear on the taller ridges. The feature reads the same ground heightmap, opens the entrance through the roof, and accepts a rise of 2.
- Taller ridge-hills terrain. Biome JSON does not sculpt hills. Land shape comes from `lab:ridge_hills` noise settings `final_density`. Noise settings are dimension-wide, so this mod does not scale the whole Overworld router. A Java density type `dave_mod:ridge_hills_terrain` wraps vanilla `minecraft:overworld/final_density` and applies only where the multi-noise lookup at sea level returns `lab:ridge_hills`. The mask uses sea-level climate so a lifted peak does not spill into a neighboring biome when depth changes with Y. Parameters: vertical scale `2.15` above sea level 63, ridge boost `0.22` from folded ridges, peak boost `0.12` from jagged noise, fade from Y 176 to Y 216 so the sky slide stays air. Surrounding biomes keep vanilla density. Seed `1` and the existing climate placement stay.
- Feature height bands. Tall oak, jungle, and giant mushroom trees use Y 62 to 176. Brown and red mushroom patches use Y 62 to 176. Those bands keep the trees, mushrooms, and arches on the taller ground.
- Custom worldgen density types. This slice registers `dave_mod:ridge_hills_terrain`.
- Biome placement control. Keep the Overworld multi-noise table in `projects/datapacks/ridge-hills/data/minecraft/dimension/overworld.json`. Do not change which climate points become `lab:ridge_hills`.
- Path from the datapack. Keep `projects/datapacks/ridge-hills/` as the placement and surface reference. Do not delete or edit it. The vanilla ridge-hills instance keeps that pack's vanilla density. On the Fabric world, `file/ridge-hills.zip` loads after the mod pack, so this mod also installs `world/datapacks/zz-ridge-terrain.zip` with the taller `lab:ridge_hills` noise settings. Surface rules stay in the datapack.

## Stack

- Minecraft 26.4.1 from `config/lab.json`
- Fabric Loader 0.20.1
- Fabric API 0.170.0+26.4.1
- Java 25
- Gradle, Fabric Loom

## Runtime

The vanilla ridge-hills instance stays on port 25565. This mod runs on `instances/dave-mod`, port 25566, RCON 25576. That Fabric world uses seed `1` and the ridge-hills datapack so the biome lands in the same places. Recreate the Fabric world after these worldgen edits.

Stand for a look: spectator at `1119.5 80 143.5`, facing south and slightly down.

## Acceptance

1. `./gradlew build` from this directory writes a remapped jar.
2. That jar plus Fabric API sit in `instances/dave-mod/mods/`.
3. The Fabric server log contains `dave_mod loaded`.
4. RCON `/davemod` reports the marker block id.
5. The ridge-hills datapack files are unchanged.
6. On seed `1`, generated `lab:ridge_hills` chunks contain tall oak logs, jungle logs, giant mushroom stems, and mushrooms, and the ground at `1119, 143` is still grass. Tall oak trunks are 32 to 48 blocks high and bend without filling any 2×2 face. The old short oak placement is gone. Every tall oak has at least one sideways oak-log shoot with a connected leaf tuft, and some have two to four.
7. On seed `1`, `lab:ridge_hills` relief is taller than the previous Y 49-111 range, neighboring biomes keep vanilla heights, and no solid columns appear above Y 220.
8. Run the Gradle path test for all 17 heights. After generating the seed-1 viewing area, `tools/check_twist.py` must verify the saved trunks, shoot lengths, and leaf support without modifying the world. Reject an empty sample or incomplete viewing area.
