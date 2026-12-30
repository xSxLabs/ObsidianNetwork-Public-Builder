#!/usr/bin/env python3
"""Virtual gliders must not enter the native random durability selection.
Keep native flight physics, actual Elytra wear, existing Shift acceleration,
and server-authoritative energy debit. No synthetic equipment stacks."""
import os,re,json
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a[:160],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def server(s):
 s=once(s,"    private static final double BOOST_ACCELERATION",r'''    public static final long ARMOR_FLIGHT_COST_PER_5_TICKS=1000L,ARMOR_BOOST_COST_PER_5_TICKS=5000L;
    public static long flightCost(ItemStack stack){
        return stack.getItem() instanceof NetworkElytraItem?FLIGHT_COST_PER_5_TICKS:ARMOR_FLIGHT_COST_PER_5_TICKS;
    }
    public static long boostCost(ItemStack stack){
        return stack.getItem() instanceof NetworkElytraItem?SHIFT_COST_PER_5_TICKS:ARMOR_BOOST_COST_PER_5_TICKS;
    }
    private static final double BOOST_ACCELERATION''')
 a=s.index("        long energy = EnergyTool.energy(chest);")
 s=s[:a]+s[a:].replace("FLIGHT_COST_PER_5_TICKS","flightCost(chest)").replace("SHIFT_COST_PER_5_TICKS","boostCost(chest)")
 # Debit suit FE each tick, to prevent a short Shift burst between debits.
 s=once(s,"if (player.tickCount % 5 == 0) {","if (armorElytra || player.tickCount % 5 == 0) {\n            if (armorElytra) charge /= 5L;")
 # Both takeoff and continuation require enough FE for the next suit tick.
 s=s[:a]+s[a:].replace("flightCost(chest)","(armorElytra?flightCost(chest)/5L:flightCost(chest))")
 # Charge is still based on the five-tick rate, not the admission threshold.
 s=once(s,"long charge = boosting ? boostCost(chest) : (armorElytra?flightCost(chest)/5L:flightCost(chest));","long charge = boosting ? boostCost(chest) : flightCost(chest);")
 s=s[:a]+s[a:].replace("energy >= boostCost(chest)","energy >= (armorElytra?boostCost(chest)/5L:boostCost(chest))")
 return s
edit("item/NetworkElytraItem.java",server)
def mix(s):
 s=once(s,"EnergyTool.energy(armoredWing)>=NetworkElytraItem.FLIGHT_COST_PER_5_TICKS","EnergyTool.energy(armoredWing)>=NetworkElytraItem.flightCost(armoredWing)/5L")
 s=once(s,"  if(player.onGround())return;","  if(player.onGround()||player.isPassenger()||player.hasEffect(net.minecraft.world.effect.MobEffects.LEVITATION))return;")
 # Hook only the call site that fails with no real glider candidates.
 # The equipment list is determined by native canGlideUsing; actual Elytras
 # retain their original random wear. Cancel only the remainder of the
 # vanilla durability branch for a powered virtual glider.
 idx=s.rfind("}")
 return s[:idx]+r'''
 @Inject(method="updateFallFlying",at=@At(value="INVOKE",
   target="Lnet/minecraft/util/Util;getRandom(Ljava/util/List;Lnet/minecraft/util/RandomSource;)Ljava/lang/Object;"),
   cancellable=true)
 private void xsxVirtualGliderWear(org.spongepowered.asm.mixin.injection.callback.CallbackInfo ci){
  if(!((Object)this instanceof Player player)||!player.isFallFlying())return;
  for(net.minecraft.world.entity.EquipmentSlot slot:net.minecraft.world.entity.EquipmentSlot.values()){
   if(LivingEntity.canGlideUsing(player.getItemBySlot(slot),slot))return;
  }
  ItemStack wing=dev.obsidiannetwork.powerarmor.PowerArmorElytraBridge.chest(player);
  boolean virtual=!wing.isEmpty()&&EnergyTool.energy(wing)>=NetworkElytraItem.flightCost(wing)/5L;
  if(!virtual&&ModList.get().isLoaded("curios")){
   wing=dev.obsidiannetwork.wireless.NetworkElytraCurios.find(player);
   virtual=wing.getItem() instanceof NetworkElytraItem&&EnergyTool.energy(wing)>=NetworkElytraItem.FLIGHT_COST_PER_5_TICKS;
  }
  // An empty native list cannot be sampled, even if FE ran out or the
  // equipment changed between takeoff and this durability tick.
  if(!virtual)player.stopFallFlying();
  ci.cancel(); // server tick already accounts for FE, never double debit
 }
'''+s[idx:]
edit("mixin/NetworkElytraCuriosGlideMixin.java",mix)
def client(s):
 return once(s,"EnergyTool.energy(wing)<NetworkElytraItem.SHIFT_COST_PER_5_TICKS","EnergyTool.energy(wing)<(wing.getItem() instanceof NetworkElytraItem?NetworkElytraItem.boostCost(wing):NetworkElytraItem.boostCost(wing)/5L)")
