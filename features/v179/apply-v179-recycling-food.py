#!/usr/bin/env python3
"""Add twelve recycling recipes and three furnace recipes, with original food sprites."""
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
RECIPES=[("STONE","COBBLESTONE",1),("SANDSTONE","SAND",4),("RED_SANDSTONE","RED_SAND",4),("SMOOTH_SANDSTONE","SAND",4),("CUT_SANDSTONE","SAND",4),("CHISELED_SANDSTONE","SAND",4),("SMOOTH_RED_SANDSTONE","RED_SAND",4),("CUT_RED_SANDSTONE","RED_SAND",4),("CHISELED_RED_SANDSTONE","RED_SAND",4),("QUARTZ_BLOCK","QUARTZ",4),("GLOWSTONE","GLOWSTONE_DUST",4),("CLAY","CLAY_BALL",4)]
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

# Shared refinery/furnace server-authoritative input SORT, off by default.
# Rebalance only after a committed inventory mutation, not each server tick.
be="refinery/V179OreRefineryBE.java"
edit(be,"private int energy,redstone,inputMask,cursor;",
"""private int energy,redstone,inputMask,cursor;
 private boolean sortEnabled,sortDirty=true;
 private long sortNextCheck=Long.MIN_VALUE;
 private final ItemStack[] sortObserved=new ItemStack[18];
 private boolean sortInventoryChanged(){
  for(int i=0;i<18;i++)if(sortObserved[i]==null||!ItemStack.matches(sortObserved[i],stacks[i]))return true;
  return false;
 }
 private void rememberSortedInventory(){
  for(int i=0;i<18;i++)if(sortObserved[i]==null||!ItemStack.matches(sortObserved[i],stacks[i]))
   sortObserved[i]=stacks[i].copy();
 }
 public boolean sortEnabled(){return sortEnabled;}
 public void toggleSort(){sortEnabled=!sortEnabled;sortDirty=true;sortNextCheck=Long.MIN_VALUE;setChanged();}
 // Preserve existing lane identities/progress; allocate only empty lanes
 // whose output is empty. Never modify output, upgrades, or energy.
 private void sortInputs(ServerLevel world){
  if(!sortEnabled)return;
  long now=world.getGameTime();
  // Committed edits are serviced on the next tick. The cheap periodic
  // comparison also detects in-place changes by other inventory handlers.
  if(!sortDirty){
   if(now<sortNextCheck)return;
   if(!sortInventoryChanged()){sortNextCheck=now+5;return;}
  }
  sortNextCheck=now+5;
  sortDirty=false;
  if(inputMask==0){rebuildInventoryHints();sortDirty=false;if(inputMask==0){rememberSortedInventory();return;}}
  ItemStack[] types=new ItemStack[9];
  int[] totals=new int[9],lanes=new int[9],group=new int[9];
  Arrays.fill(group,-1);
  int groups=0;
  for(int i=0;i<9;i++){
   ItemStack stack=stacks[i];
   if(stack.isEmpty())continue;
   int g=0;
   while(g<groups&&!ItemStack.isSameItemSameComponents(stack,types[g]))g++;
   if(g==groups){types[g]=stack.copyWithCount(1);groups++;}
   group[i]=g;totals[g]+=stack.getCount();lanes[g]++;
  }
  ItemStack[] products=new ItemStack[groups];
  for(int i=0;i<9;i++){
   if(group[i]>=0)continue;
   int best=-1;
   for(int g=0;g<groups;g++){
    if(totals[g]<=lanes[g])continue;
    // Existing output is not a reason to disable a processing lane if
    // the next product matches and there is still space for it.
    if(!stacks[i+9].isEmpty()){
     if(products[g]==null)products[g]=resolve(world,types[g]);
     if(products[g].isEmpty()||!hasOutputRoom(i,products[g]))continue;
    }
    if(best<0||totals[g]*lanes[best]>totals[best]*lanes[g])best=g;
   }
   if(best>=0){group[i]=best;lanes[best]++;}
  }
  int[] remaining=totals.clone(),left=lanes.clone();
  boolean changed=false;
  for(int i=0;i<9;i++){
   int g=group[i];if(g<0)continue;
   int count=(remaining[g]+left[g]-1)/left[g];
   remaining[g]-=count;left[g]--;
   ItemStack old=stacks[i];
   if(old.getCount()==count&&ItemStack.isSameItemSameComponents(old,types[g]))continue;
   stacks[i]=types[g].copyWithCount(count);
   inventoryChanged(i);changed=true;
  }
  sortDirty=false;
  rememberSortedInventory();
  if(changed)setChanged();
 }""")
