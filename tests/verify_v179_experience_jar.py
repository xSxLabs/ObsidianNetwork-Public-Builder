#!/usr/bin/env python3
import json,sys,zipfile
from PIL import Image
import io
with zipfile.ZipFile(sys.argv[1]) as z:
 a="assets/obsidiannetwork/";j="dev/obsidiannetwork/"
 for name in ("experience_cell","experience_terminal"):
  assert a+"items/"+name+".json" in z.namelist()
  r=json.loads(z.read("data/obsidiannetwork/recipe/"+name+".json"))
  assert r["result"]["id"]=="obsidiannetwork:"+name
  for loc in ("en_us","de_de"):
   lang=json.loads(z.read(a+"lang/"+loc+".json"))
   assert lang[("item" if name=="experience_cell" else "block")+".obsidiannetwork."+name]
 for path in ("textures/item/experience_cell.png","textures/block/experience_terminal_front.png"):
  with Image.open(io.BytesIO(z.read(a+path))) as img:assert img.width>0 and img.height>0
 for cls,tokens in (
  ("experience/ExperienceCellItem",(b"xsx_experience_points",b"getLongOr",b"putLong",b"Capacity: 1,000,000 levels",b"withPoints")),
  ("experience/ExperienceMath",(b"pointsAt",b"levelAt",b"CELL_CAPACITY")),
  ("experience/ExperienceTerminalMenu",(b"xsxCellTerminalNetwork",b"xsxCellTerminalDrives",b"xsxExperienceShells",b"mayModify",b"openRoot",b"commit",b"setExperienceLevels",b"setExperiencePoints",b"broadcastChanges",b"clickMenuButton")),
  ("blockentity/StorageDriveBlockEntity",(b"ExperienceCellItem",b"xsxExperienceRevision",b"xsxExperienceShells")),
  ("blockentity/StorageDriveBlockEntity$1",(b"ExperienceCellItem",b"xsxExperienceRevision")),
  ("menu/DriveMenu",(b"ExperienceCellItem",)),
  ("menu/DriveMenu$1",(b"ExperienceCellItem",)),
  ("menu/DriveMenu$DriveContainer",(b"ExperienceCellItem",b"xsxExperienceRevision")),
  ("client/ExperienceTerminalScreen",(b"Store Experience (XP)",b"Retrieve Experience (XP)",b"All",b"handleInventoryButtonClick")),
 ):
  data=z.read(j+cls+".class")
  for token in tokens:assert token in data,(cls,token)
 assert b"getTicker" not in z.read(j+"experience/ExperienceTerminalBlock.class")
 print("V179_EXPERIENCE_V16_PHYSICAL_DRIVES_64BIT_XP_ONLY_FINAL_JAR_PASS")
