#!/usr/bin/env python3
"""Single expensive 2M item storage cell crafting recipe; keep all other tiers."""
import json,os
from pathlib import Path
R=Path(os.environ["V1_RESOURCE_ROOT"])
base=R/"data/obsidiannetwork"
target="obsidiannetwork:storage_cell_2m"
canonical=base/"recipe/storage_cell_2m.json"
def output(doc):
 value=doc.get("result")
 return value.get("id",value.get("item")) if isinstance(value,dict) else value
def recipes():
 for directory in ("recipe","recipes"):
  for path in sorted((base/directory).rglob("*.json")):
   yield path,json.loads(path.read_text("utf8"))
original=json.loads(canonical.read_text("utf8"))
assert output(original)==target,("2M recipe output",original)
assert original["type"] in ("minecraft:crafting_shaped","minecraft:crafting_shapeless")
result={"type":"minecraft:crafting_shaped","category":"misc",
        "pattern":["DCD","NSN","DCD"],
        "key":{"D":"minecraft:diamond_block","N":"minecraft:netherite_block",
               "C":"obsidiannetwork:storage_cell_1m","S":"minecraft:nether_star"},
        "result":{"id":target,"count":1}}
assert sum(row.count("C") for row in result["pattern"])==2
assert sum(row.count("D") for row in result["pattern"])==4
assert sum(row.count("N") for row in result["pattern"])==2
assert sum(row.count("S") for row in result["pattern"])==1
for path,doc in list(recipes()):
 if path!=canonical and output(doc)==target and doc.get("type") in ("minecraft:crafting_shaped","minecraft:crafting_shapeless"):
  path.unlink()
  print("Removed alternate 2M crafting recipe",path)
canonical.write_text(json.dumps(result,indent=2)+"\n","utf8")
matches=[p for p,d in recipes() if output(d)==target and d.get("type") in ("minecraft:crafting_shaped","minecraft:crafting_shapeless")]
assert matches==[canonical],matches
assert json.loads(canonical.read_text("utf8"))==result
print("V33_2M_CELL_SINGLE_ENDGAME_CRAFT_2X1M_4_DIAMOND_2_NETHERITE_1_STAR_PASS")