edit(be,"private void inventoryChanged(int i){","private void inventoryChanged(int i){\n  if(i<18)sortDirty=true;")
edit(be,"if(!(level instanceof ServerLevel world))return;\n  if(be.inputMask==0)",
     "if(!(level instanceof ServerLevel world))return;\n  be.sortInputs(world);\n  if(be.inputMask==0)")
edit(be,'super.saveAdditional(out);out.putInt("refineryEnergy",energy);',
     'super.saveAdditional(out);out.putInt("refinerySort",sortEnabled?1:0);out.putInt("refineryEnergy",energy);')
edit(be,'super.loadAdditional(in);\n  energy=',
     'super.loadAdditional(in);\n  sortEnabled=in.getIntOr("refinerySort",0)!=0;sortDirty=true;\n  energy=')
menu="refinery/V179OreRefineryMenu.java"
edit(menu,"new SimpleContainerData(13)","new SimpleContainerData(14)")
edit(menu,"case 3->be.redstoneMode();default->","case 3->be.redstoneMode();case 13->be.sortEnabled()?1:0;default->")
edit(menu,"public int getCount(){return 13;}","public int getCount(){return 14;}")
edit(menu,"public int redstone(){return synced.get(3);}","public int redstone(){return synced.get(3);}\n public boolean sortEnabled(){return synced.get(13)!=0;}")
edit(menu,"if(id!=0||machine==null||!machine.stillValid(p))return false;\n  machine.cycleRedstone();return true;",
"""if(machine==null||!machine.stillValid(p))return false;
  if(id==0){machine.cycleRedstone();return true;}
  if(id==1){machine.toggleSort();return true;}
  return false;""")
screen="client/V179OreRefineryScreen.java"
edit(screen,"private Button mode;","private Button mode,sort;\n private int lastSort=-1;")
edit(screen,"super.init();lastMode=-1;lastEnergy=-1;","super.init();lastMode=-1;lastEnergy=-1;lastSort=-1;")
edit(screen,"}).bounds(leftPos+174,topPos+81,42,19).build());",
""" }).bounds(leftPos+174,topPos+81,42,19).build());
  sort=addRenderableWidget(Button.builder(Component.literal(menu.sortEnabled()?"SORT ON":"SORT OFF"),b->{
   if(minecraft!=null&&minecraft.gameMode!=null)minecraft.gameMode.handleInventoryButtonClick(menu.containerId,1);
  }).bounds(leftPos+174,topPos+104,42,19).build());""")
edit(screen,"super.containerTick();","""super.containerTick();
  int s=menu.sortEnabled()?1:0;
  if(sort!=null&&s!=lastSort){lastSort=s;sort.setMessage(Component.literal(s==1?"SORT ON":"SORT OFF"));}""")
print("V179_REFINERY_FURNACE_PERSISTENT_SORT_INPUT_LANES_PASS")

# Burger: two Baked Bread (10 hunger, 12 saturation each) and one
# Grilled Steak (16 hunger, 25.6 saturation). FoodProperties multiplies
# nutrition * 2 * saturationModifier; retain the actual additive total.
anchor="   public static final DeferredItem<net.minecraft.world.item.Item> V179_BAKED_BREAD ="
edit("ObsidianNetwork.java",anchor,'''   public static final DeferredItem<net.minecraft.world.item.Item> V179_BURGER =
     ITEMS.registerSimpleItem("burger",props->props.stacksTo(64).food(
       new net.minecraft.world.food.FoodProperties.Builder().nutrition(36).saturationModifier(49.6F/72F).build()));
'''+anchor)
tab="            output.accept((ItemLike)V179_BAKED_BREAD.get());"
edit("ObsidianNetwork.java",tab,tab+"\n            output.accept((ItemLike)V179_BURGER.get());")
put(A/"models/item/burger.json",{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/burger"}})
put(A/"items/burger.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/burger"}})
put(R/"data/obsidiannetwork/recipe/burger.json",{"type":"minecraft:crafting_shapeless","category":"misc",
    "ingredients":["obsidiannetwork:baked_bread","obsidiannetwork:baked_bread","obsidiannetwork:grilled_steak"],
    "result":{"id":"obsidiannetwork:burger","count":1}})
