package lukas.yeepmod;

import com.google.gson.JsonArray;
import com.google.gson.JsonDeserializationContext;
import com.google.gson.JsonElement;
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
        JsonArray tris = o.getAsJsonArray("triangles");
        UnbakedGeometry g = (textures, baker, state, name) -> {
            MutableMesh raw = Renderer.get().mutableMesh(), m = Renderer.get().mutableMesh();
            QuadEmitter e = raw.emitter();
            e.pushTransform(ModelStateHelper.asQuadTransform(state, (SpriteFinderGetter) (Object) baker.materials()));
            var palette = baker.materials().get(textures.getMaterial("palette"), name);
            var bombs = textures.getMaterial("bombs") == null ? palette : baker.materials().get(textures.getMaterial("bombs"), name);
            for (JsonElement t : tris) {
                JsonArray a = t.getAsJsonArray();
                for (int i = 0; i < 4; i++) {
                    int k = Math.min(i, 2) * 5;
                    e.pos(i, a.get(k).getAsFloat(), a.get(k + 1).getAsFloat(), a.get(k + 2).getAsFloat()).uv(i, a.get(k + 3).getAsFloat(), a.get(k + 4).getAsFloat());
                }
                e.materialBake(a.size() == 15 ? palette : bombs, 32).emit();
            }
            e.popTransform();
            Smooth.copy(raw, m.emitter());
            return (QuadCollection) (Object) new MeshQuadCollection(m.immutableCopy());
        };
        return new CuboidModel(g, null, true, c.deserialize(o.get("display"), ItemTransforms.class), TextureSlots.parseTextureMap(o.getAsJsonObject("textures")), null);
    }
}
