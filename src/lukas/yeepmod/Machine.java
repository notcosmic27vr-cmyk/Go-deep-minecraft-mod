package lukas.yeepmod;

import java.util.HashSet;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.NonNullList;
import net.minecraft.core.Registry;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Container;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SingleRecipeInput;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BaseContainerBlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

/**
 * Go Deep's three furnaces and its mixing table. Slot numbers and heat levels are the game's: a fuel gives heat 1 to 3, a
 * furnace only takes fuel up to its tier, and each thing needs its own heat. Everything takes 10 seconds.
 */
public class Machine extends BaseContainerBlockEntity {
    static final String[] KINDS = {"furnace_tier1", "furnace_tier2", "furnace_tier3", "mixing_table"};
    static final int[] IN = {3, 3, 5, 3}, FUEL = {5, 5, 10, 0};
    static final int TIME = 200;
    static BlockEntityType<Machine> type;

    private final int kind = Math.max(0, kind(getBlockState().getBlock()));
    private NonNullList<ItemStack> items = NonNullList.withSize(size(kind), ItemStack.EMPTY);
    private int burn, heat;
    private final int[] done = new int[IN[kind]];

    final ContainerData data = new ContainerData() {
        @Override public int getCount() { return 3 + done.length; }
        @Override public int get(int i) { return i == 0 ? burn : i == 1 ? heat : i == 2 ? kind : done[i - 3]; }
        @Override public void set(int i, int v) {}
    };

    public Machine(BlockPos pos, BlockState s) { super(type, pos, s); }

    static void register(Block... b) {
        type = Registry.register(BuiltInRegistries.BLOCK_ENTITY_TYPE, YeepMod.id("machine"), new BlockEntityType<>(Machine::new, Set.of(b)));
    }

    static int kind(Block b) {
        return switch (BuiltInRegistries.BLOCK.getKey(b).getPath()) {
            case "sandstone_furnace" -> 0;
            case "dark_furnace" -> 1;
            case "furnace_tier3" -> 2;
            case "mixing_table" -> 3;
            default -> -1;
        };
    }

    /** Before the blocks are registered only their names are known. */
    static boolean kind2(String name) { return name.equals("furnace_tier3") || name.equals("mixing_table"); }

    static int outs(int kind) { return kind == 3 ? 1 : IN[kind]; }
    static int size(int kind) { return IN[kind] + outs(kind) + FUEL[kind]; }

    /** Go Deep's fuels, and the Minecraft things that match them. 0 = not a fuel. */
    static int heatOf(ItemStack s) {
        Integer h = Tech.FUEL.get(Tech.id(s));
        if (h != null) return h;
        if (s.is(net.minecraft.tags.ItemTags.LOGS_THAT_BURN)) return 1;
        return switch (Tech.id(s)) { case "minecraft:charcoal", "minecraft:wheat" -> 2; case "minecraft:coal" -> 3; default -> 0; };
    }

    /** What this cooks into, or empty. Ordinary Minecraft smelting works too, at the lowest heat. */
    private static ItemStack cooked(ItemStack s, ServerLevel level) {
        String to = Tech.COOK.get(Tech.id(s));
        if (to != null) return new ItemStack(Tech.item(to));
        if (level == null || s.isEmpty()) return ItemStack.EMPTY;
        var in = new SingleRecipeInput(s);
        return level.recipeAccess().getRecipeFor(RecipeType.SMELTING, in, level).map(r -> r.value().assemble(in)).orElse(ItemStack.EMPTY);
    }

    private static int needs(ItemStack s) { return Tech.HEAT.getOrDefault(Tech.id(s), 1); }

    static boolean accepts(int kind, int slot, ItemStack s, ServerLevel level) {
        if (slot < IN[kind]) {
            if (kind == 3) return Tech.MIX.stream().anyMatch(m -> m.getKey().contains(Tech.id(s)));
            return level == null || !cooked(s, level).isEmpty() && needs(s) <= kind + 1;
        }
        if (slot < IN[kind] + outs(kind)) return false;
        return heatOf(s) > 0 && heatOf(s) <= kind + 1;
    }

    static void tick(Level l, BlockPos pos, BlockState state, Machine m) { if (l instanceof ServerLevel s) m.run(s, pos); }

