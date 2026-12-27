package lukas.yeepmod;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** A shape with exactly as many part states as it has cells, and (for doors) an open state. */
public class SizedBlock extends TiltBlock {
    public static final BooleanProperty OPEN = BooleanProperty.create("open");
    // the state list is built inside Block's constructor, before our own fields exist
    private static IntegerProperty nextPart;
    private static boolean nextTilt, nextDoor;

    private final IntegerProperty part;
    private final VoxelShape[][] openShapes;

    /** shape: cells, or cells@upright cells@beam|plate. open: one collision box per part, or null. */
    static SizedBlock make(BlockBehaviour.Properties p, String shape, String open) {
        String[] s = shape.split("@");
        nextPart = IntegerProperty.create("part", 0, Math.max(1, s[0].split(";").length - 1));
        nextTilt = s.length > 1;
        nextDoor = open != null;
        return new SizedBlock(p, s, open);
    }

    private SizedBlock(BlockBehaviour.Properties p, String[] s, String open) {
        super(p, s[0], s.length > 1 ? new String[]{s[1], s[2]} : null);
        part = nextPart;
        if (open == null) openShapes = null;
        else {
            String[] cells = s[0].split(";"), boxes = open.split("/", -1);
            for (int i = 0; i < cells.length; i++) cells[i] = cells[i].substring(0, cells[i].indexOf(':') + 1) + boxes[i];
            openShapes = shapes(String.join(";", cells));
            registerDefaultState(defaultBlockState().setValue(OPEN, false));
        }
    }

    @Override
    protected IntegerProperty part() { return part == null ? nextPart : part; }

    @Override
    public void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
        b.add(FACING, nextPart);
        if (nextTilt) b.add(UPRIGHT);
        if (nextDoor) b.add(OPEN);
    }

    @Override
    public VoxelShape getShape(BlockState s, BlockGetter level, BlockPos pos, CollisionContext c) {
        if (openShapes != null && s.getValue(OPEN) && s.getValue(part) < openShapes.length) return openShapes[s.getValue(part)][s.getValue(FACING).get2DDataValue()];
        return super.getShape(s, level, pos, c);
    }

    boolean isDoor() { return openShapes != null; }

    /** Where every piece of this one is. */
    java.util.List<BlockPos> pieces(BlockPos pos, BlockState s) {
        int[][] cells = cells(s);
        BlockPos anchor = shift(pos, cells[s.getValue(part)], s.getValue(FACING), -1);
        java.util.List<BlockPos> r = new java.util.ArrayList<>();
        for (int[] c : cells) r.add(shift(anchor, c, s.getValue(FACING), 1).immutable());
        return r;
    }

    /** Opens or closes every piece at once. Returns whether it is open now. */
    boolean toggle(Level level, BlockPos pos, BlockState s) {
        int[][] cells = cells(s);
        BlockPos anchor = shift(pos, cells[s.getValue(part)], s.getValue(FACING), -1);
        boolean open = !s.getValue(OPEN);
        for (int i = 0; i < cells.length; i++) {
            BlockPos q = shift(anchor, cells[i], s.getValue(FACING), 1).immutable();
            if (level.getBlockState(q) == s.setValue(part, i)) level.setBlock(q, s.setValue(part, i).setValue(OPEN, open), 2 | 16);
        }
        return open;
    }
}
