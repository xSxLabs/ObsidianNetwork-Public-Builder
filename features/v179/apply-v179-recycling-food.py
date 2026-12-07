#!/usr/bin/env python3
"""Add six recycling recipes and three furnace recipes, with original food sprites."""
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
RECIPES=[("STONE","COBBLESTONE",1),("SANDSTONE","SAND",4),("RED_SANDSTONE","RED_SAND",4),("QUARTZ_BLOCK","QUARTZ",4),("GLOWSTONE","GLOWSTONE_DUST",4),("CLAY","CLAY_BALL",4)]
be="refinery/V179OreRefineryBE.java"
edit(be,"return s.is(Items.ANCIENT_DEBRIS)||","return "+"||".join("s.is(Items."+i+")" for i,o,n in RECIPES)+"||s.is(Items.ANCIENT_DEBRIS)||")
anchor="public static ItemStack refineryResult(ServerLevel w,ItemStack s){"
edit(be,anchor,anchor+"\n"+"\n".join("  if(s.is(Items."+i+"))return new ItemStack(Items."+o+","+str(n)+");" for i,o,n in RECIPES))
anchor="  r.addRecipes(TYPE,rows);"
edit("compat/jei/V179RefineryJeiPlugin.java",anchor,"\n".join("  rows.add(new Row(List.of(new ItemStack(net.minecraft.world.item.Items."+i+")),new ItemStack(net.minecraft.world.item.Items."+o+","+str(n)+")));" for i,o,n in RECIPES)+"\n"+anchor)
foods=[("crispy_potato","Crispy Potato","baked_potato",10,"0.6"),("grilled_steak","Grilled Steak","cooked_beef",16,"0.8")]
anchor="   public static final DeferredItem<net.minecraft.world.item.Item> V179_BAKED_BREAD ="
for name,label,ingredient,nutrition,saturation in foods:
    field="V179_"+name.upper()
    edit("ObsidianNetwork.java",anchor,f'''   public static final DeferredItem<net.minecraft.world.item.Item> {field} =
     ITEMS.registerSimpleItem("{name}",props->props.stacksTo(64).food(
       new net.minecraft.world.food.FoodProperties.Builder().nutrition({nutrition}).saturationModifier({saturation}F).build()));
'''+anchor)
    tab="            output.accept((ItemLike)V179_BAKED_BREAD.get());"
    edit("ObsidianNetwork.java",tab,tab+"\n            output.accept((ItemLike)"+field+".get());")
    put(A/"models/item"/(name+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+name}})
    put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
    put(R/"data/obsidiannetwork/recipe"/(name+"_smelting.json"),{"type":"minecraft:smelting","category":"food","ingredient":"minecraft:"+ingredient,"result":"obsidiannetwork:"+name,"experience":0.1,"cookingtime":200})
    for locale in ("en_us","de_de"):
        p=A/"lang"/(locale+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork."+name]=label;put(p,v)
put(R/"data/obsidiannetwork/recipe/rotten_flesh_leather.json",{"type":"minecraft:smelting","category":"misc","ingredient":"minecraft:rotten_flesh","result":"minecraft:leather","experience":0.1,"cookingtime":200})
# Hand-authored static 16x16 sprites; no animation or runtime renderer.
# Crispy Potato: irregular golden tuber, curled split skin and crispy ridges.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(8,1),(12,1),(14,3),(15,6),(14,10),(11,13),(8,15),(4,14),(1,12),(0,9),(2,5),(5,3)],fill=(79,40,23,255))
d.polygon([(8,2),(12,2),(13,4),(14,6),(13,9),(10,12),(7,14),(4,13),(1,10),(3,6),(6,4)],fill=(181,100,35,255))
d.polygon([(8,3),(11,2),(13,5),(12,8),(10,10),(7,12),(4,12),(2,9),(4,6)],fill=(235,167,65,255))
d.polygon([(7,4),(10,3),(12,5),(10,7),(8,8),(7,10),(4,10),(4,8)],fill=(255,217,132,255))
for points,c in [([(7,5),(8,6),(7,8),(5,9)],(132,66,26,255)), ([(11,5),(10,6),(10,8),(8,10)],(159,82,29,255)), ([(12,9),(10,11),(8,12)],(116,57,25,255))]:d.line(points,fill=c,width=1)
for xy,c in [((5,6),(255,241,177,255)),((9,4),(255,232,161,255)),((3,10),(251,194,91,255)),((11,10),(203,120,40,255)),((6,12),(230,149,49,255)),((12,4),(242,185,82,255)),((8,9),(255,227,147,255))]:d.point(xy,fill=c)
im.save(A/"textures/item/crispy_potato.png")
# Grilled Steak: thick mahogany cut, golden fat rim, seared diagonal grill marks.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(9,1),(13,1),(15,4),(15,7),(13,10),(10,13),(6,15),(2,14),(0,11),(0,8),(2,5),(5,3)],fill=(56,24,19,255))
d.polygon([(9,2),(13,2),(14,4),(14,7),(12,10),(9,12),(6,14),(3,13),(1,11),(1,8),(3,5),(6,4)],fill=(132,59,34,255))
d.polygon([(9,2),(12,2),(13,4),(13,6),(11,9),(8,11),(5,12),(2,10),(2,8),(4,5),(7,3)],fill=(186,93,50,255))
d.polygon([(9,3),(12,3),(13,5),(11,8),(9,9),(8,11),(5,11),(3,9),(4,6),(7,4)],fill=(208,123,72,255))
d.line([(2,8),(4,5),(7,3),(10,2),(12,2)],fill=(245,188,120,255),width=1)
d.line([(3,11),(6,12),(9,11),(12,8),(14,6)],fill=(226,156,88,255),width=1)
for pts in [[(6,4),(10,7)],[(4,6),(9,10)],[(3,8),(6,11)],[(10,3),(13,5)]]:
    d.line(pts,fill=(88,36,23,255),width=1)
for xy,c in [((5,5),(249,181,108,255)),((8,5),(232,147,84,255)),((6,8),(232,149,88,255)),((10,9),(239,172,99,255)),((4,10),(211,128,73,255)),((10,4),(172,80,43,255))]:d.point(xy,fill=c)
im.save(A/"textures/item/grilled_steak.png")
print("V179_RECYCLING_AND_GRILLED_FOOD_ASSETS_PASS")

# Lossless reverse crafting, only for existing compressed item IDs.
# The historical 3x registry ID is displayed as 2x; preserve saved inventories.
# Deliberately do not reverse the vanilla obsidian conversion.
recipe_root=R/"data/obsidiannetwork/recipe"
for name,source,result in (
    ("decompress_cobblestone_1x","compressed_cobblestone_1x","minecraft:cobblestone"),
    ("decompress_cobblestone_2x","compressed_cobblestone_3x","obsidiannetwork:compressed_cobblestone_1x"),
    ("decompress_obsidian_1x","compressed_obsidian_1x","minecraft:obsidian"),
):
    forward=json.loads((recipe_root/(source+".json")).read_text("utf8"))
    assert forward["type"]=="minecraft:crafting_shaped" and forward["pattern"]==[list(forward["key"])[0]*3]*3
    assert list(forward["key"].values())==[result] and forward["result"]=={"id":"obsidiannetwork:"+source,"count":1},("V179_COMPRESSION_REVERSE_DRIFT",source)
    path=recipe_root/(name+".json")
    assert not path.exists(),("V179_DECOMPRESSION_RECIPE_COLLISION",name)
    put(path,{"type":"minecraft:crafting_shapeless","category":"misc",
              "ingredients":["obsidiannetwork:"+source],"result":{"id":result,"count":9}})
print("V179_LOSSLESS_COMPRESSED_COBBLE_OBSIDIAN_REVERSE_RECIPES_PASS")

# Early-game progression: use copper blocks instead of obsidian only in
# explicitly selected starter recipes. All backpack colors share one tier.
# Keep existing ingredient quantities, outputs, item IDs and advanced recipes.
starter_recipes=("solid_fuel_generator","network_controller","storage_drive","importer","exporter")+tuple("network_backpack_mk"+str(i) for i in range(1,25))
for name in starter_recipes:
    path=recipe_root/(name+".json")
    recipe=json.loads(path.read_text("utf8"))
    assert recipe["type"]=="minecraft:crafting_shaped",("V179_STARTER_RECIPE_TYPE",name)
    keys=[k for k,v in recipe["key"].items() if v=="minecraft:obsidian"]
    assert len(keys)==1,("V179_STARTER_OBSIDIAN_DRIFT",name,keys)
    recipe["key"][keys[0]]="minecraft:copper_block"
    put(path,recipe)
# Do not change actual obsidian compression or advanced-tier material costs.
for name in ("compressed_obsidian_1x","storage_cell_256k","storage_cell_512k",
             "network_hologram_terminal","network_portal_a","network_teleporter",
             "network_tesseract","power_card_blast_protection"):
    recipe=json.loads((recipe_root/(name+".json")).read_text("utf8"))
    assert "minecraft:obsidian" in recipe.get("key",{}).values() or "minecraft:obsidian" in recipe.get("ingredients",[]),("V179_ADVANCED_OBSIDIAN_COST_DRIFT",name)
print("V179_29_STARTER_RECIPES_COPPER_BLOCKS_ADVANCED_OBSIDIAN_PRESERVED_PASS")
