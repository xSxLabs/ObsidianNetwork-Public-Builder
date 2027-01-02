#!/usr/bin/env python3
"""v51: state-aware material payment for imported and captured schematics.
No blanket BlockEntity or fluid rejection. Do not fabricate unavailable items
or copy block entity inventories. Preserve exact-key rollback and FE preflight."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
p=J/"blockentity/NetworkDeviceBlockEntity.java";s=p.read_text("utf8")
a=s.index(" private void printer(ServerLevel world,NetworkRuntime net){")
# Preserve all earlier range, world border, chunk, FE and blueprint checks.
m=re.search(r'(?m)^ *if\(!world\.getBlockState\(dest\)\.isAir\(\)\)\s*\{',s[a:]);assert m
start=a+m.start()
b=s.index("  BlockState targetState=",start)
old=s[start:b]
# Extract only the actual lookup of the target block, not the old blanket
# unsupported predicate, early occupied check or single-item debit.
lookup=re.search(r'(?ms)^ *(?:var|Identifier|ResourceLocation)\s+\w+\s*=\s*Identifier\.tryParse\(name\);.*?^ *(?:var|Block)\s+block\s*=\s*[^;]+;',old)
if not lookup:
 lookup=re.search(r'(?m)^ *(?:var|Block)\s+block\s*=\s*[^;]+;',old)
assert lookup, "Printer registry lookup drift"
registry=lookup.group(0)
assert "block" in registry and "BuiltInRegistries" in registry
c=s.index("  boolean placed=world.setBlock(dest,targetState,3);",b)
fluid=s.index("setStatus(\"UNSUPPORTED FLUID BLOCKSTATE \"+name);return;",b)
fluid_start=s.rfind("if(",b,fluid)
# Locate enclosing fluid guard by its specific predicate, not nested refund ifs.
m=re.search(r'(?m)^ *if\s*\(\s*!targetState\.getFluidState\(\)\.isEmpty\(\)\s*\)\s*\{',s[b:c]);assert m
state=s[b:b+m.start()]
assert "V177SchematicStore.state(" in state and "targetState.rotate(" in state
end_match=re.search(r'(?m)^ *if\s*\(\s*!spendFE\(250L\)\s*\)',s[c:]);assert end_match
end=c+end_match.start()
# Native state restoration occurs BEFORE material calculation.
replacement=r'''
  // V51_PRINTER_STATE_AWARE: permit registered blocks with a real material.
'''+registry+r'''
  if(block==null||block==Blocks.AIR){
   setStatus("MISSING BLOCK REGISTRATION "+name);return;
  }
'''+state+r'''
  BlockState current=world.getBlockState(dest);
  if(current==targetState){
   index++;completed++;missing=ItemStack.EMPTY;setStatus("BUILDING");sync();return;
  }
  if(!current.isAir()){
   setStatus("BLOCKED AT "+dest.toShortString());return;
  }
  var required=dev.obsidiannetwork.schematic.V51PrinterMaterials.required(targetState);
  if(required==null){
   setStatus("NO OBTAINABLE MATERIAL: "+name);return;
  }
  var payment=dev.obsidiannetwork.schematic.V51PrinterMaterials.reserve(world,net,required);
  if(!payment.missing().isEmpty()){
   missing=payment.missing();setStatus("MISSING "+missing.getHoverName().getString());return;
  }
  missing=ItemStack.EMPTY;
  boolean placed;
  try{placed=world.setBlock(dest,targetState,3);}
  catch(RuntimeException ex){payment.refund();throw ex;}
  if(!placed){
   payment.refund();setStatus("PROTECTED/BLOCKED AT "+dest.toShortString());return;
  }
  payment.returnContainers(world,worldPosition);
'''
s=s[:start]+replacement+s[end:]
p.write_text(s,"utf8")
# Use the exact terminal keys and preserve legacy variants for rollback.
p=J/"schematic/V51PrinterMaterials.java"
p.write_text(r'''package dev.obsidiannetwork.schematic;
import java.util.ArrayList;
import java.util.List;
import dev.obsidiannetwork.building.V179BuildingStates;
import dev.obsidiannetwork.core.*;
import dev.obsidiannetwork.platform.MinecraftItemStackCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Containers;
import net.minecraft.world.item.*;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

public final class V51PrinterMaterials {
 private V51PrinterMaterials(){}
 public static List<ItemStack> required(BlockState state){
  var result=new ArrayList<ItemStack>(2);
  var fluid=state.getFluidState();
  boolean liquid=!fluid.isEmpty()&&state.getBlock()==fluid.createLegacyBlock().getBlock();
  if(!liquid){
   Item item=state.getBlock().asItem();
   if(item==Items.AIR){
    if(state.is(Blocks.FARMLAND)||state.is(Blocks.DIRT_PATH))item=Items.DIRT;
    else if(state.is(Blocks.WHEAT))item=Items.WHEAT_SEEDS;
    else if(state.is(Blocks.CARROTS))item=Items.CARROT;
    else if(state.is(Blocks.POTATOES))item=Items.POTATO;
    else if(state.is(Blocks.BEETROOTS))item=Items.BEETROOT_SEEDS;
    else if(state.is(Blocks.PUMPKIN_STEM)||state.is(Blocks.ATTACHED_PUMPKIN_STEM))item=Items.PUMPKIN_SEEDS;
    else if(state.is(Blocks.MELON_STEM)||state.is(Blocks.ATTACHED_MELON_STEM))item=Items.MELON_SEEDS;
   }
   if(item==Items.AIR)return null;
   // Count slabs, layers etc. No free double slabs.
   result.add(new ItemStack(item,Math.max(1,V179BuildingStates.units(state))));
  }
  if(!fluid.isEmpty()){
   Item bucket=fluid.getType().getBucket();
   if(bucket==Items.AIR||bucket==Items.BUCKET)return null;
   result.add(new ItemStack(bucket));
  }
  return result;
 }
 private record Debit(ItemKey key,ExactStackDescriptor descriptor,long count,boolean exact){}
 public static final class Payment{
  private final NetworkRuntime net;
  private final List<Debit> debits=new ArrayList<>();
  private final List<ItemStack> containers=new ArrayList<>();
  private ItemStack missing=ItemStack.EMPTY;
  private Payment(NetworkRuntime net){this.net=net;}
  public ItemStack missing(){return missing;}
  public void refund(){
   for(var d:debits){
    long restored;
    if(d.exact()){
     net.descriptors().registerKnown(d.key(),d.descriptor().canonicalPayload());
     restored=net.storage().insertExact(d.key(),d.descriptor().canonicalPayload(),d.count());
    }else restored=net.storage().insert(d.key(),d.count());
    if(restored!=d.count())throw new IllegalStateException("Printer material rollback failed: "+d.key());
   }
   debits.clear();containers.clear();
  }
  public void returnContainers(ServerLevel world,BlockPos pos){
   var codec=new MinecraftItemStackCodec(world.registryAccess());
   for(var stack:containers){
    var d=codec.describe(stack.copyWithCount(1));
    net.descriptors().registerKnown(d.key(),d.canonicalPayload());
    long accepted=net.storage().insertExact(d.key(),d.canonicalPayload(),stack.getCount());
    if(accepted<stack.getCount())Containers.dropItemStack(world,pos.getX()+.5,pos.getY()+.5,pos.getZ()+.5,stack.copyWithCount(stack.getCount()-(int)accepted));
   }
   debits.clear();containers.clear();
  }
 }
 public static Payment reserve(ServerLevel world,NetworkRuntime net,List<ItemStack> required){
  Payment pay=new Payment(net);
  var codec=new MinecraftItemStackCodec(world.registryAccess());
  for(var material:required){
   var d=codec.describe(material.copyWithCount(1));
   var canonical=d.key();
   var legacy=ItemKey.simple(BuiltInRegistries.ITEM.getKey(material.getItem()).toString());
   long count=material.getCount();
   long exact=net.storage().extract(canonical,count);
   if(exact>0)pay.debits.add(new Debit(canonical,d,exact,true));
   long left=count-exact;
   if(left>0&&!legacy.equals(canonical)){
    long taken=net.storage().extract(legacy,left);
    if(taken>0)pay.debits.add(new Debit(legacy,d,taken,false));
    left-=taken;
   }
   if(left>0){pay.refund();pay.missing=material.copyWithCount((int)left);return pay;}
   if(material.getItem() instanceof BucketItem)
    pay.containers.add(new ItemStack(Items.BUCKET,material.getCount()));
  }
  return pay;
 }
}
''',"utf8")
# Unknown mod IDs must not silently become air. Keep existing worlds readable,
# but reject an import missing a required mod with the concrete registry ID.
p=J/"schematic/V177SchematicStore.java";s=p.read_text("utf8")
old="   states[i]=toState(names[i]);"
assert s.count(old)==1
s=s.replace(old,r'''   String raw=names[i];
   int bracket=raw.indexOf('[');
   Identifier blockId=Identifier.tryParse(bracket<0?raw:raw.substring(0,bracket));
   if(blockId==null||!BuiltInRegistries.BLOCK.containsKey(blockId))
    throw new IOException("Missing required block/mod: "+raw);
   states[i]=toState(raw);''',1)
p.write_text(s,"utf8")
print("V51_PRINTER_REGISTERED_BLOCKS_AND_BUCKET_MATERIALS_SOURCE_PASS")
