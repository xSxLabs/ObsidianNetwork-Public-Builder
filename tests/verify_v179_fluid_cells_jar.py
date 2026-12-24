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
 print("V179_V17_FLUID_CELLS_LIQUID_XP_LEVEL_DISPLAY_FINAL_JAR_PASS")
