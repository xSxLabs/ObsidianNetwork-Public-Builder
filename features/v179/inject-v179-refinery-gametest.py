#!/usr/bin/env python3
"""Real loaded-server refinery conservation, output blocking and wake-up."""
import os, json
from pathlib import Path
# CI-only nonempty foreign-metal tag reproduces the production reload failure.
tag=Path(os.environ['V1_RESOURCE_ROOT'])/'data/obsidiannetwork/tags/item/refinery/ingots/titanium.json'
backup=Path('/tmp/v179-titanium-original.json')
backup.write_bytes(tag.read_bytes())
data=json.loads(tag.read_text('utf8'))
data['values'] += ['minecraft:iron_ingot','minecraft:copper_ingot']
tag.write_text(json.dumps(data), 'utf8')
p=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/build103/V179RefineryGameTests.java"
p.parent.mkdir(parents=True,exist_ok=True)
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.build103;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.refinery.V179OreRefineryBE;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.*;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SingleRecipeInput;
import net.minecraft.world.level.block.Rotation;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.RegisterGameTestsEvent;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.transaction.Transaction;

@EventBusSubscriber(modid="obsidiannetwork")
public final class V179RefineryGameTests {
 @SubscribeEvent public static void register(RegisterGameTestsEvent e){
  var env=e.registerEnvironment(Identifier.parse("obsidiannetwork:v179_refinery_env"),
    new TestEnvironmentDefinition.AllOf(java.util.List.of()));
  e.registerTest(Identifier.parse("obsidiannetwork:v179_refinery_atomic_blocked_resume"),
    new RefineryTest(new TestData<net.minecraft.core.Holder<TestEnvironmentDefinition<?>>>(
     env,Identifier.parse("obsidiannetwork:build103_empty"),400,0,true,Rotation.NONE)));
 }
 private static final class RefineryTest extends GameTestInstance{
  RefineryTest(TestData<net.minecraft.core.Holder<TestEnvironmentDefinition<?>>> d){super(d);}
  @Override public com.mojang.serialization.MapCodec<? extends GameTestInstance> codec(){
   throw new UnsupportedOperationException("CI only");
  }
  @Override protected net.minecraft.network.chat.MutableComponent typeDescription(){
   return Component.literal("Ore Refinery exact FE and item conservation");
  }
  @Override public void run(GameTestHelper h){
   var w=(ServerLevel)h.getLevel();
   // Exercise the exact placement callback with missing, malformed and valid dropped filter tags.
   for(boolean importing:new boolean[]{true,false}){
    var block=importing?ObsidianNetwork.IMPORTER.get():ObsidianNetwork.EXPORTER.get();
    var pos=h.absolutePos(new BlockPos(importing?1:2,1,1));
    w.setBlock(pos,block.defaultBlockState(),3);
    var entity=w.getBlockEntity(pos);
    if(entity==null)throw new IllegalStateException("transfer block entity missing");
    var key=new dev.obsidiannetwork.core.ItemKey("minecraft:iron_ingot",0L,0L);
    byte[] good=dev.obsidiannetwork.core.ItemKeyListCodec.encode(java.util.Set.of(key));
    for(byte[] payload:new byte[][]{good,new byte[0],new byte[]{1},new byte[]{99,0},good}){
     var stack=new ItemStack(block);
     var tag=new net.minecraft.nbt.CompoundTag();
     tag.putByteArray("filter_keys",payload);
     net.minecraft.world.item.component.CustomData.set(net.minecraft.core.component.DataComponents.CUSTOM_DATA,stack,tag);
     block.setPlacedBy(w,pos,w.getBlockState(pos),null,stack);
     var keys=importing?((dev.obsidiannetwork.blockentity.ImporterBlockEntity)entity).filterKeys():((dev.obsidiannetwork.blockentity.ExporterBlockEntity)entity).filterKeys();
     if(!keys.equals(java.util.Set.of(key)))throw new IllegalStateException("filter changed after malformed placement data");
    }
    var wrong=new ItemStack(block);
    var tag=new net.minecraft.nbt.CompoundTag();
    tag.putString("filter_keys","not bytes");
    net.minecraft.world.item.component.CustomData.set(net.minecraft.core.component.DataComponents.CUSTOM_DATA,wrong,tag);
    block.setPlacedBy(w,pos,w.getBlockState(pos),null,wrong);
    block.setPlacedBy(w,pos,w.getBlockState(pos),null,new ItemStack(block));
    var keys=importing?((dev.obsidiannetwork.blockentity.ImporterBlockEntity)entity).filterKeys():((dev.obsidiannetwork.blockentity.ExporterBlockEntity)entity).filterKeys();
    if(!keys.equals(java.util.Set.of(key)))throw new IllegalStateException("wrong tag cleared valid filter");
    w.removeBlock(pos,false);
   }
   System.out.println("V179_IMPORT_EXPORT_MALFORMED_FILTER_PLACEMENT_PASS");
   var titaniumInput=new SingleRecipeInput(new ItemStack(ObsidianNetwork.V179_DUST_TITANIUM.get()));
   var titaniumRecipe=w.getServer().getRecipeManager().getRecipeFor(RecipeType.SMELTING,titaniumInput,w)
     .orElseThrow(()->new IllegalStateException("nonempty titanium tag recipe missing"));
   if(!titaniumRecipe.value().assemble(titaniumInput).is(Items.COPPER_INGOT))
     throw new IllegalStateException("pending tag result not selected deterministically");
   System.out.println("V179_PENDING_NONEMPTY_TAG_SMELTING_PASS");
   var p=h.absolutePos(new BlockPos(3,1,3));
   w.setBlock(p,ObsidianNetwork.V179_ORE_REFINERY.get().defaultBlockState(),3);
   var be=(V179OreRefineryBE)w.getBlockEntity(p);
   if(be==null)throw new IllegalStateException("refinery missing");
   var items=w.getCapability(Capabilities.Item.BLOCK,p,Direction.NORTH);
   var energy=w.getCapability(Capabilities.Energy.BLOCK,p,Direction.SOUTH);
   if(items==null||energy==null)throw new IllegalStateException("refinery capabilities missing");
   var raw=ItemResource.of(new ItemStack(Items.RAW_IRON));
   var dust=ItemResource.of(new ItemStack(ObsidianNetwork.V179_DUST_IRON.get()));
   try(var tx=Transaction.openRoot()){
    if(energy.insert(12000,tx)!=12000||items.insert(raw,2,tx)!=2)throw new IllegalStateException("funding");
    if(items.insert(dust,1,tx)!=0||items.extract(raw,1,tx)!=0)throw new IllegalStateException("port direction");
    tx.commit();
   }
   if(V179OreRefineryBE.speedWork(16)!=34||V179OreRefineryBE.cycleCost(16)!=8000)throw new IllegalStateException("upgrade scaling");
   // Fill every output slot with a different material. No partial output.
   for(int i=9;i<18;i++)be.setItem(i,new ItemStack(ObsidianNetwork.V179_DUST_COPPER.get(),64));
   h.startSequence().thenExecuteAfter(105,()->{
    if(be.getItem(0).getCount()!=2||be.energyStored()!=12000||be.progressTicks()!=80)
     throw new IllegalStateException("blocked refinery consumed raw or energy");
    be.setItem(9,ItemStack.EMPTY);
   }).thenExecuteAfter(100,()->{
    if(!be.getItem(0).isEmpty()||be.getItem(9).getCount()!=4||
       !be.getItem(9).is(ObsidianNetwork.V179_DUST_IRON.get())||be.energyStored()!=4000)
     throw new IllegalStateException("refinery did not resume exact 1:2 processing");
    try(var rollback=Transaction.openRoot()){
     if(items.extract(dust,2,rollback)!=2)throw new IllegalStateException("output port");
    }
    if(be.getItem(9).getCount()!=4)throw new IllegalStateException("output rollback");
    try(var commit=Transaction.openRoot()){
     if(items.extract(dust,4,commit)!=4)throw new IllegalStateException("output extraction");
     commit.commit();
    }
   }).thenExecuteAfter(35,()->{
    if(be.energyStored()!=4000||!be.getItem(9).isEmpty()||be.progressTicks()!=0)
     throw new IllegalStateException("idle machine consumed resources");
    System.out.println("V179_REAL_REFINERY_ATOMIC_FE_BLOCKED_RESUME_PASS");
   }).thenExecuteAfter(1,()->{
    for(int i=0;i<9;i++){be.setItem(i,new ItemStack(i%2==0?Items.COBBLESTONE:Items.GRAVEL));be.setItem(i+9,ItemStack.EMPTY);}
    be.setItem(18,new ItemStack(ObsidianNetwork.SPEED_UPGRADE.get(),16));
    try(var tx=Transaction.openRoot()){if(energy.insert(72000,tx)!=72000)throw new IllegalStateException("parallel funding");tx.commit();}
   }).thenExecuteAfter(8,()->{
    for(int i=0;i<9;i++)if(!be.getItem(i).isEmpty()||!be.getItem(i+9).is(i%2==0?Items.GRAVEL:Items.SAND)||be.getItem(i+9).getCount()!=1)throw new IllegalStateException("parallel crushing lane "+i);
    if(be.energyStored()!=4000)throw new IllegalStateException("parallel FE conservation");
    System.out.println("V179_NINE_LANE_CRUSHING_PASS");
   }).thenExecuteAfter(1,()->{
    for(int i=0;i<18;i++)be.setItem(i,ItemStack.EMPTY);
    be.setItem(0,new ItemStack(Items.ANCIENT_DEBRIS));
    try(var tx=Transaction.openRoot()){if(energy.insert(4000,tx)!=4000)throw new IllegalStateException("debris funding");tx.commit();}
    if(!V179OreRefineryBE.refineryInput(new ItemStack(Items.ANCIENT_DEBRIS)))throw new IllegalStateException("debris input");
   }).thenExecuteAfter(8,()->{
    if(!be.getItem(0).isEmpty()||!be.getItem(9).is(ObsidianNetwork.V179_DEBRIS_DUST.get())||be.getItem(9).getCount()!=2||be.energyStored()!=0)
     throw new IllegalStateException("ancient debris must produce exactly two dust");
    var dustInput=new SingleRecipeInput(new ItemStack(ObsidianNetwork.V179_DEBRIS_DUST.get()));
    var recipe=w.getServer().getRecipeManager().getRecipeFor(RecipeType.SMELTING,dustInput,w).orElseThrow();
    var scrap=recipe.value().assemble(dustInput);
    if(!scrap.is(Items.NETHERITE_SCRAP)||scrap.getCount()!=1)throw new IllegalStateException("dust furnace recipe");
    be.setItem(9,ItemStack.EMPTY);
    be.setItem(18,ItemStack.EMPTY);
    w.setBlock(p,ObsidianNetwork.V179_ELECTRIC_FURNACE.get().defaultBlockState(),3);
    var furnace=(V179OreRefineryBE)w.getBlockEntity(p);
    if(furnace==null||!furnace.isFurnace())throw new IllegalStateException("electric furnace missing");
    furnace.setItem(18,new ItemStack(ObsidianNetwork.SPEED_UPGRADE.get(),16));
    var furnaceItems=w.getCapability(Capabilities.Item.BLOCK,p,Direction.NORTH);
    var furnaceEnergy=w.getCapability(Capabilities.Energy.BLOCK,p,Direction.SOUTH);
    try(var tx=Transaction.openRoot()){
     if(furnaceItems.insert(ItemResource.of(new ItemStack(ObsidianNetwork.V179_DEBRIS_DUST.get())),2,tx)!=2||furnaceEnergy.insert(16000,tx)!=16000)throw new IllegalStateException("dust furnace funding");
     tx.commit();
    }
   }).thenExecuteAfter(8,()->{
    var furnace=(V179OreRefineryBE)w.getBlockEntity(p);
    if(!furnace.getItem(0).isEmpty()||!furnace.getItem(9).is(Items.NETHERITE_SCRAP)||furnace.getItem(9).getCount()!=2||furnace.energyStored()!=0)
     throw new IllegalStateException("electric furnace dust conservation");
    System.out.println("V179_REAL_DEBRIS_DUST_TO_NETHERITE_SCRAP_PASS");
   }).thenExecuteAfter(1,()->{
    var furnace=(V179OreRefineryBE)w.getBlockEntity(p);
    furnace.setItem(9,ItemStack.EMPTY);
    var baked=new ItemStack(ObsidianNetwork.V179_BAKED_BREAD.get());
    var food=baked.get(net.minecraft.core.component.DataComponents.FOOD);
    var normal=new ItemStack(Items.BREAD).get(net.minecraft.core.component.DataComponents.FOOD);
    if(food==null||normal==null||food.nutrition()!=2*normal.nutrition()||Math.abs(food.saturation()-2*normal.saturation())>0.001F||baked.getMaxStackSize()!=64||baked.get(net.minecraft.core.component.DataComponents.CONSUMABLE)==null)
     throw new IllegalStateException("baked bread food values");
    var breadInput=new SingleRecipeInput(new ItemStack(Items.BREAD));
    var recipe=w.getServer().getRecipeManager().getRecipeFor(RecipeType.SMELTING,breadInput,w).orElseThrow();
    var output=recipe.value().assemble(breadInput);
    if(!output.is(ObsidianNetwork.V179_BAKED_BREAD.get())||output.getCount()!=1)throw new IllegalStateException("bread smelting recipe");
    var furnaceItems=w.getCapability(Capabilities.Item.BLOCK,p,Direction.NORTH);
    var furnaceEnergy=w.getCapability(Capabilities.Energy.BLOCK,p,Direction.SOUTH);
    try(var tx=Transaction.openRoot()){
     if(furnaceItems.insert(ItemResource.of(new ItemStack(Items.BREAD)),1,tx)!=1||furnaceEnergy.insert(8000,tx)!=8000)throw new IllegalStateException("bread furnace funding");
     tx.commit();
    }
   }).thenExecuteAfter(8,()->{
    var furnace=(V179OreRefineryBE)w.getBlockEntity(p);
    if(!furnace.getItem(0).isEmpty()||!furnace.getItem(9).is(ObsidianNetwork.V179_BAKED_BREAD.get())||furnace.getItem(9).getCount()!=1||furnace.energyStored()!=0)
     throw new IllegalStateException("bread furnace conservation");
    System.out.println("V179_REAL_BAKED_BREAD_NUTRITION_AND_FURNACE_PASS");
   }).thenSucceed();
  }
 }
}
''',"utf8")
print("V179_REFINERY_REAL_GAMETEST_INJECTED")
