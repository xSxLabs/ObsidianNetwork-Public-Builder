#!/usr/bin/env python3
"""Shared look-relative gadget rotation and real block previews.
Native neighbour shapes take precedence over a pane's isolated orientation."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def once(s,a,b):
 assert s.count(a)==1,(a[:160],s.count(a))
 return s.replace(a,b,1)
def tool(s):
 s=once(s,'   write(tool,"replacement",V177SchematicStore.serialize(sample));',
 '''   write(tool,"replacement",V177SchematicStore.serialize(sample));
   write(tool,"replacement_yaw",Integer.toString(xsxLookIndex(p.getDirection())));''')
 s=once(s,'write(tool,"plan",plan);write(tool,"corner","");',
 '''write(tool,"plan",plan);write(tool,"corner","");
    write(tool,"copy_yaw",Integer.toString(xsxLookIndex(p.getDirection())));''')
 s=once(s,'private List<V179BuilderJobs.Change> pastePlan(Level world,ItemStack tool,',
 'private List<V179BuilderJobs.Change> pastePlan(Level world,Player p,ItemStack tool,')
 s=once(s,'pastePlan(world,tool,hit,face,pos->V179BuilderJobs.allowed(world,p,pos))',
 'pastePlan(world,p,tool,hit,face,pos->V179BuilderJobs.allowed(world,p,pos))')
 s=once(s,'pastePlan(world,tool,hit,face,loaded)','pastePlan(world,p,tool,hit,face,loaded)')
 s=once(s,'int turn=rotation(tool);boolean mirrored=mirror(tool)==1;',
 'int turn=Math.floorMod(rotation(tool)+xsxLookTurn(p,tool,"copy_yaw"),4);boolean mirrored=mirror(tool)==1;')
 a='replacement=V179BuildingStates.placement(V177SchematicStore.toState(target));'
 assert s.count(a)==2
 s=s.replace(a,'''replacement=V179BuildingStates.xsxGadgetRotate(
       V179BuildingStates.placement(V177SchematicStore.toState(target)),
       xsxLookTurn(p,tool,"replacement_yaw"),p.getDirection());''')
 s=once(s,' public Kind kind(){return kind;}',r''' // Absolute north reference for legacy selections without saved facing.
 public static int xsxLookIndex(Direction d){
  return switch(d){case EAST->1;case SOUTH->2;case WEST->3;default->0;};
 }
 private static int xsxLookTurn(Player p,ItemStack tool,String key){
  return Math.floorMod(xsxLookIndex(p.getDirection())-setting(tool,key,0,3),4);
 }
 public Kind kind(){return kind;}''')
 # Resolve each exchanger destination in both the preview and server planner.
 a='   BlockPos mate=V179BuildingStates.mate(dest,placed);'
 s=once(s,a,'''   if(kind==Kind.EXCHANGER)placed=V179BuildingStates.xsxExchangerConnections(world,dest,placed);
'''+a)
 return s
edit("building/V179BuildingTool.java",tool)
def states(s):
 a=' public static BlockState xsxConnectedPlacement(ServerLevel w,BlockPos pos,BlockState proposed){'
 s=once(s,a,r''' public static BlockState xsxGadgetRotate(BlockState state,int turns,Direction look){
  state=state.rotate(switch(Math.floorMod(turns,4)){
   case 1->net.minecraft.world.level.block.Rotation.CLOCKWISE_90;
   case 2->net.minecraft.world.level.block.Rotation.CLOCKWISE_180;
   case 3->net.minecraft.world.level.block.Rotation.COUNTERCLOCKWISE_90;
   default->net.minecraft.world.level.block.Rotation.NONE;});
  // For an isolated pane, use a straight plane perpendicular to the look.
  // Connected panes keep their rotated shape; vanilla joins actual neighbours.
  if(state.getBlock() instanceof net.minecraft.world.level.block.IronBarsBlock
      &&!xsxPaneHasArm(state)){
   boolean eastWest=look.getAxis()==Direction.Axis.Z;
   state=state.setValue(BlockStateProperties.EAST,eastWest)
      .setValue(BlockStateProperties.WEST,eastWest)
      .setValue(BlockStateProperties.NORTH,!eastWest)
      .setValue(BlockStateProperties.SOUTH,!eastWest);
  }
  return state;
 }
 private static boolean xsxPaneHasArm(BlockState state){
  return state.getValue(BlockStateProperties.NORTH)||state.getValue(BlockStateProperties.SOUTH)
    ||state.getValue(BlockStateProperties.EAST)||state.getValue(BlockStateProperties.WEST);
 }
 public static BlockState xsxExchangerConnections(Level w,BlockPos pos,BlockState proposed){
  BlockState resolved=xsxConnectedPlacement(w,pos,proposed);
  if(proposed.getBlock() instanceof net.minecraft.world.level.block.IronBarsBlock
      &&!xsxPaneHasArm(resolved))return proposed;
  return resolved;
 }
 public static BlockState xsxConnectedPlacement(Level w,BlockPos pos,BlockState proposed){''')
 return s
edit("building/V179BuildingStates.java",states)
def jobs(s):
 a='  if(c.old()==c.replacement())return false;'
 return once(s,a,r'''  if(!j.undo&&j.key.kind()==V179BuildingTool.Kind.EXCHANGER){
   BlockState adjusted=V179BuildingStates.xsxExchangerConnections(w,pos,c.replacement());
   if(adjusted!=c.replacement())c=new Change(pos,c.old(),adjusted,c.face());
  }
'''+a)
edit("building/V179BuilderJobs.java",jobs)
def preview(s):
 s=once(s,'||item.kind()!=V179BuildingTool.Kind.COPY_PASTER','||item.kind()==V179BuildingTool.Kind.WAND')
 s=once(s,'||target.getType()!=HitResult.Type.BLOCK\n     ||!target.getBlockPos().equals(hit)||target.getDirection()!=face)',
 '||target.getType()!=HitResult.Type.BLOCK\n     ||!target.getBlockPos().equals(hit)||target.getDirection()!=face||look!=mc.player.getDirection())')
 s=once(s,'if(item.kind()==V179BuildingTool.Kind.COPY_PASTER)return;',
 'if(item.kind()!=V179BuildingTool.Kind.WAND)return;')
 return s
edit("client/V179BuildingPreviewClient.java",preview)
def renderer(s):
 a='''   if(!mc.level.hasChunkAt(p)||!mc.level.getBlockState(p).isAir())continue;
   BlockState state=change.replacement();
   drawSized(mc,ev,cam,state,p.getX()+.01,p.getY()+.01,p.getZ()+.01,.98,.98,.98);'''
 b='''   if(!mc.level.hasChunkAt(p)||mc.level.getBlockState(p)!=change.old())continue;
   BlockState state=change.replacement();
   // Exchanger target is occupied: render the actual replacement model
   // on the exposed clicked side instead of hiding thin panes inside stone.
   boolean exchange=!change.old().isAir();
   BlockPos ghost=exchange?p.relative(change.face()):p;
   if(!mc.level.hasChunkAt(ghost)||(exchange&&!mc.level.getBlockState(ghost).isAir()))continue;
   drawSized(mc,ev,cam,state,ghost.getX()+.01,ghost.getY()+.01,ghost.getZ()+.01,.98,.98,.98);'''
 s=once(s,a,b)
 s=once(s,'''    drawSized(mc,ev,cam,dev.obsidiannetwork.building.V179BuildingStates.mateState(state),
       mate.getX()+.01,mate.getY()+.01,mate.getZ()+.01,.98,.98,.98);''',
 '''    BlockPos ghostMate=exchange?mate.relative(change.face()):mate;
    if(mc.level.hasChunkAt(ghostMate)&&mc.level.getBlockState(ghostMate).isAir())
     drawSized(mc,ev,cam,dev.obsidiannetwork.building.V179BuildingStates.mateState(state),
       ghostMate.getX()+.01,ghostMate.getY()+.01,ghostMate.getZ()+.01,.98,.98,.98);''')
 return s
edit("client/V173WorldGhostRenderer.java",renderer)
def screen(s):
 s=once(s,'Component.literal("Rotate: "+menu.value(4)*90+"°")','Component.literal("Look + "+menu.value(4)*90+"°")')
 s=once(s,'Paste: right-click target','Paste: aim to rotate, right-click')
 return s
edit("client/V179BuildingToolScreen.java",screen)
print("V179_V27_GADGET_LOOK_ROTATION_REAL_BLOCK_PREVIEW_SOURCE_PASS")
