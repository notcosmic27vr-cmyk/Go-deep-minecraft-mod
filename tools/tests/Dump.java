import java.util.*;import net.minecraft.core.registries.*;import net.minecraft.world.level.block.*;
public class Dump{public static void main(String[] a)throws Exception{
 net.minecraft.SharedConstants.tryDetectVersion();net.minecraft.server.Bootstrap.bootStrap();
 for(Object r:new Object[]{BuiltInRegistries.BLOCK,BuiltInRegistries.ITEM,BuiltInRegistries.SOUND_EVENT,BuiltInRegistries.CREATIVE_MODE_TAB,BuiltInRegistries.BLOCK_ENTITY_TYPE,BuiltInRegistries.MENU})T.unfreeze(r);
 new lukas.yeepmod.YeepMod().onInitialize();var o=lukas.yeepmod.ShapeBlock.class.getDeclaredField("offsets");o.setAccessible(true);var x=lukas.yeepmod.ShapeBlock.class.getDeclaredField("boxes");x.setAccessible(true);
 for(Block b:BuiltInRegistries.BLOCK)if(b instanceof lukas.yeepmod.ShapeBlock){var sb=new StringJoiner(";");int[][] f=(int[][])o.get(b);String[] g=(String[])x.get(b);for(int i=0;i<f.length;i++)sb.add(f[i][0]+","+f[i][1]+","+f[i][2]+":"+(i<g.length?g[i]:""));System.out.println("SPEC|"+BuiltInRegistries.BLOCK.getKey(b).getPath()+"|"+b.getClass().getSimpleName()+"|"+sb);}
 System.exit(0);}}
