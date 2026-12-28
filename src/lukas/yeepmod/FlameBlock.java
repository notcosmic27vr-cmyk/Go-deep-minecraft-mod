package lukas.yeepmod;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/** A shape that burns: Go Deep's fire at a point given in the model's own (south-facing) space. */
public class FlameBlock extends ShapeBlock {
    private final double x, y, z;
    final boolean big;

    public FlameBlock(BlockBehaviour.Properties p, String shape, double x, double y, double z, boolean big) {
        super(p, shape);
        this.x = x; this.y = y; this.z = z; this.big = big;
    }

    /** Where it burns, in the world. */
    net.minecraft.world.phys.Vec3 flame(BlockState s, BlockPos pos) {
        double a = x, b = z;
        Direction f = s.getValue(FACING);
        int turns = f == Direction.WEST ? 1 : f == Direction.NORTH ? 2 : f == Direction.EAST ? 3 : 0;
        for (int i = 0; i < turns; i++) { double t = 1 - b; b = a; a = t; }
        return new net.minecraft.world.phys.Vec3(pos.getX() + a, pos.getY() + y, pos.getZ() + b);
    }

    @Override
    public void animateTick(BlockState s, Level level, BlockPos pos, RandomSource r) {
        if (s.getValue(PART) != 0) return;
        Flames.seen.accept(pos.immutable(), s);
        if (big && r.nextInt(12) == 0) level.playLocalSound(pos.getX() + x, pos.getY() + y, pos.getZ() + z, GoDeepSounds.FIRE, SoundSource.BLOCKS, .5f, 1f, false);
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState s, net.minecraft.world.entity.LivingEntity who, net.minecraft.world.item.ItemStack stack) {
        super.setPlacedBy(level, pos, s, who, stack);
        if (level.isClientSide()) Flames.seen.accept(pos.immutable(), level.getBlockState(pos));
    }

    @Override public boolean isRandomlyTicking(BlockState s) { return s.getValue(part()) == 0 && TiltBlock.tall(s); }
    @Override public void randomTick(BlockState s, net.minecraft.server.level.ServerLevel level, BlockPos pos, net.minecraft.util.RandomSource r) { TiltBlock.complete(level, pos, s, part()); }
    @Override public long getSeed(BlockState s, BlockPos pos) { return TiltBlock.look(s, pos, part()); }

    @Override
    public void onPlace(BlockState s, Level level, BlockPos pos, BlockState was, boolean moved) {
        super.onPlace(s, level, pos, was, moved);
        if (!level.isClientSide() && was.getBlock() != this && isRandomlyTicking(s)) level.scheduleTick(pos, this, 2);
    }

    @Override
    public void tick(BlockState s, net.minecraft.server.level.ServerLevel level, BlockPos pos, net.minecraft.util.RandomSource r) { TiltBlock.complete(level, pos, s, part()); }
}
