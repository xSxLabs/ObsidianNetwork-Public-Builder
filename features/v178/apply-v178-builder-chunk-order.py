#!/usr/bin/env python3
"""Chunk-major, top-down traversal with exact migration of old layer-major jobs."""
import os,subprocess,tempfile
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def change(rel,old,new):
    p=J/rel
    s=p.read_text("utf8")
    assert s.count(old)==1,("MINER_CHUNK_ORDER_DRIFT",rel,old,s.count(old))
    p.write_text(s.replace(old,new,1),"utf8")
card="mining/V178MiningShapeCard.java"
be="mining/V178MiningBuilderBE.java"
change(card,"public BlockPos at(long index){",'''// O(1) chunk-major mapping, including partially selected edge chunks.
  // No region-sized allocation, sorting, or list of chunk coordinates.
  public BlockPos chunkAt(long index){
   long xColumn=(long)width()*height();
   int z0=Math.max(minZ,((minZ+(int)(index/xColumn))>>4)<<4);
   int zd=Math.min(maxZ,z0|15)-z0+1;
   long bandStart=(long)(z0-minZ)*xColumn;
   long zColumn=(long)zd*height();
   int x0=Math.max(minX,((minX+(int)((index-bandStart)/zColumn))>>4)<<4);
   int xd=Math.min(maxX,x0|15)-x0+1;
   long local=index-bandStart-(long)(x0-minX)*zColumn;
   int layer=xd*zd;
   return new BlockPos(x0+(int)(local%xd),maxY-(int)(local/layer),
       z0+(int)((local/xd)%zd));
  }
  // Old layer-major prefix is also a contiguous prefix inside each chunk.
  // Jump it without loading/reading any already processed blocks.
  public long migratedNext(long index,long oldPrefix){
   if(oldPrefix==0||index>=volume())return index;
   long xColumn=(long)width()*height();
   int z0=Math.max(minZ,((minZ+(int)(index/xColumn))>>4)<<4);
   int zd=Math.min(maxZ,z0|15)-z0+1;
   long bandStart=(long)(z0-minZ)*xColumn;
   long zColumn=(long)zd*height();
   int x0=Math.max(minX,((minX+(int)((index-bandStart)/zColumn))>>4)<<4);
   int xd=Math.min(maxX,x0|15)-x0+1;
   long start=bandStart+(long)(x0-minX)*zColumn;
   long plane=(long)width()*depth();
   long layers=oldPrefix/plane,rem=oldPrefix%plane;
   int oldZ=minZ+(int)(rem/width()),oldX=minX+(int)(rem%width());
   int rows=Math.max(0,Math.min(zd,oldZ-z0));
   int partial=oldZ>=z0&&oldZ<z0+zd?
       Math.max(0,Math.min(xd,oldX-x0)):0;
   return Math.max(index,start+layers*xd*zd+(long)rows*xd+partial);
  }
  // Legacy order retained for regression tests and save migration checks.
  public BlockPos at(long index){''')
change(be,"private long cursor=0L;","private long cursor=0L,legacyPrefix=0L,legacySkipped=0L;")
change(be,'public long position(){return cursor;}',
    'public long position(){return legacyPrefix+(cursor-legacySkipped);}')
change(be,'cursor+"/"+bounds.volume()','position()+"/"+bounds.volume()')
change(be,"bounds.at(cursor)","bounds.chunkAt(cursor)")
change(be,"BlockPos target=machine.bounds.at(machine.cursor);",'''if(machine.legacyPrefix!=0){
     long next=machine.bounds.migratedNext(machine.cursor,machine.legacyPrefix);
     if(next>machine.cursor){
      machine.legacySkipped+=next-machine.cursor;machine.cursor=next;continue;
     }
    }
    BlockPos target=machine.bounds.chunkAt(machine.cursor);''')
change(be,"card=incoming.copyWithCount(1);cursor=0L;setChanged();",
    "card=incoming.copyWithCount(1);cursor=legacyPrefix=legacySkipped=0L;setChanged();")
change(be,"card=ItemStack.EMPTY;bounds=null;cursor=0L;setChanged();",
    "card=ItemStack.EMPTY;bounds=null;cursor=legacyPrefix=legacySkipped=0L;setChanged();")
change(be,'out.putLong("xsxMiningCursor",cursor);',
    '''out.putLong("xsxMiningCursor",cursor);
   out.putInt("xsxMiningOrder",1);
   out.putLong("xsxMiningLegacyPrefix",legacyPrefix);
   out.putLong("xsxMiningLegacySkipped",legacySkipped);''')
