package lukas.yeepmod;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Any of the mod's blocks, painted and turned any way: sideways, upside down, or a little off the grid. Each cell remembers
 * what it shows, so one kind of block covers every colour and direction, and two things can share a cell.
 */
public class Painted extends Block implements EntityBlock {
    static final IntegerProperty LIGHT = IntegerProperty.create("light", 0, 15), SOUND = IntegerProperty.create("sound", 0, 5);
    private static final SoundType[] SOUNDS = {GoDeepSounds.WOOD, GoDeepSounds.STONE, GoDeepSounds.METAL, GoDeepSounds.DIRT, GoDeepSounds.GRASS, GoDeepSounds.GLASS};
    static Painted block;
    static BlockEntityType<Entity> type;
    private static boolean clearing;

    /**
     * One thing shown in a cell. state: the block and which part of it. turn: 0-23, see {@link #turn}. x y z: how far this
     * cell is from the thing's first cell. dx dy dz: nudge off the grid. paint: "from=to" colours, comma separated; from can
     * be a colour in the block's picture, "main" (the colour it has most of) or "*" (everything).
     */
    record Piece(String state, int turn, int x, int y, int z, float dx, float dy, float dz, String paint, boolean glow) {
        static final Codec<Piece> CODEC = RecordCodecBuilder.create(i -> i.group(Codec.STRING.fieldOf("state").forGetter(Piece::state), Codec.INT.optionalFieldOf("turn", 0).forGetter(Piece::turn),
                Codec.INT.optionalFieldOf("x", 0).forGetter(Piece::x), Codec.INT.optionalFieldOf("y", 0).forGetter(Piece::y), Codec.INT.optionalFieldOf("z", 0).forGetter(Piece::z),
                Codec.FLOAT.optionalFieldOf("dx", 0f).forGetter(Piece::dx), Codec.FLOAT.optionalFieldOf("dy", 0f).forGetter(Piece::dy), Codec.FLOAT.optionalFieldOf("dz", 0f).forGetter(Piece::dz),
                Codec.STRING.optionalFieldOf("paint", "").forGetter(Piece::paint), Codec.BOOL.optionalFieldOf("glow", false).forGetter(Piece::glow)).apply(i, Piece::new));

        BlockState block() { return parse(state); }
        Piece painted(String p) { return new Piece(state, turn, x, y, z, dx, dy, dz, p, glow); }
    }

    private static final Map<String, BlockState> PARSED = new ConcurrentHashMap<>();
    static BlockState parse(String s) {
        return PARSED.computeIfAbsent(s, k -> {
            try { return BlockStateParser.parseForBlock(BuiltInRegistries.BLOCK, k, false).blockState(); }
            catch (com.mojang.brigadier.exceptions.CommandSyntaxException e) { return Blocks.AIR.defaultBlockState(); }
        });
    }

    // ---- turning: 6 ways up (0 up, 1 down, 2 north, 3 south, 4 west, 5 east) x 4 ways round (south, west, north, east)
    private static final int[][] TURNS = new int[24][];
    static {
        int[][] up = {{1, 0, 0, 0, 1, 0, 0, 0, 1}, {1, 0, 0, 0, -1, 0, 0, 0, -1}, {1, 0, 0, 0, 0, 1, 0, -1, 0}, {1, 0, 0, 0, 0, -1, 0, 1, 0}, {0, -1, 0, 1, 0, 0, 0, 0, 1}, {0, 1, 0, -1, 0, 0, 0, 0, 1}};
        int[][] round = {{1, 0, 0, 0, 1, 0, 0, 0, 1}, {0, 0, -1, 0, 1, 0, 1, 0, 0}, {-1, 0, 0, 0, 1, 0, 0, 0, -1}, {0, 0, 1, 0, 1, 0, -1, 0, 0}};
        for (int t = 0; t < 24; t++) {
            TURNS[t] = new int[9];
            for (int r = 0; r < 3; r++) for (int c = 0; c < 3; c++) for (int k = 0; k < 3; k++) TURNS[t][r * 3 + c] += up[t / 4][r * 3 + k] * round[t % 4][k * 3 + c];
        }
    }

    /** Rows of the turning matrix. */
    static int[] turn(int t) { return TURNS[t < 0 || t > 23 ? 0 : t]; }

    static BlockPos spin(int t, int x, int y, int z) {
        int[] m = turn(t);
        return new BlockPos(m[0] * x + m[1] * y + m[2] * z, m[3] * x + m[4] * y + m[5] * z, m[6] * x + m[7] * y + m[8] * z);
    }

