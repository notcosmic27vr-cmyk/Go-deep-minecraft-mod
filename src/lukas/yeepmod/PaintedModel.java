package lukas.yeepmod;

import java.awt.image.BufferedImage;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.Predicate;
import net.fabricmc.fabric.api.blockgetter.v2.FabricBlockGetter;
import net.fabricmc.fabric.api.client.model.loading.v1.ModelLoadingPlugin;
import net.fabricmc.fabric.api.client.model.loading.v1.wrapper.WrapperBlockStateModel;
import net.fabricmc.fabric.api.client.renderer.v1.Renderer;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.MutableMesh;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.MutableQuadView;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.QuadEmitter;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.QuadView;
import net.fabricmc.fabric.api.client.renderer.v1.model.FabricBlockStateModel;
import net.fabricmc.fabric.api.client.renderer.v1.sprite.FabricTextureAtlas;
import net.fabricmc.fabric.api.client.renderer.v1.sprite.SpriteFinder;
import net.fabricmc.fabric.api.util.TriState;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.block.BlockAndTintGetter;
import net.minecraft.client.renderer.block.dispatch.BlockStateModel;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.sprite.Material;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.Identifier;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.state.BlockState;

/** Draws a painted cell: borrows the real block's own picture, turns it, and swaps the painted colours. */
public class PaintedModel extends WrapperBlockStateModel {
    /** A picture's pixels, its average colour, and how many pixels across. */
    record Pixels(int[] rgb, int w, int h, int mean) {}
    private static final Map<Identifier, Pixels> PIXELS = new ConcurrentHashMap<>();
    private static final Map<BlockState, Integer> MAIN = new ConcurrentHashMap<>();
    /** Paint, taken apart once: chunks are drawn by several threads, so nothing in here may change after it is made. */
    private static final Map<String, Paint> PAINTS = new ConcurrentHashMap<>();
    private static final int MOST_PAINTS = 4096, TEXTURE = -1;

    /** from -> to, in the order written; main[i]: from is the block's own main colour. swap: the same as a map, or null if it depends on the block. all: the "*" colour, or null. */
    record Paint(int[] from, boolean[] main, int[] to, Map<Integer, Integer> swap, Integer all) {
        static Paint parse(String paint) {
            String[] parts = paint.split(",");
            int[] from = new int[parts.length], to = new int[parts.length];
            boolean[] main = new boolean[parts.length];
            boolean any = false;
            int n = 0;
            Integer all = null;
            for (String f : parts) {
                int i = f.indexOf('=');
                if (i < 0) continue;
                int c = Integer.parseInt(f.substring(i + 1), 16);
                String k = f.substring(0, i);
                if (k.equals("*")) { all = c; continue; }
                main[n] = k.equals("main");
                any |= main[n];
                if (!main[n]) from[n] = Integer.parseInt(k, 16);
                to[n++] = c;
            }
            Paint p = new Paint(java.util.Arrays.copyOf(from, n), main, java.util.Arrays.copyOf(to, n), null, all);
            return any ? p : new Paint(p.from, main, p.to, p.fill(0), all);
        }

        boolean needsMain() { return swap == null; }

        /** The colours to swap, filled in the order written. */
        Map<Integer, Integer> fill(int mainColour) {
            Map<Integer, Integer> m = new HashMap<>();
            for (int i = 0; i < to.length; i++) m.put(main[i] ? mainColour : from[i], to[i]);
            return m;
        }
    }

    private static Paint paint(String s) {
        Paint p = PAINTS.get(s);
        if (p == null) {
            p = Paint.parse(s);
            if (PAINTS.size() >= MOST_PAINTS) PAINTS.clear();
            PAINTS.put(s, p);
        }
        return p;
    }

    PaintedModel(BlockStateModel m) { super(m); }

    static void register() {
        ModelLoadingPlugin.register(c -> {
            PIXELS.clear();
            MAIN.clear();
            PAINTS.clear();
            c.modifyBlockModelAfterBake().register((m, x) -> x.state().getBlock() == Painted.block ? new PaintedModel(m) : m);
        });
    }

    private static BlockStateModel model(BlockState s) { return Minecraft.getInstance().getModelManager().getBlockStateModelSet().get(s); }

