#!/usr/bin/env python3
"""Verify actual distributed JAR, not merely generated source."""
import sys,zipfile,json,io
from PIL import Image
with zipfile.ZipFile(sys.argv[1]) as z:
 a="assets/obsidiannetwork/";d="data/obsidiannetwork/";j="dev/obsidiannetwork/"
 for cls,markers in (
  ("refinery/V179OreRefineryBE",("inputMask","outputBlocked","hasOutputRoom","refineryEnergy")),
  ("refinery/V179OreRefineryMenu",("addDataSlots","quickMoveStack")),
  ("client/V179OreRefineryScreen",("RegisterMenuScreensEvent","refinery")),
  ("compat/jei/V179RefineryJeiPlugin",("registerRecipes","registerRecipeCatalysts","ore_refining")),
  ("platform/MinecraftAutocraftingService",("V179OreRefineryBE","V179RefineryMaterials")),
  ("client/TemplateCreatorScreen",("REFINING",))):
  data=z.read(j+cls+".class")
  for m in markers:assert m.encode() in data,(cls,m)
 model=json.loads(z.read(a+"models/block/ore_refinery.json"))
 assert len(model["elements"])==5
 assert sum(len(e["faces"]) for e in model["elements"])==22
 for t in set(model["textures"].values()):
  with Image.open(io.BytesIO(z.read(a+"textures/"+t.split(":")[1]+".png"))) as im:
   assert im.size==(32,32) and im.convert("RGBA").getchannel("A").getextrema()==(255,255)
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
 for k in en:
  if k.startswith("gui.obsidiannetwork.refinery.") or k=="block.obsidiannetwork.ore_refinery":assert en[k]==de[k]
 assert not any(n.startswith(j+"build103/") for n in z.namelist())
 print("V179_REFINERY_FINAL_JAR_ASSETS_GUI_JEI_TEMPLATE_PASS")
