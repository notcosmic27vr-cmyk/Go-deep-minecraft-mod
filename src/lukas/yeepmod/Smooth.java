package lukas.yeepmod;

import net.fabricmc.fabric.api.client.renderer.v1.mesh.MeshView;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.MutableQuadView;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.QuadEmitter;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.QuadView;
import net.minecraft.core.Direction;

/**
 * Soft shadows only come out right when a face that fills its whole block lists its corners in Minecraft's own order.
 * Ours come from game models in any order, often as two triangles, which gave jagged dark wedges along walls and kerbs.
 */
final class Smooth {
    private static final float E = .002f;
    /** Corners of each face (down, up, north, south, west, east), as Minecraft orders them: x, y, z are 0 or 1. */
    private static final int[][][] CORNERS = {
        {{0, 0, 1}, {0, 0, 0}, {1, 0, 0}, {1, 0, 1}}, {{0, 1, 0}, {0, 1, 1}, {1, 1, 1}, {1, 1, 0}},
        {{1, 1, 0}, {1, 0, 0}, {0, 0, 0}, {0, 1, 0}}, {{0, 1, 1}, {0, 0, 1}, {1, 0, 1}, {1, 1, 1}},
        {{0, 1, 0}, {0, 0, 0}, {0, 0, 1}, {0, 1, 1}}, {{1, 1, 1}, {1, 0, 1}, {1, 0, 0}, {1, 1, 0}}};

    private static final Direction[] SIDES = Direction.values();

    /** Which corner of a full block face this is (0-3), or -1 if it isn't one. */
    static int corner(Direction f, float x, float y, float z) {
        int[][] all = CORNERS[f.ordinal()];
        int skip = f.getAxis().ordinal();
        for (int i = 0; i < 4; i++) {
            int[] c = all[i];
            if ((skip == 0 || Math.abs(x - c[0]) < E) && (skip == 1 || Math.abs(y - c[1]) < E) && (skip == 2 || Math.abs(z - c[2]) < E)) return i;
        }
        return -1;
    }

    static Direction face(QuadView q) {
        var n = q.faceNormal();
        float x = n.x(), y = n.y(), z = n.z();
        for (Direction d : SIDES) if (x * d.getStepX() + y * d.getStepY() + z * d.getStepZ() > .9995f) return d;
        return null;
    }

    /** Finds the triangle pairs of one mesh that make up a full face. Quads go by their number in the mesh. */
    private static final class Halves {
        private final int n;
        /** The quad each one is drawn with, or -1. All of these stay null until the first half turns up: most meshes have none. */
        private int[] mate;
        /** The corner a half is missing, and where its x, y, z, u, v per corner start in points. */
        private int[] gap, start;
        private float[] points;
        private int used, at;
        /** Halves still waiting for the other one: a small hash table, one chain of quads per bucket (0 = end, else quad + 1). */
        private long[] key;
        private int[] next, buckets;

        Halves(int n) { this.n = n; }

        private void begin() {
            mate = new int[n];
            java.util.Arrays.fill(mate, -1);
            gap = new int[n];
            start = new int[n];
            key = new long[n];
            next = new int[n];
            buckets = new int[Integer.highestOneBit(n) * 2];
            points = new float[Math.min(n, 8) * 20];
        }

        int mate(int me) { return mate == null ? -1 : mate[me]; }

        void add(QuadView q) {
            int me = at++;
            Direction f = face(q);
            if (f == null) return;
            int c0 = corner(f, q.x(0), q.y(0), q.z(0)), c1 = c0 < 0 ? -1 : corner(f, q.x(1), q.y(1), q.z(1)),
                    c2 = c1 < 0 ? -1 : corner(f, q.x(2), q.y(2), q.z(2)), c3 = c2 < 0 ? -1 : corner(f, q.x(3), q.y(3), q.z(3));
            if (c3 < 0) return;
            int seen = 1 << c0 | 1 << c1 | 1 << c2 | 1 << c3;
            if (Integer.bitCount(seen) != 3) return;
            if (mate == null) begin();
            if (used == points.length) points = java.util.Arrays.copyOf(points, used * 2);
            int s = start[me] = used;
            used += 20;
            for (int i = 0; i < 4; i++) {
                int k = s + (i == 0 ? c0 : i == 1 ? c1 : i == 2 ? c2 : c3) * 5;
                points[k] = q.x(i);
                points[k + 1] = q.y(i);
                points[k + 2] = q.z(i);
                points[k + 3] = q.u(i);
                points[k + 4] = q.v(i);
            }
            int miss = gap[me] = Integer.numberOfTrailingZeros(15 - seen);
            float d = f.getAxis() == Direction.Axis.X ? q.x(0) : f.getAxis() == Direction.Axis.Y ? q.y(0) : q.z(0);
            long plane = (long) Math.round(d * 512) << 32 | f.ordinal() << 2;
            int other = (miss + 2) % 4;                            // its other half is missing the corner across from the one we miss
            int o = find(plane | other);
            if (o >= 0 && same(s, miss, start[o], other)) {
                remove(o);
                mate[me] = o;
                mate[o] = me;
                return;
            }
            int was = find(plane | miss);
            if (was >= 0) remove(was);
            key[me] = plane | miss;
            int b = bucket(key[me]);
            next[me] = buckets[b];
            buckets[b] = me + 1;
        }

