#!/usr/bin/env python3
"""Normalize reactor-worker cells and direct chamber loot requests to vanilla zombies.
Supports both the native worker type and a structure-only tagged zombie-villager
implementation. This is intentionally independent of worldgen and rendering."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def edit(rel,old,new):
 p=J/rel
 s=p.read_text("utf8")
 assert s.count(old)==1,(rel,old,s.count(old))
 p.write_text(s.replace(old,new,1),"utf8")
p="mobchamber/MobCellItem.java"
edit(p," public static ItemStack filled(EntityType<?> type){",r''' public static EntityType<?> chamberType(EntityType<?> type){
  if(type==null)return null;
  var key=BuiltInRegistries.ENTITY_TYPE.getKey(type);
  if(key!=null&&key.getNamespace().equals("obsidiannetwork")&&
     (key.getPath().equals("zombified_reactor_worker")||key.getPath().startsWith("zombified_reactor_worker_")))
   return EntityType.ZOMBIE;
  return type;
 }
 public static ItemStack filled(EntityType<?> type){
  type=chamberType(type);''')
edit(p,"  return allowedType(result)?result:null;","  result=chamberType(result);\n  return allowedType(result)?result:null;")
edit(p,"  ItemStack result=filled(target.getType());",
r'''  // Only the normal zombie is captured. Never preserve the structure-only
  // worker tag, skin variant, custom entity loot, or any rare drop source.
  ItemStack result=filled(target.entityTags().contains("xsxlabs_reactor_worker")?EntityType.ZOMBIE:chamberType(target.getType()));''')
p="mobchamber/MobChamberLoot.java"
# Normalize direct loot requests too, including caller-created synthetic cells.
edit(p," public static Batch roll(ServerLevel w,BlockPos pos,EntityType<?> type,boolean looting,boolean beheading){",
" public static Batch roll(ServerLevel w,BlockPos pos,EntityType<?> type,boolean looting,boolean beheading){\n  type=MobCellItem.chamberType(type);")
print("V37_REACTOR_WORKER_CHAMBER_TYPE_NORMALIZATION_SOURCE_PASS")
