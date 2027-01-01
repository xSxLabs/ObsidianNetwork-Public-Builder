#!/usr/bin/env python3
"""Integrate the approved Test 04 item-model/egg/glass asset deltas exactly.
Backpack geometry remains identical, but both unique accents become visible.
No new runtime rendering, textures or animation frames for existing blocks."""
import os,base64,zlib,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
A=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
APPROVED_SHA="a7602adf4f254b9f6f91ddb0b2da8bce336670b290937e52e7dfebb928d"
# Canonical SHA was computed against the user-approved resource pack.
APPROVED_SHA="a7602adf4f254b9f6f91ddb0b2da8bce336670b290937e52a4942e7dfebb928d"
DELTA=json.loads(zlib.decompress(base64.b64decode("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")))
def read(p):return json.loads(p.read_text("utf8"))
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def verify_approved(read_bytes):
 h=hashlib.sha256()
 for rel in sorted(DELTA):
  data=read_bytes(rel)
  if rel.endswith(".json"):data=json.dumps(json.loads(data),sort_keys=True,separators=(",",":")).encode()
  h.update(rel.encode()+b"\0"+data+b"\0")
 assert h.hexdigest()==APPROVED_SHA,(h.hexdigest(),APPROVED_SHA)
# Ten high-contrast accent colors, 24 unique unordered pairs. Avoid nearly
# identical hue variants and merely swapping primary and secondary.
COLORS={"gold":(255,204,38),"white":(236,241,249),"cyan":(28,225,240),
 "red":(239,54,62),"lime":(154,237,39),"violet":(143,80,246),
 "blue":(48,114,245),"orange":(255,132,25),"pink":(250,65,174),
 "green":(30,190,104)}
PAIRS=[("gold","white"),("cyan","red"),("lime","gold"),("violet","cyan"),
 ("orange","blue"),("pink","cyan"),("lime","violet"),("orange","white"),
 ("violet","gold"),("red","blue"),("pink","green"),("cyan","orange"),
 ("blue","lime"),("orange","violet"),("lime","red"),("violet","green"),
 ("green","orange"),("pink","blue"),("blue","white"),("gold","cyan"),
 ("red","green"),("white","violet"),("green","white"),("orange","lime")]
assert len(PAIRS)==len({frozenset(p) for p in PAIRS})==24
def model_geometry(m):
 return [(e["from"],e["to"],e.get("rotation"),sorted(e["faces"])) for e in m["elements"]]
def main():
 assert len(DELTA)==104
 # Apply only approved paths. No block model or other texture in this set.
 for rel,value in DELTA.items():
  p=A/rel
  assert rel.startswith(("items/","models/item/","textures/item/inventory_world/")),rel
  if rel.endswith(".json"):
   old=read(p) if p.exists() else {}
   put(p,{**old,**value})
  else:
   p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(base64.b64decode(value))
 verify_approved(lambda r:(A/r).read_bytes())
 for tier,(primary,secondary) in enumerate(PAIRS,1):
  name="network_backpack_mk"+str(tier)
  tex=A/"textures/block"/(name+".png")
  assert Image.open(tex).size==(32,32)
  # Approved black housing, matching its original 4-quadrant UV layout.
  im=Image.new("RGBA",(32,32),(10,12,17,255));d=ImageDraw.Draw(im)
  d.rectangle((0,0,15,15),fill=(22,24,30,255))
  for x in (1,14):d.line((x,1,x,14),fill=(39,42,51,255))
  for x in range(16,32):
   for y in range(32):
    col=COLORS[primary if y<16 else secondary]
    shade=((x*3+y*5)%7)-3
    im.putpixel((x,y),tuple(max(0,min(255,int(v*.86)+shade)) for v in col)+(255,))
  im.save(tex)
  model=A/"models/block"/(name+".json");m=read(model);before=model_geometry(m)
  assert len(m["elements"])==29,(name,len(m["elements"]))
  # Make the front pouch and both side-pocket trims visibly secondary.
  # Their existing quads change UV only. Top band and main rails stay primary.
  for i in (6,7,13,14):
   for face in m["elements"][i]["faces"].values():
    assert face["texture"]=="#accent"
    face["texture"]="#glow";face["uv"]=[8,8,16,16]
  assert model_geometry(m)==before
  put(model,m)
 print("V44_APPROVED_TEST04_104_ASSETS_24_DISTINCT_VISIBLE_BACKPACK_PAIRS_PASS")
if __name__=="__main__":main()