    // ---- the block
    Painted(BlockBehaviour.Properties p) {
        super(p);
        registerDefaultState(defaultBlockState().setValue(LIGHT, 0).setValue(SOUND, 0));
    }

    static void register() {
        ResourceKey<Block> key = ResourceKey.create(Registries.BLOCK, YeepMod.id("painted"));
        block = Registry.register(BuiltInRegistries.BLOCK, key, new Painted(BlockBehaviour.Properties.of().strength(1.5f).noOcclusion().dynamicShape().noLootTable().lightLevel(s -> s.getValue(LIGHT)).setId(key)));
        type = Registry.register(BuiltInRegistries.BLOCK_ENTITY_TYPE, YeepMod.id("painted"), new BlockEntityType<>(Entity::new, Set.of(block)));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> b) { b.add(LIGHT, SOUND); }
    @Override protected SoundType getSoundType(BlockState s) { return SOUNDS[s.getValue(SOUND)]; }
    @Override public BlockEntity newBlockEntity(BlockPos pos, BlockState s) { return new Entity(pos, s); }

    @Override
    protected VoxelShape getShape(BlockState s, BlockGetter level, BlockPos pos, CollisionContext c) {
        return level.getBlockEntity(pos) instanceof Entity e ? e.shape(false) : Shapes.block();
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState s, BlockGetter level, BlockPos pos, CollisionContext c) {
        return level.getBlockEntity(pos) instanceof Entity e ? e.shape(true) : Shapes.empty();
    }

    @Override protected boolean propagatesSkylightDown(BlockState s) { return true; }
    @Override protected int getLightDampening(BlockState s) { return 0; }

    @Override
    protected ItemStack getCloneItemStack(LevelReader level, BlockPos pos, BlockState s, boolean data) {
        return level.getBlockEntity(pos) instanceof Entity e && !e.pieces.isEmpty() ? new ItemStack(e.pieces.get(0).block().getBlock()) : ItemStack.EMPTY;
    }

    @Override
    public void playerDestroy(ServerLevel level, ServerPlayer player, BlockPos pos, BlockState s, BlockEntity be, ItemStack tool) {
        super.playerDestroy(level, player, pos, s, be, tool);
        if (be instanceof Entity e) for (Piece p : e.pieces) popResource(level, pos, new ItemStack(p.block().getBlock()));
    }

