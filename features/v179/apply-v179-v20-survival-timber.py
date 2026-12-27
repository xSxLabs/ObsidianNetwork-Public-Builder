#!/usr/bin/env python3
"""v20 follow-up: bounded Nether timber, no OP requirement for ordinary controllers."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
p=J/"multitool/MultitoolItem.java";s=p.read_text("utf8")
anchor="  if(logs&&!hasLeaves(server,pos))return result;"
s=replace(s,anchor,r'''  if(logs&&xsxNetherStem(state)){
   CHAIN.set(true);
   try{xsxNetherTimber(server,player,stack,state,pos);}
   finally{CHAIN.remove();}
   return result;
  }
'''+anchor)
pos=s.rfind("}")
s=s[:pos]+r'''
 // V179_V20_NETHER_TIMBER: bounded connected stems and matching canopy only.
 private static boolean xsxNetherStem(BlockState s){
  return s.is(Blocks.CRIMSON_STEM)||s.is(Blocks.WARPED_STEM);
 }
 private static boolean xsxNetherCanopy(BlockState s,boolean crimson){
  return s.is(crimson?Blocks.NETHER_WART_BLOCK:Blocks.WARPED_WART_BLOCK)||s.is(Blocks.SHROOMLIGHT);
 }
 private static boolean xsxTimberBounds(BlockPos p,BlockPos root){
  return Math.abs(p.getX()-root.getX())<=12&&Math.abs(p.getY()-root.getY())<=32
   &&Math.abs(p.getZ()-root.getZ())<=12;
 }
 private static boolean xsxTimberAllowed(ServerLevel w,ServerPlayer p,BlockPos at){
  return w.hasChunkAt(at)&&w.mayInteract(p,at)&&dev.obsidiannetwork.claims.V178Claims.mayModify(w,at,p.getUUID());
 }
 private static void xsxNetherTimber(ServerLevel w,ServerPlayer p,ItemStack tool,BlockState original,BlockPos root){
  if(!xsxTimberAllowed(w,p,root))return;
  boolean crimson=original.is(Blocks.CRIMSON_STEM);
  Block stem=crimson?Blocks.CRIMSON_STEM:Blocks.WARPED_STEM;
  var seen=new HashSet<BlockPos>();
  var stems=new java.util.ArrayList<BlockPos>();
  var queue=new ArrayDeque<BlockPos>();
  var canopy=new ArrayDeque<BlockPos>();
  var canopySeen=new HashSet<BlockPos>();
  seen.add(root.immutable());queue.add(root.immutable());
  // Plan from connected stems before breaking anything else. Require actual
  // attached foliage so a plain stem structure is not treated as a tree.
  while(!queue.isEmpty()&&stems.size()<LOG_LIMIT){
   BlockPos at=queue.removeFirst();stems.add(at);
   for(int dx=-1;dx<=1;dx++)for(int dy=-1;dy<=1;dy++)for(int dz=-1;dz<=1;dz++){
    if(dx==0&&dy==0&&dz==0)continue;
    BlockPos next=at.offset(dx,dy,dz);
    if(!xsxTimberBounds(next,root)||!seen.add(next)||!xsxTimberAllowed(w,p,next))continue;
    BlockState n=w.getBlockState(next);
    if(n.is(stem)&&stems.size()+queue.size()<LOG_LIMIT)queue.add(next);
    else if(xsxNetherCanopy(n,crimson)&&canopySeen.add(next)&&canopy.size()<LEAF_LIMIT)canopy.add(next);
   }
  }
  if(canopy.isEmpty())return;
  for(BlockPos at:stems){
   if(at.equals(root))continue;
   if(tool.isEmpty()||!xsxTimberAllowed(w,p,at)||!w.getBlockState(at).is(stem)||!p.gameMode.destroyBlock(at))return;
  }
  // Normal player break path preserves claim/event permissions, drops and tool wear.
  int removed=0;
  while(!canopy.isEmpty()&&removed<LEAF_LIMIT&&!tool.isEmpty()){
   BlockPos at=canopy.removeFirst();
   if(!xsxTimberAllowed(w,p,at)||!xsxNetherCanopy(w.getBlockState(at),crimson))continue;
   if(!p.gameMode.destroyBlock(at))continue;
   removed++;
   for(int dx=-1;dx<=1;dx++)for(int dy=-1;dy<=1;dy++)for(int dz=-1;dz<=1;dz++){
    if(dx==0&&dy==0&&dz==0)continue;
    BlockPos next=at.offset(dx,dy,dz);
    if(!xsxTimberBounds(next,root)||!canopySeen.add(next)||!xsxTimberAllowed(w,p,next))continue;
    if(xsxNetherCanopy(w.getBlockState(next),crimson)&&canopy.size()+removed<LEAF_LIMIT)canopy.add(next);
   }
  }
 }
'''+s[pos:]
p.write_text(s,"utf8")
# Existing mob fixture: normal player must configure both controllers.
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
anchor='System.out.println("V179_V20_MOB_CAPTURE_LOOT_COPPER_LEATHER_PASS");'
s=replace(s,anchor,anchor+r'''
     {
      var time20=ObsidianNetwork.V179_NETWORK_TIME_CONTROLLER.get();
      var weather20=ObsidianNetwork.V179_NETWORK_WEATHER_CONTROLLER.get();
      w.setBlock(p18,time20.defaultBlockState(),3);
      if(!time20.allowed(w,p18,player18)||!time20.action(w,p18,player18,3)||time20.value(w,p18,1)!=3)
       throw new IllegalStateException("v20 time controller denied normal player");
      w.setBlock(p18,weather20.defaultBlockState(),3);
      if(!weather20.allowed(w,p18,player18)||!weather20.action(w,p18,player18,1)||weather20.value(w,p18,1)!=1)
       throw new IllegalStateException("v20 weather controller denied normal player");
      w.setBlock(p18,net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(),3);
      System.out.println("V179_V20_SURVIVAL_WORLD_CONTROLLERS_PASS");
     }
''')
p.write_text(s,"utf8")
# Report only method names and source locations, not private source snippets.
pattern=re.compile(r'\b(?:hasPermissions?|getProfilePermissions|isOp|performPrefixedCommand|LEVEL_GAMEMASTERS|LEVEL_ADMINS|LEVEL_OWNERS)\b')
for p in sorted(J.rglob("*.java")):
 if "build103" in p.parts:continue
 for line_no,line in enumerate(p.read_text("utf8",errors="replace").splitlines(),1):
  hits=sorted(set(pattern.findall(line)))
  if hits:print("V179_OP_AUDIT",p.relative_to(J),line_no,",".join(hits))
print("V179_V20_NETHER_TIMBER_SURVIVAL_CONTROLLERS_SOURCE_PASS")
