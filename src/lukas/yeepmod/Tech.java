package lukas.yeepmod;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.util.datafix.DataFixTypes;
import net.minecraft.world.Container;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.level.saveddata.SavedDataType;

/** Go Deep's research trees and recipes (godeep_tech.json, taken from the game's files), and what each player has researched. */
final class Tech {
    /** One thing on a research tree. x and y are the game's own positions, in metres on the board. */
    record Node(String tree, String key, String title, String icon, float x, float y, int price, boolean free, List<String> unlocks, int[] links) {}
    /** A crafting table recipe: rows of item ids, "" for an empty square. */
    record Recipe(String result, int count, String[][] rows) {
        int w() { return rows[0].length; }
        int h() { return rows.length; }
    }

    static final List<Node> NODES = new ArrayList<>();
    static final List<Recipe> RECIPES = new ArrayList<>();
    /** cooked item id -> what it turns into, and the heat it needs */
    static final Map<String, String> COOK = new HashMap<>();
    static final Map<String, Integer> HEAT = new HashMap<>(), FUEL = new HashMap<>();
    static final List<Map.Entry<Set<String>, String>> MIX = new ArrayList<>();
    /** item id -> the node that unlocks its recipe */
    static final Map<String, Integer> GATE = new HashMap<>();
    static final int DAILY = 100, DATA;

    static {
        try (var in = new InputStreamReader(Tech.class.getResourceAsStream("/godeep_tech.json"), StandardCharsets.UTF_8)) {
            JsonObject o = JsonParser.parseReader(in).getAsJsonObject();
            for (JsonElement e : o.getAsJsonArray("nodes")) {
                JsonObject n = e.getAsJsonObject();
                JsonArray c = n.getAsJsonArray("con");
                int[] links = new int[c.size()];
                for (int i = 0; i < links.length; i++) links[i] = c.get(i).getAsInt();
                List<String> un = new ArrayList<>();
                for (JsonElement u : n.getAsJsonArray("un")) { un.add(u.getAsString()); GATE.put(u.getAsString(), NODES.size()); }
                NODES.add(new Node(n.get("tree").getAsString(), n.get("key").getAsString(), n.get("title").getAsString(), n.get("icon").getAsString(),
                        n.get("x").getAsFloat(), n.get("y").getAsFloat(), n.get("price").getAsInt(), n.get("free").getAsBoolean(), un, links));
            }
            for (JsonElement e : o.getAsJsonArray("rec")) {
                JsonArray r = e.getAsJsonArray(), rows = r.get(2).getAsJsonArray();
                String[][] g = new String[rows.size()][];
                for (int y = 0; y < g.length; y++) {
                    JsonArray row = rows.get(y).getAsJsonArray();
                    g[y] = new String[row.size()];
                    for (int x = 0; x < g[y].length; x++) g[y][x] = row.get(x).getAsString();
                }
                RECIPES.add(new Recipe(r.get(0).getAsString(), r.get(1).getAsInt(), g));
            }
            for (JsonElement e : o.getAsJsonArray("cook")) {
                JsonArray c = e.getAsJsonArray();
                COOK.put(c.get(0).getAsString(), c.get(1).getAsString());
                HEAT.put(c.get(0).getAsString(), c.get(2).getAsInt());
            }
            for (JsonElement e : o.getAsJsonArray("fuel")) FUEL.put(e.getAsJsonArray().get(0).getAsString(), e.getAsJsonArray().get(1).getAsInt());
            for (JsonElement e : o.getAsJsonArray("mix")) {
                Set<String> s = new HashSet<>();
                for (JsonElement i : e.getAsJsonArray().get(0).getAsJsonArray()) s.add(i.getAsString());
                MIX.add(Map.entry(s, e.getAsJsonArray().get(1).getAsString()));
            }
        } catch (IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
        DATA = 3 + (NODES.size() + 14) / 15;
    }

    static String id(ItemStack s) {
        var k = BuiltInRegistries.ITEM.getKey(s.getItem());
        return s.isEmpty() ? "" : k.getNamespace().equals("yeepmod") ? k.getPath() : k.toString();
    }

    static Item item(String id) { return Crates.item(id); }

    // ------------------------------------------------------------------ recipes

    /** The Go Deep recipe laid out in this grid, wherever in it and also mirrored. */
    static Recipe match(Container grid, int w, int h) {
        int x0 = w, y0 = h, x1 = -1, y1 = -1;
        String[][] g = new String[h][w];
        for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++) {
                g[y][x] = id(grid.getItem(y * w + x));
                if (g[y][x].isEmpty()) continue;
                x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
            }
        if (x1 < 0) return null;
        next:
        for (Recipe r : RECIPES) {
            if (r.w() != x1 - x0 + 1 || r.h() != y1 - y0 + 1) continue;
            for (int flip = 0; flip < 2; flip++) {
                boolean same = true;
                for (int y = 0; y < r.h() && same; y++)
                    for (int x = 0; x < r.w() && same; x++) same = r.rows[y][flip == 0 ? x : r.w() - 1 - x].equals(g[y0 + y][x0 + x]);
                if (same) return r;
            }
        }
        return null;
    }

    /** Which node still has to be researched to make this, or -1. */
    static int locked(Player p, String result) {
        Integer n = GATE.get(result);
        return n == null || p.hasInfiniteMaterials() || !(p.level() instanceof ServerLevel s) || data(s).of(p).has(n) ? -1 : n;
    }