edit("client/NetworkElytraBoostClient.java",client)
def speed(s):
 return once(s,"EnergyTool.energy(wing) < NetworkElytraItem.FLIGHT_COST_PER_5_TICKS","EnergyTool.energy(wing) < (wing.getItem() instanceof NetworkElytraItem?NetworkElytraItem.flightCost(wing):NetworkElytraItem.flightCost(wing)/5L)")
edit("mixin/NetworkElytraSpeedCheckMixin.java",speed)
def jets(s):
 s=once(s,"(gliding?125L:20L)","(gliding?dev.obsidiannetwork.item.NetworkElytraItem.flightCost(chest)/5L:20L)")
 return once(s,"EnergyTool.energy(chest)>=1500L","EnergyTool.energy(chest)>=dev.obsidiannetwork.item.NetworkElytraItem.boostCost(chest)/5L")
edit("client/PowerArmorBuild98Client.java",jets)

def runtime(s):
 s=once(s," public static boolean powered(ServerPlayer p){",r''' public static final long BASE_FE_PER_5_TICKS=40L,CREATIVE_FLIGHT_FE_PER_5_TICKS=400L,NIGHT_VISION_FE_PER_5_TICKS=100L;
 public static boolean xsxCanPaySuit(ServerPlayer p,long cost){
  for(EquipmentSlot slot:SLOTS)if(EnergyTool.energy(p.getItemBySlot(slot))<cost)return false;
  return true;
 }
 public static long xsxSuitDrain(boolean flying){
  return flying?CREATIVE_FLIGHT_FE_PER_5_TICKS:BASE_FE_PER_5_TICKS;
 }
 public static boolean powered(ServerPlayer p){''')
 s=once(s,"if(EnergyTool.energy(p.getItemBySlot(slot))<20L)return false;","if(EnergyTool.energy(p.getItemBySlot(slot))<BASE_FE_PER_5_TICKS)return false;")
 s=once(s,'boolean canFly=powered(p)&&hasCard(p,"flight");','boolean canFly=powered(p)&&hasCard(p,"flight")&&xsxCanPaySuit(p,CREATIVE_FLIGHT_FE_PER_5_TICKS);')
 s=once(s,"long suitDrain=canFly&&p.getAbilities().flying?80L:20L;","long suitDrain=xsxSuitDrain(canFly&&p.getAbilities().flying);")
 s=once(s,'''   if(hasCard(p,"night_vision")&&hasCard(p,"nightvision_on"))
    p.addEffect(new net.minecraft.world.effect.MobEffectInstance(
      net.minecraft.world.effect.MobEffects.NIGHT_VISION,225,0,true,false,false));''',r'''   if(hasCard(p,"night_vision")&&hasCard(p,"nightvision_on")&&xsxCanPaySuit(p,NIGHT_VISION_FE_PER_5_TICKS)){
    for(EquipmentSlot armorSlot:SLOTS)EnergyTool.consume(p.getItemBySlot(armorSlot),NIGHT_VISION_FE_PER_5_TICKS);
    p.addEffect(new net.minecraft.world.effect.MobEffectInstance(
      net.minecraft.world.effect.MobEffects.NIGHT_VISION,225,0,true,false,false));
   }''')
 return s
edit("powerarmor/PowerArmorRuntime.java",runtime)
print("V179_V27_VIRTUAL_GLIDER_NO_EMPTY_RANDOM_ARMOR_FE_SOURCE_PASS")
print("V179_V27_ARMOR_BASE_CREATIVE_FLIGHT_NIGHT_VISION_ENERGY_SOURCE_PASS")
