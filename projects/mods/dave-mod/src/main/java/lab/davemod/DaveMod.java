package lab.davemod;

import com.mojang.brigadier.Command;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.commands.Commands;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class DaveMod implements ModInitializer {
    public static final String MOD_ID = "dave_mod";
    public static final Logger LOGGER = LoggerFactory.getLogger(MOD_ID);

    public static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(MOD_ID, path);
    }

    @Override
    public void onInitialize() {
        ModBlocks.initialize();
        ModWorldgen.initialize();
        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) ->
            dispatcher.register(Commands.literal("davemod").executes(context -> {
                context.getSource().sendSuccess(
                    () -> Component.literal("dave_mod loaded; block dave_mod:marker; ridge hills tall oaks with side shoots, mushrooms, arches, taller terrain"),
                    false
                );
                return Command.SINGLE_SUCCESS;
            }))
        );
        LOGGER.info("dave_mod loaded; registered dave_mod:marker");
    }
}
