package lukas.yeepmod;

import java.util.function.BiConsumer;
import net.fabricmc.fabric.api.particle.v1.FabricParticleTypes;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Registry;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.block.state.BlockState;

/** Go Deep's fire has no picture: it is made of plain glowing cubes. These are its particles, one kind for each of the game's layers. */
final class Flames {
    static final String[] NAMES = {"fire_core", "fire_stream", "fire_glow", "fire_ember", "fire_smoke", "torch_fire", "furnace_fire"};
    static final SimpleParticleType[] TYPES = new SimpleParticleType[NAMES.length];
    static final int CORE = 0, STREAM = 1, GLOW = 2, EMBER = 3, SMOKE = 4, TORCH = 5, FURNACE = 6;
    /** Tells the client where something burns. Does nothing on a server. */
    static BiConsumer<BlockPos, BlockState> seen = (p, s) -> {};

    static void register() {
        for (int i = 0; i < NAMES.length; i++) TYPES[i] = Registry.register(BuiltInRegistries.PARTICLE_TYPE, YeepMod.id(NAMES[i]), FabricParticleTypes.simple());
    }

    private Flames() {}
}
