import java.util.*;import net.minecraft.core.*;import net.minecraft.core.registries.*;import net.minecraft.server.level.*;import net.minecraft.world.*;import net.minecraft.world.item.*;import net.minecraft.world.item.context.*;import net.minecraft.world.level.*;import net.minecraft.world.level.block.*;import net.minecraft.world.level.block.state.*;import net.minecraft.world.phys.*;import lukas.yeepmod.*;
public class P{
 static int pt(BlockState s){for(var p:s.getProperties())if(p instanceof net.minecraft.world.level.block.state.properties.IntegerProperty q&&q.getName().contains("part"))return s.getValue(q);return 0;}
 static int booms,chain;static Map<BlockPos,BlockState> W=new HashMap<>();static int drops;static BlockState AIR;
 static class CC extends ServerChunkCache{CC(){super(null,null,null,null,null,null,0,0,false,null);}public net.minecraft.world.level.chunk.LevelChunk getChunkNow(int x,int z){return null;}}
 static CC cc;static class FL extends ServerLevel{public ServerChunkCache getChunkSource(){return cc;}public <T extends net.minecraft.world.entity.Entity> List<T> getEntitiesOfClass(Class<T> c,AABB b,java.util.function.Predicate<? super T> f){return List.of();}public void playSound(net.minecraft.world.entity.Entity e,BlockPos p,net.minecraft.sounds.SoundEvent s,net.minecraft.sounds.SoundSource c,float v,float q){} public void explode(net.minecraft.world.entity.Entity e,double x,double y,double z,float r,Level.ExplosionInteraction i){booms++;} public void scheduleTick(BlockPos p,Block b,int d){chain++;}FL(){super(null,null,null,null,null,null,false,0L,null,false);}
  public BlockState getBlockState(BlockPos p){return W.getOrDefault(p,AIR);} public boolean setBlock(BlockPos p,BlockState s,int f){W.put(p.immutable(),s);return true;} public boolean setBlock(BlockPos p,BlockState s,int f,int g){return setBlock(p,s,f);}
  public boolean isInWorldBounds(BlockPos p){return p.getY()>=-64&&p.getY()<320;}
  public boolean destroyBlock(BlockPos p,boolean d){BlockState s=W.remove(p);if(s==null)return false;if(d)drops++;((ShapeBlock)s.getBlock()).affectNeighborsAfterRemoval(s,this,p,false);return true;}}
 public static void main(String[] a)throws Exception{
  net.minecraft.SharedConstants.tryDetectVersion();net.minecraft.server.Bootstrap.bootStrap();AIR=Blocks.AIR.defaultBlockState();
  for(Object r:new Object[]{BuiltInRegistries.BLOCK,BuiltInRegistries.ITEM,BuiltInRegistries.SOUND_EVENT,BuiltInRegistries.CREATIVE_MODE_TAB,BuiltInRegistries.BLOCK_ENTITY_TYPE,BuiltInRegistries.MENU})T.unfreeze(r);
  new YeepMod().onInitialize();new GoDeepExtras().onInitialize();
  var uf=sun.misc.Unsafe.class.getDeclaredField("theUnsafe");uf.setAccessible(true);FL L=(FL)((sun.misc.Unsafe)uf.get(null)).allocateInstance(FL.class);cc=(CC)((sun.misc.Unsafe)uf.get(null)).allocateInstance(CC.class);
  int n=0,bad=0,stood=0,slid=0;var od=ShapeBlock.class.getDeclaredField("offsets");od.setAccessible(true);BlockPos C=new BlockPos(5,70,5);Random R=new Random(1);
  for(Block b:BuiltInRegistries.BLOCK)if(b instanceof TiltBlock){int cells=((int[][])od.get(b)).length;
   for(Direction look:Direction.Plane.HORIZONTAL)for(Direction face:Direction.values())for(boolean sneak:new boolean[]{false,true})for(int wall=0;wall<2;wall++){
    W.clear();drops=0;BlockState stone=Blocks.STONE.defaultBlockState();W.put(C.relative(face.getOpposite()),stone);
    if(wall==1)W.put(C.relative(look.getClockWise(),1+R.nextInt(3)),stone);
    Map<BlockPos,BlockState> before=new HashMap<>(W);
    var ctx=new BlockPlaceContext(L,null,InteractionHand.MAIN_HAND,ItemStack.EMPTY,new BlockHitResult(Vec3.atCenterOf(C),face,C,false)){public Direction getHorizontalDirection(){return look;}public boolean isSecondaryUseActive(){return sneak;}public BlockPos getClickedPos(){return C;}public Direction getClickedFace(){return face;}public Level getLevel(){return L;}};
    BlockState s=b.getStateForPlacement(ctx);n++;if(s==null){if(wall==0&&cells==1)bad++;continue;}
    if(s.getValueOrElse(TiltBlock.UPRIGHT,false))stood++;
    W.put(C,s);b.setPlacedBy(L,C,s,null,ItemStack.EMPTY);
    boolean ok=W.size()==before.size()+cells;for(var e:before.entrySet())ok&=W.get(e.getKey())==e.getValue();
    Set<Integer> parts=new HashSet<>();List<BlockPos> mine=new ArrayList<>();for(var e:W.entrySet())if(e.getValue().getBlock()==b){parts.add(pt(e.getValue()));mine.add(e.getKey());e.getValue().getShape(EmptyBlockGetter.INSTANCE,e.getKey());}
    ok&=parts.size()==cells;
    BlockPos hit=mine.get(R.nextInt(mine.size()));BlockState hs=W.remove(hit);if(pt(hs)==0)drops++;((ShapeBlock)b).affectNeighborsAfterRemoval(hs,L,hit,false);
    ok&=W.equals(before)&&drops==1;if(!ok&&bad++<8)System.out.println("BAD "+BuiltInRegistries.BLOCK.getKey(b)+" look="+look+" face="+face+" sneak="+sneak+" wall="+wall+" left="+W.size()+" drops="+drops);
   }}
  int dn=0,dbad=0;for(Block b:BuiltInRegistries.BLOCK)if(b instanceof SizedBlock d){var dm=SizedBlock.class.getDeclaredMethod("isDoor");dm.setAccessible(true);if(!(boolean)dm.invoke(d))continue;var tg=SizedBlock.class.getDeclaredMethod("toggle",Level.class,BlockPos.class,BlockState.class);tg.setAccessible(true);
   for(Direction f:Direction.Plane.HORIZONTAL){W.clear();BlockState st=b.defaultBlockState().setValue(ShapeBlock.FACING,f);W.put(C,st);b.setPlacedBy(L,C,st,null,ItemStack.EMPTY);int n0=W.size();double cv=0,ov=0;for(var e:W.entrySet()){var sh=e.getValue().getShape(L,e.getKey());for(var x:sh.toAabbs())cv+=x.getXsize()*x.getYsize()*x.getZsize();}
    for(int k=0;k<5;k++){var ks=new ArrayList<>(W.keySet());BlockPos h=ks.get(R.nextInt(ks.size()));boolean o=(boolean)tg.invoke(d,L,h,W.get(h));for(var s:W.values())if(s.getValue(SizedBlock.OPEN)!=o||W.size()!=n0){dbad++;break;}if(k==0)for(var e:W.entrySet()){var sh=e.getValue().getShape(L,e.getKey());for(var x:sh.toAabbs())ov+=x.getXsize()*x.getYsize()*x.getZsize();}dn++;}
    if(f==Direction.SOUTH&&ov>cv*.92)System.out.println("door barely opens "+BuiltInRegistries.BLOCK.getKey(b)+" "+cv+" "+ov);}}
  System.out.println("door toggles "+dn+" bad "+dbad);
  int turns=0,tbad=0,stuck=0;var tm=Class.forName("lukas.yeepmod.Turner").getDeclaredMethod("turn",Level.class,BlockPos.class,boolean.class);tm.setAccessible(true);var pm=ShapeBlock.class.getDeclaredMethod("part");pm.setAccessible(true);
  for(Block b:BuiltInRegistries.BLOCK)if(b instanceof ShapeBlock){int cells=((int[][])od.get(b)).length;var part=(net.minecraft.world.level.block.state.properties.IntegerProperty)pm.invoke(b);
   for(int wall=0;wall<2;wall++){W.clear();drops=0;W.put(C,b.defaultBlockState());b.setPlacedBy(L,C,b.defaultBlockState(),null,ItemStack.EMPTY);
    if(wall==1){for(int k=0;k<6;k++){BlockPos q=C.offset(R.nextInt(7)-3,R.nextInt(4),R.nextInt(7)-3);if(!W.containsKey(q))W.put(q,Blocks.STONE.defaultBlockState());}}
    int stones=0;for(var s:W.values())if(s.getBlock()==Blocks.STONE)stones++;
    for(int k=0;k<14;k++){List<BlockPos> mine=new ArrayList<>();for(var e:W.entrySet())if(e.getValue().getBlock()==b)mine.add(e.getKey());BlockPos hit=mine.get(R.nextInt(mine.size()));
     boolean did=(boolean)tm.invoke(null,L,hit,R.nextInt(3)==0&&lukas.yeepmod.S.tipOk(L.getBlockState(hit)));turns++;if(!did)stuck++;W.values().removeIf(s->s.isAir());
     Set<Integer> parts=new HashSet<>();int n2=0,st=0;for(var s:W.values()){if(s.getBlock()==b){n2++;parts.add(s.getValue(part));}else st++;}
     if(n2!=cells||parts.size()!=cells||st!=stones||drops!=0||(!did&&wall==0)){if(tbad++<6)System.out.println("TURN BAD "+BuiltInRegistries.BLOCK.getKey(b)+" "+n2+"/"+cells+" did="+did);break;}}
    // still breaks cleanly afterwards
    List<BlockPos> mine=new ArrayList<>();for(var e:W.entrySet())if(e.getValue().getBlock()==b)mine.add(e.getKey());BlockPos hit=mine.get(R.nextInt(mine.size()));BlockState hs=W.remove(hit);if(hs.getValue(part)==0)drops++;((ShapeBlock)b).affectNeighborsAfterRemoval(hs,L,hit,false);
    if(W.size()!=stones||drops!=1){if(tbad++<6)System.out.println("BREAK BAD "+BuiltInRegistries.BLOCK.getKey(b)+" "+W.size()+" "+drops);}}}
  System.out.println("turns "+turns+" bad "+tbad+" no room "+stuck);
  System.out.println("booms "+booms);System.out.println("placements "+n+" bad "+bad+" upright "+stood+" slid "+slid);System.exit(0);}}
