package lukas.yeepmod;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;

/** Blocks that use Go Deep's items: baskets, the campfire, the keycard door and zipline anchors. */
final class Props {
    static boolean handles(BlockState s, ItemStack held) {
        return switch (Crates.id(s.getBlock())) {
            case "marshmallow_basket", "skewer_basket" -> s.getBlock() instanceof ShapeBlock;
            case "zipline_anchor" -> s.getBlock() instanceof Rope && !(held.getItem() instanceof net.minecraft.world.item.BlockItem);
            case "campfire" -> held.getItem() == Crates.item("gd_item_skewer_stick");
            default -> false;
        };
    }

    static void use(ServerLevel level, BlockPos pos, BlockState s, Player p, InteractionHand hand) {
        switch (Crates.id(s.getBlock())) {
            case "marshmallow_basket" -> take(level, pos, p, "gd_item_marshmallow");
            case "skewer_basket" -> take(level, pos, p, "gd_item_skewer_stick");
            case "zipline_anchor" -> ((Rope) s.getBlock()).click(level, pos, s, p);
            default -> {                         // toast a marshmallow on the skewer
                ItemStack m = Crates.find(p, Crates.item("gd_item_marshmallow"));
                if (m.isEmpty()) { p.sendOverlayMessage(Component.literal("You need a marshmallow")); return; }
                m.consume(1, p);
                p.getFoodData().eat(6, .8f);
                p.sendOverlayMessage(Component.literal("Toasted marshmallow!"));
                level.playSound(null, pos, SoundEvents.GENERIC_EAT.value(), SoundSource.PLAYERS, .8f, 1f);
            }
        }
    }

    private static void take(ServerLevel level, BlockPos pos, Player p, String item) {
        Crates.give(p, new ItemStack(Crates.item(item)));
        level.playSound(null, pos, SoundEvents.ITEM_PICKUP, SoundSource.BLOCKS, .5f, 1f);
    }

    /** Whether the player may open this door. The keycard wears out after four doors, as in the game. */
    static boolean unlock(ServerLevel level, BlockPos pos, BlockState s, Player p) {
        if (!Crates.id(s.getBlock()).startsWith("gd_door_keycard") || s.getValue(SizedBlock.OPEN) || p.hasInfiniteMaterials()) return true;
        ItemStack card = Crates.find(p, Crates.item("gd_item_keycard_green"));
        if (card.isEmpty()) {
            p.sendOverlayMessage(Component.literal("Green Keycard needed"));
            level.playSound(null, pos, SoundEvents.CHEST_LOCKED, SoundSource.BLOCKS, .7f, 1f);
            return false;
        }
        card.hurtAndBreak(1, level, null, i -> level.playSound(null, pos, SoundEvents.ITEM_BREAK.value(), SoundSource.PLAYERS, .8f, 1f));
        return true;
    }

    private Props() {}
}