for locale in ("en_us","de_de"):
    p=A/"lang"/(locale+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork.burger"]="Beef Burger";put(p,v)
# Static 16px sprite: toasted golden top and bottom bread, thick grilled steak.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(1,6),(1,5),(3,3),(5,2),(10,2),(13,3),(14,5),(14,6),(13,7),(2,7)],fill="#66351e")
d.polygon([(2,5),(4,3),(11,3),(13,5),(13,6),(2,6)],fill="#d59343")
d.line([(4,3),(10,3),(12,4)],fill="#f6cb79")
d.line([(3,6),(12,6)],fill="#b86b30")
for xy in [(5,4),(8,3),(10,5),(6,5),(12,4)]:d.point(xy,fill="#ffe0a2")
d.polygon([(1,7),(3,6),(12,6),(14,7),(14,9),(12,10),(3,10),(1,9)],fill="#54251b")
d.line([(2,7),(13,7)],fill="#a75c39")
d.line([(2,8),(13,8)],fill="#843b25")
for x in (3,7,11):d.line([(x,7),(x+1,9)],fill="#4c2219")
d.polygon([(1,10),(3,9),(12,9),(14,10),(14,12),(12,13),(3,13),(1,12)],fill="#69361f")
d.polygon([(2,10),(13,10),(13,12),(11,12),(4,12),(2,11)],fill="#d38c40")
d.line([(3,10),(12,10)],fill="#f3bc68")
d.line([(4,12),(11,12)],fill="#ad5928")
im.save(A/"textures/item/burger.png")
print("V179_BURGER_2_BREAD_1_STEAK_ADDITIVE_FOOD_ASSETS_PASS")

# Preserve the original burger registry ID for existing test worlds.
# New meat items are ordinary furnace recipes, shared with Electric Furnace.
# Cod and salmon converge to a single Grilled Fish item.
from decimal import Decimal
meats=[
 ("grilled_porkchop","Grilled Porkchop",("cooked_porkchop",),16,"0.8","porkchop_burger","Porkchop Burger"),
 ("grilled_chicken","Grilled Chicken",("cooked_chicken",),12,"0.6","chicken_burger","Chicken Burger"),
 ("grilled_fish","Grilled Fish",("cooked_cod","cooked_salmon"),12,"0.8","fish_burger","Fish Burger"),
 ("grilled_mutton","Grilled Mutton",("cooked_mutton",),12,"0.8","lamb_burger","Lamb Burger"),
]
def register_food(name,label,nutrition,modifier):
    field="V179_"+name.upper()
    edit("ObsidianNetwork.java",anchor,f'''   public static final DeferredItem<net.minecraft.world.item.Item> {field} =
     ITEMS.registerSimpleItem("{name}",props->props.stacksTo(64).food(
       new net.minecraft.world.food.FoodProperties.Builder().nutrition({nutrition}).saturationModifier({modifier}).build()));
'''+anchor)
    edit("ObsidianNetwork.java",tab,tab+"\n            output.accept((ItemLike)"+field+".get());")
    put(A/"models/item"/(name+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+name}})
    put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
    for locale in ("en_us","de_de"):
        p=A/"lang"/(locale+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork."+name]=label;put(p,v)
for meat,label,ingredients,nutrition,modifier,burger,burger_label in meats:
    register_food(meat,label,nutrition,modifier+"F")
    total=nutrition+20
    saturation=Decimal(24)+2*nutrition*Decimal(modifier)
    register_food(burger,burger_label,total,f"{saturation}F/{2*total}F")
    for ingredient in ingredients:
        recipe_name=meat+"_smelting" if len(ingredients)==1 else meat+"_from_"+ingredient
        put(recipe_root/(recipe_name+".json"),{"type":"minecraft:smelting","category":"food","ingredient":"minecraft:"+ingredient,"result":"obsidiannetwork:"+meat,"experience":0.1,"cookingtime":200})
    put(recipe_root/(burger+".json"),{"type":"minecraft:crafting_shapeless","category":"misc",
        "ingredients":["obsidiannetwork:baked_bread","obsidiannetwork:baked_bread","obsidiannetwork:"+meat],
        "result":{"id":"obsidiannetwork:"+burger,"count":1}})
# Different 16x16 icons, with separate silhouettes and filling colors.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(2,4),(6,2),(11,2),(14,5),(15,9),(12,13),(8,14),(5,11),(2,11),(0,8)],fill="#633328")
d.polygon([(2,5),(6,3),(11,3),(13,5),(14,9),(11,12),(8,13),(5,10),(2,10),(1,8)],fill="#d18b6a")
d.line([(2,5),(6,3),(11,3),(13,5)],fill="#f5c49a",width=2)
for x,y in [(4,5),(7,4),(10,4)]:d.line([(x,y),(x+3,y+5)],fill="#985039",width=1)
d.line([(7,12),(10,12),(13,9)],fill="#a85b43")
im.save(A/"textures/item/grilled_porkchop.png")
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(2,13),(1,11),(3,9),(5,10),(7,7),(8,3),(11,1),(14,2),(15,5),(13,8),(9,10),(6,11),(5,14),(3,15)],fill="#683719")
d.polygon([(3,13),(2,11),(4,10),(5,11),(8,8),(9,4),(11,2),(13,3),(14,5),(12,7),(9,9),(6,10),(4,14)],fill="#dc9b48")
d.line([(3,12),(5,11),(7,9)],fill="#f4d3a1",width=2)
d.line([(9,4),(11,3),(13,4)],fill="#ffd387")
d.line([(10,5),(12,6)],fill="#985025")
im.save(A/"textures/item/grilled_chicken.png")
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(0,4),(4,6),(7,3),(11,3),(15,6),(15,9),(12,12),(8,12),(4,9),(0,12),(1,8)],fill="#503b2d")
d.polygon([(1,5),(4,7),(8,4),(11,4),(14,6),(14,9),(11,11),(8,11),(4,8),(1,11),(2,8)],fill="#c99868")
d.line([(7,5),(10,4),(13,6)],fill="#f7d3a0")
d.line([(7,6),(9,10)],fill="#92623d")
d.line([(10,6),(11,10)],fill="#92623d")
d.point((13,7),fill="#3c2c24")
im.save(A/"textures/item/grilled_fish.png")
# Grilled mutton: browned cut with a pale rib bone and dark grill marks.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(1,10),(3,9),(4,5),(7,2),(11,2),(14,4),(15,7),(13,10),(10,12),(6,11),(4,14),(1,14),(0,12)],fill="#582b21")
d.polygon([(2,11),(4,10),(6,10),(4,13),(1,13)],fill="#e8c99f")
d.polygon([(4,6),(7,3),(11,3),(13,4),(14,7),(12,10),(9,11),(6,9)],fill="#b96f50")
d.line([(5,5),(7,3),(11,3),(13,5)],fill="#ecc199")
for x,y in [(6,5),(9,4),(11,5)]:d.line([(x,y),(x+2,y+4)],fill="#713429")
d.point((10,9),fill="#d79166")
im.save(A/"textures/item/grilled_mutton.png")
for burger,colors in (
 ("porkchop_burger",("#783c29","#d28b68","#bd7655","#945038")),
 ("chicken_burger",("#8b4a23","#e5b469","#c59147","#a16b32")),
 ("fish_burger",("#66503b","#e3c79a","#c6aa7d","#8b7959")),
 ("lamb_burger",("#663027","#b57054","#9e5140","#5e3027")),
):
    im=Image.open(A/"textures/item/burger.png").convert("RGBA")
    d=ImageDraw.Draw(im)
    d.polygon([(1,7),(3,6),(12,6),(14,7),(14,9),(12,10),(3,10),(1,9)],fill=colors[0])
    d.line([(2,7),(13,7)],fill=colors[1])
    d.line([(2,8),(13,8)],fill=colors[2])
    for x in (3,7,11):d.line([(x,7),(x+1,9)],fill=colors[3])
    im.save(A/"textures/item"/(burger+".png"))
