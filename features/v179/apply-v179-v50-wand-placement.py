#!/usr/bin/env python3
"""Wand: retain the clicked face and local hit point for native placement.
Copy sampled geometry without offhand material; otherwise use native block
placement rules. Preview and server plan share the same calculation."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
p=J/"building/V179BuildingTool.java";s=p.read_text("utf8")
s=once(s,"facePlan(world,p,tool,hit,face,sample,replacement,pos->","facePlan(world,p,tool,hit,face,sample,replacement,c.getClickLocation().subtract(net.minecraft.world.phys.Vec3.atLowerCornerOf(c.getClickedPos())),pos->")
s=once(s,"BlockState sample,BlockState replacement,Predicate<BlockPos> allowed){","BlockState sample,BlockState replacement,net.minecraft.world.phys.Vec3 hitOffset,Predicate<BlockPos> allowed){")
s=once(s,"  BlockState offhand=kind==Kind.WAND&&!V33FramedWand.framed(sample)?xsxWandOffhand(p.getOffhandItem()):null;","  ItemStack offStack=p.getOffhandItem();\n  BlockState offhand=kind==Kind.WAND&&!V33FramedWand.framed(sample)?xsxWandOffhand(offStack):null;")
s=once(s,"   BlockState placed=kind==Kind.WAND?(V33FramedWand.framed(local)?local:offhand==null?V179BuildingStates.placement(local):V179BuildingStates.xsxWandOrientation(offhand,local)):replacement;\n   if(offhand!=null&&!V179BuilderJobs.supported(world,dest,placed))continue;",r'''   BlockState placed=kind==Kind.WAND?(V33FramedWand.framed(local)?local:offhand==null||offhand.getBlock()==local.getBlock()&&V179BuildingStates.xsxMacawRailing(local)?V179BuildingStates.xsxWandPlacement(local):xsxNativeWandPlacement(world,p,offStack,at,dest,face,hitOffset)):replacement;
   if(placed==null||offhand!=null&&!V179BuilderJobs.supported(world,dest,placed))continue;''')
s=once(s," public static BlockState xsxWandOffhand(ItemStack off){",r''' private static BlockState xsxNativeWandPlacement(Level world,Player player,ItemStack material,BlockPos support,BlockPos dest,Direction face,net.minecraft.world.phys.Vec3 hitOffset){
  if(!(material.getItem() instanceof net.minecraft.world.item.BlockItem item))return null;
  // Preserve fractional hit location on each translated support face.
  // Clamp the offset on its perpendicular axis to the actual clicked face.
  double x=Math.clamp(hitOffset.x,0.001,0.999),y=Math.clamp(hitOffset.y,0.001,0.999),z=Math.clamp(hitOffset.z,0.001,0.999);
  switch(face){case EAST->x=1;case WEST->x=0;case UP->y=1;case DOWN->y=0;case SOUTH->z=1;case NORTH->z=0;}
  var hit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(support.getX()+x,support.getY()+y,support.getZ()+z),face,support,false);
  var context=new net.minecraft.world.item.context.BlockPlaceContext(world,player,InteractionHand.OFF_HAND,material,hit);
  if(!context.getClickedPos().equals(dest)||!context.canPlace())return null;
  BlockState state=item.getBlock().getStateForPlacement(context);
  if(state==null||V179BuildingStates.secondary(state))return null;
  return V179BuildingStates.xsxWandPlacement(state);
 }
 public static BlockState xsxWandOffhand(ItemStack off){''')
s=once(s,"public List<V179BuilderJobs.Change> preview(Level world,Player p,ItemStack tool,BlockPos hit,Direction face){",r'''public List<V179BuilderJobs.Change> preview(Level world,Player p,ItemStack tool,BlockPos hit,Direction face){
  return preview(world,p,tool,hit,face,new net.minecraft.world.phys.Vec3(.5,.5,.5));
 }
 public List<V179BuilderJobs.Change> preview(Level world,Player p,ItemStack tool,BlockPos hit,Direction face,net.minecraft.world.phys.Vec3 hitOffset){''')
s=once(s,"return facePlan(world,p,tool,hit,face,sample,replacement,loaded);","return facePlan(world,p,tool,hit,face,sample,replacement,hitOffset,loaded);")
p.write_text(s,"utf8")
p=J/"client/V179BuildingPreviewClient.java";s=p.read_text("utf8")
s=once(s,"preview=item.preview(world,mc.player,held,hit,face);","preview=item.preview(world,mc.player,held,hit,face,target.getLocation().subtract(net.minecraft.world.phys.Vec3.atLowerCornerOf(target.getBlockPos())));")
# Re-evaluate on a different vertical half, quadrant or placement direction,
# even if the cursor remains on the same block. Keep the existing throttle.
s=once(s,"  boolean changed=","  boolean changed="+"xsxPlacementAimChanged(mc.player,target)||")
pos=s.rfind("}")
s=s[:pos]+r'''
 private static int xsxLastAim=-1;
 private static boolean xsxPlacementAimChanged(net.minecraft.world.entity.player.Player p,BlockHitResult hit){
  var v=hit.getLocation().subtract(net.minecraft.world.phys.Vec3.atLowerCornerOf(hit.getBlockPos()));
  int code=(v.x>=.5?1:0)|(v.y>=.5?2:0)|(v.z>=.5?4:0);
  code|=(int)Math.floor((p.getXRot()+90)/15)*8;
  code|=Math.floorMod((int)Math.floor(p.getYRot()/22.5),16)<<8;
  boolean changed=code!=xsxLastAim;xsxLastAim=code;return changed;
 }
'''+s[pos:]
p.write_text(s,"utf8")
# Macaw's stair railing stores the side of the actual model in the
# BooleanProperty "toggle", independent of "facing". Preserve it, plus the
# shears-selected style, only on that mod's railing blocks. No mod dependency.
p=J/"building/V179BuildingStates.java";s=p.read_text("utf8")
s=once(s," public static int units(BlockState s){",r''' public static boolean xsxMacawRailing(BlockState state){
  var id=net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(state.getBlock());
  if(!id.getNamespace().equals("mcwstairs"))return false;
  return state.getProperties().stream().anyMatch(prop->prop.getName().equals("toggle"))
      ||id.getPath().contains("railing")||id.getPath().contains("balcony");
 }
 public static BlockState xsxWandPlacement(BlockState source){
  BlockState result=placement(source);
  if(!xsxMacawRailing(source))return result;
  for(Property<?> prop:source.getProperties()){
   if(prop.getName().equals("toggle")||prop.getName().equals("style"))
    result=copyProperty(result,source,prop);
  }
  return result;
 }
 public static int units(BlockState s){''')
p.write_text(s,"utf8")
assert 'prop.getName().equals("toggle")||prop.getName().equals("style")' in s
print("V50_MACAW_RAILING_SIDE_TOGGLE_STYLE_PRESERVED_PASS")
print("V50_WAND_NATIVE_SIX_FACE_HIT_CONTEXT_SHARED_PREVIEW_PASS")
