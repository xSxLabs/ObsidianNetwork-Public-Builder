#!/usr/bin/env python3
"""Preserve per-source geometry when the wand selects a different material.
Neighbour-derived connections still use the native loaded-only resolver.
No copied NBT, fluid, machine progress or material counts across block types."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/building"
def edit(rel,a,b):
 p=J/rel;s=p.read_text("utf8")
 assert s.count(a)==1,(rel,a[:160],s.count(a))
 p.write_text(s.replace(a,b,1),"utf8")
edit("V179BuildingStates.java"," public static BlockState xsxConnectedPlacement(ServerLevel w,BlockPos pos,BlockState proposed){",r''' // Copy geometry, not arbitrary state. Across block types never inherit
 // counted layers, double slabs, candles, eggs or other material quantities.
 @SuppressWarnings({"rawtypes","unchecked"})
 public static BlockState xsxWandOrientation(BlockState material,BlockState source){
  if(material.getBlock()==source.getBlock())return placement(source);
  BlockState result=material;
  for(Property<?> prop:source.getProperties()){
   String name=prop.getName();
   if(!GEOMETRY.contains(name)||COUNTS.contains(name)||name.equals("open")
       ||name.equals("part")||name.equals("type"))continue;
   Property target=result.getBlock().getStateDefinition().getProperty(name);
   if(target==null)continue;
   // Only properties with an identical meaning/domain can transfer.
   // In particular wall heights are not pane connection booleans.
   if(!target.getPossibleValues().equals(prop.getPossibleValues()))continue;
   Comparable value=source.getValue(prop);
   if(target.getPossibleValues().contains(value))result=result.setValue(target,value);
  }
  // Copy slab position between slab materials, but not free double slabs.
  if(result.hasProperty(BlockStateProperties.SLAB_TYPE)&&source.hasProperty(BlockStateProperties.SLAB_TYPE)){
   SlabType type=source.getValue(BlockStateProperties.SLAB_TYPE);
   if(type!=SlabType.DOUBLE)result=result.setValue(BlockStateProperties.SLAB_TYPE,type);
  }
  return result;
 }
 public static BlockState xsxConnectedPlacement(ServerLevel w,BlockPos pos,BlockState proposed){''')
edit("V179BuildingTool.java",
 "BlockState placed=kind==Kind.WAND?(offhand==null?V179BuildingStates.placement(local):offhand):replacement;",
 "BlockState placed=kind==Kind.WAND?(offhand==null?V179BuildingStates.placement(local):V179BuildingStates.xsxWandOrientation(offhand,local)):replacement;")
# Both actual placement and preview use facePlan, hence identical orientation.
s=(J/"V179BuilderJobs.java").read_text("utf8")
assert "V179BuildingStates.xsxConnectedPlacement(w,pos,c.replacement())" in s
assert "w.markAndNotifyBlock(" in s
s=(J/"V179BuildingStates.java").read_text("utf8")
assert "Block.updateFromNeighbourShapes(proposed,w,pos)" in s
assert "IronBarsBlock" in s and "FenceBlock" in s and "WallBlock" in s and "StairBlock" in s
print("V179_V27_WAND_OFFHAND_ORIENTATION_NATIVE_CONNECTIONS_SOURCE_PASS")
