package lukas.yeepmod;
import net.minecraft.core.*;import net.minecraft.core.registries.BuiltInRegistries;import net.minecraft.world.level.block.*;import net.minecraft.world.level.block.state.*;
public class Cells{public static void main(String[] a)throws Exception{S.boot();var o=new StringBuilder("{");var snd=new net.minecraft.world.level.block.SoundType[]{GoDeepSounds.WOOD,GoDeepSounds.STONE,GoDeepSounds.METAL,GoDeepSounds.DIRT,GoDeepSounds.GRASS,GoDeepSounds.GLASS};
 for(Block b:BuiltInRegistries.BLOCK)if(b instanceof ShapeBlock){BlockState d=b.defaultBlockState();o.append(o.length()>1?",":"").append('"').append(BuiltInRegistries.BLOCK.getKey(b).getPath()).append("\":[").append(java.util.Arrays.deepToString(Turner.cells(d))).append(',').append(d.getLightEmission()).append(',').append(Math.max(0,java.util.Arrays.asList(snd).indexOf(d.getSoundType()))).append(']');}
 java.nio.file.Files.writeString(java.nio.file.Path.of(a[0]),o+"}");System.out.println("cells written");}}
