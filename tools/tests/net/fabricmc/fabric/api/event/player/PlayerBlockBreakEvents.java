package net.fabricmc.fabric.api.event.player;
public final class PlayerBlockBreakEvents {
    public static net.fabricmc.fabric.api.event.Event<After> AFTER=new net.fabricmc.fabric.api.event.Event<After>(){public void register(After a){}};
    public interface After { void afterBlockBreak(net.minecraft.world.level.Level level, net.minecraft.world.entity.player.Player player, net.minecraft.core.BlockPos pos, net.minecraft.world.level.block.state.BlockState state, net.minecraft.world.level.block.entity.BlockEntity blockEntity); }
}
