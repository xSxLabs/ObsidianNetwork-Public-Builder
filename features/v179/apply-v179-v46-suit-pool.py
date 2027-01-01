#!/usr/bin/env python3
"""Conserved proportional worn armor FE; no persistent pool or second battery."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def edit(path,fn):
 p=J/path;s=p.read_text("utf8");n=fn(s);assert n!=s,path;p.write_text(n,"utf8")
def body(s,signature,replacement):
 a=s.index(signature);b=s.index("{",a);depth=1;i=b+1
 while depth:
  if s[i]=="{":depth+=1
  if s[i]=="}":depth-=1
  i+=1
 return s[:b+1]+replacement+s[i-1:]
(J/"powerarmor/V46SuitEnergy.java").write_text(r'''package dev.obsidiannetwork.powerarmor;
import dev.obsidiannetwork.core.EnergyTool;
import net.minecraft.world.entity.player.Player;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V46SuitEnergy{
 private V46SuitEnergy(){}
 private static boolean armor(ItemStack s){return s.getItem() instanceof PowerArmorItem;}
 public static long total(Player p){
  long sum=0;for(var slot:PowerArmorRuntime.SLOTS){var s=p.getItemBySlot(slot);if(armor(s))sum+=EnergyTool.energy(s);}return sum;
 }
 public static long capacity(Player p){
  long sum=0;for(var slot:PowerArmorRuntime.SLOTS){var s=p.getItemBySlot(slot);if(armor(s))sum+=EnergyTool.capacity(s);}return sum;
 }
 private static long proportional(long energy,long cumulative,long cap){
  if(energy==0||cumulative==0)return 0;
  if(energy==cap)return cumulative;
  if(energy<=Long.MAX_VALUE/cumulative)return energy*cumulative/cap;
  return java.math.BigInteger.valueOf(energy).multiply(java.math.BigInteger.valueOf(cumulative)).divide(java.math.BigInteger.valueOf(cap)).longValueExact();
 }
 private static void distribute(Player p,long energy,long cap){
  if(cap<=0)return;
  long cumulative=0,previous=0;
  for(var slot:PowerArmorRuntime.SLOTS){
   var s=p.getItemBySlot(slot);if(!armor(s))continue;
   cumulative+=EnergyTool.capacity(s);
   long next=proportional(energy,cumulative,cap),amount=next-previous;previous=next;
   if(EnergyTool.energy(s)!=amount)EnergyTool.setEnergy(s,amount);
  }
 }
 public static void balance(Player p){long cap=capacity(p);if(cap>0)distribute(p,total(p),cap);}
 public static boolean consume(Player p,long cost){
  long energy=total(p);if(cost<0||energy<cost)return false;
  if(cost>0)distribute(p,energy-cost,capacity(p));return true;
 }
 public static boolean canPay(Player p,long cost){return cost>=0&&total(p)>=cost;}
 // Ordinary elytra/tools are still standalone, armor only when worn.
 public static long available(Player p,ItemStack s){return armor(s)?total(p):EnergyTool.energy(s);}
 public static boolean consumeItem(Player p,ItemStack s,long cost){return armor(s)?consume(p,cost):EnergyTool.consume(s,cost);}
 @SubscribeEvent public static void before(PlayerTickEvent.Pre e){if(e.getEntity() instanceof ServerPlayer p)balance(p);}
 @SubscribeEvent public static void after(PlayerTickEvent.Post e){if(e.getEntity() instanceof ServerPlayer p)balance(p);}
}
''',"utf8")
def runtime(s):
 s=body(s,"public static boolean xsxCanPaySuit(", "\n  return V46SuitEnergy.canPay(p,cost*SLOTS.length);\n ")
 s=body(s,"public static boolean powered(", "\n  return full(p)&&!V177ArmorIntegrity.failed(p)&&xsxCanPaySuit(p,BASE_FE_PER_5_TICKS);\n ")
 # Existing loops already charge one per-part amount, so route each debit
 # to the conserved pool without changing number or amount of debits.
 s,n=re.subn(r'EnergyTool\.consume\(\s*(\w+)\.getItemBySlot\(\w+\)\s*,\s*([^;\n]+?)\)',r'V46SuitEnergy.consume(\1,\2)',s)
 assert n==4,n
 # Remaining damage gate uses its own ServerPlayer variable.
 s,n=re.subn(r'EnergyTool\.energy\(\s*(\w+)\.getItemBySlot\(\w+\)\s*\)\s*<\s*(\w+)',r'!V46SuitEnergy.canPay(\1,\2*SLOTS.length)',s)
 assert n==1,n
 return s
edit("powerarmor/PowerArmorRuntime.java",runtime)
def shield(s):
 s,n=re.subn(r'EnergyTool\.energy\(p\.getItemBySlot\(\w+\)\)\s*<\s*perPart\s*\+\s*(?:20L|40L|PowerArmorRuntime\.BASE_FE_PER_5_TICKS)',r'!V46SuitEnergy.canPay(p,(perPart+PowerArmorRuntime.BASE_FE_PER_5_TICKS)*PowerArmorRuntime.SLOTS.length)',s);assert n==1,n
 s,n=re.subn(r'EnergyTool\.consume\(p\.getItemBySlot\(\w+\),\s*perPart\)',r'V46SuitEnergy.consume(p,perPart)',s);assert n==1,n
 return s
edit("powerarmor/PowerArmorEnergyShield.java",shield)
def elytra(s):
 s,n=re.subn(r'EnergyTool\.energy\((chest)\)',r'dev.obsidiannetwork.powerarmor.V46SuitEnergy.available(player,\1)',s);assert n>=3,n
 s,n=re.subn(r'EnergyTool\.consume\(chest,\s*(\w+)\)',r'dev.obsidiannetwork.powerarmor.V46SuitEnergy.consumeItem(player,chest,\1)',s);assert n==1,n
 return s
edit("item/NetworkElytraItem.java",elytra)
def repulsor(s):
 s=s.replace("||EnergyTool.energy(stack)<PowerArmorRuntime.BASE_FE_PER_5_TICKS","")
 s=s.replace("return card;","return card&&V46SuitEnergy.canPay(p,PowerArmorRuntime.BASE_FE_PER_5_TICKS*PowerArmorRuntime.SLOTS.length);",1)
 s=s.replace("EnergyTool.energy(p.getItemBySlot(EquipmentSlot.CHEST))","V46SuitEnergy.total(p)")
 return s
edit("powerarmor/V27RepulsorFlight.java",repulsor)
def mg(s):
 s,n=re.subn(r'EnergyTool\.energy\(chest\)',r'V46SuitEnergy.total(p)',s);assert n>=1,n
 s,n=re.subn(r'EnergyTool\.consume\(chest,\s*([^;\n]+?)\)',r'V46SuitEnergy.consume(p,\1)',s);assert n==1,n
 return s
edit("powerarmor/V176MicroMgFire.java",mg)
# Client prediction uses the exact same total for the armor-specific flight
# branch; do not borrow armor energy for ordinary standalone wings.
def boost(s):
 s,n=re.subn(r'EnergyTool\.energy\((suit|wing)\)',r'dev.obsidiannetwork.powerarmor.V46SuitEnergy.available(mc.player,\1)',s);assert n>=1,n
 return s
edit("client/NetworkElytraBoostClient.java",boost)
print("V46_WORN_SUIT_CONSERVED_FE_POOL_SOURCE_PASS")
