#!/usr/bin/env python3
"""V179 v5: Ancient Debris -> 2 Debris Dust -> Netherite Scrap."""
import os,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork"
def edit(path,old,new):
    p=J/path;s=p.read_text("utf8")
    assert s.count(old)==1,(path,old,s.count(old))
    p.write_text(s.replace(old,new,1),"utf8")
def put(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n","utf8")
anchor="   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY ="
edit("ObsidianNetwork.java",anchor,'''   public static final DeferredItem<net.minecraft.world.item.Item> V179_DEBRIS_DUST =
     ITEMS.registerSimpleItem("debris_dust",props->props.stacksTo(64));
'''+anchor)
anchor="            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());"
edit("ObsidianNetwork.java",anchor,anchor+"\n            output.accept((ItemLike)V179_DEBRIS_DUST.get());")
be="refinery/V179OreRefineryBE.java"
edit(be,"return s.is(Items.COBBLESTONE)||s.is(Items.GRAVEL)||V179RefineryMaterials.raw(s)!=null;",
        "return s.is(Items.ANCIENT_DEBRIS)||s.is(Items.COBBLESTONE)||s.is(Items.GRAVEL)||V179RefineryMaterials.raw(s)!=null;")
edit(be,"public static ItemStack refineryResult(ServerLevel w,ItemStack s){",
        "public static ItemStack refineryResult(ServerLevel w,ItemStack s){\n  if(s.is(Items.ANCIENT_DEBRIS))return new ItemStack(ObsidianNetwork.V179_DEBRIS_DUST.get(),2);")
edit("compat/jei/V179RefineryJeiPlugin.java","  r.addRecipes(TYPE,rows);",
     "  rows.add(new Row(List.of(new ItemStack(net.minecraft.world.item.Items.ANCIENT_DEBRIS)),new ItemStack(ObsidianNetwork.V179_DEBRIS_DUST.get(),2)));\n  r.addRecipes(TYPE,rows);")
put(A/"models/item/debris_dust.json",{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/debris_dust"}})
put(A/"items/debris_dust.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/debris_dust"}})
put(R/"data/obsidiannetwork/recipe/debris_dust_smelting.json",{"type":"minecraft:smelting","category":"misc","ingredient":"obsidiannetwork:debris_dust","result":"minecraft:netherite_scrap","experience":2.0,"cookingtime":200})
for locale in ("en_us","de_de"):
    p=A/"lang"/(locale+".json");v=json.loads(p.read_text("utf8"))
    v["item.obsidiannetwork.debris_dust"]="Debris Dust";put(p,v)
# Original 16px opaque mineral pile with a transparent silhouette and copper-grey flecks.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(2,11),(3,8),(5,7),(6,5),(9,5),(11,8),(13,9),(14,12),(12,14),(3,14)],fill=(58,38,37,255))
d.polygon([(3,11),(5,8),(7,6),(9,6),(11,9),(13,11),(12,13),(4,13)],fill=(112,77,65,255))
for x,y,c in [(5,10,(181,126,91)),(6,8,(158,112,91)),(7,7,(196,153,124)),(8,9,(76,50,46)),(9,7,(134,107,101)),(10,10,(187,135,103)),(11,11,(143,102,81)),(6,12,(72,51,48)),(8,12,(164,115,88)),(10,12,(90,70,67)),(4,11,(145,100,82)),(8,10,(139,122,111))]:
    d.point((x,y),fill=(*c,255))
im.save(A/"textures/item/debris_dust.png")
print("V179_DEBRIS_DUST_REFINING_SMELTING_JEI_PASS")
