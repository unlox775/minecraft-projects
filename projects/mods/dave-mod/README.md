# dave-mod

Fabric mod for the lab. Mod id `dave_mod`. Version `1.2.0`.

Spec: [SPEC.md](SPEC.md)

The ridge-hills datapack is unchanged. This mod runs on the Fabric instance `dave-mod`, not on the vanilla ridge-hills server. The Fabric world loads the ridge-hills datapack so `lab:ridge_hills` keeps the same seed-1 placement. The mod then adds sparse hill oaks, mushroom patches, and arch-like hillside openings. Grass and dirt stay as the datapack surface rules left them.

```bash
cd projects/mods/dave-mod
./gradlew build
```

The remapped jar is `build/libs/dave-mod-1.2.0.jar`. Ridge arches use count 12 placement attempts on the ocean-floor heightmap. Brown mushrooms use count 40 and red mushrooms use count 30. Trees mix twisting tall oaks, jungle trees, and giant brown/red mushroom trees.

Tall oaks rise 32–48 blocks. Following the bends from root to crown takes 64–96 logs, not counting the side shoots. About a third follow a spiral; the others wind at different rates along X and Z. Recreate the Fabric world to see the changes in previously explored areas.