print("V179_FOUR_BURGER_VARIANTS_AND_GRILLED_MEATS_PASS")

# Furnace deconstruction: prefer cobblestone only when the actual crafting
# ingredient accepts it. Retain reverse recipe validation, counts and costs.
# Applies to preview, single and Shift batch through the shared base plan.
import re
p=J/"menu/DeconstructionTerminalMenu.java"
source=p.read_text("utf8")
signature=re.search(r"\bcomputeBasePlan\s*\(\s*(?:[\w.]+\.)?ServerLevel\s+\w+\s*,\s*(?:[\w.]+\.)?ItemStack\s+(\w+)\s*\)\s*\{",source)
assert signature is not None,"V179_FURNACE_REVERSE_PLAN_DRIFT"
start=signature.end()
# The existing method uses exactly one cheapest(ingredient) call.
match=re.search(r"\bcheapest\(\s*([^();]+?)\s*\)",source[start:])
assert match is not None and match.start()<12000,"V179_FURNACE_REVERSE_INGREDIENT_DRIFT"
expr=match.group(1)
before=source[start:start+match.start()]
assert "ingredients3x3(" in before and "xsxDeclaredResult(" in before
source=source[:start+match.start()]+f"xsxV179ReverseIngredient({signature.group(1)}, {expr})"+source[start+match.end():]
pos=source.rfind("}")
source=source[:pos]+r'''
 // V179_FURNACE_COBBLESTONE_REVERSE: no changes to any other recipe.
 private static ItemStack xsxV179ReverseIngredient(ItemStack input,net.minecraft.world.item.crafting.Ingredient ingredient){
  if(input.is(net.minecraft.world.item.Items.FURNACE)){
   ItemStack cobble=new ItemStack(net.minecraft.world.item.Items.COBBLESTONE);
   if(ingredient.test(cobble))return cobble;
  }
  return cheapest(ingredient);
 }
'''+source[pos:]
assert source.count("xsxV179ReverseIngredient(")==2
p.write_text(source,"utf8")
print("V179_FURNACE_COBBLESTONE_REVERSE_PASS")

