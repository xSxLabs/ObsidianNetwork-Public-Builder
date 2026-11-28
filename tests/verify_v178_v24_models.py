#!/usr/bin/env python3
"""Validate every mod model's geometry and local texture references, source or JAR."""
import json,sys,zipfile
from pathlib import Path
BASE="assets/obsidiannetwork/"
def validate(names,read):
 names=set(names);paths=sorted(p for p in names if p.startswith(BASE+"models/") and p.endswith(".json"))
 models={p:json.loads(read(p)) for p in paths}
 def inherited(p,seen=None):
  if seen is None:seen=set()
  assert p not in seen,("model parent cycle",p)
  d=models[p];parent=d.get("parent","")
  t={}
  if parent.startswith("obsidiannetwork:"):
   target=BASE+"models/"+parent.split(":",1)[1]+".json"
   assert target in models,(p,target)
   t=inherited(target,seen|{p})
  return {**t,**d.get("textures",{})}
 faces=0
 for p,d in models.items():
  if not d.get("elements"):continue
  textures=inherited(p)
  for e in d["elements"]:
   assert e.get("faces"),("empty faces",p)
   for f in e["faces"].values():
    faces+=1;ref=f["texture"];seen=set()
    while isinstance(ref,str) and ref.startswith("#"):
     assert ref not in seen and ref[1:] in textures,(p,ref)
     seen.add(ref);ref=textures[ref[1:]]
    if isinstance(ref,dict):ref=ref.get("sprite")
    assert isinstance(ref,str) and ref,(p,ref)
    if ref.startswith("obsidiannetwork:"):
     tex=BASE+"textures/"+ref.split(":",1)[1]+".png"
     assert tex in names,(p,tex)
 for tool,count,maximum in (("multitool",518,2808),("hammer",110,659)):
  m=models[BASE+"models/item/"+tool+".json"];assert len(m["elements"])==count,tool
  assert sum(len(e["faces"]) for e in m["elements"])<=maximum,tool
 assert len(models)>=590
 print("V24_ALL_MODELS_VALID",len(models),"faces",faces)
def main(p):
 if p.is_file():
  with zipfile.ZipFile(p) as z:
   validate(z.namelist(),z.read)
   for cls,markers in (
    ("client/V178MiniRaster",("V24_PREVIOUS_PIXELS","V24_TINT")),
    ("client/V178TerrainMap$Atlas",("v24Pixels",)),
    ("client/V178JarvisHud",("v24ScanFlags","v24ScanWorld")),
    ("client/V176BackpackWornRenderer",("v24CuriosFind",))):
    data=z.read("dev/obsidiannetwork/"+cls+".class")
    for marker in markers:assert marker.encode() in data,(cls,marker)
 else:
  validate([f.relative_to(p).as_posix() for f in p.rglob("*") if f.is_file()],lambda n:(p/n).read_bytes())
if __name__=="__main__":main(Path(sys.argv[1]))
