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
   // Exercise loaded smithing recipe, including component preservation and
   // rejection of ordinary tools, wrong additions and dedicated power armor.
   {
    var template=new ItemStack(ObsidianNetwork.BATTERY_REMOVAL_TEMPLATE.get());
    var tool=new ItemStack(Items.DIAMOND_PICKAXE);
    tool.setDamageValue(37);
    tool.set(net.minecraft.core.component.DataComponents.CUSTOM_NAME,Component.literal("Removal conservation test"));
    var expected=tool.copy();
    dev.obsidiannetwork.core.EnergyTool.setEnergy(tool,123);
    var input=new net.minecraft.world.item.crafting.SmithingRecipeInput(template,tool,new ItemStack(Items.IRON_NUGGET));
    var recipe=w.getServer().getRecipeManager().getRecipeFor(RecipeType.SMITHING,input,w).orElseThrow().value();
    var result=recipe.assemble(input);
    if(!ItemStack.matches(expected,result)||!dev.obsidiannetwork.core.EnergyTool.upgraded(tool)
       ||dev.obsidiannetwork.core.EnergyTool.energy(tool)!=123||template.getCount()!=1)
     throw new IllegalStateException("battery removal component conservation");
    var plain=new net.minecraft.world.item.crafting.SmithingRecipeInput(template,expected,new ItemStack(Items.IRON_NUGGET));
    var wrong=new net.minecraft.world.item.crafting.SmithingRecipeInput(template,tool,new ItemStack(Items.DIAMOND));
    if(recipe.matches(plain,w)||recipe.matches(wrong,w)||!recipe.assemble(plain).isEmpty()||!recipe.assemble(wrong).isEmpty())
     throw new IllegalStateException("battery removal invalid input");
    System.out.println("V179_REAL_BATTERY_REMOVAL_CONSERVATION_PASS");
   }
   // Invoke the exact shared server preview/action plan with real loaded recipes.
   try{
    var menu=dev.obsidiannetwork.menu.DeconstructionTerminalMenu.class;
    var plan=menu.getDeclaredMethod("plan",ServerLevel.class,ItemStack.class);
    plan.setAccessible(true);
    var railPlan=((java.util.Optional<?>)plan.invoke(null,w,new ItemStack(Items.RAIL,16))).orElseThrow();
    var out=railPlan.getClass().getDeclaredMethod("out");out.setAccessible(true);
    var consume=railPlan.getClass().getDeclaredMethod("consume");consume.setAccessible(true);
    int iron=0;
    for(ItemStack item:(ItemStack[])out.invoke(railPlan)){
     if(item.isEmpty())continue;
     if(!item.is(Items.IRON_INGOT))throw new IllegalStateException("non-vanilla rail recovery");
     iron+=item.getCount();
    }
    if(iron!=6||((Integer)consume.invoke(railPlan))!=16)throw new IllegalStateException("rail recovery count");
    for(var material:new net.minecraft.world.item.Item[]{Items.IRON_CHESTPLATE,Items.IRON_PICKAXE,Items.IRON_SWORD}){
     int full=material==Items.IRON_CHESTPLATE?8:material==Items.IRON_PICKAXE?3:2;
     var worn=new ItemStack(material);
     int max=worn.getMaxDamage();
     for(int damage:new int[]{1,max/2,max-1,0}){
      worn.setDamageValue(damage);
      var recovery=((java.util.Optional<?>)plan.invoke(null,w,worn)).orElseThrow();
      int ingots=0,all=0;
      for(ItemStack item:(ItemStack[])out.invoke(recovery)){
       if(item.isEmpty())continue;
       all+=item.getCount();
       if(item.is(Items.IRON_INGOT))ingots+=item.getCount();
      }
      int expected=(int)(((long)full*(max-damage)+max/2L)/max);
      if(all==0||ingots<expected||ingots>full||damage==0&&ingots!=full)
       throw new IllegalStateException("durability recovery "+material+" "+damage+" "+ingots+" expected "+expected);
     }
    }
    System.out.println("V179_REAL_RAIL_AND_DURABILITY_RECOVERY_PASS");
   }catch(ReflectiveOperationException ex){throw new IllegalStateException("deconstruction plan access",ex);}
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
   }).thenExecuteAfter(1,()->{
    var furnace=(V179OreRefineryBE)w.getBlockEntity(p);
    furnace.setItem(9,ItemStack.EMPTY);
    net.minecraft.world.item.Item[] ins={Items.ROTTEN_FLESH,Items.BAKED_POTATO,Items.COOKED_BEEF};
    net.minecraft.world.item.Item[] outs={Items.LEATHER,ObsidianNetwork.V179_CRISPY_POTATO.get(),ObsidianNetwork.V179_GRILLED_STEAK.get()};
    for(int i=0;i<3;i++){
     var input=new SingleRecipeInput(new ItemStack(ins[i]));
     var recipe=w.getServer().getRecipeManager().getRecipeFor(RecipeType.SMELTING,input,w).orElseThrow();
     var result=recipe.value().assemble(input);
     if(!result.is(outs[i])||result.getCount()!=1)throw new IllegalStateException("furnace recipe "+i);
     if(i>0){
      var old=new ItemStack(ins[i]).get(net.minecraft.core.component.DataComponents.FOOD);
      var food=result.get(net.minecraft.core.component.DataComponents.FOOD);
      if(old==null||food==null||food.nutrition()!=2*old.nutrition()||Math.abs(food.saturation()-2*old.saturation())>0.001F||result.get(net.minecraft.core.component.DataComponents.CONSUMABLE)==null||result.getMaxStackSize()!=64)throw new IllegalStateException("food values "+i);
     }
     if(!furnace.acceptsInput(new ItemStack(ins[i])))throw new IllegalStateException("furnace input "+i);
     furnace.setItem(i,new ItemStack(ins[i]));
    }
    try(var tx=Transaction.openRoot()){
     if(w.getCapability(Capabilities.Energy.BLOCK,p,Direction.SOUTH).insert(24000,tx)!=24000)throw new IllegalStateException("food funding");
     tx.commit();
    }
   }).thenExecuteAfter(8,()->{
    var furnace=(V179OreRefineryBE)w.getBlockEntity(p);
    net.minecraft.world.item.Item[] outs={Items.LEATHER,ObsidianNetwork.V179_CRISPY_POTATO.get(),ObsidianNetwork.V179_GRILLED_STEAK.get()};
    for(int i=0;i<3;i++){
     if(!furnace.getItem(i).isEmpty()||!furnace.getItem(i+9).is(outs[i])||furnace.getItem(i+9).getCount()!=1)throw new IllegalStateException("food conservation "+i);
     furnace.setItem(i+9,ItemStack.EMPTY);
    }
    if(furnace.energyStored()!=0)throw new IllegalStateException("food FE");
    // V46: native vanilla smelting results, no doubling for raw or ore blocks.
    net.minecraft.world.item.Item[] oreIn={Items.RAW_IRON,Items.IRON_ORE,Items.DEEPSLATE_IRON_ORE,Items.RAW_GOLD,Items.GOLD_ORE,Items.RAW_COPPER,Items.COPPER_ORE,Items.NETHER_QUARTZ_ORE,Items.ANCIENT_DEBRIS};
    net.minecraft.world.item.Item[] oreOut={Items.IRON_INGOT,Items.IRON_INGOT,Items.IRON_INGOT,Items.GOLD_INGOT,Items.GOLD_INGOT,Items.COPPER_INGOT,Items.COPPER_INGOT,Items.QUARTZ,Items.NETHERITE_SCRAP};
    for(int i=0;i<oreIn.length;i++){
     var stack=new ItemStack(oreIn[i]);var result=V179OreRefineryBE.furnaceResult(w,stack);
     if(!furnace.acceptsInput(stack)||!result.is(oreOut[i])||result.getCount()!=1)
      throw new IllegalStateException("Electric Smelter native ore recipe "+oreIn[i]);
    }
    System.out.println("V46_ELECTRIC_SMELTER_NATIVE_ORE_1_TO_1_PASS");
    furnace.setItem(18,ItemStack.EMPTY);
    w.setBlock(p,ObsidianNetwork.V179_ORE_REFINERY.get().defaultBlockState(),3);
    var recycler=(V179OreRefineryBE)w.getBlockEntity(p);
    if(recycler==null||recycler.isFurnace())throw new IllegalStateException("recycling machine missing");
    recycler.setItem(18,new ItemStack(ObsidianNetwork.SPEED_UPGRADE.get(),16));
    net.minecraft.world.item.Item[] inputs={Items.STONE,Items.SANDSTONE,Items.RED_SANDSTONE,Items.QUARTZ_BLOCK,Items.GLOWSTONE,Items.CLAY};
    for(int i=0;i<inputs.length;i++){
     if(!recycler.acceptsInput(new ItemStack(inputs[i])))throw new IllegalStateException("recycling input "+i);
     recycler.setItem(i,new ItemStack(inputs[i]));
    }
    try(var tx=Transaction.openRoot()){
     if(w.getCapability(Capabilities.Energy.BLOCK,p,Direction.SOUTH).insert(48000,tx)!=48000)throw new IllegalStateException("recycling funding");
     tx.commit();
    }
   }).thenExecuteAfter(8,()->{
    var recycler=(V179OreRefineryBE)w.getBlockEntity(p);
    net.minecraft.world.item.Item[] outputs={Items.COBBLESTONE,Items.SAND,Items.RED_SAND,Items.QUARTZ,Items.GLOWSTONE_DUST,Items.CLAY_BALL};
    int[] counts={1,4,4,4,4,4};
    for(int i=0;i<outputs.length;i++)
     if(!recycler.getItem(i).isEmpty()||!recycler.getItem(i+9).is(outputs[i])||recycler.getItem(i+9).getCount()!=counts[i])throw new IllegalStateException("recycling conservation "+i);
    if(recycler.energyStored()!=0)throw new IllegalStateException("recycling FE");
    System.out.println("V179_REAL_RECYCLING_FOOD_PASS");
   }).thenExecuteAfter(1,()->{
    var cp=h.absolutePos(new BlockPos(1,1,1));
    w.setBlock(cp,ObsidianNetwork.V179_STANDALONE_AUTOCRAFTER.get().defaultBlockState(),3);
    var crafter=(dev.obsidiannetwork.standalone.StandaloneCrafterBE)w.getBlockEntity(cp);
    if(crafter==null)throw new IllegalStateException("standalone missing");
    var planks=new ItemStack(Items.OAK_PLANKS);
    for(int r=0;r<16;r++){crafter.program(r,0,planks);crafter.program(r,3,planks);}
    crafter.toggle(15);
    if(!crafter.preview(w,15).is(Items.STICK)||crafter.preview(w,15).getCount()!=4)throw new IllegalStateException("program 16 preview");
    crafter.toggleLock(0);
    var itemsPort=w.getCapability(Capabilities.Item.BLOCK,cp,Direction.NORTH);
    var fePort=w.getCapability(Capabilities.Energy.BLOCK,cp,Direction.SOUTH);
    try(var tx=Transaction.openRoot()){
     if(itemsPort.insert(ItemResource.of(planks),2,tx)!=2||fePort.insert(600,tx)!=600)throw new IllegalStateException("crafter funding");
     tx.commit();
    }
    if(!crafter.getItem(0).isEmpty())throw new IllegalStateException("empty slot lock ignored");
    crafter.setItem(27,new ItemStack(ObsidianNetwork.SPEED_UPGRADE.get(),16));
    for(int i=18;i<27;i++)crafter.setItem(i,new ItemStack(Items.COBBLESTONE,64));
   }).thenExecuteAfter(3,()->{
    var cp=h.absolutePos(new BlockPos(1,1,1));
    var crafter=(dev.obsidiannetwork.standalone.StandaloneCrafterBE)w.getBlockEntity(cp);
    int count=0;for(int i=0;i<18;i++)count+=crafter.getItem(i).getCount();
    if(count!=2||crafter.energyStored()!=600)throw new IllegalStateException("blocked crafter consumed input/FE");
    crafter.setItem(18,ItemStack.EMPTY);
   }).thenExecuteAfter(3,()->{
    var cp=h.absolutePos(new BlockPos(1,1,1));
    var crafter=(dev.obsidiannetwork.standalone.StandaloneCrafterBE)w.getBlockEntity(cp);
    int count=0;for(int i=0;i<18;i++)count+=crafter.getItem(i).getCount();
    if(count!=0||crafter.energyStored()!=0||!crafter.getItem(18).is(Items.STICK)||crafter.getItem(18).getCount()!=4)throw new IllegalStateException("standalone craft conservation");
    var mp=h.absolutePos(new BlockPos(2,1,1));
    w.setBlock(mp,ObsidianNetwork.V179_STORAGE_MONITOR.get().defaultBlockState(),3);
    var monitor=(dev.obsidiannetwork.standalone.StorageMonitorBE)w.getBlockEntity(mp);
    var sample=new ItemStack(Items.DIAMOND,32);
    monitor.program(sample);
    if(sample.getCount()!=32||!monitor.sample().is(Items.DIAMOND)||monitor.sample().getCount()!=1||monitor.online())throw new IllegalStateException("monitor programming");
    monitor.program(ItemStack.EMPTY);
    if(!monitor.sample().isEmpty())throw new IllegalStateException("monitor reset");
    System.out.println("V179_STANDALONE_CRAFTER_CONSERVATION_PASS");
    // Both shared machines: automatic balance on multiple insertions without
    // touching the toggle again. Existing compatible products stay untouched.
    for(boolean electric:new boolean[]{false,true}){
     var machineBlock=electric?ObsidianNetwork.V179_ELECTRIC_FURNACE.get():ObsidianNetwork.V179_ORE_REFINERY.get();
     w.setBlock(p,machineBlock.defaultBlockState(),3);
     var sorted=(V179OreRefineryBE)w.getBlockEntity(p);
     for(int i=0;i<19;i++)sorted.setItem(i,ItemStack.EMPTY);
     if(sorted.sortEnabled())sorted.toggleSort();
     var input=electric?Items.RAW_IRON:Items.COBBLESTONE;
     var product=electric?Items.IRON_INGOT:Items.GRAVEL;
     for(int i=9;i<18;i++)sorted.setItem(i,new ItemStack(product,1));
     sorted.setItem(0,new ItemStack(input,18));
     sorted.toggleSort();
     V179OreRefineryBE.tick(w,p,w.getBlockState(p),sorted);
     for(int i=0;i<9;i++)if(sorted.getItem(i).getCount()!=2)throw new IllegalStateException("SORT first balance "+electric+" "+i);
     var itemPort=w.getCapability(Capabilities.Item.BLOCK,p,Direction.NORTH);
     try(var tx=Transaction.openRoot()){
      if(itemPort.insert(ItemResource.of(new ItemStack(input)),9,tx)!=9)throw new IllegalStateException("SORT refill");
      tx.commit();
     }
     V179OreRefineryBE.tick(w,p,w.getBlockState(p),sorted);
     for(int i=0;i<9;i++)if(sorted.getItem(i).getCount()!=3||sorted.getItem(i+9).getCount()!=1)throw new IllegalStateException("SORT continuous balance "+electric+" "+i);
     sorted.toggleSort();
     for(int i=0;i<9;i++)sorted.setItem(i,ItemStack.EMPTY);
     sorted.setItem(0,new ItemStack(input,18));
     V179OreRefineryBE.tick(w,p,w.getBlockState(p),sorted);
     if(sorted.getItem(0).getCount()!=18||!sorted.getItem(1).isEmpty())throw new IllegalStateException("SORT OFF moved items "+electric);
    }
    System.out.println("V179_REAL_BOTH_MACHINE_CONTINUOUS_SORT_PASS");
   }).thenSucceed();
  }
 }
}
''',"utf8")
print("V179_REFINERY_REAL_GAMETEST_INJECTED")
