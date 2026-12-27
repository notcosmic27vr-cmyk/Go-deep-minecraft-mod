package lukas.yeepmod;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/** Clay pots: smash one and there may be something inside. Sneak while breaking to keep the pot itself. */
public class LootPot extends TiltBlock {
    public LootPot(BlockBehaviour.Properties p, String shape) { super(p, shape); }

    @Override
    public void playerDestroy(Level level, Player player, BlockPos pos, BlockState state, BlockEntity be, ItemStack tool) {
        if (player.isShiftKeyDown()) { super.playerDestroy(level, player, pos, state, be, tool); return; }
        if (level instanceof net.minecraft.server.level.ServerLevel s) for (ItemStack i : Crates.roll("pot_tier0", s.getRandom())) popResource(level, pos, i);
    }
}
