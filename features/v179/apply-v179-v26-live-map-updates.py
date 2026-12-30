#!/usr/bin/env python3
"""v26: event-driven terrain refresh for surface and cached cave layers.
Client only, coalesced dirty work, no extra packets, forced chunks or render reads.
"""
import os,json
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
def once(s,a,b):
 assert s.count(a)==1,(a[:160],s.count(a))
 return s.replace(a,b,1)
p=J/"mixin/V26LiveMapMixin.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.mixin;

import dev.obsidiannetwork.client.V178TerrainMap;
import dev.obsidiannetwork.client.V179CaveMap;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(ClientLevel.class)
public abstract class V26LiveMapMixin {
 @Inject(method="setBlock(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;II)Z",at=@At("RETURN"))
 private void xsxMapBlockChanged(BlockPos pos,BlockState state,int flags,int limit,CallbackInfoReturnable<Boolean> cir){
  if(!cir.getReturnValueZ())return;
  ClientLevel world=(ClientLevel)(Object)this;
  V178TerrainMap.xsxMapChanged(world,pos);
  V179CaveMap.xsxMapChanged(world,pos);
 }
 // Native chunk replacement can include changes made while the chunk was
 // unloaded, so no individual block-update packet is necessarily received.
 @Inject(method="onChunkLoaded(Lnet/minecraft/world/level/ChunkPos;)V",at=@At("RETURN"))
 private void xsxMapChunkLoaded(ChunkPos chunk,CallbackInfo ci){
  ClientLevel world=(ClientLevel)(Object)this;
  V178TerrainMap.xsxMapChunkLoaded(world,chunk.x(),chunk.z());
  V179CaveMap.xsxMapChunkLoaded(world,chunk.x(),chunk.z());
 }
}
''',"utf8")
p=R/"obsidiannetwork.mixins.json";v=json.loads(p.read_text("utf8"))
assert "V26LiveMapMixin" not in v["client"]
v["client"].append("V26LiveMapMixin")
p.write_text(json.dumps(v,indent=2)+"\n","utf8")
p=J/"client/V178TerrainMap.java";s=p.read_text("utf8")
s=once(s,"private static void refreshSurface(ClientLevel world,int cx,int cz){",r'''private static final int XSX_DIRTY_SURFACE_LIMIT=8192;
 private static final java.util.LinkedHashSet<Long> XSX_DIRTY_SURFACE=new java.util.LinkedHashSet<>();
 private static java.lang.ref.WeakReference<ClientLevel> xsxDirtyWorld=new java.lang.ref.WeakReference<>(null);
 private static long xsxDirtyTick=Long.MIN_VALUE;
 private static void xsxSurfaceWorld(ClientLevel world){
  if(xsxDirtyWorld.get()!=world){
   XSX_DIRTY_SURFACE.clear();xsxDirtyWorld=new java.lang.ref.WeakReference<>(world);
   xsxDirtyTick=Long.MIN_VALUE;
  }
 }
 private static void xsxQueueSurface(int cx,int cz){
  long key=pos(cx,cz);
  if(XSX_DIRTY_SURFACE.contains(key))return;
  if(XSX_DIRTY_SURFACE.size()>=XSX_DIRTY_SURFACE_LIMIT)XSX_DIRTY_SURFACE.removeFirst();
  XSX_DIRTY_SURFACE.add(key);
 }
 public static void xsxMapChanged(ClientLevel world,net.minecraft.core.BlockPos at){
  xsxSurfaceWorld(world);
  int x=at.getX(),z=at.getZ();
  xsxQueueSurface(x>>4,z>>4);
  // The slope raster reads the neighboring east/south height, including
  // across chunk boundaries. Refresh the dependent west/north tiles too.
  if((x&15)==0)xsxQueueSurface((x>>4)-1,z>>4);
  if((z&15)==0)xsxQueueSurface(x>>4,(z>>4)-1);
 }
 public static void xsxMapChunkLoaded(ClientLevel world,int cx,int cz){
  xsxSurfaceWorld(world);
  var known=cache(v25Dimension(world));
  if(known.containsKey(pos(cx,cz)))xsxQueueSurface(cx,cz);
  if(known.containsKey(pos(cx-1,cz)))xsxQueueSurface(cx-1,cz);
  if(known.containsKey(pos(cx,cz-1)))xsxQueueSurface(cx,cz-1);
 }
 private static void xsxDrainSurface(ClientLevel world,int cx,int cz,long deadline,int max){
  xsxSurfaceWorld(world);
  if(XSX_DIRTY_SURFACE.isEmpty())return;
  long tick=world.getGameTime();
  if(tick==xsxDirtyTick)return;
  xsxDirtyTick=tick;
  // Prioritize edits in the actual map center before the remaining FIFO.
  int done=0,probes=0;
  long center=pos(cx,cz);
  if(System.nanoTime()<deadline&&XSX_DIRTY_SURFACE.remove(center)){
   if(world.hasChunk(cx,cz)){refreshSurface(world,cx,cz);done++;}
  }
  while(done<max&&probes++<64&&!XSX_DIRTY_SURFACE.isEmpty()&&System.nanoTime()<deadline){
   long key=XSX_DIRTY_SURFACE.removeFirst();
   int x=(int)(key>>32),z=(int)key;
   if(!world.hasChunk(x,z))continue;
   refreshSurface(world,x,z);done++;
  }
 }
 private static void refreshSurface(ClientLevel world,int cx,int cz){
  if(xsxDirtyWorld.get()==world)XSX_DIRTY_SURFACE.remove(pos(cx,cz));''')
# Run changed tiles before the existing bounded wide prefetch, sharing its
# clock. The existing periodic loaded-only refresh remains a fallback.
s=once(s,"b1843FillVisible(world,cx,cz,start);","xsxDrainSurface(world,cx,cz,start+1_200_000L,4);\n   b1843FillVisible(world,cx,cz,start);")
# Maintain the hidden surface cache while underground, only if dirty work
# exists, and at most one chunk per tick. Never repeat on a render frame.
s=once(s,'    V178MiniRaster.tick(world);V178MapInfo.tick(world);return;',r'''    if(!XSX_DIRTY_SURFACE.isEmpty())
     xsxDrainSurface(world,cx,cz,System.nanoTime()+400_000L,1);
    V178MiniRaster.tick(world);V178MapInfo.tick(world);return;''')
p.write_text(s,"utf8")

p=J/"client/V179CaveMap.java";s=p.read_text("utf8")
s=once(s," private static final int LIVE_RADIUS=4,LIVE_COLUMNS=(LIVE_RADIUS*2+1)*(LIVE_RADIUS*2+1);",r''' private static final int LIVE_RADIUS=4,LIVE_COLUMNS=(LIVE_RADIUS*2+1)*(LIVE_RADIUS*2+1);
 private static final int XSX_DIRTY_CAVE_LIMIT=16384;
 private static final java.util.LinkedHashSet<Long> XSX_DIRTY_CAVE=new java.util.LinkedHashSet<>();''')
s=once(s," private static boolean startTile(ClientLevel w,int x,int z,int y,boolean overwrite){",r''' // A cave pixel depends on the sampled block and its five blocks below.
 // Therefore one changed block affects at most six Y layers in its column.
 private static boolean xsxHasCachedSection(SectionKey key){
  return SECTIONS.containsKey(key)||(background!=null&&background.key.equals(key))
     ||(foreground!=null&&sectionKey(foreground.x,foreground.z,foreground.y).equals(key));
 }
 public static void xsxMapChanged(ClientLevel w,BlockPos at){
  if(owner.get()!=w)return;
  int x=at.getX()>>4,z=at.getZ()>>4,y=at.getY();
  SectionKey low=sectionKey(x,z,y),high=sectionKey(x,z,y+5);
  if(!xsxHasCachedSection(low)&&!xsxHasCachedSection(high))return;
  long key=at.asLong();
  if(XSX_DIRTY_CAVE.contains(key))return;
  if(XSX_DIRTY_CAVE.size()>=XSX_DIRTY_CAVE_LIMIT){
   // Extreme bulk edits: invalidate the affected sections rather than
   // retaining a stale cache or doing unbounded work on the packet thread.
   xsxInvalidateSection(low);
   if(!low.equals(high))xsxInvalidateSection(high);
   return;
  }
  XSX_DIRTY_CAVE.add(key);
 }
 private static boolean xsxInvalidateSection(SectionKey key){
  Section old=SECTIONS.remove(key);
  if(old!=null&&Math.floorDiv(slice,16)==key.y())revision++;
  if(foreground!=null&&sectionKey(foreground.x,foreground.z,foreground.y).equals(key))foreground=null;
  if(background!=null&&background.key.equals(key))background=null;
  return old!=null;
 }
 public static void xsxMapChunkLoaded(ClientLevel w,int cx,int cz){
  if(owner.get()!=w)return;
  boolean removed=false;
  int min=Math.floorDiv(w.getMinY(),16),max=Math.floorDiv(w.getMinY()+w.getHeight()-1,16);
  for(int sy=min;sy<=max;sy++)removed|=xsxInvalidateSection(new SectionKey(cx,cz,sy));
  if(removed){activeCursor=0;prefetchCursor=0;}
 }
 private static void xsxDrainCave(ClientLevel w,long deadline){
  boolean changed=false;
  for(int n=0;n<96&&!XSX_DIRTY_CAVE.isEmpty()&&System.nanoTime()<deadline;n++){
   BlockPos at=BlockPos.of(XSX_DIRTY_CAVE.removeFirst());
   int x=at.getX(),z=at.getZ(),cx=x>>4,cz=z>>4;
   if(!w.hasChunk(cx,cz)){
    xsxInvalidateSection(sectionKey(cx,cz,at.getY()));
    xsxInvalidateSection(sectionKey(cx,cz,at.getY()+5));
    continue;
   }
   int index=(x&15)+16*(z&15);
   int last=Math.min(w.getMinY()+w.getHeight()-1,at.getY()+5);
   for(int y=Math.max(w.getMinY(),at.getY());y<=last;y++){
    SectionKey key=sectionKey(cx,cz,y);
    int[] tile=exact(cx,cz,y);
    boolean fg=foreground!=null&&foreground.x==cx&&foreground.z==cz
          &&foreground.y==y&&index<foreground.column;
    boolean bg=background!=null&&background.key.equals(key);
    if(bg&&index==background.column){
     // The vertical carry-floor state may already include the old block.
     // Restart this one column, never the whole section.
     background.y=background.lowest;
     background.floorY=Integer.MIN_VALUE;background.floorColor=0;
    }
    boolean bgDone=bg&&index<background.column;
    if(tile==null&&!fg&&!bgDone)continue;
    int fresh=color(w,x,z,y);
    if(tile!=null&&tile[index]!=fresh){tile[index]=fresh;if(y==slice)changed=true;}
    if(fg)foreground.pixels[index]=fresh;
    if(bgDone)background.data.layers[Math.floorMod(y,16)][index]=fresh;
   }
  }
  if(changed)revision++;
 }
 private static boolean startTile(ClientLevel w,int x,int z,int y,boolean overwrite){''')
s=once(s,"   SECTIONS.clear();foreground=null;background=null;owner=new WeakReference<>(world);","   SECTIONS.clear();XSX_DIRTY_CAVE.clear();foreground=null;background=null;owner=new WeakReference<>(world);")
# Prioritize real edits over speculative prefetch. The whole cave sampler
# retains its existing 1.2ms deadline; idle queue costs only a cheap check.
s=once(s,"  boolean ready=exact(cx,cz,desired)!=null;","  if(!XSX_DIRTY_CAVE.isEmpty())xsxDrainCave(world,begin+450_000L);\n  boolean ready=exact(cx,cz,desired)!=null;")
assert "BUDGET_NS=1_200_000L" in s
assert s.count("SECTIONS.clear()")==1 and "getChunk(" not in s
p.write_text(s,"utf8")
print("V179_V26_MAP_BLOCK_UPDATES_CHUNK_RELOAD_CAVE_DIRTY_COLUMNS_SOURCE_PASS")
