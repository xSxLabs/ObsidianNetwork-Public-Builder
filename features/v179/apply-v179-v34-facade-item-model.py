#!/usr/bin/env python3
"""Client-only cable facade model delegates to the original camo item model.
Old and newly crafted facades use exactly the same existing FACADE_BLOCK component.
No changes to item identity, recipes, storage descriptors, or server ticks."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
p=J/"client/V34FacadeItemModels.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.item.CableFacadeItem;
import dev.obsidiannetwork.registry.ModDataComponents;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.item.ItemModel;
import net.minecraft.client.renderer.item.ItemModelResolver;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.item.MissingItemModel;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.ItemOwner;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ModelEvent;

/** A single immutable appearance table per resource reload. No render-time
 * item allocations, parsing, world scans, mutations, or network packets. */
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V34FacadeItemModels{
 private static final Identifier FACADE=Identifier.parse("obsidiannetwork:cable_facade");
 private record Appearance(ItemStack sample,ItemModel model){}
 @SubscribeEvent public static void bake(ModelEvent.ModifyBakingResult event){
  var models=event.getBakingResult().itemStackModels();
  ItemModel fallback=models.get(FACADE);
  if(fallback==null)return;
  Map<String,Appearance> appearances=new HashMap<>();
  for(Block block:BuiltInRegistries.BLOCK){
   if(!(block.asItem() instanceof BlockItem item)||item.getBlock()!=block)continue;
   try{
    if(!CableFacadeItem.suitable(item))continue;
    ItemStack sample=new ItemStack(item);
    Identifier id=sample.get(DataComponents.ITEM_MODEL);
    if(id==null||id.equals(FACADE))continue;
    ItemModel model=models.get(id);
    if(model==null||model instanceof MissingItemModel)continue;
    appearances.put(BuiltInRegistries.BLOCK.getKey(block).toString(),new Appearance(sample,model));
   }catch(RuntimeException ignored){
    // A modded block with a context-sensitive shape is not a safe facade.
   }
  }
  models.put(FACADE,new FacadeModel(fallback,Map.copyOf(appearances)));
 }
 private record FacadeModel(ItemModel fallback,Map<String,Appearance> appearances) implements ItemModel{
  @Override public void update(ItemStackRenderState output,ItemStack item,ItemModelResolver resolver,
    ItemDisplayContext context,ClientLevel level,ItemOwner owner,int seed){
   if(item.getItem() instanceof CableFacadeItem&&context==ItemDisplayContext.GUI){
    String source=item.get(ModDataComponents.FACADE_BLOCK.get());
    Appearance appearance=source==null?null:appearances.get(source);
    if(appearance!=null){
     appearance.model().update(output,appearance.sample(),resolver,context,level,owner,seed);
     return;
    }
   }
   fallback.update(output,item,resolver,context,level,owner,seed);
  }
 }
}
''',"utf8")
# Preserve original component, creation and recipe paths; appearance-only.
s=(J/"item/CableFacadeItem.java").read_text("utf8")
assert "FACADE_BLOCK" in s and "forBlock(" in s
assert "encodedState(" in s
print("V34_FACADE_GUI_ORIGINAL_CAMO_MODEL_RELOAD_CACHE_SOURCE_PASS")
