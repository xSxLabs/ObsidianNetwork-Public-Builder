#!/usr/bin/env python3
"""Add event-driven Hello Mr. Stark advancement for any complete Power Armor set."""
import os,json,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
A=R/"assets/obsidiannetwork"
D=R/"data/obsidiannetwork"
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
# Use every registered model-backed armor tier, including MK1's unsuffixed IDs.
for slot in ("helmet","chestplate","leggings","boots"):
 ids=sorted("obsidiannetwork:"+p.stem for p in (A/"items").glob("power_armor*.json")
  if re.fullmatch(r"power_armor(?:_mk[0-9]+)?_"+slot,p.stem))
 assert len(ids)==24,(slot,ids)
 put(D/"tags/item"/("stark_"+slot+".json"),{"replace":False,"values":ids})
put(D/"advancement/hello_mr_stark.json",{
 "parent":"minecraft:adventure/root",
 "display":{"icon":{"id":"obsidiannetwork:power_armor_helmet"},"title":{"translate":"advancement.obsidiannetwork.hello_mr_stark.title"},
 "description":{"translate":"advancement.obsidiannetwork.hello_mr_stark.description"},"frame":"task",
 "show_toast":True,"announce_to_chat":True,"hidden":False},
 "criteria":{"full_power_armor":{"trigger":"minecraft:impossible"}},
 "requirements":[["full_power_armor"]]
})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"))
 v["advancement.obsidiannetwork.hello_mr_stark.title"]="Hello Mr. Stark"
 v["advancement.obsidiannetwork.hello_mr_stark.description"]="Wear a complete set of Power Armor."
 put(p,v)
p=J/"powerarmor/V179PowerArmorAdvancement.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.powerarmor;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.Item;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.LivingEquipmentChangeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

/** No tick listener: check only equipment-type changes and joining the world. */
@EventBusSubscriber(modid="obsidiannetwork")
public final class V179PowerArmorAdvancement {
 private V179PowerArmorAdvancement(){}
 private static final Identifier ID=Identifier.parse("obsidiannetwork:hello_mr_stark");
 private static final TagKey<Item> HEAD=tag("helmet"),CHEST=tag("chestplate"),LEGS=tag("leggings"),FEET=tag("boots");
 private static TagKey<Item> tag(String name){return TagKey.create(Registries.ITEM,Identifier.parse("obsidiannetwork:stark_"+name));}
 public static boolean fullSet(ServerPlayer p){
  return p.getItemBySlot(EquipmentSlot.HEAD).is(HEAD)
      &&p.getItemBySlot(EquipmentSlot.CHEST).is(CHEST)
      &&p.getItemBySlot(EquipmentSlot.LEGS).is(LEGS)
      &&p.getItemBySlot(EquipmentSlot.FEET).is(FEET);
 }
 private static void check(ServerPlayer p){
  if(!fullSet(p)||!(p.level() instanceof ServerLevel w))return;
  var advancement=w.getServer().getAdvancements().get(ID);
  if(advancement!=null&&!p.getAdvancements().getOrStartProgress(advancement).isDone())
   p.getAdvancements().award(advancement,"full_power_armor");
 }
 @SubscribeEvent public static void equipment(LivingEquipmentChangeEvent e){
  if(!(e.getEntity() instanceof ServerPlayer p)||e.getFrom().getItem()==e.getTo().getItem())return;
  switch(e.getSlot()){
   case HEAD,CHEST,LEGS,FEET->check(p);
   default->{}
  }
 }
 @SubscribeEvent public static void login(PlayerEvent.PlayerLoggedInEvent e){
  if(e.getEntity() instanceof ServerPlayer p)check(p);
 }
}
''',"utf8")
# Loaded-world regression: all four pieces are required, across different tiers.
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
anchor='System.out.println("V179_V21_ARMED_MOBS_REAL_INTERACTION_CAPTURE_PASS");'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+r'''
     {
      var slotsStark=new net.minecraft.world.entity.EquipmentSlot[]{
       net.minecraft.world.entity.EquipmentSlot.HEAD,net.minecraft.world.entity.EquipmentSlot.CHEST,
       net.minecraft.world.entity.EquipmentSlot.LEGS,net.minecraft.world.entity.EquipmentSlot.FEET};
      var idsStark=new String[]{"power_armor_helmet","power_armor_mk2_chestplate","power_armor_mk24_leggings","power_armor_boots"};
      var oldStark=new ItemStack[4];
      for(int k=0;k<4;k++){oldStark[k]=player18.getItemBySlot(slotsStark[k]).copy();player18.setItemSlot(slotsStark[k],ItemStack.EMPTY);}
      try{
       for(int k=0;k<4;k++){
        if(dev.obsidiannetwork.powerarmor.V179PowerArmorAdvancement.fullSet(player18))throw new IllegalStateException("Stark advancement accepted incomplete armor");
        var itemStark=net.minecraft.core.registries.BuiltInRegistries.ITEM.getOptional(net.minecraft.resources.Identifier.parse("obsidiannetwork:"+idsStark[k])).orElseThrow();
        player18.setItemSlot(slotsStark[k],new ItemStack(itemStark));
       }
       if(!dev.obsidiannetwork.powerarmor.V179PowerArmorAdvancement.fullSet(player18))throw new IllegalStateException("Stark full mixed-tier armor rejected");
       var advancementStark=w.getServer().getAdvancements().get(net.minecraft.resources.Identifier.parse("obsidiannetwork:hello_mr_stark"));
       if(advancementStark==null)throw new IllegalStateException("Stark advancement not loaded");
      }finally{for(int k=0;k<4;k++)player18.setItemSlot(slotsStark[k],oldStark[k]);}
      System.out.println("V179_HELLO_MR_STARK_FULL_SET_PASS");
     }
''',1)
p.write_text(s,"utf8")
print("V179_HELLO_MR_STARK_ADVANCEMENT_SOURCE_PASS")
