package lukas.yeepmod;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.model.loading.v1.UnbakedModelDeserializer;

public class GoDeepClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        UnbakedModelDeserializer.register(YeepMod.id("part"), new PartModel());
        PaintedModel.register();
        Screens.register();
        FlameView.register();
    }
}
