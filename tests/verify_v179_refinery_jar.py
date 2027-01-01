#!/usr/bin/env python3
"""Verify actual distributed JAR, not merely generated source."""
import sys,zipfile,json,io
from PIL import Image
with zipfile.ZipFile(sys.argv[1]) as z:
 a="assets/obsidiannetwork/";d="data/obsidiannetwork/";j="dev/obsidiannetwork/"
 for cls,markers in (
  ("refinery/V179OreRefineryBE",("inputMask","outputBlocked","hasOutputRoom","refineryEnergy","laneProgress","speedWork","cycleCost")),
  ("refinery/V179LavaGeneratorBE",("lavaMb","storedFe","tank","power")),
  ("reactor/ReactorControllerBlockEntity",("fuelMultiplier","V179_DUAL_ROD","V179_QUAD_ROD")),
  ("refinery/V179OreRefineryMenu",("addDataSlots","quickMoveStack")),
  ("client/V179OreRefineryScreen",("RegisterMenuScreensEvent","refinery")),
  ("compat/jei/V179RefineryJeiPlugin",("registerRecipes","registerRecipeCatalysts","ore_refining")),
  ("platform/MinecraftAutocraftingService",("V179OreRefineryBE","refineryResult","furnaceResult")),
  ("client/TemplateCreatorScreen",("REFINING",))):
  data=z.read(j+cls+".class")
  for m in markers:assert m.encode() in data,(cls,m)
 model=json.loads(z.read(a+"models/block/ore_refinery.json"))
 assert len(model["elements"])==5
 assert sum(len(e["faces"]) for e in model["elements"])==22
 for t in set(model["textures"].values()):
  with Image.open(io.BytesIO(z.read(a+"textures/"+t.split(":")[1]+".png"))) as im:
   assert im.size==(32,32) and im.convert("RGBA").getchannel("A").getextrema()==(255,255)
 for name in ("ore_refinery","electric_furnace","lava_generator"):
  variants=json.loads(z.read(a+"blockstates/"+name+".json"))["variants"]
  for f,y in (("north",0),("east",90),("south",180),("west",270)):
   for lit in (("",) if name=="lava_generator" else (",lit=false",",lit=true")):
    variant=variants["facing="+f+lit]
    assert variant.get("y",0)==y
    assert variant["model"]=="obsidiannetwork:block/"+name+("_on" if name=="electric_furnace" and lit==",lit=true" else "")
  assert len(variants)==(4 if name=="lava_generator" else 8)
  item=json.loads(z.read(a+"models/item/"+name+".json"))
  assert item["display"]["gui"]["rotation"]==([30,225,0] if a+"items/armor_trim_cell.json" in z.namelist() else [12,180,0])
  assert item["parent"]=="obsidiannetwork:block/"+name
 for name in ("solid_fuel_generator","storage_drive","network_controller","crafting_terminal","autocrafter","template_creator","template_manager"):
  definition=json.loads(z.read(a+"items/"+name+".json"))["model"]["model"]
  if name=="network_controller" and a+"items/armor_trim_cell.json" in z.namelist():
   assert definition=="obsidiannetwork:item/inventory_world/network_controller"
   effective=json.loads(z.read(a+"models/"+definition.split(":",1)[1]+".json"))
   assert effective["display"]["gui"]["rotation"]==[30,225,0]
  else:
   assert definition=="obsidiannetwork:item/"+name
   assert json.loads(z.read(a+"models/item/"+name+".json"))["display"]["gui"]["rotation"]==([30,225,0] if a+"items/armor_trim_cell.json" in z.namelist() else [12,180,0])
 off=z.read(a+"textures/block/electric_furnace_front.png")
 on=z.read(a+"textures/block/electric_furnace_front_on.png")
 assert off!=on
 assert b"updateFurnaceLit" in z.read(j+"refinery/V179OreRefineryBE.class")
 sprites=[]
 for name in ("uranium_rod","dual_uranium_rod","quad_uranium_rod"):
  with Image.open(io.BytesIO(z.read(a+"textures/item/"+name+".png"))) as im:
   assert im.size==(32,32) and im.getchannel("A").getextrema()==(0,255)
   sprites.append(im.tobytes())
 assert len(set(sprites))==3
 for name,parent in (("solid_fuel_generator","solid_fuel_generator"),("storage_drive","storage_drive_0"),("network_controller","network_controller"),("crafting_terminal","crafting_terminal"),("autocrafter","autocrafter"),("template_creator","template_creator"),("template_manager","template_manager")):
  assert json.loads(z.read(a+"models/item/"+name+".json"))["parent"]=="obsidiannetwork:block/"+parent
  z.read(a+"models/block/"+parent+".json")
 for name in ("uranium_rod","dual_uranium_rod","quad_uranium_rod"):
  assert d+"recipe/"+name+".json" not in z.namelist()
  with Image.open(io.BytesIO(z.read(a+"textures/item/"+name+".png"))) as im:assert im.convert("RGBA").getchannel("A").getbbox()
 dusts=[n for n in z.namelist() if n.startswith(a+"textures/item/refined_") and n.endswith("_dust.png")]
 assert len(dusts)==24
 pixels=set()
 en=json.loads(z.read(a+"lang/en_us.json"));de=json.loads(z.read(a+"lang/de_de.json"))
 for n in dusts:
  ident=n.rsplit("/",1)[1][:-4]
  with Image.open(io.BytesIO(z.read(n))) as im:
   assert im.size==(16,16) and im.convert("RGBA").getchannel("A").getextrema()==(0,255)
   pixels.add(im.tobytes())
  assert json.loads(z.read(a+"models/item/"+ident+".json"))["textures"]["layer0"]=="obsidiannetwork:item/"+ident
  assert json.loads(z.read(a+"items/"+ident+".json"))["model"]["model"]=="obsidiannetwork:item/"+ident
  assert json.loads(z.read(d+"recipe/refinery/"+ident+"_smelting.json"))["ingredient"]=="obsidiannetwork:"+ident
  k="item.obsidiannetwork."+ident;assert en[k]==de[k] and en[k].startswith("Refined ")
 assert len(pixels)==24
 for name,label in (("standalone_autocrafter","Standalone Autocrafter"),("storage_monitor","Storage Monitor")):
  assert en["block.obsidiannetwork."+name]==de["block.obsidiannetwork."+name]==label
  variants=json.loads(z.read(a+"blockstates/"+name+".json"))["variants"]
  assert len(variants)==4
  assert json.loads(z.read(a+"models/item/"+name+".json"))["display"]["gui"]["rotation"]==([30,225,0] if a+"items/armor_trim_cell.json" in z.namelist() else [12,180,0])
  for face in ("front","top"):
   with Image.open(io.BytesIO(z.read(a+"textures/block/"+name+"_"+face+".png"))) as im:
    assert im.size==(32,32) and im.convert("RGBA").getchannel("A").getextrema()==(255,255)
  z.read(d+"recipe/"+name+".json");z.read(d+"loot_table/blocks/"+name+".json")
 for cls,markers in (("standalone/StandaloneCrafterBE",("getRemainingItems","insertCopy","programs","energy","toggleLock")),("standalone/StandaloneCrafterMenu",("clickMenuButton","quickMoveStack")),("standalone/StorageMonitorBE",("runtimeForAccessory","amount","getUpdatePacket")),("client/StorageMonitorRenderer",("submitText","extractRenderState")),("client/StandaloneCrafterScreen",("containerTick",))):
  data=z.read(j+cls+".class")
  for marker in markers:assert marker.encode() in data,(cls,marker)

 for name,label,ingredient in (("crispy_potato","Crispy Potato","baked_potato"),("grilled_steak","Grilled Steak","cooked_beef")):
  assert en["item.obsidiannetwork."+name]==de["item.obsidiannetwork."+name]==label
  recipe=json.loads(z.read(d+"recipe/"+name+"_smelting.json"))
  assert recipe["ingredient"]=="minecraft:"+ingredient and recipe["result"]=="obsidiannetwork:"+name and recipe["type"]=="minecraft:smelting"
  assert json.loads(z.read(a+"items/"+name+".json"))["model"]["model"]=="obsidiannetwork:item/"+name
  assert json.loads(z.read(a+"models/item/"+name+".json"))["textures"]["layer0"]=="obsidiannetwork:item/"+name
  with Image.open(io.BytesIO(z.read(a+"textures/item/"+name+".png"))) as im:
   assert im.size==(16,16) and im.convert("RGBA").getchannel("A").getextrema()==(0,255)
  assert ("V179_"+name.upper()).encode() in z.read(j+"ObsidianNetwork.class")
 recipe=json.loads(z.read(d+"recipe/rotten_flesh_leather.json"))
 assert recipe["ingredient"]=="minecraft:rotten_flesh" and recipe["result"]=="minecraft:leather" and recipe["type"]=="minecraft:smelting"
 assert z.read(a+"textures/item/crispy_potato.png")!=z.read(a+"textures/item/grilled_steak.png")

 assert en["item.obsidiannetwork.baked_bread"]==de["item.obsidiannetwork.baked_bread"]=="Baked Bread"
 recipe=json.loads(z.read(d+"recipe/baked_bread_smelting.json"))
 assert recipe["ingredient"]=="minecraft:bread" and recipe["result"]=="obsidiannetwork:baked_bread" and recipe["type"]=="minecraft:smelting"
 assert json.loads(z.read(a+"items/baked_bread.json"))["model"]["model"]=="obsidiannetwork:item/baked_bread"
 assert json.loads(z.read(a+"models/item/baked_bread.json"))["textures"]["layer0"]=="obsidiannetwork:item/baked_bread"
 with Image.open(io.BytesIO(z.read(a+"textures/item/baked_bread.png"))) as im:
  assert im.size==(16,16) and im.convert("RGBA").getchannel("A").getextrema()==(0,255)
 assert b"V179_BAKED_BREAD" in z.read(j+"ObsidianNetwork.class")

 assert en["item.obsidiannetwork.debris_dust"]==de["item.obsidiannetwork.debris_dust"]=="Debris Dust"
 recipe=json.loads(z.read(d+"recipe/debris_dust_smelting.json"))
 assert recipe["ingredient"]=="obsidiannetwork:debris_dust" and recipe["result"]=="minecraft:netherite_scrap" and recipe["type"]=="minecraft:smelting"
 assert json.loads(z.read(a+"items/debris_dust.json"))["model"]["model"]=="obsidiannetwork:item/debris_dust"
 assert json.loads(z.read(a+"models/item/debris_dust.json"))["textures"]["layer0"]=="obsidiannetwork:item/debris_dust"
 with Image.open(io.BytesIO(z.read(a+"textures/item/debris_dust.png"))) as im:
  assert im.size==(16,16) and im.convert("RGBA").getchannel("A").getextrema()==(0,255)
 for cls in ("refinery/V179OreRefineryBE","compat/jei/V179RefineryJeiPlugin"):
  assert b"V179_DEBRIS_DUST" in z.read(j+cls+".class")

 for k in en:
  if k.startswith("gui.obsidiannetwork.refinery.") or k=="block.obsidiannetwork.ore_refinery":assert en[k]==de[k]
 assert not any(n.startswith(j+"build103/") for n in z.namelist())
 # Live block updates must reach both map caches via a client-only mixin.
 mix26=json.loads(z.read("obsidiannetwork.mixins.json"))
 assert "V26LiveMapMixin" in mix26["client"] and "V26LiveMapMixin" not in mix26["mixins"]
 for cls,markers in (
  ("mixin/V26LiveMapMixin",("setBlock(","onChunkLoaded(","xsxMapChanged","xsxMapChunkLoaded")),
  ("client/V178TerrainMap",("XSX_DIRTY_SURFACE_LIMIT","XSX_DIRTY_SURFACE","xsxDrainSurface","xsxMapChanged","xsxMapChunkLoaded","refreshSurface")),
 ):
  raw=z.read(j+cls+".class")
  for marker in markers:assert marker.encode() in raw,(cls,marker)
 print("V179_V26_LIVE_MAP_BOTH_CACHES_CLIENT_HOOK_FINAL_JAR_PASS")
 for cls,markers in (("client/V179CaveMap",("MOTION_BLOCKING","getEyeY","caveMode","autoSamples","onGround","candidateTicks","SECTIONS","MAX_SECTIONS","NEAR_RADIUS","sectionKey","sectionOffset","sampleForeground","sampleBackground","publish","exact","hasChunk","nanoTime","xsxLiveTunnel","xsxRoofSolid","xsxRepairLive","LIVE_RADIUS","LIVE_COLUMNS","XSX_DIRTY_CAVE","XSX_DIRTY_CAVE_LIMIT","xsxDrainCave","xsxMapChanged","xsxMapChunkLoaded","xsxInvalidateSection")),("client/V178ClaimsClient",("cave_auto","caveModeLabel","cycleCaveMode")),("client/V178MapSettingsScreen",("caveModeLabel","cycleCaveMode")),("client/V179MiniPlayerHeads",("extractRenderState","edgeFactor","getPlayerInfo","V179PlayerPositions")),("claims/V179PlayerPositions",("v179_player_positions","playToServer","isInvisibleTo","sendToPlayer"))):
  data=z.read(j+cls+".class")
  for marker in markers:assert marker.encode() in data,(cls,marker)
 for cls,markers in (
  ("client/V179CaveMap$SectionTask",("floorY","floorColor","lowest","step","layers")),
  ("client/V179CaveMap$Section",("layers","complete")),
  ("client/V179CaveMap$SectionKey",("x","z","y")),
 ):
  data=z.read(j+cls+".class")
  for marker in markers:assert marker.encode() in data,(cls,marker)
 print("V179_V24_CAVE_CHUNK_SECTION_FINAL_JAR_PASS")
 for name,source,result in (
  ("decompress_cobblestone_1x","compressed_cobblestone_1x","minecraft:cobblestone"),
  ("decompress_cobblestone_2x","compressed_cobblestone_3x","obsidiannetwork:compressed_cobblestone_1x"),
  ("decompress_obsidian_1x","compressed_obsidian_1x","minecraft:obsidian"),
 ):
  reverse=json.loads(z.read(d+"recipe/"+name+".json"))
  assert reverse=={"type":"minecraft:crafting_shapeless","category":"misc","ingredients":["obsidiannetwork:"+source],"result":{"id":result,"count":9}},name
  forward=json.loads(z.read(d+"recipe/"+source+".json"))
  assert forward["result"]=={"id":"obsidiannetwork:"+source,"count":1} and list(forward["key"].values())==[result],source
 print("V179_LOSSLESS_DECOMPRESSION_FINAL_JAR_PASS")
 with Image.open(io.BytesIO(z.read(a+"textures/gui/minimap_mob_heads.png"))) as im:
  assert im.size==(128,16)
  for i in range(26):
   assert im.crop(((i%16)*8,(i//16)*8,(i%16+1)*8,(i//16+1)*8)).getbbox() is not None,i
 assert b"V179MobHeads" in z.read(j+"client/V178MapMobCache.class")
 assert b"minimap_mob_heads.png" in z.read(j+"client/V179MobHeads.class")
 print("V179_CACHED_MOB_HEAD_ATLAS_FINAL_JAR_PASS")
 starters=("solid_fuel_generator","network_controller","storage_drive","importer","exporter")+tuple("network_backpack_mk"+str(i) for i in range(1,25))
 for name in starters:
  recipe=json.loads(z.read(d+"recipe/"+name+".json"))
  assert "minecraft:copper_block" in recipe["key"].values() and "minecraft:obsidian" not in recipe["key"].values(),name
 for name in ("compressed_obsidian_1x","storage_cell_256k","storage_cell_512k","network_hologram_terminal","network_portal_a","network_teleporter","network_tesseract","power_card_blast_protection"):
  recipe=json.loads(z.read(d+"recipe/"+name+".json"))
  assert "minecraft:obsidian" in recipe.get("key",{}).values() or "minecraft:obsidian" in recipe.get("ingredients",[]),name
 print("V179_29_STARTER_COPPER_BLOCK_RECIPES_FINAL_JAR_PASS")
 for cls,markers in (("refinery/V179OreRefineryBE",("sortEnabled","sortInputs","toggleSort","sortDirty","refinerySort")),("refinery/V179OreRefineryMenu",("sortEnabled","toggleSort")),("client/V179OreRefineryScreen",("SORT ON","SORT OFF","sortEnabled"))):
  data=z.read(j+cls+".class")
  for marker in markers:assert marker.encode() in data,(cls,marker)
 print("V179_SHARED_MACHINE_SORT_FINAL_JAR_PASS")
 assert en["item.obsidiannetwork.burger"]==de["item.obsidiannetwork.burger"]=="Beef Burger"
 assert json.loads(z.read(d+"recipe/burger.json"))=={"type":"minecraft:crafting_shapeless","category":"misc","ingredients":["obsidiannetwork:baked_bread","obsidiannetwork:baked_bread","obsidiannetwork:grilled_steak"],"result":{"id":"obsidiannetwork:burger","count":1}}
 assert json.loads(z.read(a+"items/burger.json"))["model"]["model"]=="obsidiannetwork:item/burger"
 assert json.loads(z.read(a+"models/item/burger.json"))["textures"]["layer0"]=="obsidiannetwork:item/burger"
 with Image.open(io.BytesIO(z.read(a+"textures/item/burger.png"))) as im:
  assert im.size==(16,16) and im.convert("RGBA").getchannel("A").getextrema()==(0,255)
 assert b"V179_BURGER" in z.read(j+"ObsidianNetwork.class")
 for meat,label,ingredients,burger,burger_label in (
  ("grilled_porkchop","Grilled Porkchop",("cooked_porkchop",),"porkchop_burger","Porkchop Burger"),
  ("grilled_chicken","Grilled Chicken",("cooked_chicken",),"chicken_burger","Chicken Burger"),
  ("grilled_fish","Grilled Fish",("cooked_cod","cooked_salmon"),"fish_burger","Fish Burger"),
  ("grilled_mutton","Grilled Mutton",("cooked_mutton",),"lamb_burger","Lamb Burger"),
 ):
  for name,display in ((meat,label),(burger,burger_label)):
   assert en["item.obsidiannetwork."+name]==de["item.obsidiannetwork."+name]==display
   assert ("V179_"+name.upper()).encode() in z.read(j+"ObsidianNetwork.class")
   assert json.loads(z.read(a+"items/"+name+".json"))["model"]["model"]=="obsidiannetwork:item/"+name
   assert json.loads(z.read(a+"models/item/"+name+".json"))["textures"]["layer0"]=="obsidiannetwork:item/"+name
   with Image.open(io.BytesIO(z.read(a+"textures/item/"+name+".png"))) as im:
    assert im.size==(16,16) and im.convert("RGBA").getchannel("A").getextrema()==(0,255)
  for ingredient in ingredients:
   recipe_name=meat+"_smelting" if len(ingredients)==1 else meat+"_from_"+ingredient
   rec=json.loads(z.read(d+"recipe/"+recipe_name+".json"))
   assert rec["type"]=="minecraft:smelting" and rec["ingredient"]=="minecraft:"+ingredient and rec["result"]=="obsidiannetwork:"+meat
  assert json.loads(z.read(d+"recipe/"+burger+".json"))=={"type":"minecraft:crafting_shapeless","category":"misc","ingredients":["obsidiannetwork:baked_bread","obsidiannetwork:baked_bread","obsidiannetwork:"+meat],"result":{"id":"obsidiannetwork:"+burger,"count":1}}
 assert len({z.read(a+"textures/item/"+name+".png") for name in ("burger","porkchop_burger","chicken_burger","fish_burger","lamb_burger")})==5
 print("V179_FOUR_BURGER_VARIANTS_FINAL_JAR_PASS")
 print("V179_BURGER_FINAL_JAR_PASS")
 for cls,markers in (
  ("backpack/V179BackpackMagnetWheel",("target","magnetSettings","magnetWhitelist","persist","Backpack Magnet ON","Backpack Magnet OFF")),
  ("backpack/V176BackpackCommands",("magnettoggle","V179BackpackMagnetWheel")),
  ("backpack/V176BackpackCuriosCompat",("firstInstalledMagnet",)),
  ("client/V179BackpackMagnetWheelClient",("withMagnet","MAGNET ON","MAGNET OFF","networkbackpack magnettoggle")),
  ("client/NetworkActionWheelClient",("V179BackpackMagnetWheelClient","withMagnet")),
  ("client/V178WheelPreferences",("Backpack Magnet",)),
 ):
  data=z.read(j+cls+".class")
  for marker in markers:assert marker.encode() in data,(cls,marker)
 print("V179_ACTION_WHEEL_BACKPACK_MAGNET_FINAL_JAR_PASS")
 tooltip=z.read(j+"powerarmor/V179PowerSuitUpgradeTooltip.class")
 for marker in (b"ItemTooltipEvent",b"UpgradeCardItem",b"ArmorStationMenu",b"maxCardCount",b"Max. per Power Suit: ",b"Not installable",b"SubscribeEvent"):
  assert marker in tooltip,marker
 print("V179_POWER_SUIT_CARD_TOOLTIP_SHARED_LIMIT_FINAL_JAR_PASS")
 guard=z.read(j+"conduit/V179ItemCableIdleGuard.class")
 for marker in (b"realTarget",b"hasChunkAt",b"getCapability",b"backpackSource",b"getStackInSlot",b"confirmedAmount",b"MAX_FAILED_SOURCE_PROBES"):
  assert marker in guard,marker
 for cls in ("blockentity/LogisticsCableBlockEntity","conduit/ItemConduitTicker"):
  data=z.read(j+cls+".class")
  for marker in (b"V179ItemCableIdleGuard",b"realTarget",b"preview",b"confirmedAmount"):
   assert marker in data,(cls,marker)
 print("V179_ITEM_CABLE_IDLE_GUARD_BOTH_PATHS_FINAL_JAR_PASS")
 bag=z.read(j+"backpack/NetworkBackpackBlockEntity.class")
 for marker in (b"xsxCableHasFreeCapacity",b"xsxRejectedIngress",b"xsxCableUsed",b"xsxCableCapacity"):
  assert marker in bag,marker
 assert b"xsxCableHasFreeCapacity" in guard
 print("V179_FULL_BACKPACK_INGRESS_IDLE_FINAL_JAR_PASS")

 tesseract=z.read(j+"blockentity/TesseractBlockEntity.class")
 for marker in (b"relayItemsToBuffer",b"sameOwner",b"equalsIgnoreCase",b"getResource",b"getAmountAsInt",b"openRoot",b"commit",b"runCycle"):
  assert marker in tesseract,marker
 print("V179_TESSERACT_RECEIVER_BUFFER_FINAL_JAR_PASS")
 worn=z.read(j+"client/V176BackpackWornRenderer.class")
 for marker in (b"rotationDegrees",b"translate",b"scale"):
  assert marker in worn,marker
 print("V179_WORN_BACKPACK_RENDERER_FINAL_JAR_PRESENT")

 assert en["item.obsidiannetwork.fried_egg"]==de["item.obsidiannetwork.fried_egg"]=="Fried Egg"
 assert b"V179_FRIED_EGG" in z.read(j+"ObsidianNetwork.class")
 assert json.loads(z.read(a+"items/fried_egg.json"))["model"]["model"]=="obsidiannetwork:item/fried_egg"
 assert json.loads(z.read(a+"models/item/fried_egg.json"))["textures"]["layer0"]=="obsidiannetwork:item/fried_egg"
 with Image.open(io.BytesIO(z.read(a+"textures/item/fried_egg.png"))) as im:
  assert im.size==(16,16) and im.convert("RGBA").getchannel("A").getextrema()==(0,255)
 for egg in ("egg","brown_egg","blue_egg"):
  name="fried_egg_smelting" if egg=="egg" else "fried_egg_from_"+egg
  assert json.loads(z.read(d+"recipe/"+name+".json"))=={"type":"minecraft:smelting","category":"food","ingredient":"minecraft:"+egg,"result":"obsidiannetwork:fried_egg","experience":0.1,"cookingtime":200}
 print("V179_FRIED_EGG_FURNACE_FINAL_JAR_PASS")

 assert en["item.obsidiannetwork.french_fries"]==de["item.obsidiannetwork.french_fries"]=="French Fries"
 assert b"V179_FRENCH_FRIES" in z.read(j+"ObsidianNetwork.class")
 assert json.loads(z.read(a+"items/french_fries.json"))["model"]["model"]=="obsidiannetwork:item/french_fries"
 assert json.loads(z.read(a+"models/item/french_fries.json"))["textures"]["layer0"]=="obsidiannetwork:item/french_fries"
 with Image.open(io.BytesIO(z.read(a+"textures/item/french_fries.png"))) as im:
  assert im.size==(16,16) and im.convert("RGBA").getchannel("A").getextrema()==(0,255)
 assert json.loads(z.read(d+"recipe/french_fries.json"))=={"type":"minecraft:crafting_shapeless","category":"misc","ingredients":["minecraft:baked_potato"],"result":{"id":"obsidiannetwork:french_fries","count":4}}
 print("V179_FRENCH_FRIES_CRAFTING_FINAL_JAR_PASS")

 for name,label,ingredients,count in (
  ("cheese","Cheese",["minecraft:milk_bucket"],1),
  ("cheeseburger","Cheeseburger",["obsidiannetwork:burger","obsidiannetwork:cheese"],1),
  ("double_beef_burger","Double Beef Burger",["obsidiannetwork:grilled_steak"]*2+["obsidiannetwork:baked_bread"]*2,1),
  ("chicken_nuggets","Chicken Nuggets",["obsidiannetwork:grilled_chicken"],4),
  ("fish_fingers","Fish Fingers",["obsidiannetwork:grilled_fish"],4),
  ("chocolate","Chocolate",["minecraft:cocoa_beans","minecraft:sugar","minecraft:milk_bucket"],1),
  ("donut","Donut",["obsidiannetwork:baked_bread","minecraft:sugar"],1),
 ):
  assert en["item.obsidiannetwork."+name]==de["item.obsidiannetwork."+name]==label
  assert ("V179_"+name.upper()).encode() in z.read(j+"ObsidianNetwork.class")
  assert json.loads(z.read(a+"items/"+name+".json"))["model"]["model"]=="obsidiannetwork:item/"+name
  assert json.loads(z.read(a+"models/item/"+name+".json"))["textures"]["layer0"]=="obsidiannetwork:item/"+name
  assert json.loads(z.read(d+"recipe/"+name+".json"))=={"type":"minecraft:crafting_shapeless","category":"misc","ingredients":ingredients,"result":{"id":"obsidiannetwork:"+name,"count":count}}
  with Image.open(io.BytesIO(z.read(a+"textures/item/"+name+".png"))) as im:
   assert im.size==(16,16) and im.convert("RGBA").getchannel("A").getextrema()==(0,255)
 print("V179_SEVEN_EXTRA_FOOD_RECIPES_FINAL_JAR_PASS")

 for name,label,count,cls in (
  ("network_weather_controller","Network Weather Controller",3,"V179WeatherControllerBlock"),
  ("network_time_controller","Network Time Controller",4,"V179TimeControllerBlock"),
 ):
  assert en["block.obsidiannetwork."+name]==de["block.obsidiannetwork."+name]==label
  assert ("V179_"+name.upper()).encode() in z.read(j+"ObsidianNetwork.class")
  assert len(json.loads(z.read(a+"blockstates/"+name+".json"))["variants"])==count*4
  for face in ("side","back","top"):
   assert a+"textures/block/"+name+"_"+face+".png" in z.namelist()
  data=z.read(j+"worldcontrol/"+cls+".class")
  api=b"setWeatherParameters" if cls=="V179WeatherControllerBlock" else b"moveToTimeMarker"
  for token in (api,b"mayModify",b"neighborChanged",b"POWERED",b"REDSTONE",b"V179WorldControlMenu"):assert token in data,(cls,token)
  for forbidden in (b"performPrefixedCommand",b"hasPermission",b"LEVEL_GAMEMASTERS"):assert forbidden not in data,(cls,forbidden)
  assert b"getTicker" not in data
 for name,label in (
  ("network_building_wand","Network Building Wand"),
  ("network_exchanger","Network Exchanger"),
  ("network_copy_paster","Network Copy Paster"),
 ):
  assert en["item.obsidiannetwork."+name]==de["item.obsidiannetwork."+name]==label
  assert ("V179_"+name.upper()).encode() in z.read(j+"ObsidianNetwork.class")
  model=json.loads(z.read(a+"models/item/"+name+".json"))
  assert 1<=len(model["elements"])<=(24 if name=="network_building_wand" else 7)
  if name=="network_building_wand":assert len(model["elements"])==8
  for texture in model["textures"].values():
   assert a+"textures/"+texture.split(":")[1]+".png" in z.namelist(),texture
  assert json.loads(z.read(d+"recipe/"+name+".json"))["result"]["id"]=="obsidiannetwork:"+name
 menu=z.read(j+"worldcontrol/V179WorldControlMenu.class")
 screen=z.read(j+"client/V179WorldControlScreen.class")
 assert b"clickMenuButton" in menu and b"Trigger: Redstone pulse" in screen and b"Signal: High - waiting for reset" in screen
 assert b"Falling Edge" not in screen and b"Apply" not in screen
 jobs=z.read(j+"building/V179BuilderJobs.class")
 for token in (b"mayModify",b"hasChunkAt",b"onBlockPlace",b"fireBlockBreak",b"restore",b"commit",b"V176BackpackBuilderSupply",b"missing",b"matches",b"Missing replacement materials.",b"V176BackpackEquipped",b"V176BackpackCells",b"persist",b"HISTORY",b"undo"):assert token in jobs,token
 for cls,tokens in (
  ("building/V179BuildingTool",(b"configure",b"menuValue",b"rotation",b"mirror",b"preview",b"facePlan",b"pastePlan")),
  ("building/V179BuildingMenu",(b"clickMenuButton",b"configure",b"undo")),
  ("building/V179OpenBuildingMenu$Handler",(b"playToServer",)),
  ("client/V179BuildingToolKeys",(b"V179OpenBuildingMenu",b"building_tool_menu")),
  ("client/V179BuildingToolScreen",(b"Rotate",b"Mirror",b"Clear selection",b"Undo",b"Preview: On")),
  ("client/V179BuildingPreviewClient",(b"preview",b"addParticle",b"Preview: ")),
 ):
  data=z.read(j+cls+".class")
  for token in tokens:assert token in data,(cls,token)
 assert j+"compat/jei/V179WipItemsJeiPlugin.class" not in z.namelist()
 assert j+"worldcontrol/V179WipGate.class" not in z.namelist()
 print("V179_WORLD_CONTROLLERS_AND_NATIVE_BUILDING_TOOLS_FINAL_JAR_PASS")

 for cls,tokens in (
  ("backpack/V176BackpackMenu",(b"xsxSyncSort",b"V179BackpackSortSync",b"setChanged")),
  ("backpack/V176BackpackMenu$Storage",(b"xsxSortSnapshot",b"xsx_v176_backpack_sort_count")),
  ("backpack/V179BackpackSortSync",(b"menuId",b"countSort")),
  ("client/V179BackpackSortSyncClient",(b"RegisterClientPayloadHandlersEvent",b"xsxApplySortMode")),
  ("client/V176BackpackScreen",(b"xsxSortRequested",b"xsxSortReceived",b"xsxApplySortMode")),
 ):
  data=z.read(j+cls+".class")
  for token in tokens:assert token in data,(cls,token)
 print("V179_BACKPACK_SORT_REJOIN_FINAL_JAR_PASS")
 miner=z.read(j+"mining/V178MiningBuilderBE.class")
 for token in (b"contains",b"isInWorldBounds",b"getDrops",b"effectivePickaxe",b"b1861StoreAll",b"speedUpgrades",b"releaseTarget"):
  assert token in miner,token
 bounds=z.read(j+"mining/V178MiningShapeCard$Bounds.class")
 for token in (b"contains",b"minX",b"maxX",b"minY",b"maxY",b"minZ",b"maxZ",b"chunkAt"):
  assert token in bounds,token
 upgrade_storages=[z.read(p) for p in z.namelist() if p.startswith(j+"mining/V178MiningBuilderMenu$") and p.endswith(".class")]
 assert any(b"installedSpeedUpgrades" in data and b"setSpeedUpgrades" in data and b"setChanged" in data for data in upgrade_storages)
 print("V179_MINER_LIVE_UPGRADE_SLOT_LOOT_EXACT_BOUNDS_FINAL_JAR_PASS")
 # Final v15 visual revision: existing clock/weather fronts retained,
 # all five non-front sides share the same plain dark-purple armor texture.
 casing=[]
 fronts={}
 for name in ("network_weather_controller","network_time_controller"):
  for face in ("side","top","back"):
   with Image.open(io.BytesIO(z.read(a+"textures/block/"+name+"_"+face+".png"))) as im:
    assert im.size==(32,32)
    casing.append(im.convert("RGBA").tobytes())
  count=3 if "weather" in name else 4
  fronts[name]=[]
  for i in range(count):
   with Image.open(io.BytesIO(z.read(a+"textures/block/"+name+"_"+str(i)+".png"))) as im:
    assert im.size==(32,32)
    fronts[name].append(im.tobytes())
   model=json.loads(z.read(a+"models/block/"+name+"_"+str(i)+".json"))
   assert len(model["elements"])==5 and model["elements"][0]["from"]==[0,0,.75]
   for tex in model["textures"].values():assert a+"textures/"+tex.split(":")[1]+".png" in z.namelist()
  assert len(set(fronts[name]))==count
 assert len(set(casing))==1
 assert fronts["network_weather_controller"][0]!=fronts["network_time_controller"][0]
 for name in ("network_exchanger","network_copy_paster"):
  obj=json.loads(z.read(a+"models/item/"+name+".json"));elems=obj["elements"]
  assert len(elems)==3
  assert max(e["to"][2] for e in elems)-min(e["from"][2] for e in elems)<=.69
  assert elems[0]["faces"]["south"]["texture"]=="#front"
  for hand in ("righthand","lefthand"):
   trans=obj["display"]["firstperson_"+hand]
   assert trans["scale"]==[.68,.68,.68] and trans["translation"]==[2.6,-1.8,-1.0]
  for face in ("front","back"):
   with Image.open(io.BytesIO(z.read(a+"textures/item/"+name+"_"+face+".png"))) as im:assert im.size==(32,64)
 wand=json.loads(z.read(a+"models/item/network_building_wand.json"))["elements"]
 assert len(wand)==8
 for axis in (0,2):assert max(e["to"][axis] for e in wand)-min(e["from"][axis] for e in wand)<=1.05
 state=z.read(j+"building/V179BuildingStates.class")
 for token in (b"placement",b"units",b"secondary",b"mateState",b"emptyForExchange",b"saveWithoutMetadata",b"getCapability",b"undoMatches",b"isEmpty",b"BlockItem"):
  assert token in state,token
 assert b"isCollisionShapeFullBlock" not in state
 tool=z.read(j+"building/V179BuildingTool.class")
 for token in (b"V179BuildingStates",b"insideCopy",b"Include both parts of paired blocks.",b"placement",b"primary"):assert token in tool,token
 for token in (b"emptyForExchange",b"mateState",b"undoMatches",b"setPlacedBy",b"Empty the block inventory or stored data first.",b"nanoTime"):
  assert token in jobs,token
 assert b"isCollisionShapeFullBlock" not in jobs
 print("V179_FINAL_STYLE_GENERAL_BLOCKS_PAIRED_AND_EMPTY_INVENTORY_FINAL_JAR_PASS")
 print("V179_REFINERY_FINAL_JAR_ASSETS_GUI_JEI_TEMPLATE_PASS")
