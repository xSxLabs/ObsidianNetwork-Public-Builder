#!/usr/bin/env python3
"""Keep vanilla/NeoForge mining progress when only our battery FE changes."""
import os,json
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
def add(rel,s):
 p=J/rel;assert not p.exists(),rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf8")
add("core/V32EnergyMiningContinuity.java",r'''package dev.obsidiannetwork.core;
import dev.obsidiannetwork.registry.ModDataComponents;
import java.util.Objects;
import net.minecraft.core.component.DataComponentType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.chat.Component;
/** Ignore exactly our installed battery's fluctuating FE component when
 * deciding whether a player is still breaking with the same tool. */
public final class V32EnergyMiningContinuity{
 private V32EnergyMiningContinuity(){}
 public static boolean onlyChargeChanged(ItemStack old,ItemStack current){
  if(old.isEmpty()||current.isEmpty()||!current.is(old.getItem()))return false;
  var fe=ModDataComponents.ENERGY_TOOL_FE.get();
  if(!old.has(fe)||!current.has(fe)||Objects.equals(old.get(fe),current.get(fe)))return false;
  var before=old.getComponents();var after=current.getComponents();
  if(before.size()!=after.size())return false;
  for(DataComponentType<?> key:before.keySet()){
   if(key==fe)continue;
   // Keep all native item identity, enchantment, mode, damage, and custom
   // component checks. Do not mask third-party break-reset decisions except
   // for the exact battery-only change. No copies or mutation in hot path.
   if(!Objects.equals(before.get(key),after.get(key)))return false;
  }
  return true;
 }
 public static void regression(){
  for(var item:new net.minecraft.world.item.Item[]{Items.DIAMOND_PICKAXE,Items.DIAMOND_AXE,Items.DIAMOND_SHOVEL,Items.DIAMOND_HOE,Items.SHEARS}){
   var old=new ItemStack(item);EnergyTool.setEnergy(old,1);
   var next=old.copy();EnergyTool.setEnergy(next,2);
   if(!onlyChargeChanged(old,next)||!onlyChargeChanged(next,old))throw new IllegalStateException("Battery mining charge continuity "+item);
   var changed=next.copy();changed.set(DataComponents.CUSTOM_NAME,Component.literal("Different tool"));
   if(onlyChargeChanged(old,changed))throw new IllegalStateException("Battery mining identity check");
   changed=next.copy();changed.remove(ModDataComponents.ENERGY_TOOL_FE.get());
   if(onlyChargeChanged(old,changed))throw new IllegalStateException("Battery removal must not be ignored");
   if(onlyChargeChanged(old,new ItemStack(Items.STICK))||onlyChargeChanged(old,old.copy()))
    throw new IllegalStateException("Unrelated item identity");
   changed=next.copy();changed.setDamageValue(1);
   // Native battery damage intercept can consume FE instead of changing damage;
   // write DAMAGE directly to test the comparison independently.
   changed=next.copy();changed.set(DataComponents.DAMAGE,1);
   if(onlyChargeChanged(old,changed))throw new IllegalStateException("Damage is not charge-only");
  }
  System.out.println("V32_BATTERY_MINING_CONTINUITY_GENERIC_TOOLS_COMPONENT_GUARDS_PASS");
 }
}
''')
add("mixin/V32EnergyMiningContinuityMixin.java",r'''package dev.obsidiannetwork.mixin;
import dev.obsidiannetwork.core.V32EnergyMiningContinuity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.MultiPlayerGameMode;
import net.minecraft.core.BlockPos;
import net.minecraft.world.item.ItemStack;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
/** Client-only correction; the authoritative server break/FE gates remain. */
@Mixin(MultiPlayerGameMode.class)
public abstract class V32EnergyMiningContinuityMixin{
 @Shadow @Final private Minecraft minecraft;
 @Shadow private BlockPos destroyBlockPos;
 @Shadow private ItemStack destroyingItem;
 @Inject(method="sameDestroyTarget",at=@At("HEAD"),cancellable=true)
 private void xsxKeepChargingProgress(BlockPos pos,CallbackInfoReturnable<Boolean> cir){
  if(minecraft.player!=null&&pos.equals(destroyBlockPos)&&
     V32EnergyMiningContinuity.onlyChargeChanged(destroyingItem,minecraft.player.getMainHandItem()))
   cir.setReturnValue(true);
 }
}
''')
p=R/"obsidiannetwork.mixins.json";cfg=json.loads(p.read_text("utf8"))
assert "V32EnergyMiningContinuityMixin" not in cfg.get("client",[])
cfg.setdefault("client",[]).append("V32EnergyMiningContinuityMixin")
p.write_text(json.dumps(cfg,indent=2)+"\n","utf8")
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
a='     dev.obsidiannetwork.powerarmor.V24DeathRecovery.regression(w,p18);'
assert s.count(a)==1
p.write_text(s.replace(a,a+"\n     dev.obsidiannetwork.core.V32EnergyMiningContinuity.regression();",1),"utf8")
print("V32_CHARGING_MINING_PROGRESS_GENERIC_BATTERY_FE_ONLY_SOURCE_PASS")
