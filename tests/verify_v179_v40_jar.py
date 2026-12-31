#!/usr/bin/env python3
import zipfile,json,sys,io
from PIL import Image
with zipfile.ZipFile(sys.argv[1]) as z:
 a="assets/obsidiannetwork/";d="data/obsidiannetwork/";j="dev/obsidiannetwork/";name="network_fuel_rod_fabricator";names=set(z.namelist())
 def read(p):return json.loads(z.read(p))
 for id,mid in (("network_cable","QRQ"),("energy_cable","CRC"),("item_cable","IRI"),("fluid_cable","GKG")):
  v=read(d+"recipe/"+id+".json");assert v["pattern"]==["SSS",mid,"SSS"] and v["key"]["S"]=="obsidiannetwork:silicon" and v["result"]["count"]==8
 for id in ("uranium_rod","dual_uranium_rod","quad_uranium_rod"):assert d+"recipe/"+id+".json" not in names
 v=read(d+"recipe/silicon_smelting.json");assert v["ingredient"]=="minecraft:quartz" and v["result"]=="obsidiannetwork:silicon"
 ref=read(a+"models/block/network_time_controller_0.json");model=read(a+"models/block/"+name+".json")
 assert ref["elements"]==model["elements"]
 assert {k:v for k,v in ref["textures"].items() if k!="north"}=={k:v for k,v in model["textures"].items() if k!="north"}
 with Image.open(io.BytesIO(z.read(a+"textures/block/"+name+"_front.png"))) as im:assert im.size==(32,32)
 for cls,tokens in (("fabricator/FuelRodFabricatorBE",("URANIUM_INGOT","URANIUM_ROD","V179_DUAL_ROD","V179_QUAD_ROD","activeSpeed","progress","duration","cost","shrink","SnapshotJournal")),("fabricator/FuelRodFabricatorCapabilities",("registerBlockEntity",)),("fabricator/FuelRodFabricatorMenu",("quickMoveStack","addDataSlots")),("client/FuelRodFabricatorScreen",("RegisterMenuScreensEvent",)),("compat/jei/V40FabricatorJeiPlugin",("registerRecipes","registerRecipeCatalysts"))):
  data=z.read(j+cls+".class")
  for token in tokens:assert token.encode() in data,(cls,token)
 print("V40_FUEL_FABRICATOR_SILICON_CABLES_FINAL_JAR_PASS")
