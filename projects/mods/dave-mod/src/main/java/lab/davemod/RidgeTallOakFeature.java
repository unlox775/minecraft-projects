package lab.davemod;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.function.BiConsumer;

import com.mojang.serialization.MapCodec;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.util.RandomSource;
import net.minecraft.util.valueproviders.ConstantInt;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.TreeFeature;
import net.minecraft.world.level.levelgen.feature.featuresize.TwoLayersFeatureSize;
import net.minecraft.world.level.levelgen.feature.foliageplacers.BlobFoliagePlacer;
import net.minecraft.world.level.levelgen.feature.foliageplacers.FoliagePlacer.FoliageAttachment;
import net.minecraft.world.level.levelgen.feature.foliageplacers.FoliagePlacer.FoliageSetter;
import net.minecraft.world.level.levelgen.feature.stateproviders.BlockStateProvider;
import net.minecraft.world.level.levelgen.feature.trunkplacers.StraightTrunkPlacer;

public final class RidgeTallOakFeature implements Feature {
    public static final RidgeTallOakFeature INSTANCE = new RidgeTallOakFeature();
    public static final MapCodec<RidgeTallOakFeature> CODEC = MapCodec.unit(INSTANCE);

    static final float SIDE_SHOOT_CHANCE = 1.00f;
    static final int SIDE_SHOOT_MIN_COUNT = 1;
    static final int SIDE_SHOOT_MAX_COUNT = 4;
    static final int SIDE_SHOOT_MIN_LENGTH = 4;
    static final int SIDE_SHOOT_MAX_LENGTH = 12;
    static final int MIN_TUFT_LEAVES = 3;
    static final int MAX_LEAF_DISTANCE = LeavesBlock.DECAY_DISTANCE - 1;

    private static final Direction[] FACES = Direction.values();
    private static final Direction[] SIDES = {Direction.NORTH, Direction.SOUTH, Direction.WEST, Direction.EAST};
    private static final Identifier SOIL_BENEATH_TREE = Identifier.fromNamespaceAndPath("minecraft", "soil_beneath_tree");

    private RidgeTallOakFeature() {
    }

    @Override
    public MapCodec<? extends Feature> codec() {
        return CODEC;
    }

    @Override
    public boolean place(WorldGenLevel level, ChunkGenerator generator, RandomSource random, BlockPos origin) {
        // Per-placement state: the feature singleton can run on several chunk workers at once.
        TwistingTrunk trunk = new TwistingTrunk(origin, 4 + random.nextInt(3));
        BlockState log = Blocks.OAK_LOG.defaultBlockState().setValue(RotatedPillarBlock.AXIS, Direction.Axis.Y);
        BlockState leaves = Blocks.OAK_LEAVES.defaultBlockState()
            .setValue(LeavesBlock.DISTANCE, LeavesBlock.DECAY_DISTANCE)
            .setValue(LeavesBlock.PERSISTENT, false)
            .setValue(LeavesBlock.WATERLOGGED, false);
        BlockStateProvider soil = level.registryAccess()
            .lookupOrThrow(Registries.BLOCK_STATE_PROVIDER)
            .getValue(SOIL_BENEATH_TREE);
        Holder<BlockStateProvider> belowTrunk = soil != null
            ? Holder.direct(soil)
            : BlockStateProvider.holderOf(Blocks.DIRT);
        return new TreeFeature(
            BlockStateProvider.holderOf(log),
            trunk,
            BlockStateProvider.holderOf(leaves),
            new SupportedCanopy(trunk),
            Optional.empty(),
            new TwoLayersFeatureSize(1, 0, 1),
            List.of(),
            true,
            belowTrunk
        ).place(level, generator, random, origin);
    }

    static List<BlockPos> trunkPath(BlockPos origin, int height, RandomSource random) {
        boolean spiral = random.nextInt(3) == 0;
        double phase = random.nextDouble() * Math.TAU;
        double phaseZ = spiral ? phase : random.nextDouble() * Math.TAU;
        double rate = Math.TAU / (20 + random.nextInt(5));
        double rateZ = spiral ? rate : Math.TAU / (15 + random.nextInt(5));
        double radius = 2.25 + random.nextDouble() * 0.75;
        double radiusZ = random.nextBoolean() ? radius : -radius;
        // One log per level plus exactly as many horizontal logs. Separate the
        // runs by two rises so successive elbows cannot share a second face.
        int runs = (height - 3) / 2;
        int lateral = 0;
        List<BlockPos> path = new ArrayList<>(2 * height);
        BlockPos cursor = origin.immutable();
        for (int y = 0; y < height; y++) {
            if (y > 0) {
                cursor = cursor.above();
            }
            path.add(cursor);
            if (y == 0 || y % 2 != 0 || y > 2 * runs) {
                continue;
            }
            BlockPos start = cursor;
            int target = (y / 2) * height / runs;
            while (lateral < target) {
                lateral++;
                double dx = radius * (Math.cos(phase + rate * lateral) - Math.cos(phase))
                    - (cursor.getX() - origin.getX());
                double dz = radiusZ * (Math.sin(phaseZ + rateZ * lateral) - Math.sin(phaseZ))
                    - (cursor.getZ() - origin.getZ());
                // Minimize squared error to the continuous curve, but only move
                // away from this run's start. That forbids backtracking and U-turns.
                double best = Double.NEGATIVE_INFINITY;
                Direction step = null;
                for (Direction side : SIDES) {
                    if (cursor.relative(side).distManhattan(start) <= cursor.distManhattan(start)) {
                        continue;
                    }
                    double score = dx * side.getStepX() + dz * side.getStepZ();
                    if (score > best) {
                        best = score;
                        step = side;
                    }
                }
                cursor = cursor.relative(step);
                path.add(cursor);
            }
        }
        return path;
    }

