#!/usr/bin/env python3
"""v21.1: stonecutting-backed Chisel patterns, snow layers and nano skin."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def reactor(s):
 return once(s,"(armored?-4.10F:-2.78F)/16F","(armored?-3.55F:-2.34F)/16F")
edit("client/V179ArcReactorClient.java",reactor)
def guard(s):
 a=" private static final ContextKey<Boolean> NANO="
 assert s.count(a)==1
 # Expose exactly the existing transition render-state flag to the older
 # worn-skin mixin. Attachment fallback is independent of event ordering.
 i=s.rfind("}")
 return s[:i]+r'''
 public static boolean xsxShowNanotechSkin(AvatarRenderState state){
  if(state.getRenderDataOrDefault(NANO,false))return true;
  var mc=net.minecraft.client.Minecraft.getInstance();
  return mc.level!=null&&mc.level.getEntity(state.id) instanceof net.minecraft.world.entity.player.Player p
     &&dev.obsidiannetwork.powerarmor.V179NanotechSettings.transitioning(p);
 }
'''+s[i:]
edit("client/PowerArmorExitRender659.java",guard)
def skin(s):
 # This mixin returns a null RenderType for a full suit even when the
 # player is not invisible and RenderPlayerEvent.Pre is not canceled.
 m=re.search(r'if\s*\(\s*!\s*\(\s*(\w+)\s+instanceof\s+AvatarRenderState\s+(\w+)\s*\)\s*\)\s*return\s*;',s)
 if m:
  return s[:m.end()]+"\n        if (dev.obsidiannetwork.client.PowerArmorExitRender659.xsxShowNanotechSkin("+m.group(2)+")) return;"+s[m.end():]
 # Source formatting varies: match the typed tier lookup, not whitespace.
 m=re.search(r'(\w+)\.getRenderData\(\s*V176AttackRenderState\.TIER\s*\)',s)
 assert m,"worn skin render-state lookup"
 start=s.rfind("\n",0,m.start())+1
 return s[:start]+"        if (dev.obsidiannetwork.client.PowerArmorExitRender659.xsxShowNanotechSkin("+m.group(1)+")) return;\n"+s[start:]
edit("mixin/V176WornSkinRenderTypeMixin.java",skin)
def snow(s):
 return once(s,"return s.is(Blocks.LEAF_LITTER)||s.is(Blocks.SHORT_GRASS)","return s.is(Blocks.SNOW)||s.is(Blocks.LEAF_LITTER)||s.is(Blocks.SHORT_GRASS)")
edit("building/V179BuildingStates.java",snow)
# Preserve actual layer count when the existing plant-refund path returns
# a snow layer item. Full snow blocks and powder snow are not replaceable.
def refund(s):
 a="p.getInventory().placeItemBackInInventory(new ItemStack(c.old().getBlock().asItem(),V179BuildingStates.units(c.old())));"
 b="p.getInventory().placeItemBackInInventory(new ItemStack(c.old().getBlock().asItem(),plantTarget&&c.old().is(net.minecraft.world.level.block.Blocks.SNOW)?c.old().getValue(net.minecraft.world.level.block.SnowLayerBlock.LAYERS):V179BuildingStates.units(c.old())));"
 return once(s,a,b)
edit("building/V179BuilderJobs.java",refund)
def creator(s):
 # Use the server's live RecipeMap (including tags/datapacks), not mod IDs.
 # Preserve the CHISEL kind so the machine gate remains Auto Chiseler.
 m=re.search(r'private\s+AutocraftTemplate\s+currentTemplate\s*\(\s*\)\s*\{',s)
 assert m,"currentTemplate"
 s=s[:m.end()]+r'''
        if(patternType()==3){
            ItemStack in=backing.getItem(1),target=backing.getItem(10);
            ItemStack result=xsxChiselRecipe(in,target);
            if(!result.isEmpty()){
                var codec=new dev.obsidiannetwork.platform.MinecraftItemStackCodec(player.level().registryAccess());
                return new AutocraftTemplate(AutocraftTemplate.Kind.CHISEL,
                    java.util.List.of(new AutocraftTemplate.Ingredient(codec.describe(in),1)),
                    codec.describe(result),result.getCount());
            }
        }
'''+s[m.end():]
 # Preview already synchronizes a non-takeable result slot. Use that slot
 # to show the actual recipe yield, including multi-output variants.
 m=re.search(r'\bpreview\.setItem\(\s*0\s*,\s*(\w+)\s*\)\s*;',s)
 assert m,"preview result"
 pos=s.rfind("\n",0,m.start())+1
 s=s[:pos]+"            if(patternType()==3) "+m.group(1)+"=xsxChiselRecipe(backing.getItem(1),backing.getItem(10));\n"+s[pos:]
 i=s.rfind("}")
 return s[:i]+r'''
    private net.minecraft.world.item.crafting.RecipeMap xsxChiselMap;
    private ItemStack xsxChiselInput=ItemStack.EMPTY,xsxChiselTarget=ItemStack.EMPTY,xsxChiselOutput=ItemStack.EMPTY;
    private ItemStack xsxChiselRecipe(ItemStack in,ItemStack target){
        if(in.isEmpty())return ItemStack.EMPTY;
        for(int i=2;i<=9;i++)if(!backing.getItem(i).isEmpty())return ItemStack.EMPTY;
        if(player.level() instanceof net.minecraft.server.level.ServerLevel level){
            var map=level.recipeAccess().recipeMap();
            if(map!=xsxChiselMap||!ItemStack.isSameItemSameComponents(in,xsxChiselInput)
                ||!ItemStack.isSameItemSameComponents(target,xsxChiselTarget)){
                xsxChiselMap=map;
                xsxChiselInput=in.copyWithCount(1);
                xsxChiselTarget=target.isEmpty()?ItemStack.EMPTY:target.copyWithCount(1);
                xsxChiselOutput=xsxFindChiselStonecutting(level,in,target);
            }
            return xsxChiselOutput.copy();
        }
        ItemStack shown=preview.getItem(0);
        return !shown.isEmpty()&&(target.isEmpty()||ItemStack.isSameItemSameComponents(shown,target))?shown:ItemStack.EMPTY;
    }
    public static ItemStack xsxFindChiselStonecutting(net.minecraft.server.level.ServerLevel level,ItemStack input,ItemStack target){
        if(input.isEmpty())return ItemStack.EMPTY;
        var single=new net.minecraft.world.item.crafting.SingleRecipeInput(input.copyWithCount(1));
        ItemStack found=ItemStack.EMPTY;
        for(var holder:level.recipeAccess().recipeMap().byType(net.minecraft.world.item.crafting.RecipeType.STONECUTTING)){
            var recipe=holder.value();
            if(!recipe.matches(single,level))continue;
            ItemStack result=recipe.assemble(single);
            if(result.isEmpty()||(!target.isEmpty()&&!ItemStack.isSameItemSameComponents(result,target)))continue;
            if(found.isEmpty())found=result.copy();
            else if(!ItemStack.matches(found,result))return ItemStack.EMPTY; // require an explicit unambiguous variant
        }
        return found;
    }
'''+s[i:]
edit("menu/TemplateCreatorMenu.java",creator)
# Loaded-world tests use actual vanilla recipe registry rather than a mock.
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
a='System.out.println("V179_V21_NEW_FEATURES_LOADED_WORLD_PASS");'
assert s.count(a)==1
s=s.replace(a,r'''
      if(!dev.obsidiannetwork.building.V179BuildingStates.xsxWandTarget(net.minecraft.world.level.block.Blocks.SNOW.defaultBlockState())||
         dev.obsidiannetwork.building.V179BuildingStates.xsxWandTarget(net.minecraft.world.level.block.Blocks.SNOW_BLOCK.defaultBlockState())||
         dev.obsidiannetwork.building.V179BuildingStates.xsxWandTarget(net.minecraft.world.level.block.Blocks.POWDER_SNOW.defaultBlockState()))
       throw new IllegalStateException("Wand snow layer policy");
      var slab214=dev.obsidiannetwork.menu.TemplateCreatorMenu.xsxFindChiselStonecutting(w,
       new ItemStack(net.minecraft.world.item.Items.STONE),new ItemStack(net.minecraft.world.item.Items.STONE_SLAB));
      if(!slab214.is(net.minecraft.world.item.Items.STONE_SLAB)||slab214.getCount()!=2)
       throw new IllegalStateException("Chisel stonecutting count");
      var invalid214=dev.obsidiannetwork.menu.TemplateCreatorMenu.xsxFindChiselStonecutting(w,
       new ItemStack(net.minecraft.world.item.Items.STONE),new ItemStack(net.minecraft.world.item.Items.DIAMOND_BLOCK));
      if(!invalid214.isEmpty())throw new IllegalStateException("Unrelated stonecutting result");
      System.out.println("V179_V214_CHISEL_RECIPE_AND_SNOW_PASS");
      '''+a,1)
p.write_text(s,"utf8")
print("V179_V214_CHISEL_SNOW_NANO_SKIN_SOURCE_PASS")
