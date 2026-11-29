#!/usr/bin/env python3
"""Verify original Template Creator/Manager model geometry and sprite chains.

Run against reconstructed resources and the final distributable jar.
"""
import json,sys,zipfile
from pathlib import Path
NAMES=("template_creator","template_manager")
FACES={"north","south","west","east","up","down"}
ROOT="assets/obsidiannetwork/"
def validate(read):
 def obj(path):return json.loads(read(ROOT+path))
 def texture(model,ref):
  seen=set()
  while ref.startswith("#"):
   assert ref not in seen,("cyclic texture",ref)
   seen.add(ref)
   ref=model["textures"][ref[1:]]
   assert isinstance(ref,str),("invalid sprite",ref)
  namespace,path=ref.split(":",1)
  assert namespace=="obsidiannetwork",ref
  assert read("assets/"+namespace+"/textures/"+path+".png").startswith(b"\x89PNG\r\n\x1a\n"),ref
 for name in NAMES:
  states=obj("blockstates/"+name+".json")["variants"]
  assert len(states)==8,(name,states)
  for connected in ("false","true"):
   stem=name+("_connected" if connected=="true" else "")
   for facing in ("north","east","south","west"):
    assert states["connected="+connected+",facing="+facing]["model"]=="obsidiannetwork:block/"+stem
   model=obj("models/block/"+stem+".json")
   assert len(model["elements"])==12,(stem,len(model["elements"]))
   for el in model["elements"]:
    assert el["faces"],("empty model element",stem,el)
    assert set(el["faces"])<=FACES
    for face in el["faces"].values():
     assert isinstance(face["texture"],str),face
     texture(model,face["texture"])
   texture(model,"#particle")
  item=obj("items/"+name+".json")
  assert item["model"]["model"]=="obsidiannetwork:item/"+name
  model=obj("models/item/"+name+".json")
  if model.get("parent")=="obsidiannetwork:block/"+name:
   # V179 v2: inventory inherits the exact disconnected world model.
   # The inherited geometry and all face/particle textures were validated above.
   assert "elements" not in model and not model.get("textures"),(name,model)
  else:
   assert model.get("parent")=="minecraft:item/generated",(name,model)
   texture(model,"#layer0")
 print("V23_TEMPLATE_CREATOR_MANAGER_ALL_8_STATES_EACH_MODELS_TEXTURES_PASS")
if __name__=="__main__":
 p=Path(sys.argv[1])
 if p.is_file():
  with zipfile.ZipFile(p) as z:validate(z.read)
 else:validate(lambda rel:(p/rel).read_bytes())
