package lukas.yeepmod;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/** Loot crates (with Go Deep's own loot chances, from godeep_loot.txt), chests and smart storage. */
final class Crates {
    private record Drop(String id, int[] counts, float[] chances) {}
    private record Roll(float weight, List<Drop> drops) {}

    private static final Map<String, List<Roll>> LOOT = load();
    /** crate block -> its loot table in the game */
    static final Map<String, String> POOL = Map.of("supply_crate", "lootCrate_supply_tier0", "large_supply_crate", "lootCrate_supply_tier1",
            "tool_crate", "lootCrate_tool_tier0", "large_tool_crate", "lootCrate_tool_tier1", "weapon_crate", "lootCrate_weapon_tier0",
            "large_weapon_crate", "lootCrate_weapon_tier1", "gd_loot_crate_locked_bear", "lootCrate_locked_bear", "gd_new_player_supply_crate", "newPlayerSupplyCrate");
    private static final Map<String, String> KEY = Map.of("gd_loot_crate_locked_bear", "gd_item_key_loot_crate_bear", "gd_new_player_supply_crate", "gd_item_key_new_player_supply_crate");
    private static final Map<UUID, Long> KEY_TAKEN = new HashMap<>();

    static String id(Block b) { return BuiltInRegistries.BLOCK.getKey(b).getPath(); }

    static Item item(String id) { return BuiltInRegistries.ITEM.getValue(YeepMod.id(id)); }

    /** Whether a click on this block belongs to us. */
    static boolean handles(Block b) {
        if (b instanceof SizedBlock || b instanceof TiltBlock || b instanceof StoreChest || b instanceof StoreBig) {
            String n = id(b);
            return POOL.containsKey(n) || Store.slots(b) > 0 || n.equals("gd_key_spawner_loot_crate") || n.equals("smart_storage_input") || n.equals("smart_storage_output");
        }
        return false;
    }

    static void use(ServerLevel level, BlockPos pos, BlockState s, Player p, InteractionHand hand) {
        Block b = s.getBlock();
        String n = id(b);
        if (POOL.containsKey(n)) crate(level, pos, s, p, n, (SizedBlock) b);
        else if (n.equals("gd_key_spawner_loot_crate")) {
            long now = level.getGameTime(), last = KEY_TAKEN.getOrDefault(p.getUUID(), Long.MIN_VALUE / 2);
            if (now >= last && now - last < 1200) { p.sendOverlayMessage(Component.literal("The next key comes back in " + ((1219 - now + last) / 20) + " seconds")); return; }
            KEY_TAKEN.put(p.getUUID(), now);
            give(p, new ItemStack(item("gd_item_key_loot_crate_bear")));
            level.playSound(null, pos, SoundEvents.ITEM_PICKUP, SoundSource.BLOCKS, .6f, 1f);
        } else if (Store.slots(b) > 0) open(level, pos, s, p);
        else {                                   // smart storage input and output: reach the storage they touch
            BlockPos at = findStorage(level, pos);
            if (at == null) { p.sendOverlayMessage(Component.literal("Put this next to a Smart Storage")); return; }
            ItemStack held = p.getItemInHand(hand);
            if (n.equals("smart_storage_input") && !held.isEmpty() && level.getBlockEntity(at) instanceof Store st) {
                int had = held.getCount();
                st.insert(held);
                boolean all = held.isEmpty();
                p.setItemInHand(hand, held);
                p.sendOverlayMessage(Component.literal(all ? "Stored" : had == held.getCount() ? "The Smart Storage is full" : "Stored what fits"));
                level.playSound(null, pos, SoundEvents.ITEM_PICKUP, SoundSource.BLOCKS, .5f, .8f);
            } else open(level, at, level.getBlockState(at), p);
        }
    }

    private static void crate(ServerLevel level, BlockPos pos, BlockState s, Player p, String n, SizedBlock b) {
        if (s.getValue(SizedBlock.OPEN)) {
            if (p.hasInfiniteMaterials()) {       // creative: fill it again
                b.toggle(level, pos, s);
                level.playSound(null, pos, GoDeepSounds.CHEST_CLOSE, SoundSource.BLOCKS, .6f, 1f);
                p.sendOverlayMessage(Component.literal("Crate refilled"));
            } else p.sendOverlayMessage(Component.literal("Empty"));
            return;
        }
        String key = KEY.get(n);
        if (key != null && !p.hasInfiniteMaterials()) {
            ItemStack k = find(p, item(key));
            if (k.isEmpty()) {
                p.sendOverlayMessage(Component.translatable("item.yeepmod." + key).append(" needed"));
                level.playSound(null, pos, SoundEvents.CHEST_LOCKED, SoundSource.BLOCKS, .7f, 1f);
                return;
            }
            k.shrink(1);
        }
        b.toggle(level, pos, s);
        level.playSound(null, pos, GoDeepSounds.CHEST_OPEN, SoundSource.BLOCKS, .8f, 1f);
        var box = net.minecraft.world.phys.AABB.unitCubeFromLowerCorner(net.minecraft.world.phys.Vec3.atLowerCornerOf(pos));
        for (BlockPos q : b.pieces(pos, s)) box = box.minmax(new net.minecraft.world.phys.AABB(q));
        var c = box.getCenter();
        for (ItemStack st : roll(POOL.get(n), level.getRandom())) {
            ItemEntity e = new ItemEntity(level, c.x, Math.min(box.maxY, box.minY + 1) - .15, c.z, st);
            RandomSource r = level.getRandom();
            e.setDeltaMovement((r.nextDouble() - .5) * .16, .28, (r.nextDouble() - .5) * .16);
            e.setPickUpDelay(12);
            level.addFreshEntity(e);
        }
    }

