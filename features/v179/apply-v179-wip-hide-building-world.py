#!/usr/bin/env python3
"""v15: five unfinished devices remain registered but inaccessible and inert."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
D=Path(os.environ["V1_RESOURCE_ROOT"])/"data/obsidiannetwork"
items={
 "network_building_wand":"V179_NETWORK_BUILDING_WAND",
 "network_exchanger":"V179_NETWORK_EXCHANGER",
 "network_copy_paster":"V179_NETWORK_COPY_PASTER",
 "network_weather_controller":"V179_NETWORK_WEATHER_CONTROLLER_ITEM",
 "network_time_controller":"V179_NETWORK_TIME_CONTROLLER_ITEM",
}
def edit(path,old,new):
 p=J/path;s=p.read_text("utf8")
 assert s.count(old)==1,(path,old,s.count(old))
 p.write_text(s.replace(old,new,1),"utf8")
# Separate reversible overlay; do not change working unrelated registrations.
for name,field in items.items():
 edit("ObsidianNetwork.java","            output.accept((ItemLike)"+field+".get());\n","")
 p=D/"recipe"/(name+".json")
 assert p.is_file(),p
 p.unlink()
# Keep old stacks and placed blocks loadable, but never perform world actions.
gate=J/"worldcontrol/V179WipGate.java"
assert not gate.exists(),gate
gate.write_text("""package dev.obsidiannetwork.worldcontrol;
public final class V179WipGate {
 private V179WipGate(){}
 public static boolean enabled(){return false;}
}
""","utf8")
for cls in ("V179TimeControllerBlock","V179WeatherControllerBlock"):
 path="worldcontrol/"+cls+".java"
 edit(path,"  if(!allowed(world,pos,p))return false;","  if(!V179WipGate.enabled()||!allowed(world,pos,p))return false;")
 edit(path,"  if(!(level instanceof ServerLevel world)||!world.getBlockState(pos).is(this))return;","  if(!V179WipGate.enabled())return;\n  if(!(level instanceof ServerLevel world)||!world.getBlockState(pos).is(this))return;")
 edit(path,"  if(level.isClientSide())return InteractionResult.SUCCESS;","  if(!V179WipGate.enabled())return InteractionResult.FAIL;\n  if(level.isClientSide())return InteractionResult.SUCCESS;")
edit("building/V179BuildingTool.java","  if(!(c.getLevel() instanceof ServerLevel world))return InteractionResult.SUCCESS;","  if(!dev.obsidiannetwork.worldcontrol.V179WipGate.enabled())return InteractionResult.FAIL;\n  if(!(c.getLevel() instanceof ServerLevel world))return InteractionResult.SUCCESS;")
edit("building/V179BuilderJobs.java","  if(changes.size()>512||JOBS.size()>=MAX_JOBS)return false;","  if(!dev.obsidiannetwork.worldcontrol.V179WipGate.enabled())return false;\n  if(changes.size()>512||JOBS.size()>=MAX_JOBS)return false;")
# JEI includes registered items even without recipes or Creative entries.
plugin=J/"compat/jei/V179WipItemsJeiPlugin.java"
assert not plugin.exists(),plugin
plugin.parent.mkdir(parents=True,exist_ok=True)
entries=",\n".join("      new net.minecraft.world.item.ItemStack(dev.obsidiannetwork.ObsidianNetwork."+f+".get())" for f in items.values())
plugin.write_text("""package dev.obsidiannetwork.compat.jei;
@mezz.jei.api.JeiPlugin
public final class V179WipItemsJeiPlugin implements mezz.jei.api.IModPlugin {
 @Override public net.minecraft.resources.Identifier getPluginUid(){
  return net.minecraft.resources.Identifier.fromNamespaceAndPath("obsidiannetwork","v179_wip_items_hide");
 }
 @Override public void onRuntimeAvailable(mezz.jei.api.runtime.IJeiRuntime runtime){
  runtime.getIngredientManager().removeIngredientsAtRuntime(
   mezz.jei.api.constants.VanillaTypes.ITEM_STACK,java.util.List.of(
"""+entries+"""
   ));
 }
}
""","utf8")
main=(J/"ObsidianNetwork.java").read_text("utf8")
for name,field in items.items():
 assert field in main and "output.accept((ItemLike)"+field+".get())" not in main,field
 assert not (D/"recipe"/(name+".json")).exists(),name
print("V179_FIVE_WIP_DEVICES_HIDDEN_INERT_REGISTRY_PRESERVED_PASS")
