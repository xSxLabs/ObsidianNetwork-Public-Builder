#!/usr/bin/env python3
"""Render the Copy Paster's shared placement plan as real block models."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/client"
def edit(rel,old,new):
 p=J/rel;s=p.read_text("utf8")
 assert s.count(old)==1,(rel,old[:160],s.count(old))
 p.write_text(s.replace(old,new,1),"utf8")
edit("V179BuildingPreviewClient.java",
 " private static List<V179BuilderJobs.Change> preview=List.of();",
 r''' private static List<V179BuilderJobs.Change> preview=List.of();
 public static List<V179BuilderJobs.Change> pasteGhost(Minecraft mc){
  if(mc.player==null||mc.level==null||world!=mc.level||mc.screen!=null
     ||mc.player.isSpectator()||mc.player.isShiftKeyDown()
     ||!(mc.player.getMainHandItem().getItem() instanceof V179BuildingTool item)
     ||item.kind()!=V179BuildingTool.Kind.COPY_PASTER
     ||!ItemStack.matches(mc.player.getMainHandItem(),tool)
     ||!(mc.hitResult instanceof BlockHitResult target)
     ||target.getType()!=HitResult.Type.BLOCK
     ||!target.getBlockPos().equals(hit)||target.getDirection()!=face)return List.of();
  return preview;
 }''')
# Preserve marker preview for wand/exchanger. Copy Paster uses persistent
# real block models and existing HUD, not a second particle representation.
edit("V179BuildingPreviewClient.java",
 "  int count=preview.size(),cap=Math.min(64,count);",
 "  if(item.kind()==V179BuildingTool.Kind.COPY_PASTER)return;\n  int count=preview.size(),cap=Math.min(64,count);")
edit("V173WorldGhostRenderer.java",
 "  map(mc,ev,camera);",
 "  xsxCopyPasterGhost(mc,ev,camera);\n  map(mc,ev,camera);")
edit("V173WorldGhostRenderer.java",
 " private static void blueprint(Minecraft mc,SubmitCustomGeometryEvent ev,Vec3 cam,",
 r''' private static void xsxCopyPasterGhost(Minecraft mc,SubmitCustomGeometryEvent ev,Vec3 cam){
  // Same cached list as the server's paste planner, including rotation,
  // mirror, offset and destination occupancy. No plan decoding per frame.
  int remaining=1024;
  for(var change:V179BuildingPreviewClient.pasteGhost(mc)){
   if(remaining--<=0)break;
   BlockPos p=change.pos();
   if(!mc.level.hasChunkAt(p)||!mc.level.getBlockState(p).isAir())continue;
   BlockState state=change.replacement();
   drawSized(mc,ev,cam,state,p.getX()+.01,p.getY()+.01,p.getZ()+.01,.98,.98,.98);
   BlockPos mate=dev.obsidiannetwork.building.V179BuildingStates.mate(p,state);
   if(mate!=null&&remaining>0&&mc.level.hasChunkAt(mate)&&mc.level.getBlockState(mate).isAir()){
    remaining--;
    drawSized(mc,ev,cam,dev.obsidiannetwork.building.V179BuildingStates.mateState(state),
       mate.getX()+.01,mate.getY()+.01,mate.getZ()+.01,.98,.98,.98);
   }
  }
 }
 private static void blueprint(Minecraft mc,SubmitCustomGeometryEvent ev,Vec3 cam,''')
print("V179_V27_COPY_PASTER_REAL_BLOCK_GHOST_SHARED_PASTE_PLAN_SOURCE_PASS")
