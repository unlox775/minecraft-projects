package lab.davemod;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;

public final class RidgeArchFeature implements Feature {
    public static final RidgeArchFeature INSTANCE = new RidgeArchFeature();
    public static final MapCodec<RidgeArchFeature> CODEC = MapCodec.unit(INSTANCE);

    private static final Heightmap.Types GROUND = Heightmap.Types.OCEAN_FLOOR_WG;
    private static final int MIN_SURFACE_Y = 56;
    private static final int MAX_SURFACE_Y = 176;
    private static final int MIN_RISE = 2;
    private static final int MAX_LENGTH = 14;
    private static final int HALF_WIDTH = 1;
    private static final int HEIGHT = 3;
    private static final int ROOF = 2;

    private RidgeArchFeature() {
    }

    @Override
    public MapCodec<? extends Feature> codec() {
        return CODEC;
    }

    @Override
    public boolean place(WorldGenLevel level, ChunkGenerator generator, RandomSource random, BlockPos origin) {
        int x = origin.getX();
        int z = origin.getZ();
        int surface = groundHeight(level, x, z);
        if (surface < MIN_SURFACE_Y || surface > MAX_SURFACE_Y) {
            surface = origin.getY();
        }
        if (surface < MIN_SURFACE_Y || surface > MAX_SURFACE_Y) {
            return false;
        }

        Direction facing = hillFacing(level, x, z, surface, random);
        if (facing == null) {
            facing = Direction.Plane.HORIZONTAL.getRandomDirection(random);
        }

        int solidTop = surface - 1;
        int floorY = Math.max(level.getMinY() + 2, solidTop - HEIGHT - ROOF + 1);
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        int carved = 0;
        boolean opened = false;

        for (int step = 0; step < MAX_LENGTH; step++) {
            int cx = x + facing.getStepX() * step;
            int cz = z + facing.getStepZ() * step;
            if (!level.ensureCanWrite(cursor.set(cx, floorY, cz))) {
                break;
            }

            int localSurface = groundHeight(level, cx, cz);
            int localSolid = localSurface - 1;
            if (step > 0 && localSolid < floorY + HEIGHT) {
                opened = true;
                break;
            }

            int carveTop = step == 0 ? HEIGHT + ROOF : HEIGHT;
            for (int dx = -HALF_WIDTH; dx <= HALF_WIDTH; dx++) {
                for (int dy = 0; dy < carveTop; dy++) {
                    int px = cx + facing.getClockWise().getStepX() * dx;
                    int pz = cz + facing.getClockWise().getStepZ() * dx;
                    cursor.set(px, floorY + dy, pz);
                    if (!level.ensureCanWrite(cursor)) {
                        continue;
                    }
                    BlockState state = level.getBlockState(cursor);
                    if (canCarve(state)) {
                        level.setBlock(cursor, Blocks.CAVE_AIR.defaultBlockState(), 2);
                        carved++;
                    }
                }
            }
            if (step == 0) {
                opened = true;
            }
        }

        return carved > 8 && opened;
    }

    private static int groundHeight(WorldGenLevel level, int x, int z) {
        return level.getHeight(GROUND, x, z);
    }

    private static Direction hillFacing(WorldGenLevel level, int x, int z, int surface, RandomSource random) {
        Direction[] dirs = Direction.Plane.HORIZONTAL.shuffledCopy(random).toArray(Direction[]::new);
        Direction best = null;
        int bestRise = MIN_RISE - 1;
        for (Direction dir : dirs) {
            int rise = 0;
            for (int step = 2; step <= 8; step++) {
                int nx = x + dir.getStepX() * step;
                int nz = z + dir.getStepZ() * step;
                rise = Math.max(rise, groundHeight(level, nx, nz) - surface);
            }
            if (rise > bestRise) {
                bestRise = rise;
                best = dir;
            }
        }
        return best;
    }

    private static boolean canCarve(BlockState state) {
        if (state.isAir()) {
            return false;
        }
        var block = state.getBlock();
        return block == Blocks.STONE
            || block == Blocks.DIRT
            || block == Blocks.GRASS_BLOCK
            || block == Blocks.COARSE_DIRT
            || block == Blocks.GRAVEL
            || block == Blocks.ANDESITE
            || block == Blocks.DIORITE
            || block == Blocks.GRANITE
            || block == Blocks.TUFF
            || block == Blocks.SHORT_GRASS
            || block == Blocks.OAK_LOG
            || block == Blocks.OAK_LEAVES;
    }
}
