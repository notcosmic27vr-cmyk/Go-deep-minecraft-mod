package lukas.yeepmod;

import java.lang.reflect.Constructor;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.function.BiFunction;
import java.util.function.Predicate;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.inventory.ResultContainer;
import net.minecraft.world.inventory.ResultSlot;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.inventory.TransientCraftingContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.CraftingRecipe;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeType;

/** The mod's own windows: research trees, crafting tables with the game's grid sizes, furnaces and the mixing table. */
final class Menus {
    /** Grid width and height of each crafting table tier, as in the game. */
    static final int[][] GRID = {{2, 3}, {3, 3}, {4, 3}, {4, 4}, {5, 4}};
    static final List<MenuType<?>> CRAFT = new ArrayList<>(), MACHINE = new ArrayList<>();
    static MenuType<?> tech;

    static void register() {
        for (int t = 0; t < GRID.length; t++) { int tier = t; CRAFT.add(type("crafting_tier" + t, (id, inv) -> new Craft(tier, id, inv, p -> true))); }
        for (int k = 0; k < Machine.KINDS.length; k++) { int kind = k; MACHINE.add(type(Machine.KINDS[k], (id, inv) -> new Work(kind, id, inv, null))); }
        tech = type("research", (id, inv) -> new Research(id, inv, p -> true));
    }

    /** The class for "how to make a menu" is private to the game, so it is filled in by hand. */
    private static MenuType<?> type(String name, BiFunction<Integer, Inventory, AbstractContainerMenu> make) {
        try {
            Constructor<?> c = null;
            for (Constructor<?> k : MenuType.class.getDeclaredConstructors()) if (k.getParameterCount() == 2) c = k;
            Class<?> supplier = c.getParameterTypes()[0];
            Object s = Proxy.newProxyInstance(supplier.getClassLoader(), new Class<?>[]{supplier}, (o, m, a) ->
                    m.getDeclaringClass() == Object.class ? switch (m.getName()) { case "hashCode" -> System.identityHashCode(o); case "equals" -> o == a[0]; default -> name; }
                            : make.apply((Integer) a[0], (Inventory) a[1]));
            c.setAccessible(true);
            return Registry.register(BuiltInRegistries.MENU, YeepMod.id(name), (MenuType<?>) c.newInstance(s, FeatureFlags.DEFAULT_FLAGS));
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        }
    }

    static void craft(Player p, int tier, Component title, Predicate<Player> valid) {
        p.openMenu(new SimpleMenuProvider((id, inv, who) -> new Craft(tier, id, inv, valid), title));
    }

    static void research(Player p, Component title, Predicate<Player> valid) {
        p.openMenu(new SimpleMenuProvider((id, inv, who) -> new Research(id, inv, valid), title));
    }

    // ------------------------------------------------------------------ crafting tables

    static final class Craft extends AbstractContainerMenu {
        final int tier, w, h;
        final ContainerData tech;
        /** Recipes this table is big enough for; the same list on both sides. */
        final List<Tech.Recipe> recipes = new ArrayList<>();
        private final TransientCraftingContainer grid;
        private final ResultContainer result = new ResultContainer();
        private final Player player;
        private final Predicate<Player> valid;
        private final int[] need = {0};
        private boolean filling;

        Craft(int tier, int id, Inventory inv, Predicate<Player> valid) {
            super(CRAFT.get(tier), id);
            this.tier = tier;
            this.valid = valid;
            player = inv.player;
            w = GRID[tier][0];
            h = GRID[tier][1];
            for (Tech.Recipe r : Tech.RECIPES) if (r.w() <= w && r.h() <= h) recipes.add(r);
            grid = new TransientCraftingContainer(this, w, h);
            addSlot(new ResultSlot(player, grid, result, 0, 142, 17 + h * 9 - 9 + 1) {
                @Override
                public void onTake(Player p, ItemStack s) {
                    if (Tech.match(grid, w, h) == null) { super.onTake(p, s); return; }     // an ordinary Minecraft recipe
                    checkTakeAchievements(s);
                    for (int i = 0; i < grid.getContainerSize(); i++) if (!grid.getItem(i).isEmpty()) grid.removeItem(i, 1);
                }
            });
            for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) addSlot(new Slot(grid, y * w + x, 12 + x * 18, 18 + y * 18));
            addStandardInventorySlots(inv, 8, 104);
            addDataSlots(tech = Tech.sync(player));
            addDataSlot(net.minecraft.world.inventory.DataSlot.shared(need, 0));
        }

        /** The node that has to be researched before this can be taken, or -1. */
        int needs() { return need[0] - 1; }

        @Override
        public void slotsChanged(Container c) {
            if (filling || !(player.level() instanceof ServerLevel s)) return;
            ItemStack out = ItemStack.EMPTY;
            need[0] = 0;
            Tech.Recipe r = Tech.match(grid, w, h);
            if (r != null) {
                int lock = Tech.locked(player, r.result());
                if (lock >= 0) need[0] = lock + 1;
                else out = new ItemStack(Tech.item(r.result()), r.count());
            } else {
                var in = grid.asCraftInput();
                Optional<RecipeHolder<CraftingRecipe>> v = s.recipeAccess().getRecipeFor(RecipeType.CRAFTING, in, s);
                if (v.isPresent()) out = v.get().value().assemble(in);
                int lock = Tech.locked(player, Tech.id(out));
                if (lock >= 0) { need[0] = lock + 1; out = ItemStack.EMPTY; }
            }
            result.setItem(0, out);
        }

