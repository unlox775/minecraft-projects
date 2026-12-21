package lab.davemod;

import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.sounds.BlockSoundSets;
import net.minecraft.world.level.block.state.BlockBehaviour;

public final class ModBlocks {
    public static final ResourceKey<Block> MARKER_BLOCK_KEY = ResourceKey.create(Registries.BLOCK, DaveMod.id("marker"));
    public static final ResourceKey<Item> MARKER_ITEM_KEY = ResourceKey.create(Registries.ITEM, DaveMod.id("marker"));
    public static Block MARKER;

    public static void initialize() {
        MARKER = Registry.register(
            BuiltInRegistries.BLOCK,
            MARKER_BLOCK_KEY,
            new Block(BlockBehaviour.Properties.of().strength(1.5F).sound(BlockSoundSets.STONE).setId(MARKER_BLOCK_KEY))
        );
        Registry.register(
            BuiltInRegistries.ITEM,
            MARKER_ITEM_KEY,
            new BlockItem(MARKER, new Item.Properties().setId(MARKER_ITEM_KEY).useBlockDescriptionPrefix())
        );
    }

    private ModBlocks() {
    }
}
