package lukas.yeepmod;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/** The red pot: blows up when it breaks. It hurts, but never breaks blocks. Other red pots nearby go off too. */
public class BoomPot extends TiltBlock {
    public BoomPot(BlockBehaviour.Properties p, String shape) { super(p, shape); }

    @Override
    public void affectNeighborsAfterRemoval(BlockState state, ServerLevel level, BlockPos pos, boolean moved) {
        super.affectNeighborsAfterRemoval(state, level, pos, moved);
        if (!moved) boom(level, pos);
    }

    private void boom(ServerLevel level, BlockPos pos) {
        double x = pos.getX() + .5, y = pos.getY() + .5, z = pos.getZ() + .5;
        level.playSound(null, pos, GoDeepSounds.BOOM, SoundSource.BLOCKS, 1.5f, 1f);
        level.explode(null, x, y, z, 2.5f, Level.ExplosionInteraction.NONE);
        for (BlockPos p : BlockPos.betweenClosed(pos.offset(-2, -2, -2), pos.offset(2, 2, 2)))
            if (level.getBlockState(p).getBlock() == this) level.scheduleTick(p.immutable(), this, 5);
    }

    @Override
    public void tick(BlockState state, ServerLevel level, BlockPos pos, net.minecraft.util.RandomSource random) {
        level.removeBlock(pos, false);          // sets off the next one
    }
}
