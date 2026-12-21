package lab.davemod;

import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.levelgen.placement.PlacedFeature;

public final class ModWorldgen {
    public static final ResourceKey<Biome> RIDGE_HILLS = ResourceKey.create(
        Registries.BIOME,
        Identifier.fromNamespaceAndPath("lab", "ridge_hills")
    );
    public static final ResourceKey<PlacedFeature> RIDGE_TALL_OAKS = placed("ridge_tall_oaks");
    public static final ResourceKey<PlacedFeature> RIDGE_JUNGLE_TREES = placed("ridge_jungle_trees");
    public static final ResourceKey<PlacedFeature> RIDGE_HUGE_MUSHROOMS = placed("ridge_huge_mushrooms");
    public static final ResourceKey<PlacedFeature> RIDGE_BROWN_MUSHROOMS = placed("ridge_brown_mushrooms");
    public static final ResourceKey<PlacedFeature> RIDGE_RED_MUSHROOMS = placed("ridge_red_mushrooms");
    public static final ResourceKey<PlacedFeature> RIDGE_ARCH = placed("ridge_arch");

    public static void initialize() {
        Registry.register(BuiltInRegistries.FEATURE_TYPE, DaveMod.id("ridge_arch"), RidgeArchFeature.CODEC);
        Registry.register(BuiltInRegistries.FEATURE_TYPE, DaveMod.id("ridge_tall_oak"), RidgeTallOakFeature.CODEC);
        Registry.register(
            BuiltInRegistries.DENSITY_FUNCTION_TYPE,
            DaveMod.id("ridge_hills_terrain"),
            RidgeHillsTerrainFunction.CODEC
        );

        var ridgeHills = BiomeSelectors.includeByKey(RIDGE_HILLS);
        BiomeModifications.addFeature(ridgeHills, GenerationStep.Decoration.VEGETAL_DECORATION, RIDGE_ARCH);
        BiomeModifications.addFeature(ridgeHills, GenerationStep.Decoration.VEGETAL_DECORATION, RIDGE_TALL_OAKS);
        BiomeModifications.addFeature(ridgeHills, GenerationStep.Decoration.VEGETAL_DECORATION, RIDGE_JUNGLE_TREES);
        BiomeModifications.addFeature(ridgeHills, GenerationStep.Decoration.VEGETAL_DECORATION, RIDGE_HUGE_MUSHROOMS);
        BiomeModifications.addFeature(ridgeHills, GenerationStep.Decoration.VEGETAL_DECORATION, RIDGE_BROWN_MUSHROOMS);
        BiomeModifications.addFeature(ridgeHills, GenerationStep.Decoration.VEGETAL_DECORATION, RIDGE_RED_MUSHROOMS);
    }

    private static ResourceKey<PlacedFeature> placed(String path) {
        return ResourceKey.create(Registries.PLACED_FEATURE, DaveMod.id(path));
    }

    private ModWorldgen() {
    }
}