    private void run(ServerLevel s, BlockPos pos) {
        boolean dirty = false;
        if (kind == 3) {
            ItemStack out = mixed();
            if (out.isEmpty() || !fits(IN[3], out)) { if (done[0] != 0) { done[0] = 0; dirty = true; } }
            else if (++done[0] >= TIME) {
                done[0] = 0;
                for (int i = 0; i < IN[3]; i++) items.get(i).shrink(1);
                put(IN[3], out);
                dirty = true;
            }
            if (done[0] % 40 == 1) s.playSound(null, pos, net.minecraft.sounds.SoundEvents.BREWING_STAND_BREW, SoundSource.BLOCKS, .5f, .8f);
        } else {
            int want = 0;                                   // the most heat anything waiting needs
            ItemStack[] to = new ItemStack[done.length];
            int[] need = new int[done.length];
            for (int i = 0; i < done.length; i++) {
                ItemStack in = items.get(i);
                to[i] = in.isEmpty() ? ItemStack.EMPTY : cooked(in, s);
                if (to[i].isEmpty()) continue;
                need[i] = needs(in);
                if (need[i] > kind + 1 || !fits(IN[kind] + i, to[i])) to[i] = ItemStack.EMPTY;
                else want = Math.max(want, need[i]);
            }
            if (want > 0 && (burn <= 0 || heat < want)) dirty |= light(s, pos, want);
            for (int i = 0; i < done.length; i++) {
                if (to[i].isEmpty() || burn <= 0 || heat < need[i]) { if (done[i] > 0) done[i] = to[i].isEmpty() ? 0 : Math.max(0, done[i] - 2); }
                else if (++done[i] >= TIME) {
                    done[i] = 0;
                    items.get(i).shrink(1);
                    put(IN[kind] + i, to[i]);
                    dirty = true;
                }
            }
            if (burn > 0) {
                burn--;
                if (burn % 8 == 0) s.sendParticles(heat > 2 ? ParticleTypes.SOUL_FIRE_FLAME : ParticleTypes.FLAME, pos.getX() + .5, pos.getY() + .35, pos.getZ() + .5, 1, .2, .1, .2, .005);
                if (burn % 60 == 0) s.playSound(null, pos, GoDeepSounds.FIRE, SoundSource.BLOCKS, .5f, 1f);
            }
        }
        if (dirty) setChanged();
    }

    /** Burns the coolest fuel that is hot enough. */
    private boolean light(ServerLevel s, BlockPos pos, int want) {
        int best = -1, cool = 0;
        for (int pass = want; pass > 0 && best < 0 && (pass == want || burn <= 0); pass--)
            for (int i = IN[kind] * 2; i < items.size(); i++) {
                int h = heatOf(items.get(i));
                if (h >= pass && h <= kind + 1 && (best < 0 || h < cool)) { best = i; cool = h; }
            }
        if (best < 0) return false;
        boolean useful = false;
        for (int i = 0; i < done.length; i++) useful |= !items.get(i).isEmpty() && needs(items.get(i)) <= cool;
        if (!useful) return false;
        heat = cool;
        burn = TIME;
        items.get(best).shrink(1);
        return true;
    }

    private ItemStack mixed() {
        if (items.get(0).isEmpty() && items.get(1).isEmpty() && items.get(2).isEmpty()) return ItemStack.EMPTY;      // idle, as most are
        Set<String> in = new HashSet<>();
        int n = 0;
        for (int i = 0; i < IN[3]; i++) if (!items.get(i).isEmpty()) { in.add(Tech.id(items.get(i))); n++; }
        if (n == in.size()) for (var m : Tech.MIX) if (m.getKey().equals(in)) return new ItemStack(Tech.item(m.getValue()));
        return ItemStack.EMPTY;
    }

    private boolean fits(int slot, ItemStack s) {
        ItemStack o = items.get(slot);
        return o.isEmpty() || ItemStack.isSameItemSameComponents(o, s) && o.getCount() + s.getCount() <= o.getMaxStackSize();
    }

    private void put(int slot, ItemStack s) { if (items.get(slot).isEmpty()) items.set(slot, s); else items.get(slot).grow(s.getCount()); }

    @Override public boolean canPlaceItem(int slot, ItemStack s) { return accepts(kind, slot, s, level instanceof ServerLevel w ? w : null); }
    @Override public boolean canTakeItem(Container to, int slot, ItemStack s) { return slot >= IN[kind] && slot < IN[kind] + outs(kind); }
    @Override protected Component getDefaultName() { return Component.translatable(getBlockState().getBlock().getDescriptionId()); }
    @Override protected NonNullList<ItemStack> getItems() { return items; }
    @Override protected void setItems(NonNullList<ItemStack> l) { items = l; }
    @Override public int getContainerSize() { return items.size(); }
    @Override protected AbstractContainerMenu createMenu(int id, Inventory inv) { return new Menus.Work(kind, id, inv, this); }

    @Override
    protected void loadAdditional(ValueInput in) {
        super.loadAdditional(in);
        items = NonNullList.withSize(size(kind), ItemStack.EMPTY);
        ContainerHelper.loadAllItems(in, items);
        burn = in.getIntOr("burn", 0);
        heat = in.getIntOr("heat", 0);
        for (int i = 0; i < done.length; i++) done[i] = in.getIntOr("done" + i, 0);
    }

    @Override
    protected void saveAdditional(ValueOutput out) {
        super.saveAdditional(out);
        ContainerHelper.saveAllItems(out, items);
        out.putInt("burn", burn);
        out.putInt("heat", heat);
        for (int i = 0; i < done.length; i++) out.putInt("done" + i, done[i]);
    }
}
