#!/usr/bin/env python3
"""Visual-only v15 revision: reuse the actual Network machine family and multitool palette."""
import os,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
A=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
T=A/"textures";M=A/"models"
N="obsidiannetwork:"
MON=T/"block/storage_monitor_front.png"
SIDE=T/"block/ore_refinery_side.png"
TOP=T/"block/ore_refinery_top.png"
# Direct reuse of the actual shipped textures, not an approximation of the style.
def read(p):
 with Image.open(p) as im:return im.convert("RGBA")
def save(im,p):im.save(p)
def model(p):return json.loads(p.read_text("utf8"))
def put(p,v):p.write_text(json.dumps(v,indent=2)+"\n","utf8")
refs=[MON,SIDE,TOP,T/"item/multitool_3d.png"]
original={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in refs}
monitor=read(MON);side=read(SIDE);top=read(TOP)
assert monitor.size==side.size==top.size==(32,32)
# Palette directly matched to the monitor, refinery and multitool.
D="#171522";BODY="#282335";MID="#383146";BEVEL="#7b5ca5";BOLT="#aea6c3"
SCREEN="#08121d";STEEL="#425c70";CYAN="#8bdbe8";ICE="#c5f3f7";BLUE="#487f99"
PURPLE="#b12dff";VIOLET="#e27aff";CORE="#ffbaff";WARM="#ffce75"
def line(d,xy,color,w=1):d.line(xy,fill=color,width=w)
def rect(d,xy,color):d.rectangle(xy,fill=color)
def sun(d,x,y,r):
 d.ellipse((x-r,y-r,x+r,y+r),fill=WARM)
 d.ellipse((x-r+1,y-r+1,x+r-1,y+r-1),fill="#ffe8a5")
 for dx,dy in ((0,-1),(0,1),(-1,0),(1,0)):
  line(d,(x+dx*(r+2),y+dy*(r+2),x+dx*(r+4),y+dy*(r+4)),WARM,2)
 for dx,dy in ((-1,-1),(1,-1),(-1,1),(1,1)):
  line(d,(x+dx*(r+1),y+dy*(r+1),x+dx*(r+2),y+dy*(r+2)),WARM)
def moon(d,x,y):
 d.ellipse((x-6,y-6,x+6,y+6),fill="#b5d6ed")
 d.ellipse((x-1,y-8,x+8,y+2),fill=SCREEN)
 d.point((x+6,y-5),fill=ICE);line(d,(x+4,y-5,x+8,y-5),ICE);line(d,(x+6,y-7,x+6,y-3),ICE)
 d.point((x+8,y+3),fill=ICE)
def cloud(d):
 d.rectangle((7,13,24,18),fill=BLUE)
 d.ellipse((7,11,15,18),fill="#96bfce")
 d.ellipse((12,8,21,18),fill="#b9dbe4")
 d.ellipse((19,12,24,18),fill="#96bfce")
 rect(d,(9,15,23,17),"#b9dbe4")
 line(d,(9,18,23,18),BLUE)
def meter(d,mode,count):
 # Thin status band inside the monitor only; preserves the existing frame.
 rect(d,(7,25,24,26),"#182b3a")
 for i in range(count):
  x=8+i*4
  rect(d,(x,25,x+2,26),CYAN if i==mode else STEEL)
def blank_display():
 im=monitor.copy();d=ImageDraw.Draw(im)
 rect(d,(7,7,24,24),SCREEN)
 line(d,(7,7,24,7),"#234050")
 return im,d