    private static final class TwistingTrunk extends StraightTrunkPlacer {
        final int chunkX;
        final int chunkZ;
        final int radius;
        final Map<BlockPos, Direction.Axis> logs = new LinkedHashMap<>();
        final Set<BlockPos> leaves = new HashSet<>();

        TwistingTrunk(BlockPos origin, int radius) {
            super(32, 16, 0);
            this.chunkX = origin.getX() & ~15;
            this.chunkZ = origin.getZ() & ~15;
            this.radius = radius;
        }

        // Keep a one-block rim inside the 3x3 feature area for vanilla neighbor updates.
        private boolean inBounds(BlockPos pos) {
            int x = pos.getX() - chunkX;
            int z = pos.getZ() - chunkZ;
            return x >= -15 && x <= 30 && z >= -15 && z <= 30;
        }

        private boolean clearLog(WorldGenLevel level, BlockPos pos) {
            if (!inBounds(pos) || !level.ensureCanWrite(pos) || !validTreePos(level, pos)) {
                return false;
            }
            for (Direction face : FACES) {
                if (level.getBlockState(pos.relative(face)).is(Blocks.OAK_LOG)) {
                    return false;
                }
            }
            return true;
        }

        @Override
        public List<FoliageAttachment> placeTrunk(WorldGenLevel level, BiConsumer<BlockPos, BlockState> setter,
                RandomSource random, int height, BlockPos origin, TreeFeature tree) {
            long seed = shootSeed(level.getSeed(), origin);
            List<BlockPos> path = trunkPath(origin, height, RandomSource.create(seed ^ 0x53AF28B1L));
            List<BlockPos> anchors = new ArrayList<>(height);
            BlockPos previous = origin;
            for (BlockPos pos : path) {
                if (!clearLog(level, pos)) {
                    return List.of();
                }
                Direction.Axis axis = pos.getX() != previous.getX() ? Direction.Axis.X
                    : pos.getZ() != previous.getZ() ? Direction.Axis.Z : Direction.Axis.Y;
                logs.put(pos, axis);
                if (axis == Direction.Axis.Y) {
                    anchors.add(pos);
                } else {
                    anchors.set(anchors.size() - 1, pos);
                }
                previous = pos;
            }
            planShoots(level, anchors, RandomSource.create(seed));
            if (leaves.isEmpty()) {
                return List.of();
            }
            placeBelowTrunkBlock(level, setter, random, origin.below(), tree);
            logs.forEach((pos, axis) -> placeLog(level, setter, random, pos, tree,
                state -> state.setValue(RotatedPillarBlock.AXIS, axis)));
            return List.of(new FoliageAttachment(path.getLast().above(), 0, 1, 1));
        }

        private void planShoots(WorldGenLevel level, List<BlockPos> anchors, RandomSource random) {
            if (random.nextFloat() >= SIDE_SHOOT_CHANCE) {
                return;
            }
            int count = SIDE_SHOOT_MIN_COUNT + random.nextInt(2);
            if (random.nextFloat() < 0.45f) count++;
            if (random.nextFloat() < 0.25f) count++;
            List<BlockPos> available = new ArrayList<>(anchors.subList(6, anchors.size() - 7));
            for (int i = 0; i < Math.min(count, SIDE_SHOOT_MAX_COUNT) && !available.isEmpty(); ) {
                BlockPos base = available.remove(random.nextInt(available.size()));
                int length = SIDE_SHOOT_MIN_LENGTH + random.nextInt(SIDE_SHOOT_MAX_LENGTH - SIDE_SHOOT_MIN_LENGTH + 1);
                int first = random.nextInt(SIDES.length);
                for (int j = 0; j < SIDES.length; j++) {
                    Direction side = SIDES[(first + j) % SIDES.length];
                    if (planShoot(level, base, side, length, random)) {
                        available.removeIf(pos -> Math.abs(pos.getY() - base.getY()) < 3);
                        i++;
                        break;
                    }
                }
            }
        }

