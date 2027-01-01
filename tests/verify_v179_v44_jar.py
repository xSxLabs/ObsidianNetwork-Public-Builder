#!/usr/bin/env python3
import sys,zipfile,json,io,runpy
from pathlib import Path
from PIL import Image
# Import the exact asset manifest without running its source mutation.
import os
os.environ.setdefault("V1_RESOURCE_ROOT",".")
m=runpy.run_path(str(Path(__file__).resolve().parents[1]/"features/v179/apply-v179-v44-inventory-assets.py"))
with zipfile.ZipFile(sys.argv[1]) as z:
 a="assets/obsidiannetwork/";j="dev/obsidiannetwork/"
 m["verify_approved"](lambda r:z.read(a+r))
 colors=set();pairs=set()
 for i,(p,s) in enumerate(m["PAIRS"],1):
  n="network_backpack_mk"+str(i)
  im=Image.open(io.BytesIO(z.read(a+"textures/block/"+n+".png"))).convert("RGBA")
  assert im.size==(32,32)
  assert im.getpixel((0,0))==(22,24,30,255)
  q=(im.getpixel((20,4)),im.getpixel((20,20)))
  assert q[0]!=q[1];pairs.add(frozenset(q));colors.add(im.tobytes())
  model=json.loads(z.read(a+"models/block/"+n+".json"))
  assert len(model["elements"])==29
  for k in (6,7,13,14):
   assert all(f["texture"]=="#glow" and f["uv"]==[8,8,16,16] for f in model["elements"][k]["faces"].values())
 assert len(pairs)==len(colors)==24
 assert "dev/obsidiannetwork/item/ArmorTrimCellItem.class" in z.namelist()
 for path,markers in (("core/EquipmentCellStore",(b"xsxIsArmorTrim",b"xsxSelectArmorTrim",b"trim_templates",b"netherite_upgrade_smithing_template")),("core/StorageNetwork",(b"xsxIsArmorTrim",b"xsxArmorTrim")),("item/EquipmentCellItem",(b"ArmorTrimCellItem",b"xsxSelectArmorTrim"))):
  data=z.read(j+path+".class");assert all(t in data for t in markers),path
 recipe=json.loads(z.read("data/obsidiannetwork/recipe/armor_trim_cell.json"))
 assert recipe["result"]=={"id":"obsidiannetwork:armor_trim_cell","count":1}
 assert recipe["key"]["T"]=="#minecraft:trim_templates"
 assert "assets/obsidiannetwork/items/armor_trim_cell.json" in z.namelist()
 cfg=json.loads(z.read("obsidiannetwork.mixins.json"))
 assert "V44FacadeInventoryMixin" in cfg["client"] and "V44FacadeInventoryMixin" not in cfg["mixins"]
 facade=z.read(j+"client/V34FacadeItemModels.class")
 for marker in (b"FACADE_BLOCK",b"BlockItem",b"SAMPLES",b"tryParse",b"getValue"):assert marker in facade,marker
 assert b"ModifyBakingResult" not in facade
 mix=z.read(j+"mixin/V44FacadeInventoryMixin.class")
 for marker in (b"appendItemLayers",b"GUI",b"CableFacadeItem",b"cancel",b"sample"):assert marker in mix,marker
 print("V44_FACADE_CAMO_NATIVE_GUI_RESOLVER_FINAL_JAR_PASS")
 print("V44_APPROVED_MODELS_BACKPACKS_ARMOR_TRIM_CELL_FINAL_JAR_PASS")
