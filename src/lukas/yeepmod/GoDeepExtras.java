package lukas.yeepmod;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.event.player.PlayerBlockBreakEvents;
import net.fabricmc.fabric.api.event.player.UseBlockCallback;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;

/** Everything added in 1.14: more Go Deep blocks (listed in godeep_blocks.txt), working crafting tables, boomshrooms. */
public class GoDeepExtras implements ModInitializer {
    private static final Map<String, Block> BLOCKS = new HashMap<>();

    @Override
    public void onInitialize() {
        Flames.register();
        net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents.ENTITY_LOAD.register(Rope::repair);
        List<Item> tab = tab("GO_DEEP_ITEMS"), yeeps = tab("ITEMS"), wood = tab("WOOD_ITEMS");
        try (var in = new BufferedReader(new InputStreamReader(GoDeepExtras.class.getResourceAsStream("/godeep_blocks.txt"), StandardCharsets.UTF_8))) {
            for (String line; (line = in.readLine()) != null; ) {
                if (line.isBlank()) continue;
                String[] f = line.split("\\|", -1);   // name|sound|strength|light|kind|parts|shape|tab
                Item item = add(f[0], f[1], Float.parseFloat(f[2]), Integer.parseInt(f[3]), f[4], Integer.parseInt(f[5]), f[6], f.length > 8 ? f[8] : null);
                if (f[7].equals("N")) continue;           // only for the map
                if (f[7].equals("Y")) { if (yeeps != null) yeeps.add(item); }
                else if (f[7].equals("W")) { if (wood != null) addWood(wood, f[0], item); }
                else if (tab != null) tab.add(item);
            }
        } catch (java.io.IOException e) {
            throw new java.io.UncheckedIOException(e);
        }

        Painted.register();
        GoDeepItems.register();
        Store.register(block("wooden_chest"), block("large_wooden_chest"), block("copper_chest"), block("smart_storage"));

        Machine.register(block("sandstone_furnace"), block("dark_furnace"), block("furnace_tier3"), block("mixing_table"));
        Menus.register();
        PlayerBlockBreakEvents.AFTER.register((level, player, pos, state, be) -> { if (level instanceof ServerLevel s) Tech.broke(s, player, state.getBlock()); });
        List<String> tables = List.of("primitive_crafting_table", "stone_crafting_table", "crafting_table_tier2", "crafting_table_tier3", "crafting_table_tier4");
        Block boom = BLOCKS.get("boomshroom");
        UseBlockCallback.EVENT.register((player, level, hand, hit) -> {
            if (player.isSpectator()) return InteractionResult.PASS;
            BlockPos pos = hit.getBlockPos();
            Block b = level.getBlockState(pos).getBlock();
            var dye = player.getItemInHand(hand).get(net.minecraft.core.component.DataComponents.DYE);
            if (dye != null && (b == Painted.block || Painted.plain(level.getBlockState(pos)))) {       // dye paints any of our plain blocks: sneak for all of its colours
                if (level instanceof ServerLevel s && Painted.paint(s, pos, dye.getTextureDiffuseColor(), player.isShiftKeyDown())) {
                    s.playSound(null, pos, SoundEvents.DYE_USE, SoundSource.BLOCKS, 1f, 1f);
                    player.getItemInHand(hand).consume(1, player);
                }
                return InteractionResult.SUCCESS;
            }
            if ((b == Painted.block || Turner.canTurn(b)) && player.getItemInHand(hand).getItem() == net.minecraft.world.item.Items.DEBUG_STICK && player.canUseGameMasterBlocks()) {
                if (!level.isClientSide() && !(b == Painted.block ? Painted.turn(level, pos, player.isShiftKeyDown()) : Turner.turn(level, pos, player.isShiftKeyDown())))
                    player.sendOverlayMessage(Component.literal("No room to turn that here"));
                return InteractionResult.SUCCESS;
            }
            if (player.isShiftKeyDown()) return InteractionResult.PASS;
            boolean ours = BuiltInRegistries.BLOCK.getKey(b).getNamespace().equals("yeepmod");
            String name = Crates.id(b);
            if (ours && (tables.contains(name) || name.equals("research_tree") || name.startsWith("block_cutter_tier") || Machine.kind(b) >= 0)) {
                if (level instanceof ServerLevel s) station(s, pos, b, player, tables.indexOf(name));
                return InteractionResult.SUCCESS;
            }
            if (Crates.handles(b)) {
                if (level instanceof ServerLevel s) Crates.use(s, pos, level.getBlockState(pos), player, hand);
                return InteractionResult.SUCCESS;
            }
            if (Props.handles(level.getBlockState(pos), player.getItemInHand(hand))) {
                if (level instanceof ServerLevel s) Props.use(s, pos, level.getBlockState(pos), player, hand);
                return InteractionResult.SUCCESS;
            }
            if (b instanceof SizedBlock d && d.isDoor()) {
                if (level instanceof ServerLevel s && Props.unlock(s, pos, level.getBlockState(pos), player)) {
                    boolean open = d.toggle(level, pos, level.getBlockState(pos));
                    boolean metal = BuiltInRegistries.BLOCK.getKey(b).getPath().matches(".*(iron|key_?card|grate|barred|portcullis|sliding|space|superhero|prison).*");
                    level.playSound(null, pos, metal ? (open ? SoundEvents.IRON_DOOR_OPEN : SoundEvents.IRON_DOOR_CLOSE)
                            : (open ? SoundEvents.WOODEN_DOOR_OPEN : SoundEvents.WOODEN_DOOR_CLOSE), SoundSource.BLOCKS, .6f, 1f);
                }
                return InteractionResult.SUCCESS;
            }
            if (b == boom) {
                if (level instanceof ServerLevel s) {
                    double x = pos.getX() + .5, y = pos.getY() + .5, z = pos.getZ() + .5;
                    s.removeBlock(pos, false);
                    s.playSound(null, pos, GoDeepSounds.BOOM, SoundSource.BLOCKS, 1.5f, 1f);
                    s.explode(null, x, y, z, 2f, Level.ExplosionInteraction.NONE);   // knocks you about, never breaks blocks
                }
                return InteractionResult.SUCCESS;
            }
            return InteractionResult.PASS;
        });
    }