# Network Wrench: preserve shape and three iron ingots, exchange exactly
# two amethyst shards for two iron nuggets (verified against v10 jar).
path=recipe_root/"network_wrench.json"
recipe=json.loads(path.read_text("utf8"))
assert recipe["type"]=="minecraft:crafting_shaped" and recipe["pattern"]==[" II"," AI","A  "]
assert recipe["key"]=={"I":"minecraft:iron_ingot","A":"minecraft:amethyst_shard"}
assert recipe["result"]=={"id":"obsidiannetwork:network_wrench","count":1}
recipe["key"]["A"]="minecraft:iron_nugget"
put(path,recipe)
print("V179_NETWORK_WRENCH_IRON_NUGGETS_PASS")

# v12: deterministic vanilla rail recycling and aggregate durability scaling.
p=J/"menu/DeconstructionTerminalMenu.java"
source=p.read_text("utf8")
sig=re.search(r"\bcomputeBasePlan\s*\(\s*(?:[\w.]+\.)?ServerLevel\s+(\w+)\s*,\s*(?:[\w.]+\.)?ItemStack\s+(\w+)\s*\)\s*\{",source)
assert sig is not None,"V179_RAIL_PLAN_DRIFT"
world,item=sig.groups()
source=source[:sig.end()]+f"""
      if ({item}.is(net.minecraft.world.item.Items.RAIL))
         return xsxVanillaRailPlan({world},{item});
"""+source[sig.end():]
# Only ordinary minecraft:rail uses the iron-only output. Verify that the
# actual recipe manager still contains a 16-rail recipe with six iron and
# one stick before enabling the reverse plan. Never reverse osmium recipes.
# For other ingredients, use vanilla iron whenever it is a legal alternative.
needle="  return cheapest(ingredient);"
assert source.count(needle)==1
source=source.replace(needle,"""  ItemStack iron=new ItemStack(net.minecraft.world.item.Items.IRON_INGOT);
  if(ingredient.test(iron))return iron;
  return cheapest(ingredient);""",1)
sig=re.search(r"\bapplyDurability\s*\(\s*(?:DeconstructionTerminalMenu\.)?Plan\s+(\w+)\s*,\s*(?:[\w.]+\.)?ItemStack\s+(\w+)\s*\)\s*\{",source)
assert sig is not None,"V179_DURABILITY_PLAN_DRIFT"
start=sig.end()
# Locate the next method signature; the previous method is completely replaced.
following=re.search(r"\bprivate\s+static\s+(?:[\w.]+\.)?Ingredient\s*\[\s*\]\s+ingredients3x3\s*\(",source[start:])
assert following is not None,"V179_DURABILITY_END_DRIFT"
end=start+following.start()
close=source.rfind("}",start,end)
assert close>start and "Math.floor" in source[start:close]
plan,stack=sig.groups()
body=r'''
      if(!STACK.isDamageableItem()||STACK.getMaxDamage()<=0||STACK.getDamageValue()<=0)return PLAN;
      final int max=STACK.getMaxDamage();
      final int remaining=Math.max(0,max-STACK.getDamageValue());
      ItemStack[] out=new ItemStack[PLAN.out.length];
      java.util.Arrays.fill(out,ItemStack.EMPTY);
      // A smithing reverse plan has an actual damageable base, not merely
      // three nonempty crafting grid slots. Preserve that item's wear.
      // Preserve the original smithing template and worn base behavior.
      if(out.length>=4&&PLAN.out[0]!=null&&!PLAN.out[0].isEmpty()
         &&PLAN.out[1]!=null&&!PLAN.out[1].isEmpty()&&PLAN.out[1].isDamageableItem()
         &&PLAN.out[2]!=null&&!PLAN.out[2].isEmpty()&&PLAN.out[3].isEmpty()){
       if(remaining>0){
        out[0]=PLAN.out[0].copy();
        ItemStack base=PLAN.out[1].copy();
        int damage=(int)Math.min(base.getMaxDamage()-1L,
           ((long)base.getMaxDamage()*(max-remaining))/max);
        base.setDamageValue(Math.max(0,damage));
        out[1]=base;
       }
       return new DeconstructionTerminalMenu.Plan(out,PLAN.consume,PLAN.cost,PLAN.score);
      }
      // Group equal materials across the entire recipe before rounding.
      // Keep the original grid layout and split the recovered quantity over
      // existing cells, so preview and both action paths use the same plan.
      boolean[] seen=new boolean[out.length];
      int recovered=0,best=-1,bestValue=-1;
      for(int i=0;i<out.length;i++){
       ItemStack sample=PLAN.out[i];
       if(seen[i]||sample==null||sample.isEmpty())continue;
       int total=0;
       for(int k=i;k<out.length;k++){
        ItemStack part=PLAN.out[k];
        if(part!=null&&!part.isEmpty()&&ItemStack.isSameItemSameComponents(sample,part)){
         seen[k]=true;total+=part.getCount();
        }
       }
       int score=value(sample);
       if(score>bestValue){best=i;bestValue=score;}
       int left=xsxDurabilityCount(total,remaining,max);
       recovered+=left;
       for(int k=i;k<out.length&&left>0;k++){
        ItemStack part=PLAN.out[k];
        if(part!=null&&!part.isEmpty()&&ItemStack.isSameItemSameComponents(sample,part)){
         int count=Math.min(left,part.getCount());
         out[k]=part.copyWithCount(count);
         left-=count;
        }
       }
      }
      // A still-existing item must not be consumed for an empty output.
      if(recovered==0&&remaining>0&&best>=0)out[best]=PLAN.out[best].copyWithCount(1);
      return new DeconstructionTerminalMenu.Plan(out,PLAN.consume,PLAN.cost,PLAN.score);
   '''
