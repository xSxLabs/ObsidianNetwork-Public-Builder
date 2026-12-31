#!/usr/bin/env python3
"""Three native Villager spawn eggs with fixed initial professions.
Release number is assigned at delivery; patch identifier is internal only."""
import os,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
A=R/"assets/obsidiannetwork"
D=R/"data/obsidiannetwork"
O="obsidiannetwork:"
prof=[
 ("network_technician","Network Technician","#3472a0","#a1e6ff"),
 ("network_engineer","Network Engineer","#834c9e","#d9b0ff"),
 ("network_nuclear_engineer","Network Nuclear Engineer","#b48926","#9bec60")]
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
def edit(p,a,b):
 s=p.read_text("utf8");assert s.count(a)==1,(p,a,s.count(a));p.write_text(s.replace(a,b,1),"utf8")
main=J/"ObsidianNetwork.java"
fields="";tab=""
for name,label,color,light in prof:
 ident=name+"_spawn_egg";field="V42_"+name.upper()+"_EGG"
 fields+=f'''   public static final DeferredItem<net.minecraft.world.item.SpawnEggItem> {field} =
     ITEMS.registerItem("{ident}",p->dev.obsidiannetwork.village.V42VillagerEggs.make(p,"{name}"));
'''
 tab+=f"            output.accept((ItemLike){field}.get());\n"
 put(A/"items"/(ident+".json"),{"model":{"type":"minecraft:model","model":O+"item/"+ident}})
 put(A/"models/item"/(ident+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":O+"item/"+ident}})
 im=Image.new("RGBA",(16,16),(0,0,0,0));d=ImageDraw.Draw(im)
 d.polygon([(6,1),(9,1),(11,3),(13,6),(14,9),(14,12),(12,14),(4,14),(2,12),(2,9),(3,6),(5,3)],fill="#292332")
 d.polygon([(6,2),(9,2),(11,4),(12,6),(13,9),(13,12),(11,13),(5,13),(3,12),(3,9),(4,6),(6,4)],fill="#ba9671")
 d.polygon([(6,2),(8,2),(10,4),(10,6),(8,7),(5,6),(4,7),(5,4)],fill="#e5caa1")
 for coords in [(6,4,7,5),(10,6,11,7),(4,8,5,9),(8,9,10,11),(11,11,12,12),(5,12,6,12)]:
  d.rectangle(coords,fill=color)
 d.point((6,4),fill=light);d.point((8,9),fill=light);d.point((10,6),fill=light)
 im.save(A/"textures/item"/(ident+".png"))
 assert not (D/"recipe"/(ident+".json")).exists()
 for lang in ("en_us","de_de"):
  p=A/"lang"/(lang+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork."+ident]=label+" Spawn Egg";put(p,v)
a="   public static final DeferredItem<net.minecraft.world.item.Item> V40_SILICON ="
edit(main,a,fields+a)
a="            output.accept((ItemLike)V40_SILICON.get());"
edit(main,a,tab+a)
p=J/"village/V42VillagerEggs.java";assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.village;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.component.TypedEntityData;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.SpawnEggItem;
public final class V42VillagerEggs{
 private V42VillagerEggs(){}
 public static SpawnEggItem make(Item.Properties properties,String profession){
  CompoundTag villager=new CompoundTag();
  villager.putString("type","minecraft:plains");
  villager.putString("profession","obsidiannetwork:"+profession);
  villager.putInt("level",1);
  CompoundTag data=new CompoundTag();
  data.put("VillagerData",villager);
  data.putBoolean("VillagerDataFinalized",true);
  // A tiny amount of existing XP preserves the assigned profession without
  // unlocking any higher-level trades. Villagers still need their job site
  // for restocking and follow ordinary villager behaviour.
  data.putInt("Xp",1);
  data.putBoolean("PersistenceRequired",true);
  return new SpawnEggItem(properties.spawnEgg(EntityType.VILLAGER)
   .component(DataComponents.ENTITY_DATA,TypedEntityData.<EntityType<?>>of(EntityType.VILLAGER,data)));
 }
}
''',"utf8")
# JEI: add each egg to the existing villager trading category and explain
# the fixed profession in the handbook. No new recipe or loot distribution.
p=J/"compat/jei/V41HandbookJeiPlugin.java"
a='  ItemStack furnace=mod("electric_furnace");'
edit(p,a,'''  for(String profession:List.of("network_technician","network_engineer","network_nuclear_engineer")){
   ItemStack egg=mod(profession+"_spawn_egg");
   if(!egg.isEmpty())r.addCraftingStation(TRADE,egg.getItem());
  }
'''+a)
a='   List<String> guide=INFO.get(path);'
edit(p,a,'''   if(path.equals("network_technician_spawn_egg")||path.equals("network_engineer_spawn_egg")||path.equals("network_nuclear_engineer_spawn_egg")){
    lines.add(line("Creative spawn egg. Spawns a normal Villager with the selected Network profession at Novice level."));
    lines.add(line("No crafting recipe. See Network Villager Trades for built-in offers. Provide the correct workstation for restocking."));
   }
'''+a)
print("V42_THREE_NATIVE_PROFESSION_SPAWN_EGGS_SOURCE_PASS")
