package lukas.yeepmod;

import com.google.gson.JsonDeserializationContext;
import com.google.gson.JsonObject;
import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.lang.ref.SoftReference;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.function.Consumer;
import net.fabricmc.fabric.api.client.model.loading.v1.UnbakedModelDeserializer;
import net.fabricmc.fabric.api.client.renderer.v1.Renderer;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.Mesh;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.MutableMesh;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.QuadEmitter;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.QuadTransform;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.QuadView;
import net.fabricmc.fabric.api.client.renderer.v1.model.MeshQuadCollection;
import net.fabricmc.fabric.api.client.renderer.v1.model.ModelStateHelper;
import net.fabricmc.fabric.api.client.renderer.v1.sprite.SpriteFinderGetter;
import net.minecraft.client.resources.model.UnbakedModel;
import net.minecraft.client.resources.model.cuboid.CuboidModel;
import net.minecraft.client.resources.model.cuboid.ItemTransforms;
import net.minecraft.client.resources.model.geometry.UnbakedGeometry;
import net.minecraft.client.resources.model.sprite.Material;
import net.minecraft.client.resources.model.sprite.TextureSlots;

/**
 * One cell of a block from godeep_meshes.bin. There are thousands of these, so the shapes stay packed in memory and
 * are only turned into quads when a block is actually drawn (and forgotten again when the game needs the room).
 */
public class PartModel implements UnbakedModelDeserializer {
    /** cells: x,y,z of each part; quads[list] = 4 x (x,y,z,u,v) per quad. Lists: every part, then every part opened. */
    record Shape(byte[] cells, short[][] quads) {}

    private static Map<String, Shape> shapes;
    private static volatile boolean drawing;

    static synchronized Map<String, Shape> shapes() {
        if (shapes != null) return shapes;
        Map<String, Shape> m = new HashMap<>();
        for (String file : new String[]{"/godeep_meshes.bin", "/godeep_item_meshes.bin"}) try (var in = new DataInputStream(new BufferedInputStream(PartModel.class.getResourceAsStream(file), 1 << 16))) {
            for (int n = in.readInt(); n > 0; n--) {
                byte[] name = new byte[in.readUnsignedShort()];
                in.readFully(name);
                byte[] cells = new byte[in.readUnsignedShort() * 3];
                short[][] q = new short[in.readUnsignedShort()][];
                in.readFully(cells);
                for (int i = 0; i < q.length; i++) q[i] = new short[in.readInt() * 20];
                for (short[] s : q) {
                    byte[] raw = new byte[s.length * 2];
                    in.readFully(raw);
                    java.nio.ByteBuffer.wrap(raw).asShortBuffer().get(s);
                }
                m.put(new String(name, StandardCharsets.UTF_8), new Shape(cells, q));
            }
        } catch (IOException e) {
            throw new java.io.UncheckedIOException(e);
        }
        return shapes = m;
    }

    @Override
    public UnbakedModel deserialize(JsonObject o, JsonDeserializationContext c) {
        Shape shape = shapes().get(o.get("mesh").getAsString());
        int part = o.get("part").getAsInt();
        String mode = o.has("mode") ? o.get("mode").getAsString() : "";
        UnbakedGeometry g = (textures, baker, state, name) -> (net.minecraft.client.resources.model.geometry.QuadCollection) (Object) new MeshQuadCollection(new Lazy(shape, part, mode,
                baker.materials().get(textures.getMaterial("palette"), name),
                ModelStateHelper.asQuadTransform(state, (SpriteFinderGetter) (Object) baker.materials())));
        return new CuboidModel(g, null, true, c.deserialize(o.get("display"), ItemTransforms.class), TextureSlots.parseTextureMap(o.getAsJsonObject("textures")), null);
    }

    /** Fills in quads. part -1 = the whole block, for items. */
    static void emit(QuadEmitter e, Shape shape, int part, String mode, Material.Baked material, int limit) {
        int parts = shape.cells.length / 3;
        for (int p = part < 0 ? 0 : part; p < (part < 0 ? parts : part + 1); p++) {
            short[] q = shape.quads[mode.equals("open") ? p + parts : p];
            int cx = part < 0 ? 0 : shape.cells[p * 3], cy = part < 0 ? 0 : shape.cells[p * 3 + 1], cz = part < 0 ? 0 : shape.cells[p * 3 + 2];
            for (int i = 0; i < q.length && limit > 0; i += 20, limit--) {
                for (int v = 0; v < 4; v++) {
                    int k = i + v * 5;
                    float x = q[k] / 1024f - cx, y = q[k + 1] / 1024f - cy, z = q[k + 2] / 1024f - cz;
                    // stood up: beams turn onto their end, flat pieces onto their edge
                    if (mode.equals("beam")) { float t = x; x = 1 - y; y = t; }
                    else if (mode.equals("plate")) { float t = y; y = 1 - z; z = t; }
                    e.pos(v, x, y, z).uv(v, (q[k + 3] & 0xffff) / 65535f, (q[k + 4] & 0xffff) / 65535f);
                }
                e.materialBake(material, 32).emit();
            }
        }
    }

    private static final class Lazy implements Mesh {
        private final Shape shape;
        private final int part;
        private final String mode;
        private final Material.Baked material;
        private final QuadTransform turn;
        private SoftReference<Mesh> built = new SoftReference<>(null);

        Lazy(Shape shape, int part, String mode, Material.Baked material, QuadTransform turn) {
            this.shape = shape;
            this.part = part;
            this.mode = mode;
            this.material = material;
            this.turn = turn;
        }

        private Mesh build(int limit) {
            MutableMesh m = Renderer.get().mutableMesh();
            QuadEmitter e = m.emitter();
            e.pushTransform(turn);
            emit(e, shape, part, mode, material, limit);
            e.popTransform();
            if (limit < Integer.MAX_VALUE) return m.immutableCopy();
            MutableMesh r = Renderer.get().mutableMesh();
            Smooth.copy(m, r.emitter());
            return r.immutableCopy();
        }

        private Mesh mesh() {
            Mesh m = built.get();
            if (m == null) built = new SoftReference<>(m = build(Integer.MAX_VALUE));
            return m;
        }

        @Override
        public int size() { return mesh().size(); }

        @Override
        public void forEach(Consumer<? super QuadView> action) {
            // While models load the game only looks at each quad's texture, and all of ours share one: show it a single quad.
            (drawing ? mesh() : build(1)).forEach(action);
        }

        @Override
        public void outputTo(QuadEmitter emitter) {
            drawing = true;
            mesh().outputTo(emitter);
        }
    }
}