body=re.sub(r"\bPLAN\b",plan,body)
body=re.sub(r"\bSTACK\b",stack,body)
source=source[:start]+body+source[close:]
pos=source.rfind("}")
source=source[:pos]+r'''
 // V179_RAIL_DURABILITY_RECOVERY: integer arithmetic, no extra tick work.
 private static int xsxDurabilityCount(int total,int remaining,int maximum){
  if(total<=0||remaining<=0||maximum<=0)return 0;
  return (int)Math.min(total,((long)total*remaining+maximum/2L)/maximum);
 }
 private static java.util.Optional<Plan> xsxVanillaRailPlan(
       net.minecraft.server.level.ServerLevel world,ItemStack input){
  for(var holder:world.recipeAccess().recipeMap().byType(net.minecraft.world.item.crafting.RecipeType.CRAFTING)){
   var recipe=(net.minecraft.world.item.crafting.CraftingRecipe)holder.value();
   ItemStack declared=xsxDeclaredResult(recipe);
   if(declared.isEmpty()||!declared.is(net.minecraft.world.item.Items.RAIL)||declared.getCount()!=16)continue;
   var ingredients=ingredients3x3(recipe);
   if(ingredients==null)continue;
   ItemStack[] grid=new ItemStack[9];
   java.util.Arrays.fill(grid,ItemStack.EMPTY);
   int iron=0,sticks=0;
   boolean valid=true;
   for(int i=0;i<9;i++){
    var ingredient=ingredients[i];
    if(ingredient==null||ingredient.isEmpty())continue;
    var ingot=new ItemStack(net.minecraft.world.item.Items.IRON_INGOT);
    var stick=new ItemStack(net.minecraft.world.item.Items.STICK);
    if(ingredient.test(ingot)){grid[i]=ingot;iron++;}
    else if(ingredient.test(stick)){grid[i]=stick;sticks++;}
    else{valid=false;break;}
   }
   if(!valid||iron!=6||sticks!=1)continue;
   ItemStack result;
   try{result=recipe.assemble(net.minecraft.world.item.crafting.CraftingInput.of(3,3,java.util.Arrays.asList(grid)));}
   catch(RuntimeException failure){continue;}
   if(result.isEmpty()||!result.is(net.minecraft.world.item.Items.RAIL)||result.getCount()!=16)continue;
   // Only return the six actual vanilla iron ingots, never wood or mod metal.
   for(int i=0;i<9;i++)if(!grid[i].is(net.minecraft.world.item.Items.IRON_INGOT))grid[i]=ItemStack.EMPTY;
   return java.util.Optional.of(new Plan(grid,16,2,6*value(new ItemStack(net.minecraft.world.item.Items.IRON_INGOT))));
  }
  return java.util.Optional.empty();
 }
'''+source[pos:]
assert source.count("xsxVanillaRailPlan(")==2
assert source.count("xsxDurabilityCount(")==2
p.write_text(source,"utf8")
print("V179_RAIL_VANILLA_IRON_AND_AGGREGATE_DURABILITY_RECOVERY_PASS")

# Fried Egg: ordinary furnace recipes, no new machine or tick workload.
register_food("fried_egg","Fried Egg",4,"0.6F")
for egg in ("egg","brown_egg","blue_egg"):
    name="fried_egg_smelting" if egg=="egg" else "fried_egg_from_"+egg
    put(recipe_root/(name+".json"),{"type":"minecraft:smelting","category":"food",
        "ingredient":"minecraft:"+egg,"result":"obsidiannetwork:fried_egg",
        "experience":0.1,"cookingtime":200})
