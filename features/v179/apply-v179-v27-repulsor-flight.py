#!/usr/bin/env python3
"""Flight Module: hover, toggled horizontal powered cruise, Shift thrust.
Reuse native fall-flying pose, existing suit FE debit and scoped speed gate.
Transient synchronized mode; never grant flight from an unvalidated request."""
import os,json
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
def once(s,a,b):
 assert s.count(a)==1,(a[:150],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def add(rel,s):
 p=J/rel;assert not p.exists();p.write_text(s,"utf8")
add("powerarmor/V27RepulsorFlight.java",r'''package dev.obsidiannetwork.powerarmor;
import dev.obsidiannetwork.core.EnergyTool;
import dev.obsidiannetwork.item.NetworkElytraItem;
import dev.obsidiannetwork.registry.ModDataComponents;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import java.util.function.Supplier;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V27RepulsorFlight {
 private static Supplier<AttachmentType<Integer>> MODE;
 private V27RepulsorFlight(){}
 static void register(DeferredRegister<AttachmentType<?>> types){
  MODE=types.register("repulsor_flight",()->AttachmentType.builder(()->0).sync(ByteBufCodecs.VAR_INT).build());
 }
 public static boolean cruising(Player p){return p!=null&&p.hasData(MODE)&&p.getData(MODE)==1;}
 public static boolean equipped(Player p){
  if(p==null||p.isSpectator())return false;
  int tier=PowerArmorRuntime.tier(p.getItemBySlot(PowerArmorRuntime.SLOTS[0]),0);
  if(tier<1||tier>24)return false;
  boolean card=false;
  for(int i=0;i<PowerArmorRuntime.SLOTS.length;i++){
   ItemStack stack=p.getItemBySlot(PowerArmorRuntime.SLOTS[i]);
   if(PowerArmorRuntime.tier(stack,i)!=tier||EnergyTool.energy(stack)<PowerArmorRuntime.BASE_FE_PER_5_TICKS)return false;
   String ids=stack.get(ModDataComponents.POWER_ARMOR_UPGRADES.get());
   if(ids!=null)for(String id:ids.split(","))if(id.equals("flight"))card=true;
  }
  return card;
 }
 public static ItemStack chest(Player p){
  return cruising(p)&&equipped(p)?p.getItemBySlot(EquipmentSlot.CHEST):ItemStack.EMPTY;
 }
 private static boolean valid(ServerPlayer p){
  return equipped(p)&&p.isAlive()&&!p.onGround()&&!p.isPassenger()&&!p.isInWater()
    &&!p.hasEffect(net.minecraft.world.effect.MobEffects.LEVITATION)
    &&!V179NanotechSettings.transitioning(p)
    &&EnergyTool.energy(p.getItemBySlot(EquipmentSlot.CHEST))>=NetworkElytraItem.ARMOR_FLIGHT_COST_PER_5_TICKS/5;
 }
 private static void hover(ServerPlayer p,boolean resume){
  p.setData(MODE,0);p.stopFallFlying();
  if(resume&&p.getAbilities().mayfly&&equipped(p)){
   p.getAbilities().flying=true;p.onUpdateAbilities();
  }
 }
 public static int toggle(ServerPlayer p){
  if(cruising(p)){
   hover(p,valid(p));p.sendOverlayMessage(Component.literal("Repulsor Flight: Hover"));return 1;
  }
  if(!valid(p)||!p.getAbilities().flying||!p.getAbilities().mayfly)return 0;
  p.setData(MODE,1);
  p.getAbilities().flying=false;p.onUpdateAbilities();
  p.startFallFlying();
  p.sendOverlayMessage(Component.literal("Repulsor Flight: Cruise"));return 1;
 }
 @SubscribeEvent public static void maintain(PlayerTickEvent.Pre e){
  if(!(e.getEntity() instanceof ServerPlayer p)||!cruising(p))return;
  if(!valid(p)){hover(p,false);return;}
  if(p.getAbilities().flying){hover(p,true);return;}
  if(!p.isFallFlying())hover(p,false);
 }
 // Same calculation on the authoritative server and predicting local client.
 // Glide collision and normal movement packets still belong to vanilla.
 public static Vec3 thrust(Vec3 current,Vec3 look,boolean boost){
  if(!Double.isFinite(current.x)||!Double.isFinite(current.y)||!Double.isFinite(current.z)
      ||!Double.isFinite(look.x)||!Double.isFinite(look.y)||!Double.isFinite(look.z))return Vec3.ZERO;
  double speed=boost?2.4D:0.9D;
  Vec3 target=look.normalize().scale(speed);
  Vec3 next=current.add(target.subtract(current).scale(boost?.18D:.12D));
  return next.lengthSqr()>speed*speed?next.normalize().scale(speed):next;
 }
}
''')
# Use an existing registration path; mode is synchronized but never saved.
edit("powerarmor/V179NanotechSettings.java",lambda s:once(s,"V179ArcReactor.register(TYPES);TYPES.register(bus);","V179ArcReactor.register(TYPES);V27RepulsorFlight.register(TYPES);TYPES.register(bus);"))
edit("powerarmor/PowerArmorCommands.java",lambda s:once(s,'e.getDispatcher().register(Commands.literal("powerarmor")','''e.getDispatcher().register(Commands.literal("powerarmor")
    .then(Commands.literal("repulsor").executes(c->V27RepulsorFlight.toggle(c.getSource().getPlayerOrException())))'''))
# Flight Module qualifies only in its explicit cruise mode. Normal hover
# never implicitly grants Elytra, and the independent Elytra card remains.
edit("powerarmor/PowerArmorElytraBridge.java",lambda s:once(s,"  if(player==null)return ItemStack.EMPTY;","  if(player==null)return ItemStack.EMPTY;\n  ItemStack repulsor=V27RepulsorFlight.chest(player);\n  if(!repulsor.isEmpty())return repulsor;"))
def server(s):
 return once(s,"        if (boosting) {",r'''        if(dev.obsidiannetwork.powerarmor.V27RepulsorFlight.cruising(player)){
            player.setDeltaMovement(dev.obsidiannetwork.powerarmor.V27RepulsorFlight.thrust(
                player.getDeltaMovement(),player.getLookAngle(),boosting));
            return;
        }
        if (boosting) {''')
edit("item/NetworkElytraItem.java",server)
def boost(s):
 return once(s,"  if(!mc.player.isFallFlying() || !mc.options.keyShift.isDown())return;",r'''  if(dev.obsidiannetwork.powerarmor.V27RepulsorFlight.cruising(mc.player)){
   var suit=dev.obsidiannetwork.powerarmor.V27RepulsorFlight.chest(mc.player);
   if(!suit.isEmpty()&&mc.player.isFallFlying()&&!mc.player.onGround()
       &&EnergyTool.energy(suit)>=NetworkElytraItem.flightCost(suit)/5L){
    boolean fast=mc.options.keyShift.isDown()&&EnergyTool.energy(suit)>=NetworkElytraItem.boostCost(suit)/5L;
    mc.player.setDeltaMovement(dev.obsidiannetwork.powerarmor.V27RepulsorFlight.thrust(mc.player.getDeltaMovement(),mc.player.getLookAngle(),fast));
   }
   return;
  }
  if(!mc.player.isFallFlying() || !mc.options.keyShift.isDown())return;''')
edit("client/NetworkElytraBoostClient.java",boost)
add("client/V27RepulsorClient.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.powerarmor.V27RepulsorFlight;
import net.minecraft.client.Minecraft;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V27RepulsorClient {
 private static boolean sprintHeld;
 @SubscribeEvent public static void tick(ClientTickEvent.Post event){
  var mc=Minecraft.getInstance();
  boolean pressed=mc.options.keySprint.isDown();
  boolean edge=pressed&&!sprintHeld;sprintHeld=pressed;
  if(!edge||mc.screen!=null||mc.player==null||mc.player.connection==null)return;
  var p=mc.player;
  if(V27RepulsorFlight.cruising(p)||(p.getAbilities().flying&&!p.onGround()&&V27RepulsorFlight.equipped(p)))
   p.connection.sendCommand("powerarmor repulsor");
 }
}
''')
# Replace approximate four-limb origins with an oriented local flight frame.
# Existing particle toggle, distance, frequency and four emitters stay.
def jets(s):
 a=s.index("   Vec3 look=p.getLookAngle();") if "   Vec3 look=p.getLookAngle();" in s else s.index("  Vec3 look=p.getLookAngle();")
 b=s.index("   int count=boost?3:1;",a)
 old=s[a:b]
 assert "for(int limb=0;limb<4;limb++)" in old and "Vec3 spawn=" in old
 return s[:a]+r'''   Vec3 look=p.getLookAngle().normalize();
   Vec3 right=new Vec3(-look.z,0,look.x);
   if(right.lengthSqr()<1.0e-5)right=new Vec3(1,0,0);
   right=right.normalize();
   Vec3 velocity=p.getDeltaMovement();
   Vec3 hoverExhaust=new Vec3(-velocity.x*.65,-1D,-velocity.z*.65).normalize();
   Vec3 exhaust=gliding?look.scale(-1):hoverExhaust;
   Vec3 bodyCenter=new Vec3(p.getX(),p.getY()+.9D,p.getZ());
   ThreadLocalRandom rand=ThreadLocalRandom.current();
   for(int limb=0;limb<4;limb++){
    boolean hand=limb<2;
    double lateral=(limb%2==0?-1:1)*(hand?.38D:.135D);
    Vec3 spawn=gliding?
       bodyCenter.add(right.scale(lateral)).add(look.scale(hand?-.27D:-.83D)):
       new Vec3(p.getX(),p.getY()+(hand?.85D:.08D),p.getZ()).add(right.scale(lateral));
    spawn=spawn.add(exhaust.scale(.08D));
'''+s[b:]
 s=s # unreachable, replaced below
def visuals(s):
 s=jets(s)
 s=once(s,"creativeArmor?0D:-look.x*(boost?0.18:0.06),\n       creativeArmor?-.14D:-look.y*(boost?0.18:0.06)-0.02,\n       creativeArmor?0D:-look.z*(boost?0.18:0.06)",
 "exhaust.x*(boost?.28D:.14D),exhaust.y*(boost?.28D:.14D),exhaust.z*(boost?.28D:.14D)")
 return s
edit("client/PowerArmorBuild98Client.java",visuals)
print("V179_V27_REPULSOR_FLIGHT_MODULE_HOVER_CRUISE_SHIFT_SOURCE_PASS")
