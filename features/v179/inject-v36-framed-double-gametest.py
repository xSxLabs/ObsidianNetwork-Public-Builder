#!/usr/bin/env python3
"""CI only: actually load FramedBlocks 11.4.0 and prove both camos survive
the production Wand planner, native codec, payment and placement APIs."""
import os
from pathlib import Path
p=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/build103/V36FramedDoubleGameTests.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.build103;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.building.*;
import dev.obsidiannetwork.backpack.V176BackpackCells;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.*;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.ModList;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.RegisterGameTestsEvent;
import java.util.*;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V36FramedDoubleGameTests {
 @SubscribeEvent public static void register(RegisterGameTestsEvent e){
  if(!ModList.get().isLoaded("framedblocks"))return;
  var env=e.registerEnvironment(Identifier.parse("obsidiannetwork:v36_double_frame_env"),new TestEnvironmentDefinition.AllOf(List.of()));
  e.registerTest(Identifier.parse("obsidiannetwork:v36_double_frame_native"),
   new Test(new TestData<net.minecraft.core.Holder<TestEnvironmentDefinition<?>>>(env,Identifier.parse("obsidiannetwork:build103_empty"),200,0,true,Rotation.NONE)));
 }
 private static void check(boolean ok,String message){if(!ok)throw new IllegalStateException("V36_DOUBLE_FRAME: "+message);}
 private static final class Test extends GameTestInstance{
  Test(TestData<net.minecraft.core.Holder<TestEnvironmentDefinition<?>>> d){super(d);}
  @Override public com.mojang.serialization.MapCodec<? extends GameTestInstance> codec(){throw new UnsupportedOperationException("CI only");}
  @Override protected net.minecraft.network.chat.MutableComponent typeDescription(){return Component.literal("Actual FramedBlocks double-frame Wand");}
  @Override public void run(GameTestHelper h){
   var w=(ServerLevel)h.getLevel();
   var player=net.neoforged.neoforge.common.util.FakePlayerFactory.get(w,new com.mojang.authlib.GameProfile(
    UUID.fromString("44ca963d-6020-498b-9c49-c59a1041a3ee"),"DoubleFrameTest"));
   check(!player.isCreative(),"survival payment fixture");
   var wand=new ItemStack(ObsidianNetwork.V179_NETWORK_BUILDING_WAND.get());
   var item=ObsidianNetwork.V179_NETWORK_BUILDING_WAND.get();
   player.getInventory().setItem(0,wand);
   try{
    String root="io.github.xfacthd.framedblocks.";
    var camoClass=Class.forName(root+"api.camo.CamoContainer");
    var factoryClass=Class.forName(root+"api.camo.block.SimpleBlockCamoContainerFactory");
    var container=Class.forName(root+"api.camo.block.SimpleBlockCamoContainer");
    var find=Class.forName(root+"api.camo.CamoContainerHelper").getMethod("findCamoFactory",ItemStack.class);
    var construct=container.getConstructor(BlockState.class,factoryClass);
    Object first=construct.newInstance(Blocks.MANGROVE_PLANKS.defaultBlockState(),find.invoke(null,new ItemStack(Items.MANGROVE_PLANKS)));
    Object second=construct.newInstance(Blocks.ACACIA_PLANKS.defaultBlockState(),find.invoke(null,new ItemStack(Items.ACACIA_PLANKS)));
    var set=Class.forName(root+"api.block.blockentity.FramedBlockEntity").getMethod("setCamo",camoClass,boolean.class);
    for(String type:List.of("framed_double_slab","framed_double_panel","framed_adj_double_slab")){
     var source=h.absolutePos(new BlockPos(1,1,1));var dest=source.east();
     var frame=BuiltInRegistries.BLOCK.getValue(Identifier.parse("framedblocks:"+type));
     check(frame!=null&&!frame.defaultBlockState().isAir(),"registered "+type);
     w.setBlock(dest,Blocks.AIR.defaultBlockState(),3);
     w.setBlock(source,frame.defaultBlockState(),3);
     var be=w.getBlockEntity(source);check(be!=null,"real block entity "+type);
     set.invoke(be,first,false);set.invoke(be,second,true);
     // Reproduce the user's exact Adjustable Double Slab with asymmetric
     // geometry. The native blueprint API writes this extra component even
     // at default height 8. Exercise a non-default height as well.
     if(type.equals("framed_adj_double_slab")){
      var entityClass=Class.forName(root+"api.block.blockentity.FramedBlockEntity");
      var blueprint=Class.forName(root+"api.blueprint.BlueprintData");
      var geometry=Class.forName(root+"common.data.component.AdjustableDoubleBlockData");
      var component=Class.forName(root+"common.FBContent").getField("DC_TYPE_ADJ_DOUBLE_BLOCK_DATA").get(null);
      Object original=entityClass.getMethod("writeToBlueprint").invoke(be);
      Object adjusted=blueprint.getMethod("withCustomData",java.util.function.Supplier.class,Object.class)
       .invoke(original,component,geometry.getConstructor(int.class).newInstance(5));
      entityClass.getMethod("applyBlueprintData",blueprint).invoke(be,adjusted);
      Object saved=entityClass.getMethod("writeToBlueprint").invoke(be);
      var typed=(net.minecraft.core.component.TypedDataComponent<?>)((Optional<?>)blueprint.getMethod("customData").invoke(saved)).orElseThrow();
      check((int)geometry.getMethod("firstHeight").invoke(typed.value())==5,"adjusted height 5/16 fixture");
     }
     BlockState state=w.getBlockState(source);
     var payload=V33FramedWand.capture(w,source,state);
     check(payload!=null,"capture "+type);
     var plan=item.preview(w,player,wand,source,Direction.EAST);
     check(plan.size()==1&&plan.getFirst().pos().equals(dest)&&plan.getFirst().framed()!=null,"production Wand plan "+type);
     var data=V33FramedWand.decode(w,state,V33FramedWand.encode(w,payload));
     check(data!=null&&data.data().equals(payload.data()),"native codec roundtrip "+type);
     if(type.equals("framed_double_slab")||type.equals("framed_double_panel")){
      var framePart=BuiltInRegistries.BLOCK.getValue(Identifier.parse("framedblocks:"+(type.endsWith("slab")?"framed_slab":"framed_panel")));
      int frames=payload.materials().stream().filter(s->s.is(framePart.asItem())).mapToInt(ItemStack::getCount).sum();
      check(frames==2,"requires exactly two constituent frames "+type);
     }
     check(payload.materials().stream().anyMatch(s->s.is(Items.MANGROVE_PLANKS))&&payload.materials().stream().anyMatch(s->s.is(Items.ACACIA_PLANKS)),"both camo payments "+type);
     // Split the actual required stacks across inventory and backpack.
     ItemStack bag=new ItemStack(ObsidianNetwork.NETWORK_BACKPACK_MK1.get());
     var slots=V176BackpackCells.slots(bag);
     slots.set(V176BackpackCells.SLOT_CELL_FIRST,new ItemStack(ObsidianNetwork.STORAGE_CELL_1K.get()));
     V176BackpackCells.writeSlots(bag,slots);
     int inv=1;boolean inBag=false;
     for(ItemStack required:payload.materials()){
      if(!inBag&&required.is(Items.ACACIA_PLANKS)){
       check(V176BackpackCells.insert(w,bag,required,required.getCount()).accepted()==required.getCount(),"backpack fixture");inBag=true;
      }else player.getInventory().setItem(inv++,required.copy());
     }
     check(inBag,"mixed material fixture");player.getInventory().setItem(8,bag);
     var pay=V33FramedWand.Payment.prepare(player,w,payload.materials());
     check(pay!=null&&pay.missing().isEmpty(),"mixed inventory/backpack preflight "+type);
     w.setBlock(dest,state,3);
     check(V33FramedWand.apply(w,dest,data)&&V33FramedWand.matches(w,dest,payload),"both camos and geometry placed "+type);
     check(pay.commit(),"atomic material debit "+type);
     for(int i=1;i<inv;i++)check(player.getInventory().getItem(i).isEmpty(),"inventory material conservation");
     check(V176BackpackCells.used(player.getInventory().getItem(8))==0,"backpack material conservation");
     player.getInventory().setItem(8,ItemStack.EMPTY);
     w.setBlock(source,Blocks.AIR.defaultBlockState(),3);w.setBlock(dest,Blocks.AIR.defaultBlockState(),3);
     System.out.println("V36_FRAMED_DOUBLE_NATIVE_CASE_PASS "+type);
    }
    System.out.println("V36_FRAMED_DOUBLE_NATIVE_MIXED_PAYMENT_PLANNER_CODEC_PASS");
    h.succeed();
   }catch(ReflectiveOperationException ex){throw new IllegalStateException("V36 native FramedBlocks 11.4.0 API",ex);}
  }
 }
}
''',"utf8")
