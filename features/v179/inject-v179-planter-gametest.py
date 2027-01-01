#!/usr/bin/env python3
"""Exercise the actual generic Planter against registered vanilla plants and loot."""
import os
from pathlib import Path
p=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/build103/Build103GameTests.java"
s=p.read_text("utf8")
anchor="                  xsxPlanter.setItem(0,net.minecraft.world.item.ItemStack.EMPTY);"
assert s.count(anchor)==1
extra=r'''
                  // Real registered plants, native loot and substrate validation.
                  var xsxPlants=new net.minecraft.world.item.Item[]{
                    net.minecraft.world.item.Items.DANDELION,
                    net.minecraft.world.item.Items.RED_MUSHROOM,
                    net.minecraft.world.item.Items.SHORT_GRASS,
                    net.minecraft.world.item.Items.FERN};
                  var xsxSoils=new net.minecraft.world.item.Item[]{
                    net.minecraft.world.item.Items.DIRT,
                    net.minecraft.world.item.Items.MYCELIUM,
                    net.minecraft.world.item.Items.DIRT,
                    net.minecraft.world.item.Items.DIRT};
                  for(int xsxP=0;xsxP<xsxPlants.length;xsxP++){
                    var input=new net.minecraft.world.item.ItemStack(xsxPlants[xsxP]);
                    var soil=new net.minecraft.world.item.ItemStack(xsxSoils[xsxP]);
                    xsxPlanter.setItem(0,soil);xsxPlanter.setItem(1,input);
                    if(!xsxPlanter.hasPlantPair()||xsxPlanter.genericPlantModel(3).isAir())
                      throw new IllegalStateException("Generic Planter rejected "+input);
                    var drops=dev.obsidiannetwork.blockentity.NetworkPlanterModCrops.harvest(level,xsxPlanterPos,input);
                    if(drops.stream().noneMatch(stack->stack.is(input.getItem())))
                      throw new IllegalStateException("Generic Planter missing native plant loot "+input+" "+drops);
                    if(!level.getBlockState(xsxPlanterPos).is(ObsidianNetwork.NETWORK_PLANTER.get()))
                      throw new IllegalStateException("Generic Planter mutated its real world block");
                  }
                  // Both logical inputs are mutually exclusive, including
                  // the shared client/server predicate used for menu clicks.
                  for(var soilItem: new net.minecraft.world.item.Item[]{
                    net.minecraft.world.item.Items.DIRT,net.minecraft.world.item.Items.SAND,
                    net.minecraft.world.item.Items.MYCELIUM,net.minecraft.world.item.Items.SOUL_SAND}){
                    var stack=new net.minecraft.world.item.ItemStack(soilItem);
                    if(!xsxPlanter.canPlaceItem(0,stack)||xsxPlanter.canPlaceItem(1,stack))
                      throw new IllegalStateException("Wrong soil slot "+stack);
                  }
                  for(var seedItem:new net.minecraft.world.item.Item[]{
                    net.minecraft.world.item.Items.WHEAT_SEEDS,net.minecraft.world.item.Items.CARROT,
                    net.minecraft.world.item.Items.OAK_SAPLING,net.minecraft.world.item.Items.DANDELION,
                    net.minecraft.world.item.Items.RED_MUSHROOM}){
                    var stack=new net.minecraft.world.item.ItemStack(seedItem);
                    if(xsxPlanter.canPlaceItem(0,stack)||!xsxPlanter.canPlaceItem(1,stack))
                      throw new IllegalStateException("Wrong seed slot "+stack);
                  }
                  xsxPlanter.setItem(0,net.minecraft.world.item.ItemStack.EMPTY);
                  if(xsxPlanter.canPlaceItem(0,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.STONE)))
                    throw new IllegalStateException("Stone accepted as soil");
                  xsxPlanter.setItem(0,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.STONE));
                  xsxPlanter.setItem(1,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.DANDELION));
                  if(xsxPlanter.hasPlantPair())
                    throw new IllegalStateException("Flower incorrectly grows on stone");
                  if(xsxPlanter.canPlaceItem(1,new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.DIAMOND_BLOCK)))
                    throw new IllegalStateException("Nonplant accepted as seed");
                  for(boolean crimson47:new boolean[]{true,false}){
                    var fungus47=new net.minecraft.world.item.ItemStack(crimson47?net.minecraft.world.item.Items.CRIMSON_FUNGUS:net.minecraft.world.item.Items.WARPED_FUNGUS);
                    var nylium47=new net.minecraft.world.item.ItemStack(crimson47?net.minecraft.world.item.Items.CRIMSON_NYLIUM:net.minecraft.world.item.Items.WARPED_NYLIUM);
                    var wrong47=new net.minecraft.world.item.ItemStack(crimson47?net.minecraft.world.item.Items.WARPED_NYLIUM:net.minecraft.world.item.Items.CRIMSON_NYLIUM);
                    xsxPlanter.setItem(0,nylium47);xsxPlanter.setItem(1,fungus47);
                    if(!xsxPlanter.hasPlantPair()||xsxPlanter.genericTreeModel(3,true).isAir()||xsxPlanter.genericTreeModel(3,false).isAir())
                      throw new IllegalStateException("V47 huge fungus pair/model");
                    var drops47=dev.obsidiannetwork.blockentity.NetworkPlanterModCrops.harvest(level,xsxPlanterPos,fungus47);
                    if(drops47.stream().noneMatch(stack->stack.is(crimson47?net.minecraft.world.item.Items.CRIMSON_STEM:net.minecraft.world.item.Items.WARPED_STEM)))
                      throw new IllegalStateException("V47 huge fungus missing stem");
                    xsxPlanter.setItem(0,wrong47);
                    if(xsxPlanter.hasPlantPair())throw new IllegalStateException("V47 wrong nylium accepted");
                  }
                  System.out.println("V47_PLANTER_NETHER_FUNGI_PASS");
                  System.out.println("V179_REAL_PLANTER_FLOWER_MUSHROOM_GRASS_FERN_SOIL_LOOT_PASS");
'''
p.write_text(s.replace(anchor,extra+anchor,1),"utf8")