        /** Clicking a recipe in the list lays it out from your inventory, as far as you have the items. */
        @Override
        public boolean clickMenuButton(Player p, int n) {
            if (n < 0 || n >= recipes.size()) return false;
            if (!(p.level() instanceof ServerLevel)) return true;
            Tech.Recipe r = recipes.get(n);
            filling = true;
            for (int i = 0; i < grid.getContainerSize(); i++) {
                ItemStack s = grid.removeItemNoUpdate(i);
                if (!s.isEmpty()) Crates.give(p, s);
            }
            for (int y = 0; y < r.h(); y++)
                for (int x = 0; x < r.w(); x++) {
                    String want = r.rows()[y][x];
                    if (want.isEmpty()) continue;
                    ItemStack have = Crates.find(p, Tech.item(want));
                    if (!have.isEmpty()) grid.setItem(y * w + x, have.split(1));
                    else if (p.hasInfiniteMaterials()) grid.setItem(y * w + x, new ItemStack(Tech.item(want)));
                }
            filling = false;
            slotsChanged(grid);
            return true;
        }

        @Override public boolean stillValid(Player p) { return valid.test(p); }
        @Override public boolean canTakeItemForPickAll(ItemStack s, Slot slot) { return slot.container != result && super.canTakeItemForPickAll(s, slot); }

        @Override
        public void removed(Player p) {
            super.removed(p);
            if (!p.level().isClientSide()) { filling = true; clearContainer(p, grid); }
        }

        @Override
        public ItemStack quickMoveStack(Player p, int i) {
            Slot slot = slots.get(i);
            if (!slot.hasItem()) return ItemStack.EMPTY;
            ItemStack s = slot.getItem(), was = s.copy();
            int inv = 1 + w * h, end = slots.size();
            if (i == 0) {
                if (!moveItemStackTo(s, inv, end, true)) return ItemStack.EMPTY;
                slot.onQuickCraft(s, was);
            } else if (i < inv ? !moveItemStackTo(s, inv, end, false) : !moveItemStackTo(s, 1, inv, false)) return ItemStack.EMPTY;
            if (s.isEmpty()) slot.setByPlayer(ItemStack.EMPTY); else slot.setChanged();
            if (s.getCount() == was.getCount()) return ItemStack.EMPTY;
            slot.onTake(p, s);
            if (i == 0) p.drop(s, false, net.minecraft.util.Prediction.PREDICTED);
            return was;
        }
    }

    // ------------------------------------------------------------------ furnaces and the mixing table

    static final class Work extends AbstractContainerMenu {
        final int kind, in, fuel;
        final ContainerData data;
        private final Machine machine;
        private final Container box;

        Work(int kind, int id, Inventory inv, Machine m) {
            super(MACHINE.get(kind), id);
            this.kind = kind;
            machine = m;
            in = Machine.IN[kind];
            fuel = Machine.FUEL[kind];
            box = m != null ? m : new net.minecraft.world.SimpleContainer(Machine.size(kind));
            for (int i = 0; i < in; i++) addSlot(new Part(i, 12 + i * 18, 22));
            for (int i = 0; i < Machine.outs(kind); i++) addSlot(new Part(in + i, kind == 3 ? 120 : 12 + i * 18, kind == 3 ? 22 : 62));
            for (int i = 0; i < fuel; i++) addSlot(new Part(in + Machine.outs(kind) + i, 112 + i % 3 * 18, 18 + i / 3 * 18));
            addStandardInventorySlots(inv, 8, 104);
            addDataSlots(data = m != null ? m.data : new net.minecraft.world.inventory.SimpleContainerData(3 + in));
        }

        private final class Part extends Slot {
            Part(int i, int x, int y) { super(box, i, x, y); }
            @Override public boolean mayPlace(ItemStack s) { return Machine.accepts(kind, getContainerSlot(), s, inventoryLevel()); }
        }

        private ServerLevel inventoryLevel() { return machine != null && machine.getLevel() instanceof ServerLevel s ? s : null; }

        @Override public boolean stillValid(Player p) { return box.stillValid(p); }

        @Override
        public ItemStack quickMoveStack(Player p, int i) {
            Slot slot = slots.get(i);
            if (!slot.hasItem()) return ItemStack.EMPTY;
            ItemStack s = slot.getItem(), was = s.copy();
            int inv = Machine.size(kind);
            // things that are both fuel and cookable (wood) go to the fuel first
            boolean moved = i < inv ? moveItemStackTo(s, inv, slots.size(), true)
                    : moveItemStackTo(s, in + Machine.outs(kind), inv, false) | (!s.isEmpty() && moveItemStackTo(s, 0, in, false));
            if (!moved) return ItemStack.EMPTY;
            if (s.isEmpty()) slot.setByPlayer(ItemStack.EMPTY); else slot.setChanged();
            slot.onTake(p, s);
            return was;
        }
    }

    // ------------------------------------------------------------------ research trees

    static final class Research extends AbstractContainerMenu {
        static final int DAILY = 1000;
        final ContainerData tech;
        private final Predicate<Player> valid;

        Research(int id, Inventory inv, Predicate<Player> valid) {
            super(Menus.tech, id);
            this.valid = valid;
            addDataSlots(tech = Tech.sync(inv.player));
        }

        @Override
        public boolean clickMenuButton(Player p, int n) {
            if (!(p.level() instanceof ServerLevel s)) return true;
            boolean ok = n == DAILY ? Tech.daily(s, p) : Tech.research(s, p, n);
            s.playSound(null, p.blockPosition(), ok ? SoundEvents.PLAYER_LEVELUP : SoundEvents.DISPENSER_FAIL, SoundSource.PLAYERS, .4f, ok ? 1.5f : 1f);
            return ok;
        }

        @Override public boolean stillValid(Player p) { return valid.test(p); }
        @Override public ItemStack quickMoveStack(Player p, int i) { return ItemStack.EMPTY; }
    }

    private Menus() {}
}