    @SuppressWarnings("unchecked")
    private static List<Painted.Piece> pieces(BlockAndTintGetter level, BlockPos pos) {
        return ((FabricBlockGetter) (Object) level).getBlockEntityRenderData(pos) instanceof List<?> l ? (List<Painted.Piece>) l : List.of();
    }

    @Override
    public void emitQuads(QuadEmitter e, BlockAndTintGetter level, BlockPos pos, BlockState state, RandomSource random, Predicate<Direction> cull) {
        SpriteFinder sprites = null;
        for (Painted.Piece p : pieces(level, pos)) {
            BlockState s = p.block();
            if (s.isAir()) continue;
            if (sprites == null) sprites = sprites();
            draw(e, p, s, level, pos, random, sprites, wrapped.particleMaterial().sprite());
        }
    }

    static SpriteFinder sprites() { return ((FabricTextureAtlas) (Object) Minecraft.getInstance().getAtlasManager().getAtlasOrThrow(net.minecraft.client.renderer.texture.TextureAtlas.LOCATION_BLOCKS)).spriteFinder(); }

    private static void draw(QuadEmitter e, Painted.Piece p, BlockState s, BlockAndTintGetter level, BlockPos pos, RandomSource random, SpriteFinder sprites, TextureAtlasSprite white) {
        int[] m = Painted.turn(p.turn());
        Paint paint = paint(p.paint());
        Map<Integer, Integer> swap = paint.needsMain() ? paint.fill(main(s, level, pos, sprites)) : paint.swap;
        Integer every = paint.all;
        e.pushTransform(q -> {
            for (int i = 0; i < 4; i++) {
                float x = q.x(i) - .5f, y = q.y(i) - .5f, z = q.z(i) - .5f;
                q.pos(i, m[0] * x + m[1] * y + m[2] * z + .5f + p.dx(), m[3] * x + m[4] * y + m[5] * z + .5f + p.dy(), m[6] * x + m[7] * y + m[8] * z + .5f + p.dz());
                if (q.hasNormal(i)) { float a = q.normalX(i), b = q.normalY(i), c = q.normalZ(i); q.normal(i, m[0] * a + m[1] * b + m[2] * c, m[3] * a + m[4] * b + m[5] * c, m[6] * a + m[7] * b + m[8] * c); }
            }
            q.cullFace(null).nominalFace(null);
            Smooth.fix(q);
            if (every != null || !swap.isEmpty()) recolour(q, sprites.find(q), white, swap, every);
            if (p.glow()) q.emissive(true).ambientOcclusion(TriState.FALSE);
            return true;
        });
        try { ((FabricBlockStateModel) (Object) model(s)).emitQuads(e, level, pos, s, random, d -> false); } finally { e.popTransform(); }
    }

    static void recolour(MutableQuadView q, TextureAtlasSprite sprite, TextureAtlasSprite white, Map<Integer, Integer> swap, Integer every) {
        int c = colour(q, sprite);
        Integer to = every;
        if (to == null) for (var s : swap.entrySet()) if (c == TEXTURE ? s.getKey() == TEXTURE : s.getKey() != TEXTURE && near(s.getKey(), c)) to = s.getValue();
        if (to == null) return;
        if (c == TEXTURE) {              // keep the pattern, change its colour
            int a = pixels(sprite).mean, r = 0xff;
            for (int k = 16; k >= 0; k -= 8) r = r << 8 | Math.min(255, (to >> k & 255) * 255 / Math.max(1, a >> k & 255));
            for (int i = 0; i < 4; i++) q.color(i, r);
        } else for (int i = 0; i < 4; i++) q.uv(i, white.getU(.5f), white.getV(.5f)).color(i, 0xff000000 | to);
    }

    private static boolean near(int a, int b) { return Math.abs((a >> 16 & 255) - (b >> 16 & 255)) < 6 && Math.abs((a >> 8 & 255) - (b >> 8 & 255)) < 6 && Math.abs((a & 255) - (b & 255)) < 6; }