        private boolean planShoot(WorldGenLevel level, BlockPos base, Direction side, int length, RandomSource random) {
            BlockPos tip = base.relative(side, length);
            for (int step = 1; step <= length; step++) {
                BlockPos pos = base.relative(side, step);
                if (logs.containsKey(pos) || !clearLog(level, pos)) {
                    return false;
                }
                // The branch may touch the path only at its attachment, never across an elbow.
                for (Direction face : FACES) {
                    BlockPos neighbor = pos.relative(face);
                    if (!neighbor.equals(base) && logs.containsKey(neighbor)) {
                        return false;
                    }
                }
            }
            List<BlockPos> tuft = random.nextInt(4) == 0
                ? tinyTuftPositions(tip, side)
                : blobTuftPositions(tip, 1 + random.nextInt(radius * 3 / 4));
            List<BlockPos> clear = tuft.stream()
                .filter(pos -> inBounds(pos) && !logs.containsKey(pos) && level.ensureCanWrite(pos)
                    && level.getBlockState(pos).isAir())
                .toList();
            if (clear.stream().filter(pos -> pos.distManhattan(tip) == 1 && !pos.equals(tip.relative(side.getOpposite())))
                    .count() < MIN_TUFT_LEAVES) {
                return false;
            }
            for (int step = 1; step <= length; step++) {
                logs.put(base.relative(side, step), side.getAxis());
            }
            leaves.addAll(clear);
            return true;
        }
    }

    private static List<BlockPos> tinyTuftPositions(BlockPos tip, Direction direction) {
        Direction sideways = direction.getClockWise();
        return List.of(
            tip.above(),
            tip.relative(sideways),
            tip.relative(sideways.getOpposite())
        );
    }

    private static List<BlockPos> blobTuftPositions(BlockPos tip, int radius) {
        List<BlockPos> positions = new ArrayList<>();
        int vertical = Math.max(1, radius - 1);
        for (int dx = -radius; dx <= radius; dx++) {
            for (int dy = -vertical; dy <= vertical; dy++) {
                for (int dz = -radius; dz <= radius; dz++) {
                    if (dx == 0 && dy == 0 && dz == 0) {
                        continue;
                    }
                    int manhattan = Math.abs(dx) + Math.abs(dy) + Math.abs(dz);
                    if (manhattan > radius + 1) {
                        continue;
                    }
                    positions.add(tip.offset(dx, dy, dz));
                }
            }
        }
        return positions;
    }

    private static final class SupportedCanopy extends BlobFoliagePlacer {
        private final TwistingTrunk trunk;

        SupportedCanopy(TwistingTrunk trunk) {
            super(ConstantInt.of(trunk.radius), ConstantInt.of(0), 5);
            this.trunk = trunk;
        }

        @Override
        public void createFoliage(WorldGenLevel level, FoliageSetter setter, RandomSource random, TreeFeature tree,
                int height, FoliageAttachment attachment, int foliageHeight, int radius) {
            // Collect vanilla blob positions without placing any leaves at decay distance.
            Set<BlockPos> candidates = trunk.leaves;
            super.createFoliage(level, new FoliageSetter() {
                @Override
                public void set(BlockPos pos, BlockState state) {
                    if (trunk.inBounds(pos) && level.ensureCanWrite(pos) && level.getBlockState(pos).isAir()) {
                        candidates.add(pos.immutable());
                    }
                }

                @Override
                public boolean isSet(BlockPos pos) {
                    return candidates.contains(pos);
                }
            }, random, tree, height, attachment, foliageHeight, radius);

            // Grow outwards from all wood. Unreachable candidates are never written.
            candidates.removeAll(trunk.logs.keySet());
            List<BlockPos> frontier = new ArrayList<>(trunk.logs.keySet());
            for (int distance = 1; distance <= MAX_LEAF_DISTANCE && !frontier.isEmpty(); distance++) {
                BlockState leaf = Blocks.OAK_LEAVES.defaultBlockState().setValue(LeavesBlock.DISTANCE, distance);
                List<BlockPos> next = new ArrayList<>();
                for (BlockPos pos : frontier) {
                    for (Direction face : FACES) {
                        BlockPos neighbor = pos.relative(face);
                        if (candidates.remove(neighbor)) {
                            setter.set(neighbor, leaf);
                            next.add(neighbor);
                        }
                    }
                }
                frontier = next;
            }
        }
    }

    private static long shootSeed(long worldSeed, BlockPos origin) {
        long hash = worldSeed;
        hash ^= (long) origin.getX() * 341873128712L;
        hash ^= (long) origin.getY() * 132897987541L;
        hash ^= (long) origin.getZ() * 42317861L;
        hash = hash * 6364136223846793005L + 1442695040888963407L;
        return hash;
    }
}
