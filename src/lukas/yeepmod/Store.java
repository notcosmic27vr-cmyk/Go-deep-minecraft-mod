package lukas.yeepmod;

import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.NonNullList;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Container;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.entity.ContainerUser;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BaseContainerBlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

/** What a Go Deep chest or smart storage holds. It lives in the block's first piece. */
public class Store extends BaseContainerBlockEntity {
    static final int PAGE = 54, PAGES = 6;
    static BlockEntityType<Store> type;

    private NonNullList<ItemStack> items = NonNullList.withSize(slots(getBlockState().getBlock()), ItemStack.EMPTY);
    private int users;

    public Store(BlockPos pos, BlockState s) { super(type, pos, s); }

    static void register(Block... blocks) {
        type = Registry.register(BuiltInRegistries.BLOCK_ENTITY_TYPE, YeepMod.id("storage"), new BlockEntityType<>(Store::new, Set.of(blocks)));
    }

    /** 0 = this block stores nothing. */
    static int slots(Block b) {
        return switch (BuiltInRegistries.BLOCK.getKey(b).getPath()) {
            case "wooden_chest" -> 27;
            case "large_wooden_chest", "copper_chest" -> PAGE;
            case "smart_storage" -> PAGE * PAGES;
            default -> 0;
        };
    }

    @Override protected Component getDefaultName() { return Component.translatable(getBlockState().getBlock().getDescriptionId()); }
    @Override protected NonNullList<ItemStack> getItems() { return items; }
    @Override protected void setItems(NonNullList<ItemStack> l) { items = l; }
    @Override public int getContainerSize() { return items.size(); }

    @Override
    protected AbstractContainerMenu createMenu(int id, Inventory inv) {
        return items.size() == 27 ? ChestMenu.threeRows(id, inv, this) : items.size() == PAGE ? ChestMenu.sixRows(id, inv, this) : page(0, id, inv);
    }

    /** Smart storage is six chests wide: one screen for each column of it. */
    ChestMenu page(int n, int id, Inventory inv) { return new ChestMenu(MenuType.GENERIC_9x6, id, inv, new Page(this, n * PAGE), 6); }

    /** Puts as much of the stack away as fits. */
    void insert(ItemStack stack) {
        for (int pass = 0; pass < 2; pass++)
            for (int i = 0; i < items.size() && !stack.isEmpty(); i++) {
                ItemStack in = items.get(i);
                if (pass == 0 ? !in.isEmpty() && ItemStack.isSameItemSameComponents(in, stack) : in.isEmpty()) {
                    int n = Math.min(stack.getCount(), stack.getMaxStackSize() - in.getCount());
                    if (n <= 0) continue;
                    if (in.isEmpty()) items.set(i, stack.split(n));
                    else { in.grow(n); stack.shrink(n); }
                }
            }
        setChanged();
    }

    @Override
    protected void loadAdditional(ValueInput in) {
        super.loadAdditional(in);
        items = NonNullList.withSize(slots(getBlockState().getBlock()), ItemStack.EMPTY);
        // vanilla can only number 256 slots in one list, so every screenful is its own
        for (int at = 0; at < items.size(); at += PAGE) {
            NonNullList<ItemStack> page = NonNullList.withSize(PAGE, ItemStack.EMPTY);
            ContainerHelper.loadAllItems(in.childOrEmpty("page" + at / PAGE), page);
            for (int i = 0; i < PAGE && at + i < items.size(); i++) items.set(at + i, page.get(i));
        }
    }

    @Override
    protected void saveAdditional(ValueOutput out) {
        super.saveAdditional(out);
        for (int at = 0; at < items.size(); at += PAGE) {
            NonNullList<ItemStack> page = NonNullList.withSize(PAGE, ItemStack.EMPTY);
            for (int i = 0; i < PAGE && at + i < items.size(); i++) page.set(i, items.get(at + i));
            ContainerHelper.saveAllItems(out.child("page" + at / PAGE), page);
        }
    }

    @Override public void startOpen(ContainerUser who) { if (users++ == 0) lid(true); }
    @Override public void stopOpen(ContainerUser who) { if (users > 0 && --users == 0) lid(false); }

    private void lid(boolean open) {
        if (level == null || level.isClientSide() || isRemoved()) return;
        BlockState s = level.getBlockState(worldPosition);
        if (s.getBlock() instanceof OpenShapeBlock && s.getValue(OpenShapeBlock.OPEN) != open) level.setBlock(worldPosition, s.setValue(OpenShapeBlock.OPEN, open), 3);
        level.playSound(null, worldPosition, open ? GoDeepSounds.CHEST_OPEN : GoDeepSounds.CHEST_CLOSE, SoundSource.BLOCKS, .6f, 1f);
    }

    /** A 54 slot window onto a bigger store. */
    record Page(Store store, int from) implements Container {
        @Override public int getContainerSize() { return PAGE; }
        @Override public boolean isEmpty() { return store.isEmpty(); }
        @Override public ItemStack getItem(int i) { return store.getItem(from + i); }
        @Override public ItemStack removeItem(int i, int n) { return store.removeItem(from + i, n); }
        @Override public ItemStack removeItemNoUpdate(int i) { return store.removeItemNoUpdate(from + i); }
        @Override public void setItem(int i, ItemStack s) { store.setItem(from + i, s); }
        @Override public void setChanged() { store.setChanged(); }
        @Override public boolean stillValid(Player p) { return Container.stillValidBlockEntity(store, p, 8f); }
        @Override public void clearContent() { for (int i = 0; i < PAGE; i++) setItem(i, ItemStack.EMPTY); }
        @Override public void startOpen(ContainerUser who) { store.startOpen(who); }
        @Override public void stopOpen(ContainerUser who) { store.stopOpen(who); }
    }
}
