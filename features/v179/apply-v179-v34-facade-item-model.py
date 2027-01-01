#!/usr/bin/env python3
"""Render a facade's actual camo block through the vanilla item resolver.
No baked-model replacement, per-frame allocation on cache hits, world queries,
new geometry, component mutations or changes to placed facades."""
import os,json
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
p=J/"client/V34FacadeItemModels.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.item.CableFacadeItem;
import dev.obsidiannetwork.registry.ModDataComponents;
import java.util.HashMap;
import java.util.Map;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;

/** Cache only the plain representative stack, not a baked model. The vanilla
 * resolver always uses the current resource pack's models and tint sources.
 * Access is restricted to the client item rendering thread. */
public final class V34FacadeItemModels{
 private static final Map<String,ItemStack> SAMPLES=new HashMap<>();
 private V34FacadeItemModels(){}
 public static ItemStack sample(ItemStack facade){
  if(!(facade.getItem() instanceof CableFacadeItem))return ItemStack.EMPTY;
  String key=facade.get(ModDataComponents.FACADE_BLOCK.get());
  if(key==null||key.isEmpty())return ItemStack.EMPTY;
  ItemStack cached=SAMPLES.get(key);
  if(cached!=null)return cached;
  Identifier id=Identifier.tryParse(key);
  if(id==null||!BuiltInRegistries.BLOCK.containsKey(id))return ItemStack.EMPTY;
  Block block=BuiltInRegistries.BLOCK.getValue(id);
  if(!(block.asItem() instanceof BlockItem item)||item.getBlock()!=block)return ItemStack.EMPTY;
  // Camo eligibility is already enforced when the facade is made/applied.
  // Only real registered block ids are cached; no unbounded arbitrary keys.
  ItemStack sample=new ItemStack(item);
  SAMPLES.put(id.toString(),sample);
  return sample;
 }
}
''',"utf8")
p=J/"mixin/V44FacadeInventoryMixin.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.mixin;
import dev.obsidiannetwork.client.V34FacadeItemModels;
import dev.obsidiannetwork.item.CableFacadeItem;
import net.minecraft.client.renderer.item.ItemModelResolver;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.world.entity.ItemOwner;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ItemModelResolver.class)
public abstract class V44FacadeInventoryMixin {
 @Shadow public abstract void appendItemLayers(ItemStackRenderState output,ItemStack item,
   ItemDisplayContext context,Level level,ItemOwner owner,int seed);

 @Inject(method="appendItemLayers",at=@At("HEAD"),cancellable=true)
 private void xsx$renderFacadeCamo(ItemStackRenderState output,ItemStack item,
   ItemDisplayContext context,Level level,ItemOwner owner,int seed,CallbackInfo ci){
  if(context!=ItemDisplayContext.GUI||!(item.getItem() instanceof CableFacadeItem))return;
  ItemStack sample=V34FacadeItemModels.sample(item);
  if(sample.isEmpty())return;
  // The sample is a BlockItem, never a facade: re-entry terminates immediately.
  // The genuine facade stack remains untouched for count, tooltip, JEI and storage.
  appendItemLayers(output,sample,context,level,owner,seed);
  ci.cancel();
 }
}
''',"utf8")
p=R/"obsidiannetwork.mixins.json";cfg=json.loads(p.read_text("utf8"))
assert "V44FacadeInventoryMixin" not in cfg["client"]
cfg["client"].append("V44FacadeInventoryMixin")
p.write_text(json.dumps(cfg,indent=2)+"\n","utf8")
s=(J/"item/CableFacadeItem.java").read_text("utf8")
assert "FACADE_BLOCK" in s and "forBlock(" in s and "encodedState(" in s
print("V44_FACADE_GUI_NATIVE_RESOLVER_CAMO_SAMPLE_CACHE_SOURCE_PASS")
