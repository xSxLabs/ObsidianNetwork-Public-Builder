#!/usr/bin/env python3
import json,sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
 names=set(z.namelist());a="assets/obsidiannetwork/";j="dev/obsidiannetwork/";d="data/obsidiannetwork/"
 for tier in ("1k","4k","16k","64k","256k","512k","1m","2m","4m"):
  name="fluid_cell_"+tier
  for p in ("items/"+name+".json","models/item/"+name+".json","textures/item/"+name+".png"):assert a+p in names,p
  assert json.loads(z.read(d+"recipe/"+name+".json"))["result"]["id"]=="obsidiannetwork:"+name
 for p in ("items/liquid_experience_bucket.json","models/item/liquid_experience_bucket.json","textures/item/liquid_experience_bucket_liquid.png","textures/block/liquid_experience_still.png","textures/block/liquid_experience_flowing.png","blockstates/liquid_experience.json"):assert a+p in names,p
 for cls,tokens in (
  ("fluidcell/FluidCellItem",(b"xsx_fluid_contents",b"FluidResource",b"validSpecial",b"Fluid types:")),
  ("fluidcell/FluidCellNetwork",(b"xsxCellTerminalDrives",b"openRoot",b"commit",b"xpMove",b"runtimeForDrive",b"ExperienceFluidRates")),
  ("fluidcell/LiquidExperience",(b"liquid_experience",b"canConvertToSource",b"bucket")),
  ("fluidcell/ExperienceFluidRates",(b"xsxlabs-experience-fluids.properties",b"default_mB_per_xp")),
  ("blockentity/StorageDriveBlockEntity",(b"FluidCellItem",b"validSpecial")),
  ("menu/DriveMenu",(b"FluidCellItem",b"validSpecial")),
  ("blockentity/FluidPortBlockEntity",(b"FluidCellNetwork",b"xsxFluidRetry",b"tanksFromPortCable",b"configuredAmount")),
  ("client/ExperienceTerminalScreen",(b"networkLevelAt",b"levels")),
 ):
  data=z.read(j+cls+".class")
  for token in tokens:assert token in data,(cls,token)
 # Check final visual assets after all historic overlays.
 from PIL import Image
 import io
 def image(name):
  with Image.open(io.BytesIO(z.read(a+"textures/item/"+name+".png"))) as im:return im.convert("RGBA")
 colors={
  "1k":(92,151,255),"4k":(79,190,255),"16k":(76,221,214),"64k":(112,224,134),
  "256k":(220,200,80),"512k":(207,90,226),"1m":(232,150,71),"2m":(166,72,255),"4m":(224,101,92)}
 ink=(12,20,25,255)
 # First row of the 5 glyphs (4 pixels wide, 1 px spacing).
 def heading(img,pattern):
  actual="".join("1" if img.getpixel((x,11))==ink else "0" for x in range(20,44))
  assert actual==pattern,actual
 for tier,color in colors.items():
  items=image("storage_cell_"+tier);fluid=image("fluid_cell_"+tier)
  assert items.size==fluid.size==(64,64)
  assert items.getpixel((18,13))[:3]==color
  assert fluid.getpixel((32,44))[:3]==color
  assert fluid.getpixel((18,13))==(64,188,232,255)
  heading(items,"111101111011110100100111")
  heading(fluid,"111101000010010111101110")
 tool=image("equipment_cell_64k")
 heading(tool,"111100110001100100000111")
 assert all(tool.getpixel((x,y))==(14,12,18,255) for x in range(23,44) for y in range(35,52))
 toolmodel=json.loads(z.read(a+"models/item/equipment_cell_64k.json"))
 assert toolmodel["textures"]=={"layer0":"obsidiannetwork:item/equipment_cell_64k"}
 bucket=image("liquid_experience_bucket")
 assert bucket.size==(16,16) and bucket.getpixel((0,0))[3]==0
 import hashlib
 assert hashlib.sha256(bucket.tobytes()).hexdigest()=="ae07a9527cf6304b709052bad95985422e32c898f7811b1d756e87cb80a8c15c"
 assert json.loads(z.read(a+"models/item/liquid_experience_bucket.json"))["textures"]=={"layer0":"obsidiannetwork:item/liquid_experience_bucket"}
 assert image("liquid_experience_bucket_liquid").getbbox() is None
 print("V179_V17_FINAL_CELL_LABELS_TIER_COLORS_TOOL_NO_OVERLAY_BUCKET_PASS")
 print("V179_V17_FLUID_CELLS_LIQUID_XP_LEVEL_DISPLAY_FINAL_JAR_PASS")
