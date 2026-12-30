#!/usr/bin/env python3
"""Final v18 resource and native-code contracts, in addition to real GameTests."""
import json,sys,zipfile,io
from PIL import Image
with zipfile.ZipFile(sys.argv[1]) as z:
 a="assets/obsidiannetwork/";d="data/obsidiannetwork/";j="dev/obsidiannetwork/"
 def data(p):return json.loads(z.read(p))
 def image(p):
  with Image.open(io.BytesIO(z.read(p))) as im:return im.convert("RGBA")
 for ident in ("network_mob_chamber","mob_cell","mob_chamber_looting_upgrade","mob_chamber_beheading_upgrade","mob_chamber_spawn_egg_upgrade"):
  assert data(d+"recipe/"+ident+".json")["result"]["id"]=="obsidiannetwork:"+ident
  assert a+"items/"+ident+".json" in z.namelist()
  for lang in ("en_us","de_de"):
   assert ("block." if ident=="network_mob_chamber" else "item.")+"obsidiannetwork."+ident in data(a+"lang/"+lang+".json")
 model=data(a+"models/block/network_mob_chamber.json")
 controller=data(a+"models/block/network_time_controller_0.json")
 assert model["elements"]==controller["elements"] and len(model["elements"])==5
 for face in ("south","east","west","up","down","trim"):
  assert model["textures"][face]==controller["textures"][face]
 assert model["textures"]["north"]=="obsidiannetwork:block/network_mob_chamber_front"
 assert image(a+"textures/block/network_mob_chamber_front.png").size==(32,32)
 assert data(a+"models/item/network_mob_chamber.json")["parent"]=="obsidiannetwork:block/network_mob_chamber"
 assert data(a+"models/item/network_mob_chamber.json")["display"]["gui"]["rotation"]==[30,225,0]
 assert image(a+"textures/item/mob_cell.png").size==(64,64)
 for name in ("mob_chamber_looting_upgrade","mob_chamber_beheading_upgrade","mob_chamber_spawn_egg_upgrade"):
  assert image(a+"textures/item/"+name+".png").size==(32,32)
 loot=data(d+"loot_table/blocks/network_mob_chamber.json")
 entry=loot["pools"][0]["entries"][0]
 assert entry["name"]=="obsidiannetwork:network_mob_chamber"
 assert {op["source"] for op in entry["functions"][0]["ops"]}=={"chamberXp","chamberEnergy"}
 for cls,tokens in (
 ("mobchamber/MobCellItem",(b"xsx_mob_type",b"MAX_STACK_SIZE",b"discard",b"mayModify",b"capture",b"getFreeSlot")),
 ("mobchamber/MobCellCaptureEvents",(b"setCanceled",b"capture")),
 ("mobchamber/MobChamberLoot",(b"getLootTable",b"getRandomItems",b"LOOTING",b"LAST_DAMAGE_PLAYER",b"getExperienceReward",b"head",b"attempt",b"MIN_SUCCESS_CHANCE",b"MAX_SUCCESS_CHANCE",b"SPAWN_EGG_CHANCE",b"spawnsEntity")),
 ("mobchamber/MobChamberBE",(b"commitPending",b"chamberPendingItems",b"chamberXp",b"openRoot",b"commit",b"restorePortable",b"preRemoveSideEffects",b"budget",b"outputHasRoom",b"SPAWN_EGG")),
 ("mobchamber/MobChamberMenu",(b"quickMoveStack",b"stillValid")),
 ("mobchamber/MobChamberMenu$2",(b"mayPlace",b"mayPickup",b"accepts",b"getMaxStackSize")),
 ("mobchamber/MobChamberCapabilities",(b"BLOCK",b"fluids",b"items",b"energy")),
 ("mobchamber/MobChamberUpgrade",(b"Looting III",b"5% chance",b"Max installed: 1")),
 ("mobchamber/MobChamberSpawnEggUpgrade",(b"5% chance",b"Max installed: 1")),
 ("client/MobChamberScreen",(b"Output",b"Speed",b"Looting",b"Heads",b"Redstone",b"Eggs",b"Success: 5-30%")),
 ):
  raw=z.read(j+cls+".class")
  for token in tokens:assert token in raw,(cls,token)
 # Production simulation must not spawn, tick or damage actual entities.
 sim=z.read(j+"mobchamber/MobChamberLoot.class")
 for forbidden in (b"addFreshEntity",b"finalizeSpawn",b"hurtServer",b"dropAllDeathLoot"):
  assert forbidden not in sim,forbidden
 recipe=data(d+"recipe/mob_chamber_beheading_upgrade.json")
 assert recipe["key"]["S"]=="minecraft:diamond_block"
 assert sum(row.count("S") for row in recipe["pattern"])==2
 assert "minecraft:skeleton_skull" not in recipe["key"].values()
 assert d+"tags/entity_type/mob_chamber_blacklist.json" not in z.namelist()
 print("V179_V18_MOB_CHAMBER_FINAL_JAR_ASSETS_PORTS_UPGRADES_PASS")
