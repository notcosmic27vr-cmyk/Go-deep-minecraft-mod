package lukas.yeepmod;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.IntegerProperty;

/** Debug stick support: turns a whole multi-cell block around the piece you clicked, instead of one piece of it. */
final class Turner {
    /** Tell clients, but skip neighbour and shape updates: those would make the other pieces break. */
    private static final int QUIET = 2 | 16;
    private static java.lang.reflect.Field offsets;

    static boolean canTurn(Block b) { return b instanceof ShapeBlock || b instanceof WaterCoolerBlock; }

    /** Next direction that fits, or with tip = true stand it up / lay it down. Returns false if there is no room. */
    static boolean turn(Level level, BlockPos pos, boolean tip) {
        BlockState s = level.getBlockState(pos);
        if (s.getBlock() instanceof WaterCoolerBlock) {
            Direction f = s.getValue(WaterCoolerBlock.FACING).getClockWise();
            for (BlockPos p : new BlockPos[]{pos, pos.above(), pos.below()}) {
                BlockState o = level.getBlockState(p);
                if (o.getBlock() == s.getBlock() && (p == pos || o.getValue(WaterCoolerBlock.HALF) != s.getValue(WaterCoolerBlock.HALF)))
                    level.setBlock(p, o.setValue(WaterCoolerBlock.FACING, f), QUIET);
            }
            return true;
        }
        ShapeBlock b = (ShapeBlock) s.getBlock();
        if (tip && b instanceof TiltBlock t && t.tips() && !(s.getValue(TiltBlock.UPRIGHT) && Painted.plain(s))) return move(level, pos, s, s.setValue(TiltBlock.UPRIGHT, !s.getValue(TiltBlock.UPRIGHT)));
        if (tip && Painted.tip(level, pos)) return true;
        Direction f = s.getValue(ShapeBlock.FACING);
        for (int i = 0; i < 3; i++) {
            f = tip ? f.getCounterClockWise() : f.getClockWise();
            if (move(level, pos, s, s.setValue(ShapeBlock.FACING, f))) return true;
        }
        return false;
    }

    private static boolean move(Level level, BlockPos pos, BlockState from, BlockState to) {
        IntegerProperty part = ((ShapeBlock) from.getBlock()).part();
        int[][] a = cells(from), b = cells(to);
        int at = from.getValue(part);
        if (at >= a.length || a.length != b.length) return false;
        BlockPos[] old = place(pos, a, at, from.getValue(ShapeBlock.FACING)), now = place(pos, b, at, to.getValue(ShapeBlock.FACING));
        java.util.Set<BlockPos> mine = new java.util.HashSet<>();
        for (int i = 0; i < old.length; i++) if (level.getBlockState(old[i]) == from.setValue(part, i)) mine.add(old[i]);
        for (BlockPos p : now) if (!mine.contains(p) && !(level.isInWorldBounds(p) && level.getBlockState(p).canBeReplaced())) return false;
        for (BlockPos p : mine) level.setBlock(p, Blocks.AIR.defaultBlockState(), QUIET);
        for (int i = 0; i < now.length; i++) level.setBlock(now[i], to.setValue(part, i), QUIET);
        return true;
    }

    private static BlockPos[] place(BlockPos pos, int[][] cells, int at, Direction f) {
        BlockPos anchor = TiltBlock.shift(pos, cells[at], f, -1);
        BlockPos[] r = new BlockPos[cells.length];
        for (int i = 0; i < r.length; i++) r[i] = TiltBlock.shift(anchor, cells[i], f, 1).immutable();
        return r;
    }

    static int[][] cells(BlockState s) {
        if (s.getBlock() instanceof TiltBlock t) return t.cells(s);
        if (!(s.getBlock() instanceof ShapeBlock)) return new int[][]{{0, 0, 0}};
        try {
            if (offsets == null) {
                offsets = ShapeBlock.class.getDeclaredField("offsets");
                offsets.setAccessible(true);
            }
            return (int[][]) offsets.get(s.getBlock());
        } catch (ReflectiveOperationException e) {
            return new int[0][];
        }
    }

    private Turner() {}
}
