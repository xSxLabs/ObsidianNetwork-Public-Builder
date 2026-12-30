#!/usr/bin/env python3
"""v26: live tunnel detection and bounded near-player cave-cache repair."""
import os
from pathlib import Path
p=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/client/V179CaveMap.java"
s=p.read_text("utf8")
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:160],s.count(a))
 s=s.replace(a,b,1)
# Heightmaps alone are insufficient for recently modified underground blocks.
# Read actual roof/side blocks. No skylight requirement (torches, shaders and
# dimensions have no effect). Retain the older tree and deep-shaft checks.
replace("  boolean covered=roofCovered(world,at,eyeY);\n  if(!covered)covered=xsxEnclosedShaft(world,at,eyeY);",r'''  boolean covered=xsxLiveTunnel(world,at,eyeY)||roofCovered(world,at,eyeY);
  if(!covered)covered=xsxEnclosedShaft(world,at,eyeY);''')
replace(" private static boolean xsxEnclosedShaft(ClientLevel world,BlockPos at,int eyeY){",r''' private static boolean xsxRoofSolid(ClientLevel w,int x,int y,int z){
  if(y<w.getMinY()||y>=w.getMinY()+w.getHeight()||!w.hasChunk(x>>4,z>>4))return false;
  ROOF_POS.set(x,y,z);
  BlockState state=w.getBlockState(ROOF_POS);
  return !state.isAir()&&!state.is(BlockTags.LEAVES)&&!state.is(BlockTags.LOGS)
     &&state.getFluidState().isEmpty()&&!state.getCollisionShape(w,ROOF_POS).isEmpty();
 }
 private static boolean xsxLiveTunnel(ClientLevel w,BlockPos at,int eyeY){
  int x=at.getX(),z=at.getZ();
  // Detect an actual ceiling in a hand-mined two-high tunnel immediately,
  // even if its heightmap or light update is not ready.
  for(int y=eyeY+1;y<=eyeY+8;y++)if(xsxRoofSolid(w,x,y,z))return true;
  // At entrances and under open shafts, recognize opposite solid walls.
  // Require two vertical blocks on each side to avoid surface shrubs.
  boolean east=xsxRoofSolid(w,x+1,eyeY,z)&&xsxRoofSolid(w,x+1,eyeY+1,z);
  boolean west=xsxRoofSolid(w,x-1,eyeY,z)&&xsxRoofSolid(w,x-1,eyeY+1,z);
  boolean north=xsxRoofSolid(w,x,eyeY,z-1)&&xsxRoofSolid(w,x,eyeY+1,z-1);
  boolean south=xsxRoofSolid(w,x,eyeY,z+1)&&xsxRoofSolid(w,x,eyeY+1,z+1);
  return (east&&west)||(north&&south);
 }
 private static boolean xsxEnclosedShaft(ClientLevel world,BlockPos at,int eyeY){''')
# Enter cave mode on the first positive observation; retain debounce when
# leaving. Sample once per tick, not per rendered frame.
replace("now-autoLastTick<4","now-autoLastTick<1")
replace("  }else if(covered!=autoCandidate){",r'''  }else if(covered){
   autoActive=autoCandidate=true;autoSamples=0;
  }else if(covered!=autoCandidate){''')
replace(" private static int activeCursor,refreshCursor,prefetchCursor;",r''' private static int activeCursor,refreshCursor,prefetchCursor;
 private static int liveX=Integer.MIN_VALUE,liveZ=Integer.MIN_VALUE,liveY=Integer.MIN_VALUE,liveCursor;
 private static final int LIVE_RADIUS=4,LIVE_COLUMNS=(LIVE_RADIUS*2+1)*(LIVE_RADIUS*2+1);''')
replace(" private static boolean startTile(ClientLevel w,int x,int z,int y,boolean overwrite){",r''' // Repair only already cached columns near the player. New tiles are
 // still produced by the existing foreground sampler. Revisit the center
 // first after moving, and patch an in-flight foreground tile too.
 private static void xsxRepairLive(ClientLevel w,int x,int z,int y,long deadline){
  if(liveX!=x||liveZ!=z||liveY!=y){liveX=x;liveZ=z;liveY=y;liveCursor=0;}
  boolean changed=false;
  for(int n=0;n<LIVE_COLUMNS&&System.nanoTime()<deadline;n++){
   long offset=offset(liveCursor);liveCursor=(liveCursor+1)%LIVE_COLUMNS;
   int bx=x+(int)(offset>>32),bz=z+(int)offset;
   int cx=bx>>4,cz=bz>>4;
   if(!w.hasChunk(cx,cz))continue;
   int[] tile=exact(cx,cz,y);
   if(tile==null)continue;
   int index=(bx&15)+16*(bz&15);
   int fresh=color(w,bx,bz,y);
   if(tile[index]!=fresh){tile[index]=fresh;changed=true;}
   if(foreground!=null&&foreground.x==cx&&foreground.z==cz&&foreground.y==y
      &&index<foreground.column)foreground.pixels[index]=fresh;
  }
  if(changed&&y==slice)revision++;
 }
 private static boolean startTile(ClientLevel w,int x,int z,int y,boolean overwrite){''')
replace("   activeCursor=refreshCursor=prefetchCursor=0;revision++;",r'''   activeCursor=refreshCursor=prefetchCursor=0;
   liveX=liveY=liveZ=Integer.MIN_VALUE;liveCursor=0;revision++;''')
# Preserve the desired layer as well as the current visible layer if the
# player moves while an older background task is in flight.
replace("  if(old!=null&&Math.floorDiv(slice,16)==task.key.y()){\n   int index=Math.floorMod(slice,16);\n   if(old.layers[index]!=null)task.data.layers[index]=old.layers[index];\n  }",r'''  if(old!=null){
   if(Math.floorDiv(slice,16)==task.key.y()){
    int index=Math.floorMod(slice,16);
    if(old.layers[index]!=null)task.data.layers[index]=old.layers[index];
   }
   if(Math.floorDiv(desired,16)==task.key.y()){
    int index=Math.floorMod(desired,16);
    if(old.layers[index]!=null)task.data.layers[index]=old.layers[index];
   }
  }''')
# Repair within the existing 1.2 ms global cave sampling budget. Do not
# allocate another image, load chunks, or introduce a second tick listener.
replace("  sampleForeground(world,desired,cx,cz,count,tick,activeDeadline);",r'''  if(ready)xsxRepairLive(world,player.blockPosition().getX(),player.blockPosition().getZ(),
      desired,begin+200_000L);
  sampleForeground(world,desired,cx,cz,count,tick,activeDeadline);''')
assert "BUDGET_NS=1_200_000L" in s
assert s.count("SECTIONS.clear()")==1
assert "getChunk(" not in s
p.write_text(s,"utf8")
print("V179_V26_LIVE_DUG_TUNNEL_DETECTION_AND_CACHE_REPAIR_SOURCE_PASS")
