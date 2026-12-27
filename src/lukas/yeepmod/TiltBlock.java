package lukas.yeepmod;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * A shape that is easier to place. Sneak while placing to stand it up (shapes listed in godeep_tilt.txt), beams grow
 * out of the wall you click, and if it doesn't fit one way it slides along until it does.
 */
public class TiltBlock extends ShapeBlock {
    public static final BooleanProperty UPRIGHT = BooleanProperty.create("upright");
    /** flat shape -> {upright shape, "beam" or "plate"} */
    private static final Map<String, String[]> TILTS = load();

    private final int[][] flat, up;
    private final VoxelShape[][] upShapes;
    private final boolean beam;

    public TiltBlock(BlockBehaviour.Properties p, String shape) {
        this(p, shape, TILTS.get(shape));
        registerDefaultState(defaultBlockState().setValue(UPRIGHT, false));
    }

    /** t: {upright shape, "beam" or "plate"}, or null if it can't stand up. */
    protected TiltBlock(BlockBehaviour.Properties p, String shape, String[] t) {
        super(p, raised(shape));
        flat = cells(shape);
        up = t == null ? null : cells(t[0]);
        beam = t != null && t[1].equals("beam");
        upShapes = t == null ? null : shapes(t[0]);
        if (t != null) registerDefaultState(defaultBlockState().setValue(UPRIGHT, false));
    }

    private static Map<String, String> raise;

    /** Lying posts float in the middle of their block, so their hitbox has to as well. */
    private static String raised(String shape) {
        if (raise == null) {
            Map<String, String> m = new HashMap<>();
            try (var in = new BufferedReader(new InputStreamReader(TiltBlock.class.getResourceAsStream("/godeep_raise.txt"), StandardCharsets.UTF_8))) {
                for (String l; (l = in.readLine()) != null; ) if (l.contains("|")) m.put(l.split("\\|")[0], l.split("\\|")[1]);
            } catch (java.io.IOException e) {
                throw new java.io.UncheckedIOException(e);
            }
            raise = m;
        }
        return raise.getOrDefault(shape, shape);
    }