# Original static 16x16 fried egg: crisp golden rim, white and sunny yolk.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(1,6),(3,3),(6,2),(9,3),(12,3),(14,5),(15,8),(14,11),(11,13),(8,14),(5,13),(2,12),(0,9)],fill="#b77b42")
d.polygon([(1,7),(4,4),(6,3),(9,4),(12,4),(14,6),(14,9),(12,11),(9,13),(5,12),(2,11),(1,9)],fill="#fff1d3")
d.polygon([(3,6),(6,4),(9,5),(12,5),(13,7),(12,10),(9,12),(5,11),(3,10)],fill="#fffdf4")
d.ellipse((5,5,11,11),fill="#ca761b")
d.ellipse((6,5,11,10),fill="#ffc23c")
d.line([(7,6),(9,6)],fill="#fff1a3")
d.point((10,9),fill="#ef9c1d")
im.save(A/"textures/item/fried_egg.png")
print("V179_FRIED_EGG_FURNACE_FOOD_ASSETS_PASS")

# French Fries: one vanilla Baked Potato makes four portions.
# Vanilla potato provides 5 hunger and 6 saturation. FoodProperties accepts
# integer nutrition only: round 1.25 down to 1; preserve 1.5 saturation.
register_food("french_fries","French Fries",1,"0.75F")
put(recipe_root/"french_fries.json",{"type":"minecraft:crafting_shapeless","category":"misc",
    "ingredients":["minecraft:baked_potato"],
    "result":{"id":"obsidiannetwork:french_fries","count":4}})
# Original static 16px sprite, three golden fries with crisp shaded edges.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(2,13),(1,11),(4,3),(6,2),(8,4),(5,13),(4,15)],fill="#a66b23")
d.polygon([(2,11),(5,3),(7,4),(4,13),(3,13)],fill="#f2bd50")
d.line([(5,4),(3,10)],fill="#ffe398")
d.polygon([(6,13),(7,2),(9,0),(11,2),(10,13),(8,15)],fill="#a66b23")
d.polygon([(7,12),(8,2),(10,2),(9,13),(8,14)],fill="#f8cb62")
d.line([(9,2),(8,10)],fill="#fff0ad")
d.polygon([(9,12),(12,5),(14,4),(15,6),(13,14),(11,15)],fill="#9d6322")
d.polygon([(10,12),(13,5),(14,6),(12,13),(11,14)],fill="#eeb346")
d.line([(13,6),(11,11)],fill="#ffe39a")
im.save(A/"textures/item/french_fries.png")
print("V179_FRENCH_FRIES_FOUR_PER_BAKED_POTATO_PASS")

# v13 food additions. Preserve additive nutrition for combined meals.
# Single-ingredient conversions retain the original food totals.
# Milk buckets use vanilla crafting remainder (empty bucket).
extra_foods=[
 ("cheese","Cheese",4,"0.6F",["minecraft:milk_bucket"],1),
 ("cheeseburger","Cheeseburger",40,"54.4F/80F",["obsidiannetwork:burger","obsidiannetwork:cheese"],1),
 ("double_beef_burger","Double Beef Burger",52,"75.2F/104F",["obsidiannetwork:grilled_steak","obsidiannetwork:grilled_steak","obsidiannetwork:baked_bread","obsidiannetwork:baked_bread"],1),
 ("chicken_nuggets","Chicken Nuggets",3,"0.6F",["obsidiannetwork:grilled_chicken"],4),
 ("fish_fingers","Fish Fingers",3,"0.8F",["obsidiannetwork:grilled_fish"],4),
 ("chocolate","Chocolate",4,"0.4F",["minecraft:cocoa_beans","minecraft:sugar","minecraft:milk_bucket"],1),
 ("donut","Donut",10,"0.6F",["obsidiannetwork:baked_bread","minecraft:sugar"],1),
]
for name,label,nutrition,modifier,ingredients,count in extra_foods:
    register_food(name,label,nutrition,modifier)
    put(recipe_root/(name+".json"),{"type":"minecraft:crafting_shapeless","category":"misc",
        "ingredients":ingredients,"result":{"id":"obsidiannetwork:"+name,"count":count}})
