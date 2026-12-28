package lukas.yeepmod;

import it.unimi.dsi.fastutil.longs.LongIterator;
import it.unimi.dsi.fastutil.longs.LongOpenHashSet;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientChunkEvents;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.particle.v1.ParticleProviderRegistry;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.SingleQuadParticle;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.core.BlockPos;
import net.minecraft.core.SectionPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.chunk.LevelChunkSection;
import net.minecraft.world.phys.Vec3;

/** Draws Go Deep's fire with the numbers of its own particle systems (0.1.7): one game metre is two blocks. */
final class FlameView {
    private static final double TICK = .05, METRE = 2;
    private static final double[] RATE = {24, 10, 4, 12, 10};
    // per layer: seconds it lives, upward pull (m/s2), spin (rad/s), start radius (m), size for the furnace and for the campfire (m, from and to)
    private static final double[] LIFE = {.4, 1, 1, 1.75, 1.82}, PULL = {3.192, 2.1, 2.1, 1.4, 1.05}, SPIN = {1.745, 3.491, 3.491, 3.491, 3.491}, RADIUS = {.08, .14, .14, .29, .33};
    private static final double[][] SMALL = {{.02, .02}, {.05, .05}, {.2, .2}, {.02, .02}, {.01, .05}}, LARGE = {{.05, .05}, {.1, .1}, {.15, .15}, {.02, .02}, {.03, .06}};
    // size over life: time, value, slope in, slope out
    private static final float[][][] SIZE = {
        {{0, 0, 3.72f}, {.532f, 1, -.63f}, {1, 0, -.07f}},
        {{0, .425f, 1.96f}, {.536f, 1, -.91f}, {1, .545f, -.21f}},
        {{0, .425f, 1.96f}, {.536f, 1, -.91f}, {1, .529f, -.21f}},
        {{0, .201f, 1.96f}, {.526f, 1, -.61f}, {1, 0, -.21f}},
        {{0, 0, -.11f}, {.568f, 1, .11f}, {1, 0, -.21f}},
        {{.5f, 1, 0}, {1, 0, -4.02f}}};
    private static final LongOpenHashSet FIRES = new LongOpenHashSet();
    private static ClientLevel in;

    static void register() {
        for (int i = 0; i < Flames.FURNACE; i++) {
            int kind = i;
            ParticleProviderRegistry.getInstance().register(Flames.TYPES[i], sprites -> (o, level, x, y, z, big, b, c, r) -> new Bit(level, x, y, z, kind, big > 0, sprites.first()));
        }
        // one packet from the server, a whole puff of furnace fire here
        ParticleProviderRegistry.getInstance().register(Flames.TYPES[Flames.FURNACE], sprites -> (o, level, x, y, z, a, b, c, r) -> { burn(level, x, y, z, false, 2, r); return null; });
        Flames.seen = (p, s) -> { if (s.getBlock() instanceof FlameBlock && s.getValue(ShapeBlock.PART) == 0) FIRES.add(p.asLong()); };
        ClientChunkEvents.CHUNK_LOAD.register(FlameView::scan);
        ClientTickEvents.END_LEVEL_TICK.register(FlameView::tick);
    }

    private static void scan(ClientLevel level, LevelChunk chunk) {
        if (level != in) { FIRES.clear(); in = level; }
        LevelChunkSection[] all = chunk.getSections();
        for (int i = 0; i < all.length; i++) {
            if (all[i].hasOnlyAir() || !all[i].maybeHas(s -> s.getBlock() instanceof FlameBlock)) continue;
            int x0 = chunk.getPos().getMinBlockX(), y0 = SectionPos.sectionToBlockCoord(chunk.getSectionYFromSectionIndex(i)), z0 = chunk.getPos().getMinBlockZ();
            for (int k = 0; k < 4096; k++) {
                BlockState s = all[i].getBlockState(k & 15, k >> 8, k >> 4 & 15);
                if (s.getBlock() instanceof FlameBlock) Flames.seen.accept(new BlockPos(x0 + (k & 15), y0 + (k >> 8), z0 + (k >> 4 & 15)), s);
            }
        }
    }

    private static void tick(ClientLevel level) {
        if (level != in) { FIRES.clear(); in = level; }
        if (FIRES.isEmpty() || Minecraft.getInstance().isPaused()) return;
        Vec3 eye = Minecraft.getInstance().gameRenderer.mainCamera().position();
        RandomSource r = level.getRandom();
        for (LongIterator it = FIRES.iterator(); it.hasNext(); ) {
            BlockPos p = BlockPos.of(it.nextLong());
            if (!level.hasChunkAt(p)) { it.remove(); continue; }
            if (eye.distanceToSqr(p.getX(), p.getY(), p.getZ()) > 34 * 34) continue;
            BlockState s = level.getBlockState(p);
            if (!(s.getBlock() instanceof FlameBlock f) || s.getValue(ShapeBlock.PART) != 0) { it.remove(); continue; }
            Vec3 at = f.flame(s, p);
            if (f.big) burn(level, at.x, at.y, at.z, true, 1, r);
            else if (r.nextInt(2) == 0) level.addParticle(Flames.TYPES[Flames.TORCH], at.x + (r.nextDouble() - .5) * .25, at.y + (r.nextDouble() - .5) * .25, at.z + (r.nextDouble() - .5) * .25, 0, 0, 0);
        }
    }

