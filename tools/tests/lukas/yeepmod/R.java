package lukas.yeepmod;
import java.util.*;import net.fabricmc.fabric.api.client.renderer.v1.mesh.*;import net.fabricmc.fabric.api.client.renderer.v1.Renderer;import net.minecraft.core.*;
/** the shading fix, with Fabric's real mesh code, over every shape in the mod */
public class R{
 static double area(QuadView q){double r=0;for(int[] t:new int[][]{{0,1,2},{0,2,3}}){double ax=q.x(t[1])-q.x(t[0]),ay=q.y(t[1])-q.y(t[0]),az=q.z(t[1])-q.z(t[0]),bx=q.x(t[2])-q.x(t[0]),by=q.y(t[2])-q.y(t[0]),bz=q.z(t[2])-q.z(t[0]);r+=Math.sqrt(Math.pow(ay*bz-az*by,2)+Math.pow(az*bx-ax*bz,2)+Math.pow(ax*by-ay*bx,2))/2;}return r;}
 static boolean wrong(QuadView q){Direction f=Smooth.face(q);if(f==null)return false;int k=f.getAxis().ordinal();float[] lo={9,9,9},hi={-9,-9,-9};for(int i=0;i<4;i++)for(int a=0;a<3;a++){lo[a]=Math.min(lo[a],q.posByIndex(i,a));hi[a]=Math.max(hi[a],q.posByIndex(i,a));}
  for(int a=0;a<3;a++)if(a!=k&&(lo[a]>=1e-4||hi[a]<=.9999))return false;for(int i=0;i<4;i++)if(Smooth.corner(f,q.x(i),q.y(i),q.z(i))!=i)return true;return false;}
 public static void main(String[] z)throws Exception{Renderer rn=net.fabricmc.fabric.impl.client.indigo.renderer.IndigoRenderer.INSTANCE;
  long before=0,after=0,qa=0,qb=0;double worst=0;String who="";
  for(var e:PartModel.shapes().entrySet()){var s=e.getValue();for(int p=0;p<s.quads().length;p++){MutableMesh a=rn.mutableMesh(),b=rn.mutableMesh();QuadEmitter m=a.emitter();short[] q=s.quads()[p];int c=(p%(s.cells().length/3))*3;
    for(int i=0;i<q.length;i+=20){for(int v=0;v<4;v++){int k=i+v*5;m.pos(v,q[k]/1024f-s.cells()[c],q[k+1]/1024f-s.cells()[c+1],q[k+2]/1024f-s.cells()[c+2]).uv(v,(q[k+3]&0xffff)/65535f,(q[k+4]&0xffff)/65535f);}m.emit();}
    Smooth.copy(a,b.emitter());long[] w=new long[2];double[] ar=new double[2];a.forEach(x->{if(wrong(x))w[0]++;ar[0]+=area(x);});b.forEach(x->{if(wrong(x))w[1]++;ar[1]+=area(x);});before+=w[0];after+=w[1];qa+=a.size();qb+=b.size();double d=Math.abs(ar[0]-ar[1])/Math.max(1e-6,ar[0]);if(ar[0]>.01&&d>worst){worst=d;who=e.getKey();}}}
  System.out.println("faces "+qa+" -> "+qb+"  badly shaded before "+before+" after "+after+"  largest change in area "+worst+" "+who);}
}