    /** The plain colour of a face, or TEXTURE if it shows a pattern. */
    static int colour(QuadView q, TextureAtlasSprite sprite) {
        Pixels p = pixels(sprite);
        float u = 0, v = 0, lu = 9, hu = -9, lv = 9, hv = -9;
        for (int i = 0; i < 4; i++) {
            float a = (q.u(i) - sprite.getU0()) / (sprite.getU1() - sprite.getU0()), b = (q.v(i) - sprite.getV0()) / (sprite.getV1() - sprite.getV0());
            u += a / 4; v += b / 4; lu = Math.min(lu, a); hu = Math.max(hu, a); lv = Math.min(lv, b); hv = Math.max(hv, b);
        }
        int x = Math.clamp((int) (u * p.w), 0, p.w - 1), y = Math.clamp((int) (v * p.h), 0, p.h - 1), c = p.rgb[y * p.w + x] & 0xffffff;
        if ((hu - lu) * p.w < 1.5f && (hv - lv) * p.h < 1.5f) return c;       // painted from a single spot of the colour sheet
        return TEXTURE;
    }

    static Pixels pixels(TextureAtlasSprite s) {
        return PIXELS.computeIfAbsent(s.contents().name(), id -> {
            try (var in = Minecraft.getInstance().getResourceManager().open(id.withPath(n -> "textures/" + n + ".png"))) {
                return read(javax.imageio.ImageIO.read(in));
            } catch (Exception e) { return new Pixels(new int[]{0x808080}, 1, 1, 0x808080); }
        });
    }

    static Pixels read(BufferedImage i) {
        int w = i.getWidth(), h = i.getHeight();
        int[] rgb = i.getRGB(0, 0, w, h, null, 0, w);
        long[] t = new long[4];
        for (int c : rgb) if (c >>> 24 > 127) { t[0] += c >> 16 & 255; t[1] += c >> 8 & 255; t[2] += c & 255; t[3]++; }
        long n = Math.max(1, t[3]);
        return new Pixels(rgb, w, h, (int) (t[0] / n << 16 | t[1] / n << 8 | t[2] / n));
    }

    /** The colour a block shows most of. */
    private static int main(BlockState s, BlockAndTintGetter level, BlockPos pos, SpriteFinder sprites) {
        var part = ((ShapeBlock) s.getBlock()).part();
        return MAIN.computeIfAbsent(s.setValue(part, 0), k -> {
            Map<Integer, Double> area = new HashMap<>();
            int n = Math.min(Turner.cells(k).length, 64);
            for (int i = 0; i < n; i++) {
                MutableMesh m = Renderer.get().mutableMesh();
                ((FabricBlockStateModel) (Object) model(k.setValue(part, i))).emitQuads(m.emitter(), level, pos, k, RandomSource.create(0), d -> false);
                m.forEach(q -> area.merge(colour(q, sprites.find(q)), area(q), Double::sum));
            }
            return area.entrySet().stream().max(Map.Entry.comparingByValue()).map(Map.Entry::getKey).orElse(TEXTURE);
        });
    }

    private static double area(QuadView q) {
        double r = 0;
        for (int[] t : new int[][]{{0, 1, 2}, {0, 2, 3}}) {
            double ax = q.x(t[1]) - q.x(t[0]), ay = q.y(t[1]) - q.y(t[0]), az = q.z(t[1]) - q.z(t[0]), bx = q.x(t[2]) - q.x(t[0]), by = q.y(t[2]) - q.y(t[0]), bz = q.z(t[2]) - q.z(t[0]);
            r += Math.sqrt(Math.pow(ay * bz - az * by, 2) + Math.pow(az * bx - ax * bz, 2) + Math.pow(ax * by - ay * bx, 2)) / 2;
        }
        return r;
    }

    @Override
    public Material.Baked particleMaterial(BlockAndTintGetter level, BlockPos pos, BlockState state) {
        List<Painted.Piece> l = pieces(level, pos);
        return l.isEmpty() || l.get(0).block().isAir() ? wrapped.particleMaterial() : model(l.get(0).block()).particleMaterial();
    }

    @Override
    public int materialFlags(BlockAndTintGetter level, BlockPos pos, BlockState state, RandomSource random) {
        int f = 0;
        for (Painted.Piece p : pieces(level, pos)) if (!p.block().isAir()) f |= model(p.block()).materialFlags();
        return f;
    }

    @Override public Object createGeometryKey(BlockAndTintGetter level, BlockPos pos, BlockState state, RandomSource random) { return null; }
}
