#!/usr/bin/env python3
"""GUI-only facade composite: keep original purple icon, overlay the actual camo block.
No world renderer, item data, recipes, texture or placement changes."""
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
import java.util.HashMap;
import java.util.Map;
import net.minecraft.client.renderer.item.ItemModelResolver;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.resources.model.cuboid.ItemTransform;
import net.minecraft.world.entity.ItemOwner;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import org.joml.Vector3f;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ItemModelResolver.class)
public abstract class V44FacadeInventoryMixin {
 @Shadow public abstract void appendItemLayers(ItemStackRenderState output,ItemStack item,
   ItemDisplayContext context,Level level,ItemOwner owner,int seed);

 @Unique private static final Map<ItemTransform,ItemTransform> xsx$insetTransforms=new HashMap<>();
 @Unique private static final float xsx$insetScale=0.48f;
 @Unique private static ItemTransform xsx$inset(ItemTransform original){
  ItemTransform cached=xsx$insetTransforms.get(original);
  if(cached!=null)return cached;
  // Scale the native GUI pose uniformly; keep rotation, tint, model geometry.
  // Move in front of the original generated icon, which is rendered first.
  ItemTransform inset=new ItemTransform(original.rotation(),
   new Vector3f(original.translation()).mul(xsx$insetScale).add(0f,0f,0.32f),
   new Vector3f(original.scale()).mul(xsx$insetScale),original.rightRotation());
  if(xsx$insetTransforms.size()>=2048)xsx$insetTransforms.clear();
  xsx$insetTransforms.put(original,inset);
  return inset;
 }

 @Inject(method="appendItemLayers",at=@At("TAIL"))
 private void xsx$renderFacadeCamo(ItemStackRenderState output,ItemStack item,
   ItemDisplayContext context,Level level,ItemOwner owner,int seed,CallbackInfo ci){
  if(context!=ItemDisplayContext.GUI||!(item.getItem() instanceof CableFacadeItem))return;
  ItemStack sample=V34FacadeItemModels.sample(item);
  if(sample.isEmpty())return;
  // Original facade layers have already been appended by vanilla.
  // Only transform the additional camo layers, never the frame.
  var state=(V44FacadeStateAccessor)(Object)output;
  int first=state.xsx$activeLayerCount();
  appendItemLayers(output,sample,context,level,owner,seed);
  var layers=state.xsx$layers();
  for(int i=first;i<state.xsx$activeLayerCount();i++){
   ItemTransform pose=((V44FacadeLayerAccessor)(Object)layers[i]).xsx$itemTransform();
   if(pose!=null)layers[i].setItemTransform(xsx$inset(pose));
  }
  // Distinguish composite icons in the GUI atlas even when the frame is shared.
  output.appendModelIdentityElement(sample.getItem());
 }
}
''',"utf8")
p=J/"mixin/V44FacadeStateAccessor.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.mixin;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;
@Mixin(ItemStackRenderState.class)
public interface V44FacadeStateAccessor{
 @Accessor("activeLayerCount") int xsx$activeLayerCount();
 @Accessor("layers") ItemStackRenderState.LayerRenderState[] xsx$layers();
}
''',"utf8")
p=J/"mixin/V44FacadeLayerAccessor.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.mixin;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.resources.model.cuboid.ItemTransform;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;
@Mixin(ItemStackRenderState.LayerRenderState.class)
public interface V44FacadeLayerAccessor{
 @Accessor("itemTransform") ItemTransform xsx$itemTransform();
}
''',"utf8")
p=R/"obsidiannetwork.mixins.json";cfg=json.loads(p.read_text("utf8"))
for name in ("V44FacadeInventoryMixin","V44FacadeStateAccessor","V44FacadeLayerAccessor"):
 assert name not in cfg["client"] and name not in cfg["mixins"]
 cfg["client"].append(name)
p.write_text(json.dumps(cfg,indent=2)+"\n","utf8")
s=(J/"item/CableFacadeItem.java").read_text("utf8")
assert "FACADE_BLOCK" in s and "forBlock(" in s and "encodedState(" in s
print("V44_FACADE_GUI_FRAME_AND_INSET_CAMO_SOURCE_PASS")
