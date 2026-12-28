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
      // All six clicked faces: four unique diagonal offsets, no depth.
      for(var face21:net.minecraft.core.Direction.values()){
       var diagonal21=dev.obsidiannetwork.building.V179BuildingTool.xsxWandDiagonalOffsets(face21);
       if(diagonal21.size()!=4||new java.util.HashSet<>(diagonal21).size()!=4)
        throw new IllegalStateException("Wand diagonal neighbor count");
       for(var offset21:diagonal21){
        int normal21=switch(face21.getAxis()){case X->offset21.getX();case Y->offset21.getY();case Z->offset21.getZ();};
        if(normal21!=0||Math.abs(offset21.getX())+Math.abs(offset21.getY())+Math.abs(offset21.getZ())!=2
           ||Math.abs(offset21.getX())>1||Math.abs(offset21.getY())>1||Math.abs(offset21.getZ())>1)
         throw new IllegalStateException("Wand diagonal plane violation");
       }
      }
      System.out.println("V179_V21_WAND_DIAGONAL_SIX_FACES_PASS");
      var offGlass21=dev.obsidiannetwork.building.V179BuildingTool.xsxWandOffhand(new ItemStack(net.minecraft.world.item.Items.GLASS));
      var offStone21=dev.obsidiannetwork.building.V179BuildingTool.xsxWandOffhand(new ItemStack(net.minecraft.world.item.Items.STONE));
      if(offGlass21==null||!offGlass21.is(net.minecraft.world.level.block.Blocks.GLASS)||offStone21==null||!offStone21.is(net.minecraft.world.level.block.Blocks.STONE)
         ||dev.obsidiannetwork.building.V179BuildingTool.xsxWandOffhand(ItemStack.EMPTY)!=null
         ||dev.obsidiannetwork.building.V179BuildingTool.xsxWandOffhand(new ItemStack(net.minecraft.world.item.Items.STICK))!=null)
       throw new IllegalStateException("Wand offhand material selection");
      System.out.println("V179_V21_WAND_OFFHAND_MATERIAL_PASS");
      System.out.println("V179_V21_NEW_FEATURES_LOADED_WORLD_PASS");
     }
''',1)
p.write_text(s,"utf8")
# The original Build103 fixture also runs against the pre-feature baseline.
# Inject the enchanting-cell-only fixture AFTER the v21 registry exists and
# the original fixture has been restored. Preserve its dirty-cache anchor.
p=J/"build103/Build103GameTests.java";s=p.read_text("utf8")
anchor='System.out.println("FULL_EQUIPMENT_CELL_REINSERT_NS "+elapsed+" cycles=25 count=64000 types=257");'
assert s.count(anchor)==1
s=s.replace(anchor,r'''
                // Separate full enchanted-book cell with 257 distinct keys:
                // real drive insertion/removal must preserve the shell and all
                // descriptors, not just the in-memory storage implementation.
                var enchanting=ObsidianNetwork.ENCHANTING_CELL.get();
                var bookStack=new net.minecraft.world.item.ItemStack(enchanting);
                var books=enchanting.readStore(bookStack);
                var bookKey=dev.obsidiannetwork.core.ItemKey.ofCanonicalComponents("minecraft:enchanted_book",new byte[0]);
                if(books.insertExact(key,new byte[0],1L)!=0)throw new IllegalStateException("Enchanting Cell accepted sword");
                for(int i=0;i<256;i++){
                  byte[] descriptor=java.nio.ByteBuffer.allocate(4).putInt(i).array();
                  var distinct=dev.obsidiannetwork.core.ItemKey.ofCanonicalComponents("minecraft:enchanted_book",descriptor);
                  if(books.insertExact(distinct,descriptor,1L)!=1L)throw new IllegalStateException("Enchanting descriptor fill failed");
                }
                if(books.insertExact(bookKey,new byte[0],63745L)!=63744L||books.free()!=0)
                  throw new IllegalStateException("Enchanting Cell capacity");
                enchanting.writeStore(bookStack,books);
                for(int cycle=0;cycle<25;cycle++){
                  if(!drive.insertCellAt(0,bookStack))throw new IllegalStateException("Enchanting Cell drive insert failed "+cycle);
                  bookStack=drive.removeCellAt(0);
                  if(bookStack.getItem()!=enchanting)throw new IllegalStateException("Enchanting Cell shell lost");
                  var decoded=enchanting.readStore(bookStack);
                  if(decoded.used()!=64000L||decoded.types()!=257||decoded.amount(bookKey)!=63744L||decoded.insertExact(key,new byte[0],1L)!=0)
                    throw new IllegalStateException("Enchanting Cell roundtrip failed "+cycle);
                  for(int i=0;i<256;i++){
                    byte[] descriptor=java.nio.ByteBuffer.allocate(4).putInt(i).array();
                    var distinct=dev.obsidiannetwork.core.ItemKey.ofCanonicalComponents("minecraft:enchanted_book",descriptor);
                    if(decoded.amount(distinct)!=1L)throw new IllegalStateException("Enchanting Cell descriptor lost "+i);
                  }
                }
                System.out.println("V179_V21_ENCHANTING_DRIVE_REINSERT_PASS");
'''+anchor,1)
p.write_text(s,"utf8")
print("V179_V21_REGRESSION_SOURCE_PASS")
