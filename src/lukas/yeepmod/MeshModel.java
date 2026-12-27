package lukas.yeepmod;

import com.google.gson.JsonArray;
import com.google.gson.JsonDeserializationContext;
import com.google.gson.JsonObject;
import net.fabricmc.fabric.api.client.model.loading.v1.UnbakedModelDeserializer;
import net.fabricmc.fabric.api.client.renderer.v1.Renderer;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.MutableMesh;
import net.fabricmc.fabric.api.client.renderer.v1.mesh.QuadEmitter;
import net.fabricmc.fabric.api.client.renderer.v1.model.MeshQuadCollection;
import net.fabricmc.fabric.api.client.renderer.v1.model.ModelStateHelper;
import net.fabricmc.fabric.api.client.renderer.v1.sprite.SpriteFinderGetter;
import net.minecraft.client.resources.model.UnbakedModel;
import net.minecraft.client.resources.model.cuboid.CuboidModel;
import net.minecraft.client.resources.model.cuboid.ItemTransforms;
import net.minecraft.client.resources.model.geometry.QuadCollection;
import net.minecraft.client.resources.model.geometry.UnbakedGeometry;
import net.minecraft.client.resources.model.sprite.TextureSlots;

/** The mod's older blocks: triangles written straight into the model file. Same as before, but shaded smoothly. */
public class MeshModel implements UnbakedModelDeserializer {
    @Override
    public UnbakedModel deserialize(JsonObject o, JsonDeserializationContext c) {
        // unpacked at once: keeping the JSON would hold a dozen objects per triangle in memory for good
        JsonArray tris = o.getAsJsonArray("triangles");
        int n = tris.size();
        float[] at = new float[n * 15];
        boolean[] plain = new boolean[n];                         // 15 numbers: the palette picture; more: the bombs one
        for (int t = 0; t < n; t++) {
            JsonArray a = tris.get(t).getAsJsonArray();
            for (int k = 0; k < 15; k++) at[t * 15 + k] = a.get(k).getAsFloat();
            plain[t] = a.size() == 15;
        }
        UnbakedGeometry g = (textures, baker, state, name) -> {
            MutableMesh raw = Renderer.get().mutableMesh(), m = Renderer.get().mutableMesh();
            QuadEmitter e = raw.emitter();
            e.pushTransform(ModelStateHelper.asQuadTransform(state, (SpriteFinderGetter) (Object) baker.materials()));
            var palette = baker.materials().get(textures.getMaterial("palette"), name);
            var bombs = textures.getMaterial("bombs") == null ? palette : baker.materials().get(textures.getMaterial("bombs"), name);
            for (int t = 0; t < plain.length; t++) {
                for (int i = 0; i < 4; i++) {
                    int k = t * 15 + Math.min(i, 2) * 5;
                    e.pos(i, at[k], at[k + 1], at[k + 2]).uv(i, at[k + 3], at[k + 4]);
                }
                e.materialBake(plain[t] ? palette : bombs, 32).emit();
            }
            e.popTransform();
            Smooth.copy(raw, m.emitter());
            return (QuadCollection) (Object) new MeshQuadCollection(m.immutableCopy());
        };
        return new CuboidModel(g, null, true, c.deserialize(o.get("display"), ItemTransforms.class), TextureSlots.parseTextureMap(o.getAsJsonObject("textures")), null);
    }
}
