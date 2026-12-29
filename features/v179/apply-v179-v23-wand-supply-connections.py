#!/usr/bin/env python3
"""v23: retain the selected offhand material while using inventory/backpacks first;
resolve neighbor-dependent block states before the existing atomic placement."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
p=J/"building/V179BuilderJobs.java";s=p.read_text("utf8")
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
a=r'''  if(j.key.kind()==V179BuildingTool.Kind.WAND){
   ItemStack offBlock=p.getOffhandItem();
   if(offBlock.getCount()>=amount&&ItemStack.isSameItemSameComponents(offBlock,wanted))
    return ()->{if(p.getOffhandItem()!=offBlock||offBlock.getCount()<amount||!ItemStack.isSameItemSameComponents(offBlock,wanted))return false;
     offBlock.shrink(amount);inv.setChanged();return true;};
  }'''
assert s.count(a)==1
s=s.replace(a,"",1)
# Inventory implementations may expose offhand as another index: exclude
# that exact stack in the first pass, then try it after all backpack paths.
s=once(s,"   if(s.getCount()>=amount&&ItemStack.isSameItemSameComponents(s,wanted))",
"""   if(j.key.kind()==V179BuildingTool.Kind.WAND&&s==p.getOffhandItem())continue;
   if(s.getCount()>=amount&&ItemStack.isSameItemSameComponents(s,wanted))""")
s=once(s,"  return null;\n }\n private static void restore(",a+"\n  return null;\n }\n private static void restore(")
# The planned replacement already captures the original offhand material.
# Native neighbor shape resolution avoids disconnected panes, bars and
# fences at existing walls and edges. Do not load new chunks or perform
# extra edits outside the established transaction/claim checks.
s=once(s,"  if(c.old()==c.replacement())return false;",r'''  if(!j.undo&&j.key.kind()==V179BuildingTool.Kind.WAND){
   BlockState adjusted=V179BuildingStates.xsxConnectedPlacement(w,pos,c.replacement());
   if(adjusted!=c.replacement())c=new Change(pos,c.old(),adjusted,c.face());
  }
  if(c.old()==c.replacement())return false;''')
p.write_text(s,"utf8")
p=J/"building/V179BuildingStates.java";s=p.read_text("utf8")
s=once(s," public static int units(BlockState s){",r''' public static BlockState xsxConnectedPlacement(ServerLevel w,BlockPos pos,BlockState proposed){
  Block b=proposed.getBlock();
  if(!(b instanceof net.minecraft.world.level.block.IronBarsBlock
     ||b instanceof net.minecraft.world.level.block.FenceBlock
     ||b instanceof net.minecraft.world.level.block.WallBlock
     ||b instanceof net.minecraft.world.level.block.StairBlock))return proposed;
  for(Direction d:SIDES)if(!w.hasChunkAt(pos.relative(d)))return proposed;
  BlockState resolved=Block.updateFromNeighbourShapes(proposed,w,pos);
  return resolved.getBlock()==b?resolved:proposed;
 }
 public static int units(BlockState s){''')
p.write_text(s,"utf8")
print("V179_V23_WAND_INVENTORY_BACKPACK_FIRST_NATIVE_CONNECTIONS_SOURCE_PASS")
