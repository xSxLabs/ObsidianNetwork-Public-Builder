#!/usr/bin/env python3
"""v25 exact opaque occlusion; no rotation, UV, texture or element removal."""
import json,math,io,os,copy
from pathlib import Path
from PIL import Image
DIR={'north':(2,-1,0,1),'south':(2,1,0,1),'west':(0,-1,1,2),'east':(0,1,1,2),'down':(1,-1,0,2),'up':(1,1,0,2)}
OPP={'north':'south','south':'north','west':'east','east':'west','down':'up','up':'down'}
def prune(model,read):
 es=model['elements'];images={};opaque={};valid=[]
 for i,e in enumerate(es):
  if 'rotation' in e or not all(e['from'][a]<e['to'][a] for a in range(3)):continue
  valid.append(i);opaque[i]={}
  for f,info in e['faces'].items():
   ref=info['texture'];seen=set()
   while ref.startswith('#'):
    if ref in seen:break
    seen.add(ref);ref=model.get('textures',{}).get(ref[1:],'')
   if not ref.startswith('obsidiannetwork:'):continue
   path=ref.split(':',1)[1]
   if path not in images:
    with Image.open(io.BytesIO(read(path))) as im:images[path]=im.convert('RGBA').getchannel('A')
   im=images[path];uv=info.get('uv')
   if im.getextrema()==(255,255):ok=True
   elif uv:
    a,b,c,d=uv;w,h=im.size
    box=(max(0,math.floor(min(a,c)*w/16)-2),max(0,math.floor(min(b,d)*h/16)-2),
         min(w,math.ceil(max(a,c)*w/16)+2),min(h,math.ceil(max(b,d)*h/16)+2))
    ok=box[0]<box[2] and box[1]<box[3] and im.crop(box).getextrema()==(255,255)
   else:ok=False
   opaque[i][f]=ok and 'cullface' not in info
 plans={}
 for i in valid:
  e=es[i];hidden=[]
  for f,info in e['faces'].items():
   if not opaque[i].get(f):continue
   axis,sign,u,v=DIR[f];plane=e['from' if sign<0 else 'to'][axis]
   x0,x1=e['from'][u],e['to'][u];y0,y1=e['from'][v],e['to'][v]
   rects=[]
   for j in valid:
    if j==i:continue
    o=es[j];lo,hi=o['from'],o['to']
    if sign>0 and not lo[axis]<=plane<hi[axis]:continue
    if sign<0 and not lo[axis]<plane<=hi[axis]:continue
    if not opaque[j].get(OPP[f]):continue
    # Strict overlap is used only with a closed and entirely opaque box.
    if (lo[axis] if sign>0 else hi[axis])!=plane and not all(opaque[j].get(k) for k in DIR):continue
    a,b,c,d=max(x0,lo[u]),min(x1,hi[u]),max(y0,lo[v]),min(y1,hi[v])
    if a<b and c<d:rects.append((a,b,c,d))
   if not rects:continue
   xs=sorted({x0,x1}|{x for r in rects for x in r[:2]})
   ys=sorted({y0,y1}|{y for r in rects for y in r[2:]})
   if all(any(l<=a and b<=h and s<=c and d<=t for l,h,s,t in rects)
          for a,b in zip(xs,xs[1:]) for c,d in zip(ys,ys[1:])):hidden.append(f)
  plans[i]=hidden[:len(e['faces'])-1]
 for i,fs in plans.items():
  for f in fs:del es[i]['faces'][f]
 return sum(map(len,plans.values()))
EXPECTED={"block/wireless_charger":(116,696,83),"item/multitool":(518,2771,97),"item/hammer":(110,656,42)}
for tier in ("basic","improved","advanced","elite","ultimate"):
 for kind,count in (("item",49),("core_on",37),("core_off",37)):
  EXPECTED["block/"+tier+"_energy_cell_"+kind]=(count,count*6,12)
def main():
 a=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
 total=0
 for name,(count,faces,removed) in EXPECTED.items():
  p=a/"models"/(name+".json");d=json.loads(p.read_text("utf8"));before=copy.deepcopy(d)
  assert len(d["elements"])==count and sum(len(e["faces"]) for e in d["elements"])==faces,(name,"v24 baseline drift")
  cut=prune(d,lambda path:(a/"textures"/(path+".png")).read_bytes())
  assert cut==removed,(name,cut,removed)
  assert {k:v for k,v in d.items() if k!="elements"}=={k:v for k,v in before.items() if k!="elements"}
  for old,new in zip(before["elements"],d["elements"]):
   assert new["faces"] and {k:v for k,v in old.items() if k!="faces"}=={k:v for k,v in new.items() if k!="faces"}
   assert all(old["faces"][f]==v for f,v in new["faces"].items())
   if "rotation" in old:assert new==old
  p.write_text(json.dumps(d,ensure_ascii=False,separators=(",",":"))+"\n","utf8")
  total+=cut;print("V25_MODEL",name,faces,faces-cut)
 assert total==402
 print("V25_402_PROVEN_OCCLUDED_FACES_PASS")
if __name__=="__main__":main()