change(be,'in.getLongOr("xsxMiningCursor",0L)));',
    '''in.getLongOr("xsxMiningCursor",0L)));
   long volume=bounds==null?0:bounds.volume();
   legacyPrefix=legacySkipped=0L;
   if(in.getIntOr("xsxMiningOrder",0)==1){
    legacyPrefix=Math.max(0L,Math.min(volume,in.getLongOr("xsxMiningLegacyPrefix",0L)));
    legacySkipped=Math.max(0L,Math.min(Math.min(cursor,legacyPrefix),in.getLongOr("xsxMiningLegacySkipped",0L)));
   }else if(cursor>0&&cursor<volume){
    legacyPrefix=cursor;cursor=0;
   }''')
# Compile the exact generated record and exhaustively check migration on
# small selections with negative, partial and cross-chunk boundaries.
s=(J/card).read_text("utf8")
record=s[s.index("public record Bounds"):s.index("public V178MiningShapeCard(Properties")]
harness='''import java.util.*;
public class ChunkOrderTest{
 record BlockPos(int x,int y,int z){}
 '''+record+'''
 static void check(boolean b){if(!b)throw new AssertionError();}
 static long oldIndex(Bounds b,BlockPos p){
  return (long)(b.maxY()-p.y())*b.width()*b.depth()+
      (long)(p.z()-b.minZ())*b.width()+p.x()-b.minX();
 }
 static void test(Bounds b){
  long n=b.volume();
  Set<BlockPos> seen=new HashSet<>();
  Set<Long> done=new HashSet<>();
  long previous=Long.MIN_VALUE;int lastY=Integer.MAX_VALUE;
  for(long i=0;i<n;i++){
   BlockPos p=b.chunkAt(i);
   check(p.x()>=b.minX()&&p.x()<=b.maxX()&&p.y()>=b.minY()&&p.y()<=b.maxY()&&p.z()>=b.minZ()&&p.z()<=b.maxZ());
   check(seen.add(p));
   long chunk=((long)(p.x()>>4)<<32)|((p.z()>>4)&0xffffffffL);
   if(chunk!=previous){check(done.add(chunk));previous=chunk;lastY=Integer.MAX_VALUE;check(p.y()==b.maxY());}
   check(p.y()<=lastY);lastY=p.y();
  }
  for(long prefix=0;prefix<=n;prefix+=Math.max(1,n/100)){
   long skipped=0,processed=0;
   for(long i=0;i<n;){
    long next=b.migratedNext(i,prefix);
    check(next>=i&&next<=n);
    if(next>i){
     for(long j=i;j<next;j++)check(oldIndex(b,b.chunkAt(j))<prefix);
     skipped+=next-i;i=next;
    }else{
     check(oldIndex(b,b.chunkAt(i))>=prefix);processed++;i++;
    }
   }
   check(skipped==prefix&&processed+prefix==n);
  }
 }
 public static void main(String[] args){
  test(new Bounds("x",-19,-3,-17,19,2,17));
  test(new Bounds("x",-17,0,15,-15,3,17));
  test(new Bounds("x",15,0,15,16,1,16));
  test(new Bounds("x",0,0,0,0,0,0));
  Bounds b=new Bounds("x",-30000000,-64,-30000000,30000000,319,30000000);
  check(b.chunkAt(0).equals(new BlockPos(-30000000,319,-30000000)));
  check(b.chunkAt(b.volume()-1).equals(new BlockPos(30000000,-64,30000000)));
  long p=b.volume()/2;
  check(b.migratedNext(0,p)>0&&b.migratedNext(0,p)<b.volume());
  System.out.println("V178_CHUNK_ORDER_EXACT_LEGACY_PREFIX_MIGRATION_JAVA_PASS");
 }
}'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/"ChunkOrderTest.java"
    p.write_text(harness,"utf8")
    subprocess.run(["java",str(p)],check=True)
s=(J/be).read_text("utf8")
for token in ("GLOBAL_MINER_TIME_BUDGET_NS=1_300_000L","V178MiningChunkTickets.ready(world,at,target)","V178Claims.mayMachineMine(world,target,machine.owner)","mined<breakLimit"):
    assert token in s,token
print("V178_CHUNK_MAJOR_TOP_DOWN_RESUME_TPS_PASS")
