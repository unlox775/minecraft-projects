package lab.davemod;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.datafixers.util.Pair;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.resources.Identifier;
import net.minecraft.world.level.biome.Climate;

import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

final class RidgeHillsClimate {
    private static final Identifier RIDGE_HILLS = Identifier.fromNamespaceAndPath("lab", "ridge_hills");
    private static volatile Climate.ParameterList<Boolean> TABLE;

    private RidgeHillsClimate() {
    }

    static boolean isRidgeHills(
        float temperature,
        float humidity,
        float continentalness,
        float erosion,
        float depth,
        float weirdness
    ) {
        Climate.ParameterList<Boolean> table = table();
        if (table == null) {
            return false;
        }
        Boolean match = table.findValue(
            Climate.target(temperature, humidity, continentalness, erosion, depth, weirdness)
        );
        return Boolean.TRUE.equals(match);
    }

    private static Climate.ParameterList<Boolean> table() {
        Climate.ParameterList<Boolean> current = TABLE;
        if (current != null) {
            return current;
        }
        synchronized (RidgeHillsClimate.class) {
            if (TABLE == null) {
                TABLE = load();
            }
            return TABLE;
        }
    }

    private static Climate.ParameterList<Boolean> load() {
        Path zip = FabricLoader.getInstance().getGameDir().resolve("world/datapacks/ridge-hills.zip");
        if (!Files.isRegularFile(zip)) {
            DaveMod.LOGGER.error("ridge-hills.zip is missing at {}; terrain lift stays off", zip);
            return new Climate.ParameterList<>(List.of());
        }
        try (ZipFile archive = new ZipFile(zip.toFile())) {
            ZipEntry entry = archive.getEntry("data/minecraft/dimension/overworld.json");
            if (entry == null) {
                DaveMod.LOGGER.error("ridge-hills.zip has no overworld biome list");
                return new Climate.ParameterList<>(List.of());
            }
            JsonObject root = JsonParser.parseReader(
                new InputStreamReader(archive.getInputStream(entry), StandardCharsets.UTF_8)
            ).getAsJsonObject();
            JsonArray biomes = root.getAsJsonObject("generator")
                .getAsJsonObject("biome_source")
                .getAsJsonArray("biomes");
            List<Pair<Climate.ParameterPoint, Boolean>> values = new ArrayList<>(biomes.size());
            for (JsonElement element : biomes) {
                JsonObject biome = element.getAsJsonObject();
                JsonObject parameters = biome.getAsJsonObject("parameters");
                boolean ridge = RIDGE_HILLS.toString().equals(biome.get("biome").getAsString());
                values.add(Pair.of(point(parameters), ridge));
            }
            DaveMod.LOGGER.info("Loaded {} climate points for ridge-hills terrain mask", values.size());
            return new Climate.ParameterList<>(values);
        } catch (Exception exception) {
            DaveMod.LOGGER.error("Could not read ridge-hills climate table", exception);
            return new Climate.ParameterList<>(List.of());
        }
    }

    private static Climate.ParameterPoint point(JsonObject parameters) {
        float offset = parameters.has("offset") ? parameters.get("offset").getAsFloat() : 0.0F;
        return new Climate.ParameterPoint(
            parameter(parameters.get("temperature")),
            parameter(parameters.get("humidity")),
            parameter(parameters.get("continentalness")),
            parameter(parameters.get("erosion")),
            parameter(parameters.get("depth")),
            parameter(parameters.get("weirdness")),
            Climate.quantizeCoord(offset)
        );
    }

    private static Climate.Parameter parameter(JsonElement element) {
        if (element.isJsonArray()) {
            JsonArray span = element.getAsJsonArray();
            return Climate.Parameter.span(span.get(0).getAsFloat(), span.get(1).getAsFloat());
        }
        return Climate.Parameter.point(element.getAsFloat());
    }
}