    private static Block block(String n) { return BuiltInRegistries.BLOCK.getValue(YeepMod.id(n)); }

    /** Opens the window that belongs to this block. */
    private static void station(ServerLevel level, BlockPos pos, Block b, Player player, int tier) {
        java.util.function.Predicate<Player> near = who -> level.getBlockState(pos).getBlock() == b
                && who.distanceToSqr(pos.getX() + .5, pos.getY() + .5, pos.getZ() + .5) <= 64;
        Component title = Component.translatable(b.getDescriptionId());
        if (tier >= 0) Menus.craft(player, tier, title, near);
        else if (Machine.kind(b) >= 0) {
            net.minecraft.world.level.block.state.BlockState s = level.getBlockState(pos);
            int[][] cells = Turner.cells(s);
            int part = s.getValue(((ShapeBlock) b).part());
            if (part < cells.length && level.getBlockEntity(TiltBlock.shift(pos, cells[part], s.getValue(ShapeBlock.FACING), -1)) instanceof Machine m) player.openMenu(m);
        } else if (Crates.id(b).equals("research_tree")) Menus.research(player, title, near);
        else player.openMenu(new SimpleMenuProvider((id, inv, p) -> new net.minecraft.world.inventory.StonecutterMenu(id, inv, ContainerLevelAccess.create(level, pos)) {
            @Override
            public boolean stillValid(Player who) { return near.test(who); }
        }, title));
    }

    private static Item add(String name, String sound, float strength, int light, String kind, int parts, String shape, String open) {
        SoundType st = switch (sound) {
            case "metal" -> GoDeepSounds.METAL;
            case "stone" -> GoDeepSounds.STONE;
            case "dirt" -> GoDeepSounds.DIRT;
            case "vegetation" -> GoDeepSounds.GRASS;
            case "glass" -> GoDeepSounds.GLASS;
            case "pot" -> GoDeepSounds.POT;
            default -> GoDeepSounds.WOOD;
        };
        BlockBehaviour.Properties p = BlockBehaviour.Properties.of().strength(strength).sound(st).noOcclusion();
        if (light > 0) p = p.lightLevel(s -> light);
        if (kind.contains("plant") || kind.startsWith("torch")) p = p.noCollision();
        ResourceKey<Block> key = ResourceKey.create(Registries.BLOCK, YeepMod.id(name));
        p = p.setId(key);
        String[] k = kind.split(",");
        Block block = switch (k[0]) {
            case "torch", "fire" -> new FlameBlock(p, shape, Double.parseDouble(k[1]), Double.parseDouble(k[2]), Double.parseDouble(k[3]), k[0].equals("fire"));
            case "sized" -> SizedBlock.make(p, shape, kind.contains("door") ? open : null);
            default -> name.equals("red_pot") ? new BoomPot(p, shape) : name.equals("zipline_anchor") ? new Rope(p, shape) : name.startsWith("clay_pot") ? new LootPot(p, shape) : Machine.kind2(name) ? (parts > 8 ? new StoreBig(p, shape) : new StoreTilt(p, shape)) : parts > 8 ? new BigShapeBlock(p, shape) : new TiltBlock(p, shape);
        };
        Registry.register(BuiltInRegistries.BLOCK, key, block);
        BLOCKS.put(name, block);
        ResourceKey<Item> ik = ResourceKey.create(Registries.ITEM, YeepMod.id(name));
        Item item = new BlockItem(block, new Item.Properties().setId(ik).useBlockDescriptionPrefix());
        return Registry.register(BuiltInRegistries.ITEM, ik, item);
    }

    /** Keep each colour's shapes together in the tab. */
    private static void addWood(List<Item> wood, String name, Item item) {
        String colour = name.substring(0, name.indexOf("_wooden_") + 8);
        int at = wood.size();
        for (int i = 0; i < wood.size(); i++) if (BuiltInRegistries.ITEM.getKey(wood.get(i)).getPath().startsWith(colour)) at = i + 1;
        wood.add(at, item);
    }

    @SuppressWarnings("unchecked")
    private static List<Item> tab(String name) {
        try {
            var f = YeepMod.class.getDeclaredField(name);
            f.setAccessible(true);
            return (List<Item>) f.get(null);
        } catch (ReflectiveOperationException e) {
            return null;
        }
    }
}