# Reuse the existing burger bread silhouette, but draw distinct fillings.
im=Image.open(A/"textures/item/burger.png").convert("RGBA");d=ImageDraw.Draw(im)
d.polygon([(2,7),(13,7),(14,8),(10,8),(9,10),(7,8),(2,8)],fill="#f5bd36")
d.line([(3,7),(12,7)],fill="#ffe17a")
im.save(A/"textures/item/cheeseburger.png")
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
base=Image.open(A/"textures/item/burger.png").convert("RGBA")
im.paste(base.crop((0,2,16,7)),(0,1))
im.paste(base.crop((0,7,16,10)),(0,6))
im.paste(base.crop((0,7,16,10)),(0,9))
im.paste(base.crop((0,10,16,14)),(0,12))
d.line([(2,9),(13,9)],fill="#d18a51")
im.save(A/"textures/item/double_beef_burger.png")
# Cheese: wedge with top and side faces and small holes.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(1,7),(11,2),(14,5),(15,11),(3,14),(1,12)],fill="#9c651e")
d.polygon([(2,7),(11,3),(14,6),(4,10)],fill="#ffdc64")
d.polygon([(3,10),(14,6),(14,11),(3,13)],fill="#e9aa2e")
for x,y in [(7,7),(10,5),(5,11),(11,9)]:d.rectangle((x,y,x+1,y+1),fill="#c98520")
d.line([(3,7),(11,3)],fill="#fff09a")
im.save(A/"textures/item/cheese.png")
# Breaded chicken nuggets.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
for x,y in [(1,2),(7,5),(2,9)]:
    d.polygon([(x,y+2),(x+2,y),(x+5,y),(x+7,y+3),(x+5,y+5),(x+1,y+5)],fill="#86501e")
    d.polygon([(x+1,y+2),(x+3,y+1),(x+5,y+1),(x+6,y+3),(x+4,y+4),(x+1,y+4)],fill="#dfa84d")
    d.point((x+3,y+1),fill="#ffdb88");d.point((x+4,y+3),fill="#ac6d2b")
im.save(A/"textures/item/chicken_nuggets.png")
# Breaded fish fingers with pale interior.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
for x,y in [(1,3),(5,6),(2,10)]:
    d.polygon([(x,y),(x+8,y),(x+10,y+2),(x+8,y+4),(x,y+4),(x-1,y+2)],fill="#885623")
    d.polygon([(x,y+1),(x+8,y+1),(x+9,y+2),(x+8,y+3),(x,y+3)],fill="#dfa447")
    d.line([(x+1,y+1),(x+7,y+1)],fill="#ffe0a0")
    d.point((x+8,y+2),fill="#fff0d4")
im.save(A/"textures/item/fish_fingers.png")
# Segmented chocolate bar.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(3,0),(12,0),(14,2),(14,14),(12,15),(3,15),(1,13),(1,2)],fill="#3c2018")
for y in (1,6,11):
    for x in (2,8):
        d.rectangle((x,y,x+4,y+3),fill="#81462c")
        d.line([(x,y),(x+4,y)],fill="#b7774b")
        d.line([(x,y),(x,y+3)],fill="#a05a36")
        d.line([(x,y+3),(x+4,y+3)],fill="#582d20")
im.save(A/"textures/item/chocolate.png")
# Sugar-glazed ring donut.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.ellipse((0,2,15,14),fill="#80471e")
d.ellipse((1,2,14,13),fill="#d79747")
d.ellipse((2,3,13,11),fill="#f4e3d0")
d.ellipse((5,5,10,10),fill="#a7672c")
d.ellipse((6,6,9,9),fill=(0,0,0,0))
for xy in [(3,5),(5,3),(10,4),(12,7),(4,10),(10,11)]:d.point(xy,fill="#fff9ed")
im.save(A/"textures/item/donut.png")
print("V179_SEVEN_EXTRA_FOOD_RECIPES_AND_SPRITES_PASS")

# v24: one portion of French Fries + one Fried Egg, additive nutrition.
# Hunger 1+4=5, saturation 1.5+4.8=6.3.
register_food("fries_n_egg","Fries n Egg",5,"0.63F")
put(recipe_root/"fries_n_egg.json",{"type":"minecraft:crafting_shapeless","category":"misc",
    "ingredients":["obsidiannetwork:french_fries","obsidiannetwork:fried_egg"],
    "result":{"id":"obsidiannetwork:fries_n_egg","count":1}})
# Original 16x16 plated meal, matching the existing pixel-art ingredients.
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.ellipse((0,3,15,15),fill="#566b79")
d.ellipse((0,2,15,14),fill="#a8bec7")
d.ellipse((2,4,13,12),fill="#dce6e7")
fries=Image.open(A/"textures/item/french_fries.png").convert("RGBA").resize((9,10),Image.Resampling.NEAREST)
egg=Image.open(A/"textures/item/fried_egg.png").convert("RGBA").resize((10,10),Image.Resampling.NEAREST)
im.alpha_composite(fries,(0,1))
im.alpha_composite(egg,(6,5))
im.save(A/"textures/item/fries_n_egg.png")
print("V179_V24_FRIES_N_EGG_ADDITIVE_FOOD_ASSET_PASS")