for name,count in (("network_weather_controller",3),("network_time_controller",4)):
 # All casing faces share the actual refinery trim, metal and corner bolts.
 save(side.copy(),T/"block"/(name+"_side.png"))
 save(top.copy(),T/"block"/(name+"_top.png"))
 back=side.copy();d=ImageDraw.Draw(back)
 rect(d,(7,7,24,24),BODY);rect(d,(10,10,21,21),D)
 d.rectangle((10,10,21,21),outline=STEEL,width=1)
 rect(d,(12,12,19,19),SCREEN)
 rect(d,(13,13,14,18),CYAN);rect(d,(17,13,18,18),BEVEL)
 line(d,(8,23,23,23),BEVEL)
 save(back,T/"block"/(name+"_back.png"))
 for i in range(count):
  im,d=blank_display()
  if "weather" in name:
   if i==0:sun(d,15,16,4)
   else:
    cloud(d)
    if i==1:
     for x in (11,16,21):line(d,(x,20,x-2,23),CYAN,2)
    else:
     d.polygon([(16,16),(21,16),(18,19),(21,19),(14,24),(16,20),(13,20)],fill=WARM)
  else:
   if i==0:
    sun(d,15,14,4);line(d,(8,22,23,22),BLUE,2)
   elif i==1:
    sun(d,15,16,5)
   elif i==2:
    moon(d,15,15);line(d,(8,23,23,23),BLUE)
   else:
    moon(d,15,16)
    d.point((8,8),fill=ICE);d.point((23,22),fill=ICE)
  meter(d,i,count);save(im,T/"block"/(name+"_"+str(i)+".png"))
  # Keep facing/mode blockstates and all actual cube geometry exactly as before.
  bm=model(M/"block"/(name+"_"+str(i)+".json"))
  assert bm["parent"]=="minecraft:block/cube" and bm["textures"]["north"]==N+"block/"+name+"_"+str(i)

def tex(name,suffix,base,hi,lo,stripes=False):
 # Small crisp edge highlights with the original mod's palette.
 im=Image.new("RGBA",(32,32),base);d=ImageDraw.Draw(im)
 rect(d,(0,0,31,2),hi);rect(d,(0,3,1,29),hi)
 rect(d,(30,3,31,31),lo);rect(d,(0,30,29,31),lo)
 if stripes:
  for y in (7,15,23):rect(d,(3,y,28,y+1),lo)
 save(im,T/"item"/(name+"_"+suffix+".png"))
def cube(lo,hi,material,faces=None):
 return {"from":lo,"to":hi,"faces":{f:{"uv":[0,0,16,16],"texture":"#"+(faces or {}).get(f,material)} for f in ("north","south","east","west","up","down")}}
def isocube(d,x,y,color):
 # High-contrast matching block icon; deliberately pixel-art, not phone graphics.
 d.polygon([(x,y-3),(x+4,y-1),(x,y+1),(x-4,y-1)],fill=ICE if color==CYAN else VIOLET)
 d.polygon([(x-4,y-1),(x,y+1),(x,y+6),(x-4,y+4)],fill=BLUE if color==CYAN else BEVEL)
 d.polygon([(x,y+1),(x+4,y-1),(x+4,y+4),(x,y+6)],fill=color)
def arrow(d,x1,x2,y,color):
 line(d,(x1,y,x2,y),color,2)
 sign=1 if x2>x1 else -1
 d.polygon([(x2,y),(x2-sign*3,y-2),(x2-sign*3,y+2)],fill=color)
for name in ("network_exchanger","network_copy_paster"):
 p=M/"item"/(name+".json");obj=model(p)
 # Rugged, portable Network terminal: front panel is an actual monitor face.
 # Remove phone camera, rounded consumer UI, and thin floating glass plates.
 im,d=blank_display()
 if name=="network_exchanger":
  isocube(d,11,11,PURPLE);isocube(d,20,19,CYAN)
  arrow(d,17,23,10,ICE);arrow(d,15,8,22,ICE)
 else:
  rect(d,(8,9,18,18),BEVEL)
  d.rectangle((9,10,17,17),outline=VIOLET,width=1)
  rect(d,(13,14,23,23),SCREEN)
  d.rectangle((13,14,23,23),outline=CYAN,width=2)
  line(d,(16,18,20,18),ICE);line(d,(18,16,18,20),ICE)
 meter(d,0 if name=="network_exchanger" else 1,2)
 save(im,T/"item"/(name+"_front.png"))
 back=side.copy();d=ImageDraw.Draw(back)
 rect(d,(8,8,23,23),BODY);rect(d,(10,10,21,21),D)
 d.polygon([(16,10),(21,15),(16,20),(11,15)],outline=BEVEL,width=2)
 rect(d,(15,14,17,16),CYAN if name=="network_exchanger" else VIOLET)
 line(d,(9,23,22,23),STEEL,2)
 save(back,T/"item"/(name+"_back.png"))
 tex(name,"body",BODY,MID,D,True)
 tex(name,"metal",BEVEL,BOLT,"#423453")
 tex(name,"edge",PURPLE,VIOLET,"#591c81")
 # Native baked model: broad machine face, chamfer-like shoulders,
 # protective upper/lower rails, side control key, no camera bump.
 obj["elements"]=[
  cube([3.85,1.4,6.9],[12.15,14.6,9.1],"body",{"north":"back","south":"front"}),
  cube([4.25,.75,7.15],[11.75,1.4,8.85],"metal"),
  cube([4.25,14.6,7.15],[11.75,15.25,8.85],"metal"),
  cube([3.45,2.15,7.25],[3.85,13.85,8.75],"metal"),
  cube([12.15,2.15,7.25],[12.55,13.85,8.75],"metal"),
  cube([12.55,9.5,7.5],[12.75,11.5,8.5],"edge"),
  cube([3.25,5,7.5],[3.45,6.8,8.5],"edge")]
 obj["display"]["gui"]={"rotation":[9,22,-8],"scale":[1.05,1.05,1.05]}
 obj["display"]["firstperson_righthand"]["rotation"]=[0,-18,0]
 obj["display"]["firstperson_lefthand"]["rotation"]=[0,18,0]
 put(p,obj)
