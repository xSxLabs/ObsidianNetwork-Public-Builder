#!/usr/bin/env python3
"""Phase 3: optional JEI, validated processing templates and English UI.
Reuse the existing bounded processing queue and transactional item handlers."""
import os,re,json
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
def edit(rel,old,new):
 p=J/rel;s=p.read_text("utf8")
 if s.count(old)==1:s=s.replace(old,new,1)
 else:
  pat=re.compile(r"\s+".join(re.escape(x) for x in re.split(r"\s+",old.strip())))
  matches=list(pat.finditer(s));assert len(matches)==1,("V179_PHASE3_DRIFT",rel,old[:100],len(matches))
  m=matches[0];s=s[:m.start()]+new+s[m.end():]
 p.write_text(s,"utf8")
# Reuse the ordinary generic processing queue, serialized as the existing
# SMELTING kind. Explicit recipe identity and endpoint guards distinguish
# refinery recipes from furnace recipes without changing old saved enums.
edit("refinery/V179OreRefineryBE.java","private static boolean hasSmeltingResult(","public static boolean hasSmeltingResult(")
edit("refinery/V179RefineryMaterials.java","public static boolean speed(ItemStack stack)",
"""public static ItemStack refinedResult(ItemStack input){
  Material m=raw(input);
  return m==null?ItemStack.EMPTY:new ItemStack(m.dust().get(),2);
 }
 public static boolean speed(ItemStack stack)""")
be="blockentity/TemplateCreatorBlockEntity.java"
edit(be,"(this.patternType + 1) % 4","(this.patternType + 1) % 5")
# Prior patches may already have fixed the old clamp; accept only known forms.
p=J/be;s=p.read_text("utf8")
pattern=r'Math\.min\([234],\s*in\.getIntOr\("pattern_type",\s*0\)\)'
s,n=re.subn(pattern,'Math.min(4, in.getIntOr("pattern_type", 0))',s);assert n==1,("V179_TEMPLATE_LOAD",n)
p.write_text(s,"utf8")
menu="menu/TemplateCreatorMenu.java"
edit(menu,"Math.floorMod(value, 4)","Math.floorMod(value, 5)")
edit(menu,"int type = this.patternType();",
"""int type = this.patternType();
         if(type==4){
            ItemStack raw=this.backing.getItem(1);
            for(int i=2;i<=9;i++)if(!this.backing.getItem(i).isEmpty())return null;
            var material=dev.obsidiannetwork.refinery.V179RefineryMaterials.raw(raw);
            if(material==null)return null;
            if(this.player.level() instanceof ServerLevel server
               &&!dev.obsidiannetwork.refinery.V179OreRefineryBE.hasSmeltingResult(server,material))return null;
            ItemStack dust=new ItemStack(material.dust().get(),2);
            ItemStack sample=this.backing.getItem(10);
            if(!sample.isEmpty()&&(!ItemStack.isSameItemSameComponents(sample,dust)||sample.getCount()!=2))return null;
            return new AutocraftTemplate(AutocraftTemplate.Kind.SMELTING,
              java.util.List.of(new AutocraftTemplate.Ingredient(codec.describe(raw),1)),codec.describe(dust),2);
         }""")
edit(menu,"ItemStack out = ItemStack.EMPTY;\n            if (this.patternType() == 0 && this.player.level() instanceof ServerLevel level) {",
"""ItemStack out = ItemStack.EMPTY;
            if(this.patternType()==4&&this.player.level() instanceof ServerLevel refineryLevel){
               ItemStack raw=this.backing.getItem(1);
               var material=dev.obsidiannetwork.refinery.V179RefineryMaterials.raw(raw);
               boolean single=true;
               for(int i=2;i<=9;i++)if(!this.backing.getItem(i).isEmpty())single=false;
               if(single&&material!=null&&dev.obsidiannetwork.refinery.V179OreRefineryBE.hasSmeltingResult(refineryLevel,material))
                  out=new ItemStack(material.dust().get(),2);
            }
            if (this.patternType() == 0 && this.player.level() instanceof ServerLevel level) {""")
