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
  body=m["SHELLS"][p][0]
  assert im.getpixel((0,0))==body+(255,)
  assert im.crop((16,0,32,16)).tobytes()==im.crop((16,16,32,32)).tobytes(),n
  q=im.getpixel((20,4))
  expected=tuple(int(c*.86)+((20*3+4*5)%7)-3 for c in m["COLORS"][s])+(255,)
  assert q==expected,(n,q,expected)
  pairs.add((body,q));colors.add(im.tobytes())
  model=json.loads(z.read(a+"models/block/"+n+".json"))
  assert len(model["elements"])==29
  for k in (6,7,13,14):
   assert all(f["texture"]=="#glow" and f["uv"]==[8,8,16,16] for f in model["elements"][k]["faces"].values())
 assert len(pairs)==len(colors)==24
 for shell in ("black","gray"):
  assert len({q for body,q in pairs if body==m["SHELLS"][shell][0]})==12
 assert all(g-b>=110 for g,b in zip(m["SHELLS"]["gray"][0],m["SHELLS"]["black"][0]))
 print("V45_12_BLACK_12_LIGHT_GRAY_BACKPACKS_SINGLE_ACCENT_FINAL_JAR_PASS")
 assert "dev/obsidiannetwork/item/ArmorTrimCellItem.class" in z.namelist()
 for path,markers in (("core/EquipmentCellStore",(b"xsxIsArmorTrim",b"xsxSelectArmorTrim",b"trim_templates",b"netherite_upgrade_smithing_template")),("core/StorageNetwork",(b"xsxIsArmorTrim",b"xsxArmorTrim")),("item/EquipmentCellItem",(b"ArmorTrimCellItem",b"xsxSelectArmorTrim"))):
  data=z.read(j+path+".class");assert all(t in data for t in markers),path
 recipe=json.loads(z.read("data/obsidiannetwork/recipe/armor_trim_cell.json"))
 assert recipe["result"]=={"id":"obsidiannetwork:armor_trim_cell","count":1}
 assert recipe["key"]["T"]=="#obsidiannetwork:armor_trim_templates"
 tag=json.loads(z.read("data/obsidiannetwork/tags/item/armor_trim_templates.json"))
 assert len([e for e in tag["values"] if e["id"].endswith("_armor_trim_smithing_template")])==18
 assert all("netherite_upgrade" not in e["id"] for e in tag["values"])
 assert "assets/obsidiannetwork/items/armor_trim_cell.json" in z.namelist()
 cfg=json.loads(z.read("obsidiannetwork.mixins.json"))
 for cls in ("V44FacadeInventoryMixin","V44FacadeStateAccessor","V44FacadeLayerAccessor"):
  assert cls in cfg["client"] and cls not in cfg["mixins"]
 facade=z.read(j+"client/V34FacadeItemModels.class")
 for marker in (b"FACADE_BLOCK",b"BlockItem",b"SAMPLES",b"tryParse",b"getValue"):assert marker in facade,marker
 assert b"ModifyBakingResult" not in facade
 mix=z.read(j+"mixin/V44FacadeInventoryMixin.class")
 for marker in (b"appendItemLayers",b"GUI",b"CableFacadeItem",b"TAIL",b"sample",b"setItemTransform",b"xsx$activeLayerCount",b"appendModelIdentityElement"):assert marker in mix,marker
 assert b"cancel" not in mix
 assert b"activeLayerCount" in z.read(j+"mixin/V44FacadeStateAccessor.class")
 assert b"itemTransform" in z.read(j+"mixin/V44FacadeLayerAccessor.class")
 frame=json.loads(z.read(a+"items/cable_facade.json"))
 assert frame["model"]["model"]=="obsidiannetwork:item/cable_facade"
 assert json.loads(z.read(a+"models/item/cable_facade.json"))["textures"]["layer0"]=="obsidiannetwork:item/cable_facade"
 print("V44_FACADE_ORIGINAL_FRAME_NATIVE_INSET_GUI_FINAL_JAR_PASS")
 print("V44_APPROVED_MODELS_BACKPACKS_ARMOR_TRIM_CELL_FINAL_JAR_PASS")
