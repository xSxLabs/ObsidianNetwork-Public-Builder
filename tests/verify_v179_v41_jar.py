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
 for name in ("V179RefineryJeiPlugin","V40FabricatorJeiPlugin","ObsidianNetworkJeiPlugin"):
  assert "dev/obsidiannetwork/compat/jei/"+name+".class" in z.namelist()
 print("V41_JEI_HANDBOOK_NATIVE_PAINTING_TRADES_MOB_EXAMPLES_FINAL_JAR_PASS")
