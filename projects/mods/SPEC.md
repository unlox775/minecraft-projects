# Spec: mods

Status: dave-mod adds ridge-hills tall oaks with side shoots, mushrooms, hill arches, and taller terrain

## Purpose

Hold Java mods for work datapacks cannot do: new worldgen primitives, in-game tools, debug overlays, preview bridges.

## Default stack

- Minecraft pin from `config/lab.json`
- Fabric Loader 0.20.1 + Fabric API 0.170.0+26.4.1
- Java 25
- One Gradle project per mod under `projects/mods/<name>/`

## First mod

`dave-mod` is the first Fabric project. Spec: [dave-mod/SPEC.md](dave-mod/SPEC.md).

- Mod id `dave_mod` (hyphens are not valid in a Fabric id)
- Proof block `dave_mod:marker` and command `/davemod`
- Datapack `projects/datapacks/ridge-hills/` stays the worldgen reference
- Fabric world `instances/dave-mod` loads that pack plus this mod, seed `1`, and generates mixed tall oak, jungle, and giant mushroom trees, denser mushroom patches, `dave_mod:ridge_arch` openings, and taller `lab:ridge_hills` terrain. Some tall oaks grow a deterministic side shoot. Surface grass and dirt stay as the datapack left them. Neighboring biomes keep vanilla density.

## Later mods

- `lab-bridge` — dump chunk palettes or height for the preview, teleport to studio dimensions
- more custom density function types after `dave_mod:ridge_hills_terrain`

## Out of scope until datapacks stall

- Rewriting vanilla generation in Java
- Shipping a public content mod

## Acceptance for the first mod

- `./gradlew build` in `projects/mods/dave-mod` produces a jar
- A Fabric dedicated server on a separate instance loads that jar
- The log contains `dave_mod loaded` and `/davemod` answers over RCON
- `projects/datapacks/ridge-hills/` is unchanged
- After a Fabric world recreate on seed `1`, `lab:ridge_hills` has tall oak, jungle, and giant mushroom trees plus mushrooms, the stand at `1119, 143` is still grass, and ridge-hills peaks sit higher than the old Y 111 cap