    static VoxelShape shape(Piece p, boolean solid) {
        BlockState s = p.block();
        VoxelShape v = solid ? s.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO) : s.getShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO), r = Shapes.empty();
        int[] m = turn(p.turn);
        for (AABB b : v.toAabbs()) {
            double[] a = {b.minX - .5, b.minY - .5, b.minZ - .5}, z = {b.maxX - .5, b.maxY - .5, b.maxZ - .5}, o = {.5 + p.dx, .5 + p.dy, .5 + p.dz}, lo = new double[3], hi = new double[3];
            for (int i = 0; i < 3; i++) {
                double u = 0, w = 0;
                for (int k = 0; k < 3; k++) { u += m[i * 3 + k] * a[k]; w += m[i * 3 + k] * z[k]; }
                lo[i] = Math.min(u, w) + o[i];
                hi[i] = Math.max(u, w) + o[i];
            }
            r = Shapes.or(r, Shapes.box(lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]));
        }
        return r;
    }

    // ---- what a cell holds
    public static class Entity extends BlockEntity implements net.fabricmc.fabric.api.blockgetter.v2.RenderDataBlockEntity {
        List<Piece> pieces = List.of();
        private VoxelShape look, solid;

        public Entity(BlockPos pos, BlockState s) { super(type, pos, s); }

        VoxelShape shape(boolean hard) {
            if (look == null) {
                VoxelShape a = Shapes.empty(), b = Shapes.empty();
                for (Piece p : pieces) { a = Shapes.or(a, Painted.shape(p, false)); b = Shapes.or(b, Painted.shape(p, true)); }
                solid = b;
                look = a.isEmpty() ? Block.box(4, 4, 4, 12, 12, 12) : a;
            }
            return hard ? solid : look;
        }

        void set(List<Piece> p) {
            pieces = List.copyOf(p);
            look = null;
            setChanged();
            if (level != null) level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), 2);
        }

        @Override
        protected void loadAdditional(ValueInput in) {
            super.loadAdditional(in);
            pieces = in.read("pieces", Piece.CODEC.listOf()).map(List::copyOf).orElse(List.of());
            look = null;
            if (level != null) level.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), level.isClientSide() ? 8 : 2);
        }

        @Override
        protected void saveAdditional(ValueOutput out) {
            super.saveAdditional(out);
            out.store("pieces", Piece.CODEC.listOf(), pieces);
        }

        @Override public Packet<ClientGamePacketListener> getUpdatePacket() { return ClientboundBlockEntityDataPacket.create(this); }
        @Override public CompoundTag getUpdateTag(HolderLookup.Provider p) { return saveCustomOnly(p); }
        @Override public Object getRenderData() { return pieces; }

        /** Break one cell and everything that was in it goes, wherever its other cells are. */
        @Override
        public void preRemoveSideEffects(BlockPos pos, BlockState s) {
            super.preRemoveSideEffects(pos, s);
            if (clearing || level == null || level.isClientSide()) return;
            clearing = true;
            try { for (Piece p : pieces) clear(level, pos, p, pos); } finally { clearing = false; }
        }
    }

    /** Every cell of the thing this piece belongs to. */
    static List<BlockPos> cells(BlockPos pos, Piece p) {
        BlockPos anchor = pos.offset(-p.x, -p.y, -p.z);
        List<BlockPos> r = new ArrayList<>();
        for (int[] c : Turner.cells(p.block())) r.add(anchor.offset(spin(p.turn, c[0], c[1], c[2])));
        return r;
    }

    private static void clear(Level level, BlockPos pos, Piece p, BlockPos except) {
        BlockPos anchor = pos.offset(-p.x, -p.y, -p.z);
        for (BlockPos q : cells(pos, p)) {
            if (q.equals(except) || !level.isLoaded(q) || !(level.getBlockEntity(q) instanceof Entity e)) continue;
            List<Piece> left = new ArrayList<>(e.pieces);
            left.removeIf(o -> o.turn == p.turn && o.block().getBlock() == p.block().getBlock() && q.offset(-o.x, -o.y, -o.z).equals(anchor));
            if (left.isEmpty()) level.setBlock(q, Blocks.AIR.defaultBlockState(), 3);
            else if (left.size() != e.pieces.size()) e.set(left);
        }
    }

    /** Puts a whole thing down with its first cell at anchor. mine: cells that may be overwritten. False if there's no room. */
    static boolean put(Level level, BlockPos anchor, BlockState look, int turn, float[] nudge, String paint, boolean glow, Set<BlockPos> mine) {
        ShapeBlock b = (ShapeBlock) look.getBlock();
        BlockState s = look.setValue(ShapeBlock.FACING, Direction.SOUTH).setValue(b.part(), 0);
        int[][] cells = Turner.cells(s);
        BlockPos[] at = new BlockPos[cells.length];
        for (int i = 0; i < at.length; i++) {
            at[i] = anchor.offset(spin(turn, cells[i][0], cells[i][1], cells[i][2]));
            if (!mine.contains(at[i]) && !(level.isInWorldBounds(at[i]) && level.getBlockState(at[i]).canBeReplaced())) return false;
        }
        clearing = true;
        try { for (BlockPos q : mine) level.setBlock(q, Blocks.AIR.defaultBlockState(), 2 | 16); } finally { clearing = false; }
        int sound = java.util.Arrays.asList(SOUNDS).indexOf(s.getSoundType());
        BlockState mineNow = block.defaultBlockState().setValue(LIGHT, glow ? 12 : s.getLightEmission()).setValue(SOUND, Math.max(0, sound));
        for (int i = 0; i < at.length; i++) {
            level.setBlock(at[i], mineNow, 2 | 16);
            if (level.getBlockEntity(at[i]) instanceof Entity e)
                e.set(List.of(new Piece(BlockStateParser.serialize(s.setValue(b.part(), i)), turn, at[i].getX() - anchor.getX(), at[i].getY() - anchor.getY(), at[i].getZ() - anchor.getZ(), nudge[0], nudge[1], nudge[2], paint, glow)));
        }
        return true;
    }

    /** Things that only stand there. Chests, machines and doors would stop working, so those can't be painted. */
    static boolean plain(BlockState s) {
        Block b = s.getBlock();
        Class<?> c = b.getClass();
        return b != null && (c == TiltBlock.class || c == ShapeBlock.class || c == BigShapeBlock.class || c == SizedBlock.class && !((SizedBlock) b).isDoor())
                && !Crates.handles(b) && Machine.kind(b) < 0 && !WORKS.contains(BuiltInRegistries.BLOCK.getKey(b).getPath()) && !Crates.id(b).equals("research_tree");
    }

    /** Plain shapes that still do something when used. */
    static final Set<String> WORKS = Set.of("marshmallow_basket", "skewer_basket");

    /** Paints what's at pos. whole: every colour of it, not just the main one. */
    static boolean paint(Level level, BlockPos pos, int rgb, boolean whole) {
        BlockState s = level.getBlockState(pos);
        String to = String.format("%06x", rgb & 0xffffff), paint = (whole ? "*=" : "main=") + to;
        if (level.getBlockEntity(pos) instanceof Entity e) {
            for (Piece p : e.pieces) {
                BlockPos anchor = pos.offset(-p.x, -p.y, -p.z);
                for (BlockPos q : cells(pos, p)) if (level.getBlockEntity(q) instanceof Entity o) {
                    List<Piece> l = new ArrayList<>();
                    for (Piece z : o.pieces) l.add(z.turn == p.turn && z.block().getBlock() == p.block().getBlock() && q.offset(-z.x, -z.y, -z.z).equals(anchor) ? z.painted(paint) : z);
                    o.set(l);
                }
            }
            return true;
        }
        return plain(s) && convert(level, pos, s, s.getValue(ShapeBlock.FACING).get2DDataValue(), paint);
    }

    private static boolean convert(Level level, BlockPos pos, BlockState s, int turn, String paint) {
        int[][] cells = Turner.cells(s);
        IntegerProperty part = ((ShapeBlock) s.getBlock()).part();
        int at = s.getValue(part);
        if (at >= cells.length) return false;
        BlockPos anchor = TiltBlock.shift(pos, cells[at], s.getValue(ShapeBlock.FACING), -1).immutable();
        Set<BlockPos> mine = new HashSet<>();
        for (int i = 0; i < cells.length; i++) {
            BlockPos q = TiltBlock.shift(anchor, cells[i], s.getValue(ShapeBlock.FACING), 1).immutable();
            if (level.getBlockState(q) == s.setValue(part, i)) mine.add(q);
        }
        return put(level, anchor, s, turn, new float[3], paint, false, mine);
    }

    /** Debug stick on something painted: next way round, or with tip the next way up. */
    static boolean turn(Level level, BlockPos pos, boolean tip) {
        if (!(level.getBlockEntity(pos) instanceof Entity e) || e.pieces.size() != 1) return false;
        Piece p = e.pieces.get(0);
        Set<BlockPos> mine = new HashSet<>();
        for (BlockPos q : cells(pos, p)) if (level.getBlockEntity(q) instanceof Entity o && o.pieces.size() == 1) mine.add(q.immutable());
        BlockPos anchor = pos.offset(-p.x, -p.y, -p.z);
        int t = p.turn;
        for (int i = 0; i < (tip ? 5 : 3); i++) {
            t = tip ? (t + 4) % 24 : t / 4 * 4 + (t + 1) % 4;
            if (tip && t < 4 && p.paint.isEmpty() && !p.glow && p.dx == 0 && p.dy == 0 && p.dz == 0 && restore(level, anchor, p.block(), t, mine)) return true;
            if (put(level, anchor, p.block(), t, new float[]{p.dx, p.dy, p.dz}, p.paint, p.glow, mine)) return true;
        }
        return false;
    }

    /** Right way up again and never painted: back to the ordinary block, lying flat. */
    private static boolean restore(Level level, BlockPos anchor, BlockState look, int round, Set<BlockPos> mine) {
        Direction f = Direction.from2DDataValue(round);
        BlockState s = look.setValue(ShapeBlock.FACING, f);
        if (s.hasProperty(TiltBlock.UPRIGHT)) s = s.setValue(TiltBlock.UPRIGHT, false);
        IntegerProperty part = ((ShapeBlock) s.getBlock()).part();
        int[][] cells = Turner.cells(s);
        for (int[] c : cells) {
            BlockPos q = TiltBlock.shift(anchor, c, f, 1);
            if (!mine.contains(q) && !(level.isInWorldBounds(q) && level.getBlockState(q).canBeReplaced())) return false;
        }
        clearing = true;
        try { for (BlockPos q : mine) level.setBlock(q, Blocks.AIR.defaultBlockState(), 2 | 16); } finally { clearing = false; }
        for (int i = 0; i < cells.length; i++) level.setBlock(TiltBlock.shift(anchor, cells[i], f, 1), s.setValue(part, i), 2 | 16);
        return true;
    }

    /** Debug stick, sneaking, on an ordinary block that has nowhere further to tip: from here on it can go any way up. */
    static boolean tip(Level level, BlockPos pos) {
        BlockState s = level.getBlockState(pos);
        if (!plain(s)) return false;
        for (int up = 1; up < 6; up++) if (convert(level, pos, s, up * 4 + s.getValue(ShapeBlock.FACING).get2DDataValue(), "")) return true;
        return false;
    }
}
