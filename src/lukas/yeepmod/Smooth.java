package lukas.yeepmod;

import java.util.HashMap;
import java.util.Map;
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

    /** Which corner of a full block face this is (0-3), or -1 if it isn't one. */
    static int corner(Direction f, float x, float y, float z) {
        float[] p = {x, y, z};
        int skip = f.getAxis().ordinal();
        for (int i = 0; i < 4; i++) {
            boolean ok = true;
            for (int a = 0; a < 3 && ok; a++) ok = a == skip || Math.abs(p[a] - CORNERS[f.ordinal()][i][a]) < E;
            if (ok) return i;
        }
        return -1;
    }

    static Direction face(QuadView q) {
        var n = q.faceNormal();
        for (Direction d : Direction.values()) if (n.x() * d.getStepX() + n.y() * d.getStepY() + n.z() * d.getStepZ() > .9995f) return d;
        return null;
    }

    /** Copies a mesh, joining triangle pairs that make up a full face and making every full face safe to shade. */
    static void copy(MeshView from, QuadEmitter to) {
        int n = from.size();
        int[] mate = new int[n], at = {0};
        java.util.Arrays.fill(mate, -1);
        float[][][] v = new float[n][][];
        Map<String, Integer> waiting = new HashMap<>();
        from.forEach(q -> {
            int me = at[0]++;
            Direction f = face(q);
            if (f == null) return;
            float[][] mine = new float[4][];
            int seen = 0;
            for (int i = 0; i < 4; i++) {
                int c = corner(f, q.x(i), q.y(i), q.z(i));
                if (c < 0) return;
                seen |= 1 << c;
                mine[c] = new float[]{q.x(i), q.y(i), q.z(i), q.u(i), q.v(i)};
            }
            if (Integer.bitCount(seen) != 3) return;
            v[me] = mine;
            float d = f.getAxis() == Direction.Axis.X ? q.x(0) : f.getAxis() == Direction.Axis.Y ? q.y(0) : q.z(0);
            String key = f + "/" + Math.round(d * 512) + "/" + (15 - seen);
            for (int gap = 1; gap < 16; gap <<= 1) {              // its other half is missing the corner across from the one we miss
                Integer o = waiting.get(f + "/" + Math.round(d * 512) + "/" + gap);
                if (o == null || gap == 15 - seen) continue;
                boolean same = Integer.numberOfTrailingZeros(gap) == (Integer.numberOfTrailingZeros(15 - seen) + 2) % 4;
                for (int i = 0; i < 4 && same; i++) if (mine[i] != null && v[o][i] != null) same = Math.abs(mine[i][3] - v[o][i][3]) < 1e-5 && Math.abs(mine[i][4] - v[o][i][4]) < 1e-5;
                if (!same) continue;
                waiting.remove(f + "/" + Math.round(d * 512) + "/" + gap);
                mate[me] = o;
                mate[o] = me;
                return;
            }
            waiting.put(key, me);
        });
        at[0] = 0;
        from.forEach(q -> {
            int me = at[0]++;
            if (mate[me] > me) return;                             // drawn together with its other half
            to.copyFrom(q);
            if (mate[me] >= 0) for (int i = 0; i < 4; i++) {
                float[] a = v[me][i] != null ? v[me][i] : v[mate[me]][i];
                to.pos(i, a[0], a[1], a[2]).uv(i, a[3], a[4]);
            }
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
        float[] lo = {9, 9, 9}, hi = {-9, -9, -9};
        for (int i = 0; i < 4; i++) for (int a = 0; a < 3; a++) { lo[a] = Math.min(lo[a], q.posByIndex(i, a)); hi[a] = Math.max(hi[a], q.posByIndex(i, a)); }
        int skip = f.getAxis().ordinal();
        for (int a = 0; a < 3; a++) if (a != skip && (lo[a] > .0002f || hi[a] < .9998f)) return;
        for (int i = 0; i < 4; i++) {
            float[] p = {q.x(i), q.y(i), q.z(i)};
            for (int a = 0; a < 3; a++) if (a != skip) p[a] = .5f + (p[a] - .5f) * .9994f;
            q.pos(i, p[0], p[1], p[2]);
        }
    }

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