    @Override
    public void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) {
        super.createBlockStateDefinition(b);
        b.add(UPRIGHT);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext c) {
        Direction facing = c.getHorizontalDirection().getOpposite(), face = c.getClickedFace();
        boolean stand = up != null && c.isSecondaryUseActive();
        if (beam && !stand && face.getAxis().isHorizontal())
            for (Direction d : Direction.Plane.HORIZONTAL) {
                int[] a = spin(1, 0, d);
                if (a[0] == face.getStepX() && a[1] == face.getStepZ()) facing = d;
            }
        int[][] cells = stand ? up : flat;
        // try each cell of the shape at the clicked spot, from the bottom up (top down on a ceiling)
        List<Integer> order = new ArrayList<>();
        for (int i = 0; i < cells.length; i++) order.add(i);
        int s = face == Direction.DOWN ? -1 : 1;
        order.sort((a, b) -> Integer.compare(cells[a][1] * s, cells[b][1] * s));
        for (int at : order) {
            BlockPos anchor = shift(c.getClickedPos(), cells[at], facing, -1);
            boolean fits = true;
            for (int i = 0; i < cells.length && fits; i++) {
                BlockPos q = shift(anchor, cells[i], facing, 1);
                fits = i == at || (c.getLevel().getBlockState(q).canBeReplaced() && c.getLevel().isInWorldBounds(q));
            }
            if (fits) {
                BlockState s2 = defaultBlockState().setValue(FACING, facing).setValue(part(), at);
                return stand ? s2.setValue(UPRIGHT, true) : s2;
            }
        }
        return null;
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, LivingEntity who, ItemStack stack) {
        if (who instanceof net.minecraft.world.entity.player.Player p && level instanceof ServerLevel s) Tech.earn(s, p, .1f, 1, 1);      // building pays a little, as in the game
        int[][] cells = cells(state);
        int at = state.getValue(part());
        if (at >= cells.length) return;
        BlockPos anchor = shift(pos, cells[at], state.getValue(FACING), -1);
        for (int i = 0; i < cells.length; i++)
            if (i != at) level.setBlock(shift(anchor, cells[i], state.getValue(FACING), 1), state.setValue(part(), i), 3);
    }

    @Override
    public void affectNeighborsAfterRemoval(BlockState state, ServerLevel level, BlockPos pos, boolean moved) {
        if (!stands(state)) { super.affectNeighborsAfterRemoval(state, level, pos, moved); return; }
        int[][] cells = cells(state);
        int at = state.getValue(part());
        if (at >= cells.length) return;
        BlockPos anchor = shift(pos, cells[at], state.getValue(FACING), -1);
        for (int i = 0; i < cells.length; i++) {
            BlockPos q = shift(anchor, cells[i], state.getValue(FACING), 1);
            if (i != at && level.getBlockState(q) == state.setValue(part(), i)) level.destroyBlock(q, i == 0);
        }
    }

    @Override
    public VoxelShape getShape(BlockState s, BlockGetter level, BlockPos pos, CollisionContext c) {
        int at = s.getValue(part());
        if (!stands(s) || at >= up.length) return super.getShape(s, level, pos, c);
        return upShapes[at][s.getValue(FACING).get2DDataValue()];
    }

    boolean tips() { return up != null; }

    int[][] cells(BlockState s) { return stands(s) ? up : flat; }

    private boolean stands(BlockState s) { return up != null && s.getValue(UPRIGHT); }

    static BlockPos shift(BlockPos p, int[] c, Direction f, int sign) {
        int[] t = spin(c[0], c[2], f);
        return p.offset(t[0] * sign, c[1] * sign, t[1] * sign);
    }

    /** Same turn the blockstate models use: south is unrotated. */
    private static int[] spin(int x, int z, Direction f) {
        return f == Direction.WEST ? new int[]{-z, x} : f == Direction.NORTH ? new int[]{-x, -z} : f == Direction.EAST ? new int[]{z, -x} : new int[]{x, z};
    }

    private static int[][] cells(String shape) {
        String[] parts = shape.split(";");
        int[][] r = new int[parts.length][];
        for (int i = 0; i < r.length; i++) r[i] = ints(parts[i].split(":", -1)[0]);
        return r;
    }

    static VoxelShape[][] shapes(String shape) {
        String[] parts = shape.split(";");
        VoxelShape[][] r = new VoxelShape[parts.length][4];
        for (int i = 0; i < r.length; i++)
            for (Direction f : Direction.Plane.HORIZONTAL) {
                VoxelShape v = Shapes.empty();
                for (String box : parts[i].split(":", -1)[1].split(" ")) {
                    if (box.isEmpty()) continue;
                    int[] b = ints(box), a = spin(b[0] - 8, b[2] - 8, f), z = spin(b[3] - 8, b[5] - 8, f);
                    v = Shapes.or(v, Block.box(Math.min(a[0], z[0]) + 8, b[1], Math.min(a[1], z[1]) + 8, Math.max(a[0], z[0]) + 8, b[4], Math.max(a[1], z[1]) + 8));
                }
                r[i][f.get2DDataValue()] = v;
            }
        return r;
    }

    private static int[] ints(String s) {
        String[] n = s.split(",");
        int[] r = new int[n.length];
        for (int i = 0; i < r.length; i++) r[i] = Integer.parseInt(n[i]);
        return r;
    }

    private static Map<String, String[]> load() {
        Map<String, String[]> m = new HashMap<>();
        try (var in = new BufferedReader(new InputStreamReader(TiltBlock.class.getResourceAsStream("/godeep_tilt.txt"), StandardCharsets.UTF_8))) {
            for (String line; (line = in.readLine()) != null; ) {
                String[] f = line.split("\\|");
                if (f.length == 3) m.put(f[0], new String[]{f[1], f[2]});
            }
        } catch (java.io.IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
        return m;
    }
}
