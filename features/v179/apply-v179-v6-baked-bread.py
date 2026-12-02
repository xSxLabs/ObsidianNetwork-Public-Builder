#!/usr/bin/env python3
"""V179 v6: bake bread with exactly twice vanilla bread nutrition/saturation."""
import os,json
from pathlib import Path
from PIL import Image
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork"
def edit(path,old,new):
    p=J/path;s=p.read_text("utf8")
    assert s.count(old)==1,(path,old,s.count(old))
    p.write_text(s.replace(old,new,1),"utf8")
def put(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n","utf8")
anchor="   public static final DeferredItem<net.minecraft.world.item.Item> V179_DEBRIS_DUST ="
edit("ObsidianNetwork.java",anchor,'''   public static final DeferredItem<net.minecraft.world.item.Item> V179_BAKED_BREAD =
     ITEMS.registerSimpleItem("baked_bread",props->props.stacksTo(64).food(
       new net.minecraft.world.food.FoodProperties.Builder().nutrition(10).saturationModifier(0.6F).build()));
'''+anchor)
anchor="            output.accept((ItemLike)V179_DEBRIS_DUST.get());"
edit("ObsidianNetwork.java",anchor,anchor+"\n            output.accept((ItemLike)V179_BAKED_BREAD.get());")
put(A/"models/item/baked_bread.json",{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/baked_bread"}})
put(A/"items/baked_bread.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/baked_bread"}})
put(R/"data/obsidiannetwork/recipe/baked_bread_smelting.json",{"type":"minecraft:smelting","category":"food","ingredient":"minecraft:bread","result":"obsidiannetwork:baked_bread","experience":0.1,"cookingtime":200})
for locale in ("en_us","de_de"):
    p=A/"lang"/(locale+".json");v=json.loads(p.read_text("utf8"))
    v["item.obsidiannetwork.baked_bread"]="Baked Bread";put(p,v)
# Original hand-authored 16px diagonal rustic loaf: dark toasted crust, warm top,
# three flour-gold scoring cuts, pixel-level crumb and toasted edge shading.
rows=[
"................",
".........oooo...",
".......ooHHHHo..",
"......oHHLgHhho.",
".....oHLgLHHhco.",
"....oHggHHgHcco.",
"...oHHLHggLhcco.",
"..oHHHggLHhccdo.",
".oHHLgLHHhccddo.",
".oHLgLHHhccddo..",
"oHHgHHHhccddo...",
"oHhHHhhccddo....",
"ohhcccccddo.....",
".occcdddoo......",
"..oooooo........",
"................"]
palette={".":(0,0,0,0),"o":(77,38,19,255),"H":(219,146,56,255),"h":(183,103,34,255),"L":(255,209,119,255),"g":(242,182,82,255),"c":(154,75,27,255),"d":(113,51,22,255)}
assert len(rows)==16 and all(len(row)==16 for row in rows)
im=Image.new("RGBA",(16,16));im.putdata([palette[c] for row in rows for c in row])
im.save(A/"textures/item/baked_bread.png")
print("V179_BAKED_BREAD_FOOD_AND_ASSETS_PASS")