    /** As many bits of each layer as the game makes in this many ticks. The furnace flame has no glow layer. */
    static void burn(ClientLevel level, double x, double y, double z, boolean big, int ticks, RandomSource r) {
        for (int k = 0; k < RATE.length; k++) {
            if (k == Flames.GLOW && !big) continue;
            double n = RATE[k] * ticks * TICK, reach = RADIUS[k] * METRE * (big ? 2 : 1);
            for (int i = (int) n + (r.nextDouble() < n % 1 ? 1 : 0); i > 0; i--) {
                double a, b, c;
                do { a = r.nextDouble() * 2 - 1; b = r.nextDouble() * 2 - 1; c = r.nextDouble() * 2 - 1; } while (a * a + b * b + c * c > 1);
                level.addParticle(Flames.TYPES[k], x + a * reach, y + b * reach, z + c * reach, big ? 1 : 0, 0, 0);
            }
        }
    }

    static float curve(float[][] k, float t) {
        if (t <= k[0][0]) return k[0][1];
        for (int i = 1; i < k.length; i++) {
            if (t > k[i][0]) continue;
            float w = k[i][0] - k[i - 1][0], u = (t - k[i - 1][0]) / w, u2 = u * u, u3 = u2 * u;
            return Math.max(0, (2 * u3 - 3 * u2 + 1) * k[i - 1][1] + (u3 - 2 * u2 + u) * w * k[i - 1][2] + (3 * u2 - 2 * u3) * k[i][1] + (u3 - u2) * w * k[i][2]);
        }
        return k[k.length - 1][1];
    }

    /** Colour and see-through of a layer at a point in its life. warm: 0 to 1, embers start anywhere from yellow to white. */
    static float[] colour(int kind, float t, float warm) {
        return switch (kind) {
            case Flames.CORE -> new float[]{1, .899f, .288f, 1};
            // the game adds overlapping cubes up, so the crowded bottom of the flame is yellower than one cube
            case Flames.STREAM -> new float[]{1, .331f * (1 + .9f * Math.max(0, 1 - 2 * t)), 0, t < .517f ? 1 : (1 - t) / .483f};
            case Flames.GLOW -> new float[]{1, .331f, 0, .098f * (t < .073f ? t / .073f : t < .509f ? 1 : (1 - t) / .491f)};
            case Flames.EMBER -> {
                float[] c = t < .49f ? mix(1, 1, 1, 1, .8f, 0, t / .49f) : mix(1, .8f, 0, .792f, .321f, .056f, (t - .49f) / .51f);
                yield new float[]{c[0], c[1] * (.954f + .046f * warm), c[2] * (.439f + .561f * warm), 1};
            }
            case Flames.SMOKE -> new float[]{.208f, .208f, .208f, 1};
            default -> t < .291f ? mix(1, 1, 1, 1, .893f, .59f, t / .291f) : mix(1, .893f, .59f, 1, .077f, 0, (t - .291f) / .709f);
        };
    }

    private static float[] mix(float a, float b, float c, float x, float y, float z, float t) {
        return new float[]{a + (x - a) * t, b + (y - b) * t, c + (z - c) * t, 1};
    }

    private static final class Bit extends SingleQuadParticle {
        private final int kind;
        private final float size, spin, warm;
        private final double sway;

        Bit(ClientLevel level, double x, double y, double z, int kind, boolean big, TextureAtlasSprite sprite) {
            super(level, x, y, z, sprite);
            this.kind = kind;
            hasPhysics = false;
            xd = yd = zd = 0;
            warm = random.nextFloat();
            sway = random.nextDouble() - .5;
            if (kind == Flames.TORCH) {
                lifetime = 12 + random.nextInt(9);
                size = .035f + .025f * random.nextFloat();
                spin = 0;
                yd = .1375 * METRE * TICK;
            } else {
                lifetime = (int) Math.round(LIFE[kind] / TICK);
                double[] s = (big ? LARGE : SMALL)[kind];
                // the game's cube is 2 across at size 1, embers are flat squares 1 across
                size = (float) ((s[0] + (s[1] - s[0]) * random.nextDouble()) * (big ? 2 : 1) * METRE * (kind == Flames.EMBER ? .5 : 1));
                spin = (float) ((random.nextDouble() * 2 - 1) * SPIN[kind] * TICK);
            }
            roll = oRoll = random.nextFloat() * 6.2832f;
            look();
        }

        private void look() {
            float[] c = colour(kind, (float) age / lifetime, warm);
            setColor(c[0], c[1], c[2]);
            setAlpha(c[3]);
        }

        @Override
        public void tick() {
            xo = x; yo = y; zo = z; oRoll = roll;
            if (age++ >= lifetime) { remove(); return; }
            roll += spin;
            if (kind != Flames.TORCH) {
                yd += PULL[kind] * METRE * TICK * TICK;
                yd -= yd * .5 * TICK;
            }
            double push = kind == Flames.EMBER ? sway * METRE * TICK : 0;
            setPos(x + xd + push * Math.sin(age * .36 + warm * 6), y + yd, z + zd + push * Math.cos(age * .36 + warm * 6));
            look();
        }

        @Override public float getQuadSize(float part) { return size * curve(SIZE[kind], Math.min(1, (age + part) / lifetime)); }
        @Override protected int getLightCoords(float part) { return kind == Flames.SMOKE ? super.getLightCoords(part) : 0xF000F0; }
        @Override protected Layer getLayer() { return kind == Flames.STREAM || kind == Flames.GLOW ? Layer.TRANSLUCENT : Layer.OPAQUE; }
    }

    private FlameView() {}
}
