#!/usr/bin/env python3
"""v21: Curios visibility, food-based paste and healing, port upgrade drops and hardness."""
import os,json,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def add(rel,s):
 p=J/rel;assert not p.exists(),rel
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf8")
def put(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")

# Curios 15.0.0 (26.1.2) syncs the per-slot getRenders list to clients.
edit("client/V176BackpackWornCurios.java",lambda s:once(s,"   var candidate=items.getStackInSlot(i);","   if(i>=handler.get().getRenders().size()||!handler.get().getRenders().get(i))continue;\n   var candidate=items.getStackInSlot(i);"))

def nutrinator(s):
 return once(s,"long made=Math.max(1L,props.nutrition())*1000L;","long made=V179NutriValues.yield(props.nutrition(),props.saturation());")
edit("nutrition/NutrinatorBlockEntity.java",nutrinator)
add("nutrition/V179NutriValues.java",r'''package dev.obsidiannetwork.nutrition;
/** Values use real food components, including modded foods. No recipe lookup. */
public final class V179NutriValues {
 private V179NutriValues(){}
 public static long yield(int nutrition,float saturation){
  if(nutrition<=0)return 0L;
  double sat=Float.isFinite(saturation)?Math.max(0D,saturation):0D;
  return Math.min(1_000_000L,Math.round(nutrition*1000D+sat*500D));
 }
 public static final float HEAL_HP=8F;
 public static final long HEAL_COST=1000L;
}
''')
def feeding(s):
 s=once(s,"  if(hunger.getFoodLevel()>=20)return;","  boolean hungry=hunger.getFoodLevel()<20;\n  boolean hurt=player.getHealth()<player.getMaxHealth()&&player.level().getGameTime()%20L==0L;\n  if(!hungry&&!hurt)return;")
 s=once(s,"  if(!NutriPaste.consume(helm,NutriPaste.HUNGER_COST))return;\n  hunger.setFoodLevel(Math.min(20,hunger.getFoodLevel()+1));","  if(hungry&&NutriPaste.consume(helm,NutriPaste.HUNGER_COST))\n   hunger.setFoodLevel(Math.min(20,hunger.getFoodLevel()+1));\n  if(hurt&&NutriPaste.consume(helm,V179NutriValues.HEAL_COST))\n   player.heal(Math.min(V179NutriValues.HEAL_HP,player.getMaxHealth()-player.getHealth()));")
 return s
edit("nutrition/PowerArmorFeeding.java",feeding)

# Fluid ports store counts instead of real upgrade stacks. Clear before dropping
# to make the native block-entity removal callback idempotent.
def drops(s):
 assert "preRemoveSideEffects(" not in s
 pos=s.rfind("}")
 return s[:pos]+r'''
 @Override public void preRemoveSideEffects(net.minecraft.core.BlockPos pos,net.minecraft.world.level.block.state.BlockState state){
  if(this.level instanceof net.minecraft.server.level.ServerLevel world){
   int speed=this.speedUpgrades,stack=this.stackUpgrades;
   this.speedUpgrades=0;this.stackUpgrades=0;
   if(speed>0)net.minecraft.world.Containers.dropItemStack(world,pos.getX()+.5,pos.getY()+.5,pos.getZ()+.5,
    new net.minecraft.world.item.ItemStack(dev.obsidiannetwork.ObsidianNetwork.SPEED_UPGRADE.get(),speed));
   if(stack>0)net.minecraft.world.Containers.dropItemStack(world,pos.getX()+.5,pos.getY()+.5,pos.getZ()+.5,
    new net.minecraft.world.item.ItemStack(dev.obsidiannetwork.ObsidianNetwork.STACK_UPGRADE.get(),stack));
  }
  super.preRemoveSideEffects(pos,state);
 }
'''+s[pos:]
edit("blockentity/FluidPortBlockEntity.java",drops)
for rel in ("blockentity/ImporterBlockEntity.java","blockentity/ExporterBlockEntity.java"):
 s=(J/rel).read_text("utf8")
 assert "preRemoveSideEffects(" in s and "SPEED_UPGRADE" in s and "STACK_UPGRADE" in s,rel

# Modify the immutable cached hardness once per block state, not on every
# mining tick. Preserve unbreakable blocks and natural ores. All ordinary
# mod blocks at least iron-block hardness; the four cables stay near-instant.
add("mixin/V179BlockHardnessMixin.java",r'''package dev.obsidiannetwork.mixin;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.LiquidBlock;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(BlockBehaviour.BlockStateBase.class)
public abstract class V179BlockHardnessMixin {
 @Shadow @Final @Mutable private float destroySpeed;
 @Inject(method="initCache",at=@At("TAIL"))
 private void xsxV21Hardness(CallbackInfo ci){
  var state=(BlockState)(Object)this;
  var block=state.getBlock();
  var id=BuiltInRegistries.BLOCK.getKey(block);
  if(id==null||!id.getNamespace().equals("obsidiannetwork")||destroySpeed<0||block instanceof LiquidBlock)return;
  String path=id.getPath();
  if(path.equals("network_cable")||path.equals("item_cable")||path.equals("fluid_cable")||path.equals("energy_cable"))
   destroySpeed=.01F;
  else if(!path.endsWith("_ore"))destroySpeed=Math.max(destroySpeed,5F);
 }
}
''')
p=R/"obsidiannetwork.mixins.json";v=json.loads(p.read_text("utf8"))
assert "V179BlockHardnessMixin" not in v["mixins"]
v["mixins"].append("V179BlockHardnessMixin");put(p,v)
print("V179_V21_CURIOS_NUTRIPASTE_HEAL_FLUID_DROPS_HARDNESS_SOURCE_PASS")