    static void open(ServerLevel level, BlockPos pos, BlockState s, Player p) {
        int[][] cells = Turner.cells(s);
        int part = s.getValue(((ShapeBlock) s.getBlock()).part());
        if (part >= cells.length) return;
        BlockPos at = TiltBlock.shift(pos, cells[part], s.getValue(ShapeBlock.FACING), -1);
        if (!(level.getBlockEntity(at) instanceof Store st)) return;
        if (st.getContainerSize() <= Store.PAGE) { p.openMenu(st); return; }
        int lo = 0;
        for (int[] c : cells) lo = Math.min(lo, c[0]);
        int page = Math.min(Store.PAGES - 1, cells[part][0] - lo);
        p.openMenu(new SimpleMenuProvider((id, inv, who) -> st.page(page, id, inv), st.getDisplayName().copy().append(" " + (page + 1) + "/" + Store.PAGES)));
    }

    /** The smart storage joined to this piece, through other smart storage pieces. */
    static BlockPos findStorage(Level level, BlockPos from) {
        Set<BlockPos> seen = new HashSet<>();
        ArrayDeque<BlockPos> todo = new ArrayDeque<>();
        todo.add(from);
        seen.add(from);
        while (!todo.isEmpty() && seen.size() < 600) {
            BlockPos at = todo.poll();
            for (Direction d : Direction.values()) {
                BlockPos q = at.relative(d);
                if (!level.isLoaded(q) || seen.contains(q)) continue;
                String n = id(level.getBlockState(q).getBlock());
                if (n.equals("smart_storage")) {
                    BlockState s = level.getBlockState(q);
                    int[][] cells = Turner.cells(s);
                    int part = s.getValue(((ShapeBlock) s.getBlock()).part());
                    if (part < cells.length) return TiltBlock.shift(q, cells[part], s.getValue(ShapeBlock.FACING), -1).immutable();
                }
                if (n.startsWith("smart_storage")) { seen.add(q); todo.add(q); }
            }
        }
        return null;
    }

    static ItemStack find(Player p, Item i) {
        for (int k = 0; k < p.getInventory().getContainerSize(); k++) if (p.getInventory().getItem(k).getItem() == i) return p.getInventory().getItem(k);
        return ItemStack.EMPTY;
    }

    static void give(Player p, ItemStack s) { if (!p.getInventory().add(s)) p.drop(s, false, net.minecraft.util.Prediction.SERVER_ONLY); }

    static List<ItemStack> roll(String pool, RandomSource r) {
        List<ItemStack> out = new ArrayList<>();
        List<Roll> rolls = LOOT.getOrDefault(pool, List.of());
        float sum = 0;
        for (Roll x : rolls) sum += x.weight;
        float at = r.nextFloat() * sum;
        for (Roll x : rolls) {
            if ((at -= x.weight) >= 0) continue;
            for (Drop d : x.drops) {
                float total = 0;
                for (float c : d.chances) total += c;
                float pick = r.nextFloat() * total;
                int n = d.counts[d.counts.length - 1];
                for (int i = 0; i < d.counts.length; i++) if ((pick -= d.chances[i]) < 0) { n = d.counts[i]; break; }
                Item item = item(d.id);
                while (n > 0) {
                    ItemStack s = new ItemStack(item);
                    int k = Math.min(n, s.getMaxStackSize());
                    s.setCount(k);
                    out.add(s);
                    n -= k;
                }
            }
            break;
        }
        return out;
    }

    static Set<String> lootItems() {
        Set<String> s = new HashSet<>();
        LOOT.values().forEach(l -> l.forEach(r -> r.drops.forEach(d -> s.add(d.id))));
        return s;
    }

    /** pool|weight|item count@chance,count@chance;item ... */
    private static Map<String, List<Roll>> load() {
        Map<String, List<Roll>> m = new HashMap<>();
        try (var in = new BufferedReader(new InputStreamReader(Crates.class.getResourceAsStream("/godeep_loot.txt"), StandardCharsets.UTF_8))) {
            for (String l; (l = in.readLine()) != null; ) {
                String[] f = l.split("\\|", -1);
                if (f.length < 3) continue;
                List<Drop> drops = new ArrayList<>();
                for (String e : f[2].split(";")) {
                    if (e.isBlank()) continue;
                    String[] a = e.split(" ")[1].split(",");
                    int[] c = new int[a.length];
                    float[] w = new float[a.length];
                    for (int i = 0; i < a.length; i++) { c[i] = Integer.parseInt(a[i].split("@")[0]); w[i] = Float.parseFloat(a[i].split("@")[1]); }
                    drops.add(new Drop(e.split(" ")[0], c, w));
                }
                m.computeIfAbsent(f[0], k -> new ArrayList<>()).add(new Roll(Float.parseFloat(f[1]), drops));
            }
        } catch (IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
        return m;
    }

    private Crates() {}
}
