package lab.davemod;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.util.Interval;
import net.minecraft.world.level.levelgen.densityfunction.DensityBuffer;
import net.minecraft.world.level.levelgen.densityfunction.DensityFunction;
import net.minecraft.world.level.levelgen.densityfunction.DensitySampler;
import net.minecraft.world.level.levelgen.densityfunction.DensityVolume;
import net.minecraft.world.level.levelgen.densityfunction.DfRewriteRule;
import net.minecraft.world.level.levelgen.densityfunction.SamplerContext;

public record RidgeHillsTerrainFunction(
    DensityFunction base,
    DensityFunction temperature,
    DensityFunction humidity,
    DensityFunction continentalness,
    DensityFunction erosion,
    DensityFunction depth,
    DensityFunction weirdness,
    DensityFunction jagged,
    float verticalScale,
    float ridgeBoost,
    float peakBoost,
    float seaLevel,
    float fadeStart,
    float fadeEnd
) implements DensityFunction {
    public static final MapCodec<RidgeHillsTerrainFunction> CODEC = RecordCodecBuilder.mapCodec(
        instance -> instance.group(
            DensityFunction.CODEC.fieldOf("base").forGetter(RidgeHillsTerrainFunction::base),
            DensityFunction.CODEC.fieldOf("temperature").forGetter(RidgeHillsTerrainFunction::temperature),
            DensityFunction.CODEC.fieldOf("humidity").forGetter(RidgeHillsTerrainFunction::humidity),
            DensityFunction.CODEC.fieldOf("continentalness").forGetter(RidgeHillsTerrainFunction::continentalness),
            DensityFunction.CODEC.fieldOf("erosion").forGetter(RidgeHillsTerrainFunction::erosion),
            DensityFunction.CODEC.fieldOf("depth").forGetter(RidgeHillsTerrainFunction::depth),
            DensityFunction.CODEC.fieldOf("weirdness").forGetter(RidgeHillsTerrainFunction::weirdness),
            DensityFunction.CODEC.fieldOf("jagged").forGetter(RidgeHillsTerrainFunction::jagged),
            Codec.FLOAT.fieldOf("vertical_scale").forGetter(RidgeHillsTerrainFunction::verticalScale),
            Codec.FLOAT.fieldOf("ridge_boost").forGetter(RidgeHillsTerrainFunction::ridgeBoost),
            Codec.FLOAT.fieldOf("peak_boost").forGetter(RidgeHillsTerrainFunction::peakBoost),
            Codec.FLOAT.fieldOf("sea_level").forGetter(RidgeHillsTerrainFunction::seaLevel),
            Codec.FLOAT.fieldOf("fade_start").forGetter(RidgeHillsTerrainFunction::fadeStart),
            Codec.FLOAT.fieldOf("fade_end").forGetter(RidgeHillsTerrainFunction::fadeEnd)
        ).apply(instance, RidgeHillsTerrainFunction::new)
    );

    @Override
    public DensitySampler compileSampler(CompileContext context) {
        DensitySampler baseSampler = base.compileSampler(context);
        DensitySampler temperatureSampler = temperature.compileSampler(context);
        DensitySampler humiditySampler = humidity.compileSampler(context);
        DensitySampler continentalnessSampler = continentalness.compileSampler(context);
        DensitySampler erosionSampler = erosion.compileSampler(context);
        DensitySampler depthSampler = depth.compileSampler(context);
        DensitySampler weirdnessSampler = weirdness.compileSampler(context);
        DensitySampler jaggedSampler = jagged.compileSampler(context);
        return new Sampler(
            baseSampler,
            temperatureSampler,
            humiditySampler,
            continentalnessSampler,
            erosionSampler,
            depthSampler,
            weirdnessSampler,
            jaggedSampler,
            verticalScale,
            ridgeBoost,
            peakBoost,
            seaLevel,
            fadeStart,
            fadeEnd
        );
    }

    @Override
    public DensityFunction rewriteChildren(DfRewriteRule rule) {
        return new RidgeHillsTerrainFunction(
            rule.rewrite(base),
            rule.rewrite(temperature),
            rule.rewrite(humidity),
            rule.rewrite(continentalness),
            rule.rewrite(erosion),
            rule.rewrite(depth),
            rule.rewrite(weirdness),
            rule.rewrite(jagged),
            verticalScale,
            ridgeBoost,
            peakBoost,
            seaLevel,
            fadeStart,
            fadeEnd
        );
    }

    @Override
    public Interval range() {
        float extra = Math.abs(ridgeBoost) + Math.abs(peakBoost);
        Interval baseRange = base.range();
        return Interval.of(baseRange.min(), baseRange.max() + extra);
    }

    @Override
    public int domainAxes() {
        return ALL_AXES;
    }

    @Override
    public MapCodec<? extends DensityFunction> codec() {
        return CODEC;
    }

    private record Sampler(
        DensitySampler base,
        DensitySampler temperature,
        DensitySampler humidity,
        DensitySampler continentalness,
        DensitySampler erosion,
        DensitySampler depth,
        DensitySampler weirdness,
        DensitySampler jagged,
        float verticalScale,
        float ridgeBoost,
        float peakBoost,
        float seaLevel,
        float fadeStart,
        float fadeEnd
    ) implements DensitySampler {
        @Override
        public float sampleValue(SamplerContext context, int x, int y, int z) {
            float vanilla = base.sampleValue(context, x, y, z);
            if (y < seaLevel || y >= fadeEnd) {
                return vanilla;
            }
            int maskY = Math.round(seaLevel);
            if (!RidgeHillsClimate.isRidgeHills(
                temperature.sampleValue(context, x, maskY, z),
                humidity.sampleValue(context, x, maskY, z),
                continentalness.sampleValue(context, x, maskY, z),
                erosion.sampleValue(context, x, maskY, z),
                depth.sampleValue(context, x, maskY, z),
                weirdness.sampleValue(context, x, maskY, z)
            )) {
                return vanilla;
            }

            float fade = 1.0F;
            if (y > fadeStart) {
                fade = (fadeEnd - y) / (fadeEnd - fadeStart);
            }
            float stretched = sampleStretched(context, x, y, z, fade);
            float ridges = weirdness.sampleValue(context, x, y, z);
            float folded = 1.0F - Math.abs(3.0F * Math.abs(ridges) - 2.0F);
            float peak = Math.max(0.0F, folded);
            float jaggedValue = Math.abs(jagged.sampleValue(context, x, y, z));
            return stretched + fade * (ridgeBoost * peak + peakBoost * jaggedValue);
        }

        private float sampleStretched(SamplerContext context, int x, int y, int z, float fade) {
            double sourceY = seaLevel + (y - seaLevel) / verticalScale;
            double sampleY = y + (sourceY - y) * fade;
            int y0 = (int) Math.floor(sampleY);
            int y1 = y0 + 1;
            float t = (float) (sampleY - y0);
            float d0 = base.sampleValue(context, x, y0, z);
            float d1 = base.sampleValue(context, x, y1, z);
            return d0 + (d1 - d0) * t;
        }

        @Override
        public void sampleVolume(SamplerContext context, DensityBuffer buffer, DensityVolume volume) {
            DensitySampler.sampleVolumeNaive(context, buffer, volume, this);
        }
    }
}
