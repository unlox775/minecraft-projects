package lab.davemod;

import java.util.HashSet;

import net.minecraft.SharedConstants;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.Bootstrap;
import net.minecraft.util.RandomSource;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class RidgeTallOakFeatureTest {
    @BeforeAll
    static void bootstrap() {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
    }

    @Test
    void bendsDoubleTheLengthWithoutThickeningCorners() {
        BlockPos root = new BlockPos(-43, 91, 819);
        Direction[] faces = Direction.values();
        for (int height = 32; height <= 48; height++) {
            for (int sample = 0; sample < 1000; sample++) {
                long seed = sample * 6364136223846793005L;
                var path = RidgeTallOakFeature.trunkPath(root, height, RandomSource.create(seed));
                assertEquals(root, path.getFirst());
                assertEquals(height * 2, path.size());
                assertEquals(root.getY() + height - 1, path.getLast().getY());

                var seen = new HashSet<BlockPos>();
                BlockPos previous = null;
                for (BlockPos log : path) {
                    assertTrue(seen.add(log), "Repeated log");
                    if (previous != null) {
                        assertEquals(1, log.distManhattan(previous));
                        assertTrue(log.getY() >= previous.getY());
                    }
                    // A filled elbow would add a second face contact with the path.
                    for (Direction face : faces) {
                        BlockPos neighbor = log.relative(face);
                        if (seen.contains(neighbor)) {
                            assertEquals(previous, neighbor, "Trunk folded onto itself");
                        }
                    }
                    previous = log;
                }
            }
        }
    }
}
