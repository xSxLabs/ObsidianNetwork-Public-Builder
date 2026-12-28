#!/usr/bin/env python3
"""Loaded world regression checks for v21."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
anchor='System.out.println("V179_HELLO_MR_STARK_FULL_SET_PASS");'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+r'''
     {
      var cell21=ObsidianNetwork.ENCHANTING_CELL.get();
      var shell21=new ItemStack(cell21);
      var store21=cell21.readStore(shell21);
      var book21=dev.obsidiannetwork.core.ItemKey.ofCanonicalComponents("minecraft:enchanted_book",new byte[0]);
      var weapon21=dev.obsidiannetwork.core.ItemKey.ofCanonicalComponents("minecraft:diamond_sword",new byte[0]);
      if(store21.insertExact(weapon21,new byte[0],1)!=0||store21.insertExact(book21,new byte[0],64001)!=64000||store21.free()!=0)
       throw new IllegalStateException("v21 enchanting cell capacity or type");
      cell21.writeStore(shell21,store21);
      var decoded21=cell21.readStore(shell21);
      if(decoded21.amount(book21)!=64000||decoded21.extract(book21,1)!=1||decoded21.used()!=63999)
       throw new IllegalStateException("v21 enchanting cell roundtrip");
      var equipment21=ObsidianNetwork.EQUIPMENT_CELL_64K.get().readStore(new ItemStack(ObsidianNetwork.EQUIPMENT_CELL_64K.get()));
      if(equipment21.insertExact(book21,new byte[0],1)!=1)throw new IllegalStateException("v21 legacy equipment book compatibility");
      for(var tool21:new net.minecraft.world.item.Item[]{ObsidianNetwork.V179_NETWORK_BUILDING_WAND.get(),ObsidianNetwork.V179_NETWORK_EXCHANGER.get(),ObsidianNetwork.V179_NETWORK_COPY_PASTER.get()}){
       var stack21=new ItemStack(tool21);
       if(dev.obsidiannetwork.core.EnergyTool.capacity(stack21)!=100000L||!dev.obsidiannetwork.core.EnergyTool.upgraded(stack21))
        throw new IllegalStateException("v21 building tool FE capacity");
       dev.obsidiannetwork.core.EnergyTool.setEnergy(stack21,100000L);
       if(!dev.obsidiannetwork.core.EnergyTool.consume(stack21,100L)||dev.obsidiannetwork.core.EnergyTool.energy(stack21)!=99900L)
        throw new IllegalStateException("v21 building tool FE debit");
      }
      if(dev.obsidiannetwork.nutrition.V179NutriValues.yield(8,12.8F)<=dev.obsidiannetwork.nutrition.V179NutriValues.yield(2,0.4F))
       throw new IllegalStateException("v21 food based output");
      if(!dev.obsidiannetwork.building.V179BuildingStates.xsxWandTarget(net.minecraft.world.level.block.Blocks.LEAF_LITTER.defaultBlockState())||
         !dev.obsidiannetwork.building.V179BuildingStates.xsxWandTarget(net.minecraft.world.level.block.Blocks.DANDELION.defaultBlockState())||
         dev.obsidiannetwork.building.V179BuildingStates.xsxWandTarget(net.minecraft.world.level.block.Blocks.STONE.defaultBlockState()))
       throw new IllegalStateException("v21 plant target policy");
      if(!(ObsidianNetwork.V179_FILL_CARD.get() instanceof dev.obsidiannetwork.mining.V178MiningShapeCard))
       throw new IllegalStateException("v21 fill card shape integration");
      System.out.println("V179_V21_NEW_FEATURES_LOADED_WORLD_PASS");
     }
''',1)
p.write_text(s,"utf8")
print("V179_V21_REGRESSION_SOURCE_PASS")