    // ------------------------------------------------------------------ progress

    static final class Progress {
        int brain;
        long day;
        final Set<String> owned;

        Progress(int brain, long day, List<String> owned) { this.brain = brain; this.day = day; this.owned = new HashSet<>(owned); }

        boolean has(int n) { return NODES.get(n).free || owned.contains(NODES.get(n).tree + "/" + NODES.get(n).key); }

        /** Next to something already researched. */
        boolean open(int n) {
            for (int l : NODES.get(n).links) if (has(l)) return true;
            return NODES.get(n).free;
        }

        static final Codec<Progress> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.INT.fieldOf("braincells").forGetter(p -> p.brain),
                Codec.LONG.fieldOf("daily").forGetter(p -> p.day),
                Codec.STRING.listOf().fieldOf("researched").forGetter(p -> List.copyOf(p.owned))).apply(i, Progress::new));
    }

    static final class Data extends SavedData {
        final Map<String, Progress> players;
        Data(Map<String, Progress> m) { players = new HashMap<>(m); }
        Progress of(Player p) { return players.computeIfAbsent(p.getUUID().toString(), k -> new Progress(0, 0, List.of())); }

        static final Codec<Data> CODEC = Codec.unboundedMap(Codec.STRING, Progress.CODEC).xmap(Data::new, d -> d.players);
        static final SavedDataType<Data> TYPE = new SavedDataType<>(YeepMod.id("research"), () -> new Data(Map.of()), CODEC, DataFixTypes.SAVED_DATA_COMMAND_STORAGE);
    }

    static Data data(ServerLevel s) { return s.getServer().getDataStorage().computeIfAbsent(Data.TYPE); }

    static long today() { return System.currentTimeMillis() / 86400000L; }

    static void earn(ServerLevel s, Player p, float chance, int min, int max) {
        RandomSource r = s.getRandom();
        if (p.hasInfiniteMaterials() || r.nextFloat() >= chance) return;
        int n = min + r.nextInt(max - min + 1);
        Data d = data(s);
        d.of(p).brain += n;
        d.setDirty();
        p.sendOverlayMessage(Component.literal("+" + n + (n == 1 ? " braincell" : " braincells")));
    }

    /** What breaking a block pays: the game's own chances for natural things. */
    static void broke(ServerLevel s, Player p, Block b) {
        String n = Crates.id(b);
        if (!BuiltInRegistries.BLOCK.getKey(b).getNamespace().equals("yeepmod")) return;
        if (n.equals("wheat")) earn(s, p, .1f, 1, 1);
        else if (n.startsWith("gd_natural") || n.matches("(cave_mushroom|round_shroom|pointy_shroom|light_plant|cave_fern|cattail)")) {
            if (n.matches(".*rock.*_(2x2|3x2).*")) earn(s, p, .5f, 1, 3);
            else if (n.matches(".*(foliage|flower|debris|stump|water_lily|fern|surface_mushroom).*|cave_mushroom|round_shroom|pointy_shroom")) earn(s, p, .25f, 1, 1);
            else earn(s, p, .35f, 1, 2);
        }
    }

    static boolean research(ServerLevel s, Player p, int n) {
        Data d = data(s);
        Progress g = d.of(p);
        if (n < 0 || n >= NODES.size() || g.has(n) || !(g.open(n) || p.hasInfiniteMaterials())) return false;
        int cost = p.hasInfiniteMaterials() ? 0 : NODES.get(n).price;
        if (g.brain < cost) return false;
        g.brain -= cost;
        g.owned.add(NODES.get(n).tree + "/" + NODES.get(n).key);
        d.setDirty();
        return true;
    }

    static boolean daily(ServerLevel s, Player p) {
        Data d = data(s);
        Progress g = d.of(p);
        if (g.day == today()) return false;
        g.day = today();
        g.brain += DAILY;
        d.setDirty();
        return true;
    }

    /** Sent to the player's screen: braincells (two halves), flags (1 daily ready, 2 creative), then 15 nodes to a number. */
    static ContainerData sync(Player p) {
        if (!(p.level() instanceof ServerLevel s)) return new net.minecraft.world.inventory.SimpleContainerData(DATA);
        return new ContainerData() {
            @Override public int getCount() { return DATA; }
            @Override public void set(int i, int v) {}
            @Override
            public int get(int i) {
                Progress g = data(s).of(p);
                if (i == 0) return g.brain & 32767;
                if (i == 1) return g.brain >> 15;
                if (i == 2) return (g.day == today() ? 0 : 1) | (p.hasInfiniteMaterials() ? 2 : 0);
                int bits = 0;
                for (int k = 0; k < 15 && (i - 3) * 15 + k < NODES.size(); k++) if (g.has((i - 3) * 15 + k)) bits |= 1 << k;
                return bits;
            }
        };
    }

    static int brain(ContainerData d) { return d.get(0) | d.get(1) << 15; }
    static boolean daily(ContainerData d) { return (d.get(2) & 1) != 0; }
    static boolean creative(ContainerData d) { return (d.get(2) & 2) != 0; }
    static boolean has(ContainerData d, int n) { return (d.get(3 + n / 15) >> n % 15 & 1) != 0; }
    static boolean open(ContainerData d, int n) {
        for (int l : NODES.get(n).links) if (has(d, l)) return true;
        return creative(d);
    }

    private Tech() {}
}
