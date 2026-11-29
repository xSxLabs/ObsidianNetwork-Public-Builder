#!/usr/bin/env python3
"""v25 regression: verify every targeted model and generated class."""
import json,sys,zipfile,runpy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
g=runpy.run_path(str(root/"features/v178/apply-v178-v25-opaque-models.py"))
def validate(read):
 for name,(count,faces,removed) in g["EXPECTED"].items():
  d=json.loads(read("assets/obsidiannetwork/models/"+name+".json"))
  assert len(d["elements"])==count,name
  assert all(e["faces"] for e in d["elements"]),name
  assert sum(len(e["faces"]) for e in d["elements"])==faces-removed,name
 print("V25_ALL_18_TARGET_MODELS_402_FACE_REDUCTION_PASS")
p=Path(sys.argv[1])
if p.is_file():
 with zipfile.ZipFile(p) as z:
  validate(z.read)
  for cls,markers in (
   ("PowerArmorFirstPersonArms",("V25_ARM_TEXTURES",)),
   ("V178TerrainMap",("V25_RING_OFFSETS","v25Dimension","v25ComputeOffset")),
   ("V178ClaimsClient",("v25Dimension",)),
   ("V178MiniRaster",("v25Dimension",))):
   data=z.read("dev/obsidiannetwork/client/"+cls+".class")
   for m in markers:assert m.encode() in data,(cls,m)
else:validate(lambda n:(p/n).read_bytes())
