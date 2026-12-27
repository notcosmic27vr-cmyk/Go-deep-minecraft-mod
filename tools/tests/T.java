import java.lang.reflect.*;import java.nio.file.*;import java.util.*;import com.google.gson.*;import com.mojang.serialization.*;
import net.minecraft.core.*;import net.minecraft.core.registries.*;import net.minecraft.resources.*;import net.minecraft.world.level.block.*;import net.minecraft.world.level.block.state.*;import net.minecraft.world.phys.shapes.*;import net.minecraft.world.level.EmptyBlockGetter;import net.minecraft.world.item.crafting.Recipe;
public class T{
 static void unfreeze(Object r)throws Exception{for(Field f:MappedRegistry.class.getDeclaredFields()){f.setAccessible(true);if(f.getName().equals("frozen"))f.setBoolean(r,false);if(f.getName().equals("unregisteredIntrusiveHolders")&&(r==BuiltInRegistries.BLOCK||r==BuiltInRegistries.ITEM||r==BuiltInRegistries.BLOCK_ENTITY_TYPE))f.set(r,new IdentityHashMap<>());}}
 public static void main(String[] a)throws Exception{
  net.minecraft.SharedConstants.tryDetectVersion();net.minecraft.server.Bootstrap.bootStrap();
  for(Object r:new Object[]{BuiltInRegistries.BLOCK,BuiltInRegistries.ITEM,BuiltInRegistries.SOUND_EVENT,BuiltInRegistries.CREATIVE_MODE_TAB,BuiltInRegistries.BLOCK_ENTITY_TYPE,BuiltInRegistries.MENU})unfreeze(r);
  new lukas.yeepmod.YeepMod().onInitialize();int before=BuiltInRegistries.BLOCK.size();
  new lukas.yeepmod.GoDeepExtras().onInitialize();System.out.println("new blocks "+(BuiltInRegistries.BLOCK.size()-before));
  int vm=0,mm=0;Set<String> models=new HashSet<>();
  for(Block b:BuiltInRegistries.BLOCK){var id=BuiltInRegistries.BLOCK.getKey(b);if(!(b instanceof lukas.yeepmod.SizedBlock))continue;
   var bsj=JsonParser.parseString(Files.readString(Path.of(a[0],"assets/yeepmod/blockstates/"+id.getPath()+".json"))).getAsJsonObject();var v=bsj.getAsJsonObject("variants");if(v==null){v=new JsonObject();for(var e:bsj.getAsJsonArray("multipart")){var w=e.getAsJsonObject().getAsJsonObject("when");var ks=new ArrayList<String>();for(var x:w.entrySet())ks.add(x.getKey()+"="+x.getValue().getAsString());String k=String.join(",",ks);if(!v.has(k))v.add(k,e.getAsJsonObject().get("apply"));else models.add(e.getAsJsonObject().getAsJsonObject("apply").get("model").getAsString().substring(14));}System.out.println("multipart "+id);}Set<Set<String>> want=new HashSet<>();for(String k:v.keySet())want.add(new HashSet<>(List.of(k.split(","))));
   for(BlockState s:b.getStateDefinition().getPossibleStates()){String t=s.toString();t=t.substring(t.indexOf('[')+1,t.length()-1);if(!want.contains(new HashSet<>(List.of(t.split(",")))))if(vm++<5)System.out.println("no variant "+s);}
   for(var e:v.entrySet())models.add(e.getValue().getAsJsonObject().get("model").getAsString().substring(14));models.add(id.getPath()+"_item");}
  long[] quads={0};float[] ext={0,0};var em=(net.fabricmc.fabric.api.client.renderer.v1.mesh.QuadEmitter)java.lang.reflect.Proxy.newProxyInstance(T.class.getClassLoader(),new Class[]{net.fabricmc.fabric.api.client.renderer.v1.mesh.QuadEmitter.class},(o,m,g)->{if(m.getName().equals("emit"))quads[0]++;if(m.getName().equals("pos"))for(int i=1;i<4;i++){ext[0]=Math.min(ext[0],(float)g[i]);ext[1]=Math.max(ext[1],(float)g[i]);}if(m.getName().equals("uv"))for(int i=1;i<3;i++)if((float)g[i]<0||(float)g[i]>1)throw new RuntimeException("uv");return o;});
  var shp=Class.forName("lukas.yeepmod.PartModel").getDeclaredMethod("shapes");shp.setAccessible(true);long t0=System.nanoTime();var sm=(Map<String,?>)shp.invoke(null);System.out.println("mesh load ms "+(System.nanoTime()-t0)/1000000+" shapes "+sm.size());
  Method emit=null;for(Method m:Class.forName("lukas.yeepmod.PartModel").getDeclaredMethods())if(m.getName().equals("emit")){emit=m;m.setAccessible(true);}
  for(String m:models){Path q=Path.of(a[0],"assets/yeepmod/models/block/"+m+".json");if(!Files.exists(q)){if(mm++<5)System.out.println("no model "+m);continue;}var o=JsonParser.parseString(Files.readString(q)).getAsJsonObject();
   if(!Files.exists(Path.of(a[0],"assets/yeepmod/textures/"+o.getAsJsonObject("textures").get("palette").getAsString().substring(8)+".png")))System.out.println("no texture "+m);
   emit.invoke(null,em,sm.get(o.get("mesh").getAsString()),o.get("part").getAsInt(),o.has("mode")?o.get("mode").getAsString():"",null,Integer.MAX_VALUE);}
  System.out.println("models "+models.size()+" missing "+mm+" variants missing "+vm+" quads "+quads[0]+" reach "+ext[0]+".."+ext[1]);
  int states=0,empty=0,lit=0;Set<String> assets=new TreeSet<>();
  for(Block b:BuiltInRegistries.BLOCK){var id=BuiltInRegistries.BLOCK.getKey(b);if(!id.getNamespace().equals("yeepmod"))continue;
   String snd=b.defaultBlockState().getSoundType().getBreakSound().location().toString();if(!snd.startsWith("yeepmod"))System.out.println("vanilla sound "+id);
   if(b.defaultBlockState().getLightEmission()>0)lit++;
   var bs=JsonParser.parseString(Files.readString(Path.of(a[0],"assets/yeepmod/blockstates/"+id.getPath()+".json"))).getAsJsonObject();
   if(!bs.has("variants"))continue;var keys=bs.getAsJsonObject("variants").keySet();
   for(BlockState s:b.getStateDefinition().getPossibleStates()){states++;
    if(b.defaultBlockState().getShape(EmptyBlockGetter.INSTANCE,BlockPos.ZERO).isEmpty())empty++;
    if(b.getClass().getName().contains("Shape")||b.getClass().getName().contains("Flame")){s.getShape(EmptyBlockGetter.INSTANCE,BlockPos.ZERO);
     String k="facing="+s.getValue(lukas.yeepmod.ShapeBlock.FACING).getSerializedName();if(!keys.stream().anyMatch(q->q.contains(k)))assets.add(id.getPath());}
   }}
  System.out.println("states "+states+" emptyShape "+empty+" glowing "+lit+" missing variants "+assets);
  for(Object r:new Object[]{BuiltInRegistries.BLOCK,BuiltInRegistries.ITEM})for(Field f:MappedRegistry.class.getDeclaredFields()){f.setAccessible(true);if(f.getName().equals("unregisteredIntrusiveHolders"))System.out.println("unregistered "+((Map)f.get(r)).size());}
  var uf=sun.misc.Unsafe.class.getDeclaredField("theUnsafe");uf.setAccessible(true);
  var lvl=(net.minecraft.world.level.Level)((sun.misc.Unsafe)uf.get(null)).allocateInstance(net.minecraft.server.level.ServerLevel.class);int ticks=0;
  for(Block b:BuiltInRegistries.BLOCK)if(BuiltInRegistries.BLOCK.getKey(b).getNamespace().equals("yeepmod"))for(BlockState s:b.getStateDefinition().getPossibleStates())for(int i=0;i<(b instanceof lukas.yeepmod.FlameBlock?50:1);i++){b.animateTick(s,lvl,BlockPos.ZERO,net.minecraft.util.RandomSource.create(i));ticks++;}
  System.out.println("animate ticks ok "+ticks);
  var look=new RegistryOps.RegistryInfoLookup(){public <E> Optional<HolderGetter<E>> lookup(ResourceKey<? extends Registry<? extends E>> k){Registry<E> r=(Registry<E>)(Registry)BuiltInRegistries.REGISTRY.getValue(k.identifier());if(r==null)return Optional.empty();HolderGetter<E> g=r==(Object)BuiltInRegistries.ITEM?((MappedRegistry<E>)r).createRegistrationLookup():r;return Optional.of(g);}};
  var ops=RegistryOps.create(JsonOps.INSTANCE,look);int ok=0,bad=0;
  try(var d=Files.list(Path.of(a[0],"data/yeepmod/recipe"))){for(Path p:(Iterable<Path>)d.sorted()::iterator){
    // every item named must exist
    var res=Recipe.CODEC.parse(ops,JsonParser.parseString(Files.readString(p)));if(res.isSuccess())ok++;else if(bad++<5)System.out.println(p.getFileName()+" "+res.error().get().message());
    var m=java.util.regex.Pattern.compile("\"([a-z]+:[a-z0-9_]+)\"").matcher(Files.readString(p));while(m.find()){var q=Identifier.parse(m.group(1));if(q.getPath().startsWith("crafting_sh")||q.getPath().matches("stonecutting|smelting"))continue;if(!BuiltInRegistries.ITEM.containsKey(q))System.out.println("no item "+q+" in "+p.getFileName());}
  }}System.out.println("recipes ok "+ok+" bad "+bad);System.exit(0);
 }}
