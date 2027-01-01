#!/usr/bin/env python3
import sys,zipfile,json
with zipfile.ZipFile(sys.argv[1]) as z:
 p="dev/obsidiannetwork/compat/jei/V41HandbookJeiPlugin"
 main=z.read(p+".class")
 for marker in (b"addItemStackInfo",b"appendHoverText",b"registerInformation",b"keySet",b"registerRecipeCatalysts",b"luminous_painting",b"network_villager_trades",b"mob_chamber_examples",b"MobChamberLoot",b"FluidCellItem",b"V39PoweredDevice",b"Registry ID: ",b"Network Nuclear Engineer"):
  assert marker in main,marker
 for suffix in ("Painting","Trades","MobExamples","TradeSpec","PaintRow","TradeRow","MobRow"):
  assert p+"$"+suffix+".class" in z.namelist(),suffix
 assert len([n for n in z.namelist() if n.startswith("data/obsidiannetwork/villager_trade/") and n.endswith(".json")])==30
 root="data/obsidiannetwork/villager_trade/"
 for profession,old,new,price in (
  ("network_engineer","network_copy_paster","standalone_autocrafter",36),
  ("network_nuclear_engineer","quad_uranium_rod","network_fuel_rod_fabricator",28),
 ):
  expert=json.loads(z.read(root+profession+"/level_4/offer_1.json"))
  master=json.loads(z.read(root+profession+"/level_5/offer_2.json"))
  assert expert["gives"]=={"id":"obsidiannetwork:"+old,"count":1}
  assert master["gives"]=={"id":"obsidiannetwork:"+new,"count":1}
  assert master["wants"]=={"id":"minecraft:emerald","count":price}
  assert master["max_uses"]==2 and master["xp"]==20
  assert ("obsidiannetwork:"+new).encode() in main
  assert "assets/obsidiannetwork/items/"+new+".json" in z.namelist()
 print("V43_UNIQUE_MASTER_TRADES_JEI_AND_JAR_PASS")
 for name in ("V179RefineryJeiPlugin","V40FabricatorJeiPlugin","ObsidianNetworkJeiPlugin"):
  assert "dev/obsidiannetwork/compat/jei/"+name+".class" in z.namelist()
 print("V41_JEI_HANDBOOK_NATIVE_PAINTING_TRADES_MOB_EXAMPLES_FINAL_JAR_PASS")