        /** Whether both halves show the same bit of picture at the two corners they share. */
        private boolean same(int s, int miss, int t, int other) {
            for (int i = 0; i < 4; i++) {
                if (i == miss || i == other) continue;
                int k = i * 5 + 3;
                if (!(Math.abs(points[s + k] - points[t + k]) < 1e-5 && Math.abs(points[s + k + 1] - points[t + k + 1]) < 1e-5)) return false;
            }
            return true;
        }

        private int bucket(long k) {
            int h = (int) (k ^ k >>> 32) * 0x9e3779b9;
            return (h ^ h >>> 16) & buckets.length - 1;
        }

        private int find(long k) {
            int i = buckets[bucket(k)] - 1;
            while (i >= 0 && key[i] != k) i = next[i] - 1;
            return i;
        }

        private void remove(int q) {
            int b = bucket(key[q]);
            if (buckets[b] == q + 1) { buckets[b] = next[q]; return; }
            int i = buckets[b] - 1;
            while (next[i] != q + 1) i = next[i] - 1;
            next[i] = next[q];
        }

        /** Copies the corners of both halves of quad me into one quad. */
        void join(int me, QuadEmitter to) {
            for (int i = 0; i < 4; i++) {
                int k = start[gap[me] != i ? me : mate[me]] + i * 5;
                to.pos(i, points[k], points[k + 1], points[k + 2]).uv(i, points[k + 3], points[k + 4]);
            }
        }
    }

    /** Copies a mesh, joining triangle pairs that make up a full face and making every full face safe to shade. */
    static void copy(MeshView from, QuadEmitter to) {
        Halves h = new Halves(from.size());
        from.forEach(q -> h.add(q));
        int[] at = {0};
        from.forEach(q -> {
            int me = at[0]++;
            if (h.mate(me) > me) return;                           // drawn together with its other half
            to.copyFrom(q);
            if (h.mate(me) >= 0) h.join(me, to);
            else fix(to);
            float cx = 0, cy = 0, cz = 0;
            for (int i = 0; i < 4; i++) { cx += to.x(i) / 4; cy += to.y(i) / 4; cz += to.z(i) / 4; }
            // leaves and the like hang outside the block that draws them: corner shadows would come from the wrong place
            if (Math.min(cx, Math.min(cy, cz)) < -.1f || Math.max(cx, Math.max(cy, cz)) > 1.1f) to.ambientOcclusion(net.fabricmc.fabric.api.util.TriState.FALSE);
            to.emit();
        });
    }

    /**
     * A full face starts at Minecraft's first corner. Anything else that reaches all four sides (a lone triangle, a cut
     * corner) is shrunk by a hair, so that its shadows are worked out from where its corners really are.
     */
    static void fix(MutableQuadView q) {
        Direction f = face(q);
        if (f == null) return;
        int seen = 0;
        for (int i = 0; i < 4; i++) { int c = corner(f, q.x(i), q.y(i), q.z(i)); if (c >= 0) seen |= 1 << c; }
        if (seen == 15) { order(q); return; }
        int skip = f.getAxis().ordinal();
        for (int a = 0; a < 3; a++) {
            if (a == skip) continue;
            float lo = 9, hi = -9;
            for (int i = 0; i < 4; i++) { float p = q.posByIndex(i, a); lo = Math.min(lo, p); hi = Math.max(hi, p); }
            if (lo > .0002f || hi < .9998f) return;
        }
        for (int i = 0; i < 4; i++) {
            float x = q.x(i), y = q.y(i), z = q.z(i);
            q.pos(i, skip == 0 ? x : shrink(x), skip == 1 ? y : shrink(y), skip == 2 ? z : shrink(z));
        }
    }

    private static float shrink(float p) { return .5f + (p - .5f) * .9994f; }

    /** Turns a four-cornered full face until it starts at Minecraft's first corner. */
    static void order(MutableQuadView q) {
        Direction f = face(q);
        if (f == null) return;
        int r = -1;
        for (int i = 0; i < 4; i++) { int c = corner(f, q.x(i), q.y(i), q.z(i)); if (c < 0) return; if (c == 0) r = i; }
        if (r <= 0) return;
        float[][] v = new float[4][];
        int[] col = new int[4];
        for (int i = 0; i < 4; i++) { v[i] = new float[]{q.x(i), q.y(i), q.z(i), q.u(i), q.v(i)}; col[i] = q.color(i); }
        for (int i = 0; i < 4; i++) { float[] a = v[(i + r) & 3]; q.pos(i, a[0], a[1], a[2]).uv(i, a[3], a[4]).color(i, col[(i + r) & 3]); }
    }

    private Smooth() {}
}
