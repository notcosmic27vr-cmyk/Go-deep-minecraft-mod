package lukas.yeepmod;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.SectionPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.FloatTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.entity.Display;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.LevelChunkSection;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Zipline anchors, joined by rope. As in Go Deep: each one takes two ropes and reaches 16 metres (32 blocks).
 * A new anchor ties itself to the nearest one with a free end; clicking two anchors joins or parts them by hand.
 */
public class Rope extends TiltBlock {
    static final int REACH = 32;
    private static final double TIE = 1.87;                       // where the rope is wound round the post
    private static final Map<UUID, BlockPos> FIRST = new HashMap<>();

    public Rope(BlockBehaviour.Properties p, String shape) { super(p, shape); }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState s, LivingEntity who, ItemStack stack) {
        super.setPlacedBy(level, pos, s, who, stack);
        if (!(level instanceof ServerLevel w)) return;
        BlockPos me = base(pos, s), best = null;
        for (BlockPos q : anchors(w, me))
            if (!q.equals(me) && dist(q, me) <= REACH && (best == null || dist(q, me) < dist(best, me)) && ropes(w, q).size() < 2) best = q;
        if (best != null) tie(w, best, me);
    }

    @Override
    public void affectNeighborsAfterRemoval(BlockState s, ServerLevel level, BlockPos pos, boolean moved) {
        for (Display.BlockDisplay r : ropes(level, base(pos, s))) r.discard();
        super.affectNeighborsAfterRemoval(s, level, pos, moved);
    }

    void click(ServerLevel level, BlockPos pos, BlockState s, Player p) {
        BlockPos b = base(pos, s), a = FIRST.remove(p.getUUID());
        if (a == null || a.equals(b) || !(level.getBlockState(a).getBlock() instanceof Rope)) {
            if (b.equals(a)) { p.sendOverlayMessage(Component.literal("Let go of the rope")); return; }
            FIRST.put(p.getUUID(), b);
            p.sendOverlayMessage(Component.literal("Now click another anchor to tie or untie a rope"));
            return;
        }
        for (Display.BlockDisplay r : ropes(level, a)) if (r.entityTags().contains(tag(b))) {
            r.discard();
            p.sendOverlayMessage(Component.literal("Untied"));
            return;
        }
        if (dist(a, b) > REACH) p.sendOverlayMessage(Component.literal("Too far: ropes reach " + REACH + " blocks"));
        else if (ropes(level, a).size() > 1 || ropes(level, b).size() > 1) p.sendOverlayMessage(Component.literal("An anchor only takes two ropes"));
        else { tie(level, a, b); p.sendOverlayMessage(Component.literal("Tied")); }
    }

    private BlockPos base(BlockPos pos, BlockState s) {
        int[][] c = cells(s);
        return shift(pos, c[Math.min(c.length - 1, s.getValue(part()))], s.getValue(FACING), -1).immutable();
    }

    private static double dist(BlockPos a, BlockPos b) { return Math.sqrt(a.distSqr(b)); }

    private static String tag(BlockPos p) { return "rope_" + p.getX() + "_" + p.getY() + "_" + p.getZ(); }

    static List<Display.BlockDisplay> ropes(ServerLevel level, BlockPos p) {
        String t = tag(p);
        return level.getEntitiesOfClass(Display.BlockDisplay.class, new AABB(p).inflate(REACH + 4), e -> !e.isRemoved() && e.entityTags().contains(t));
    }

    /** Every anchor near here. Chunk sections know which blocks they hold, so nearly all can be skipped. */
    private List<BlockPos> anchors(ServerLevel level, BlockPos me) {
        List<BlockPos> out = new ArrayList<>();
        for (int cx = SectionPos.blockToSectionCoord(me.getX() - REACH); cx <= SectionPos.blockToSectionCoord(me.getX() + REACH); cx++)
            for (int cz = SectionPos.blockToSectionCoord(me.getZ() - REACH); cz <= SectionPos.blockToSectionCoord(me.getZ() + REACH); cz++) {
                LevelChunk chunk = level.getChunkSource().getChunkNow(cx, cz);
                if (chunk == null) continue;
                for (int i = 0; i < chunk.getSectionsCount(); i++) {
                    int y0 = SectionPos.sectionToBlockCoord(chunk.getSectionYFromSectionIndex(i));
                    if (y0 > me.getY() + REACH || y0 + 15 < me.getY() - REACH) continue;
                    LevelChunkSection sec = chunk.getSection(i);
                    if (sec.hasOnlyAir() || !sec.maybeHas(s -> s.getBlock() == this)) continue;
                    for (int k = 0; k < 4096; k++) {
                        BlockState s = sec.getBlockState(k & 15, k >> 8, k >> 4 & 15);
                        if (s.getBlock() == this && s.getValue(part()) == 0) out.add(new BlockPos((cx << 4) + (k & 15), y0 + (k >> 8), (cz << 4) + (k >> 4 & 15)));
                    }
                }
            }
        return out;
    }

    /** Where a rope is wound on: near the top of the post, or its end when the post lies down. */
    private Vec3 end(ServerLevel level, BlockPos p) {
        BlockState s = level.getBlockState(p);
        int[][] c = s.getBlock() == this ? cells(s) : new int[][]{{0, 0, 0}, {0, 1, 0}};
        Vec3 d = Vec3.atLowerCornerOf(shift(BlockPos.ZERO, c[c.length - 1], s.getBlock() == this ? s.getValue(FACING) : net.minecraft.core.Direction.SOUTH, 1));
        return Vec3.atCenterOf(p).add(d.scale(TIE - .5));
    }

    private void tie(ServerLevel level, BlockPos a, BlockPos b) {
        Vec3 from = end(level, a), to = end(level, b);
        Display.BlockDisplay e = new Display.BlockDisplay(EntityTypes.BLOCK_DISPLAY, level);
        e.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), data(from, to)));
        e.setPos(from);
        e.addTag("godeep_rope");
        e.addTag(tag(a));
        e.addTag(tag(b));
        level.addFreshEntity(e);
        level.playSound(null, b, GoDeepSounds.ZIPLINE, SoundSource.BLOCKS, .8f, 1f);
    }

    /** The cord as the running version of the game writes block states. */
    private static net.minecraft.nbt.Tag cord() {
        BlockState s = BuiltInRegistries.BLOCK.getValue(YeepMod.id("gd_zipline_cord")).defaultBlockState();
        return BlockState.CODEC.encodeStart(net.minecraft.nbt.NbtOps.INSTANCE, s).getOrThrow();
    }

    /** Ropes tied with 1.17 to 1.21.1 on Minecraft 26.3 were saved as air. Puts the cord back when they load. */
    static void repair(net.minecraft.world.entity.Entity e, ServerLevel level) {
        if (!(e instanceof Display.BlockDisplay d) || !d.entityTags().contains("godeep_rope")) return;
        var out = net.minecraft.world.level.storage.TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
        d.saveWithoutId(out);
        CompoundTag t = out.buildResult();
        if (cord().equals(t.get("block_state"))) return;
        t.put("block_state", cord());
        d.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), t));
    }

    /** The cord block runs along x and is one block long: stretch it to the length and turn it to point the right way. */
    static CompoundTag data(Vec3 from, Vec3 to) {
        Vec3 x = to.subtract(from), dir = x.normalize();
        Vec3 z = Math.abs(dir.y) > .99 ? new Vec3(0, 0, 1) : dir.cross(new Vec3(0, 1, 0)).normalize(), y = z.cross(dir).normalize();
        z = dir.cross(y);
        double[] m = {x.x, y.x, z.x, -(y.x + z.x) / 2, x.y, y.y, z.y, -(y.y + z.y) / 2, x.z, y.z, z.z, -(y.z + z.z) / 2, 0, 0, 0, 1};
        ListTag l = new ListTag();
        for (double v : m) l.add(FloatTag.valueOf((float) v));
        CompoundTag t = new CompoundTag();
        t.put("block_state", cord());
        t.put("transformation", l);
        t.putFloat("view_range", 8);
        return t;
    }
}