edit("client/TemplateCreatorScreen.java",
'return Component.literal(t == 0 ? "CRAFTING" : (t == 1 ? "STONECUTTING" : (t == 2 ? "SMELTING" : "CHISEL")));',
'return Component.literal(t == 4 ? "REFINING" : (t == 0 ? "CRAFTING" : (t == 1 ? "STONECUTTING" : (t == 2 ? "SMELTING" : "CHISEL"))));')
service="platform/MinecraftAutocraftingService.java"
edit(service,"private BlockPos findProcessingEndpoint(ServerLevel level, AutocraftTemplate t) {",
"""private BlockPos findProcessingEndpoint(ServerLevel level, AutocraftTemplate t) {
      // Refined dust is a dedicated output identity. Never route it into
      // a furnace or route ordinary smelting into a refinery.
      if(t.kind()==AutocraftTemplate.Kind.SMELTING
         &&t.output().key().itemId().startsWith("obsidiannetwork:refined_")){
         try{
            MinecraftItemStackCodec codec=new MinecraftItemStackCodec(level.registryAccess());
            ItemStack wanted=codec.recreate(t.output(),1);
            if(dev.obsidiannetwork.refinery.V179RefineryMaterials.dust(wanted)){
               if(t.inputs().size()!=1||t.inputs().getFirst().count()!=1||t.outputCount()!=2)return null;
               ItemStack raw=codec.recreate(t.inputs().getFirst().descriptor(),1);
               var material=dev.obsidiannetwork.refinery.V179RefineryMaterials.raw(raw);
               if(material==null||!ItemStack.isSameItemSameComponents(wanted,new ItemStack(material.dust().get()))
                  ||!dev.obsidiannetwork.refinery.V179OreRefineryBE.hasSmeltingResult(level,material))return null;
               for(BlockPos p:WorldTopologyBridge.externalCandidates(level,this.runtime)){
                  if(level.hasChunkAt(p)&&!this.endpointBusy(p)
                     &&level.getBlockEntity(p) instanceof dev.obsidiannetwork.refinery.V179OreRefineryBE
                     &&this.inputHandler(level,p,t)!=null)return p;
               }
               return null;
            }
         }catch(RuntimeException invalid){return null;}
      }""")
# JEI is an optional client plugin. Build rows only at registration; never
# search registries or inspect tags during rendering or server ticks.
p=J/"compat/jei/V179RefineryJeiPlugin.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.compat.jei;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.refinery.V179RefineryMaterials;
import mezz.jei.api.IModPlugin;
import mezz.jei.api.JeiPlugin;
import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.types.IRecipeType;
import mezz.jei.api.recipe.category.IRecipeCategory;
import mezz.jei.api.registration.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.ItemStack;
import java.util.ArrayList;
import java.util.List;

@JeiPlugin
public final class V179RefineryJeiPlugin implements IModPlugin {
 private static final Identifier ID=Identifier.fromNamespaceAndPath("obsidiannetwork","ore_refining");
 public record Row(List<ItemStack> inputs,ItemStack output){}
 private static final IRecipeType<Row> TYPE=IRecipeType.create(ID,Row.class);
 @Override public Identifier getPluginUid(){return ID;}
 @Override public void registerCategories(IRecipeCategoryRegistration r){
  r.addRecipeCategories(new Category(r.getJeiHelpers().getGuiHelper()));
 }
 @Override public void registerRecipes(IRecipeRegistration r){
  List<Row> rows=new ArrayList<>();
  for(var m:V179RefineryMaterials.MATERIALS){
   if(BuiltInRegistries.ITEM.get(m.ingots()).map(s->s.size()==0).orElse(true))continue;
   List<ItemStack> raw=new ArrayList<>();
   BuiltInRegistries.ITEM.get(m.raw()).ifPresent(set->set.forEach(h->{
    ItemStack stack=new ItemStack(h);
    if(V179RefineryMaterials.raw(stack)==m)raw.add(stack);
   }));
   if(!raw.isEmpty())rows.add(new Row(List.copyOf(raw),new ItemStack(m.dust().get(),2)));
  }
  r.addRecipes(TYPE,rows);
 }
 @Override public void registerRecipeCatalysts(IRecipeCatalystRegistration r){
  r.addCraftingStation(TYPE,ObsidianNetwork.V179_ORE_REFINERY.get());
 }
 private static final class Category implements IRecipeCategory<Row>{
  private static final Component TITLE=Component.literal("Ore Refining");
  private final IDrawable icon,arrow;
  Category(IGuiHelper g){icon=g.createDrawableItemLike(ObsidianNetwork.V179_ORE_REFINERY.get());arrow=g.getRecipeArrow();}
  @Override public IRecipeType<Row> getRecipeType(){return TYPE;}
  @Override public Component getTitle(){return TITLE;}
  @Override public int getWidth(){return 136;}
  @Override public int getHeight(){return 45;}
  @Override public IDrawable getIcon(){return icon;}
  @Override public void setRecipe(IRecipeLayoutBuilder b,Row row,IFocusGroup focus){
   b.addInputSlot(10,5).setStandardSlotBackground().addItemStacks(row.inputs());
   b.addOutputSlot(110,5).setOutputSlotBackground().add(row.output());
  }
  @Override public void draw(Row row,mezz.jei.api.gui.ingredient.IRecipeSlotsView slots,GuiGraphicsExtractor g,double mx,double my){
   arrow.draw(g,54,5);
   g.text(Minecraft.getInstance().font,"4,000 FE  |  4 s base",10,32,0xff404040);
  }
 }
}
''',"utf8")
# The user requested English for all new labels; preserve other mod entries.
en=R/"lang/en_us.json";de=R/"lang/de_de.json"
a=json.loads(en.read_text("utf8"));b=json.loads(de.read_text("utf8"))
for k,v in a.items():
 if k.startswith("item.obsidiannetwork.refined_") or k=="block.obsidiannetwork.ore_refinery" or k.startswith("gui.obsidiannetwork.refinery."):
  b[k]=v
de.write_text(json.dumps(b,ensure_ascii=False,indent=2)+"\n","utf8")
print("V179_REFINERY_ENGLISH_JEI_REFINING_TEMPLATE_GENERIC_PROCESSING_PASS")
