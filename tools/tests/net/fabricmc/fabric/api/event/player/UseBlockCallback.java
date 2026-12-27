package net.fabricmc.fabric.api.event.player;
import net.minecraft.world.*;import net.minecraft.world.entity.player.Player;import net.minecraft.world.level.Level;import net.minecraft.world.phys.BlockHitResult;
public interface UseBlockCallback{ net.fabricmc.fabric.api.event.Event<UseBlockCallback> EVENT=net.fabricmc.fabric.api.event.Event.mk(new java.util.ArrayList<>()); InteractionResult interact(Player p,Level l,InteractionHand h,BlockHitResult r);}
