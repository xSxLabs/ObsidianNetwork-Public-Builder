#!/usr/bin/env python3
import sys,zipfile,json,io
from PIL import Image
with zipfile.ZipFile(sys.argv[1]) as z:
 names=set(z.namelist());a="assets/obsidiannetwork/";d="data/obsidiannetwork/";j="dev/obsidiannetwork/"
 data=z.read(j+"village/V42VillagerEggs.class")
 for token in (b"VillagerData",b"VillagerDataFinalized",b"Xp",b"TypedEntityData",b"ENTITY_DATA",b"SpawnEggItem"):assert token in data,token
 main=z.read(j+"ObsidianNetwork.class")
 jei=z.read(j+"compat/jei/V41HandbookJeiPlugin.class")
 textures=set()
 for name,label in (("network_technician","Network Technician"),("network_engineer","Network Engineer"),("network_nuclear_engineer","Network Nuclear Engineer")):
  egg=name+"_spawn_egg";assert egg.encode() in main and egg.encode() in jei
  assert d+"recipe/"+egg+".json" not in names
  for lang in ("en_us","de_de"):assert json.loads(z.read(a+"lang/"+lang+".json"))["item.obsidiannetwork."+egg]==label+" Spawn Egg"
  assert json.loads(z.read(a+"items/"+egg+".json"))["model"]["model"]=="obsidiannetwork:item/"+egg
  assert json.loads(z.read(a+"models/item/"+egg+".json"))["textures"]["layer0"]=="minecraft:item/villager_spawn_egg"
  assert json.loads(z.read(a+"items/"+egg+".json"))["model"]["tints"][0]["type"]=="minecraft:constant"
  with Image.open(io.BytesIO(z.read(a+"textures/item/"+egg+".png"))) as im:
   assert im.size==(16,16) and im.convert("RGBA").getchannel("A").getextrema()==(0,255)
   textures.add(im.tobytes())
 assert len(textures)==3
 print("V42_THREE_NATIVE_PROFESSION_SPAWN_EGGS_FINAL_JAR_PASS")