# Slim, visibly mechanical precision wand. Dark multitool body, a narrow
# continuous violet energy rail, small emitter jaws and grip, no bulky head.
name="network_building_wand";p=M/"item"/(name+".json");obj=model(p)
tex(name,"body","#201e2d","#403d51","#100e19")
tex(name,"metal","#403d51","#726986","#201e2d")
tex(name,"grip","#201e2d","#403d51","#100e19",True)
tex(name,"edge",PURPLE,VIOLET,"#591c81")
tex(name,"core",VIOLET,CORE,PURPLE)
obj["elements"]=[
 cube([7.25,0,7.25],[8.75,.6,8.75],"metal"),
 cube([7.35,.6,7.35],[8.65,7.35,8.65],"body"),
 cube([7.1,1,7.1],[8.9,1.4,8.9],"edge"),
 *[cube([7.2,y,7.2],[8.8,y+.48,8.8],"grip") for y in (2,3.1,4.2,5.3,6.4)],
 cube([7,7.35,7],[9,7.85,9],"metal"),
 cube([7.1,7.85,7.1],[8.9,8.2,8.9],"edge"),
 cube([7.25,8.2,7.25],[8.75,13.45,8.75],"body"),
 cube([7.55,8.45,8.75],[8.45,13.1,8.91],"core"),
 cube([7.55,8.45,7.09],[8.45,13.1,7.25],"edge"),
 cube([6.9,12.95,7.1],[9.1,13.45,8.9],"metal"),
 cube([6.65,13.45,7.25],[7.35,15.25,8.75],"metal"),
 cube([8.65,13.45,7.25],[9.35,15.25,8.75],"metal"),
 cube([6.8,15.25,7.4],[7.35,15.75,8.6],"edge"),
 cube([8.65,15.25,7.4],[9.2,15.75,8.6],"edge"),
 cube([7.6,13.45,7.6],[8.4,15.8,8.4],"core"),
 cube([7.8,15.8,7.8],[8.2,16,8.2],"edge")]
obj["display"]["gui"]={"rotation":[12,22,-42],"scale":[1.12,1.12,1.12]}
put(p,obj)
# Confirm bounded geometry, no missing textures, exact casing reuse and
# original family resources untouched.
for name in ("network_building_wand","network_exchanger","network_copy_paster"):
 obj=model(M/"item"/(name+".json"))
 assert len(obj["elements"])<=(24 if name.endswith("wand") else 7)
 for e in obj["elements"]:
  assert all(0<=lo<hi<=16 for lo,hi in zip(e["from"],e["to"]))
 for loc in obj["textures"].values():assert (T/(loc.split(":")[1]+".png")).is_file()
for name in ("network_weather_controller","network_time_controller"):
 assert read(T/"block"/(name+"_side.png")).tobytes()==side.tobytes()
 assert read(T/"block"/(name+"_top.png")).tobytes()==top.tobytes()
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==digest for p,digest in original.items())
print("V179_FIVE_DEVICES_ACTUAL_NETWORK_TEXTURE_FAMILY_STATIC_MODELS_PASS")
