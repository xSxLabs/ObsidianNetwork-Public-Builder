#!/usr/bin/env python3
"""v15 visual-only: distinct precision time/weather instruments and slim tools."""
import os,json,math,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
A=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
T=A/"textures"; M=A/"models"; N="obsidiannetwork:"
def load(p):return json.loads(p.read_text("utf8"))
def put(p,v):p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def save(im,kind,name):im.save(T/kind/(name+".png"))
def rect(d,b,c):d.rectangle(b,fill=c)
def line(d,b,c,w=1):d.line(b,fill=c,width=w)
D="#15121f"; DARK="#211b2e"; MID="#342b45"; EDGE="#654c92"; HI="#a188cf"; LIP="#46335e"
GLASS="#0b1824"; SHADOW="#0a0e17"; STEEL="#718297"; WHITE="#dcebf1"
TEAL="#79d9df"; BLUE="#54b4ed"; GOLD="#ffd46e"; VIOLET="#c689ff"
faces=("north","south","east","west","up","down")
names=("network_time_controller","network_weather_controller","network_exchanger","network_copy_paster","network_building_wand")
# Protect unrelated resources, recipes and item registrations: this overlay
# reads/writes only the models and textures belonging to the five devices.
protected=[A/"blockstates"/(n+".json") for n in names[:2]]+[A/"items"/(n+".json") for n in names]
hashes={p:hashlib.sha256(p.read_bytes()).digest() for p in protected}

def chassis(accent):
 im=Image.new("RGBA",(32,32),D);d=ImageDraw.Draw(im)
 rect(d,(1,1,30,30),MID)
 rect(d,(1,1,30,2),HI);rect(d,(1,3,2,29),EDGE)
 rect(d,(3,29,30,30),LIP);rect(d,(29,3,30,28),LIP)
 rect(d,(3,3,28,28),DARK)
 for x,y in ((3,3),(27,3),(3,27),(27,27)):
  rect(d,(x,y,x+1,y+1),STEEL);d.point((x+1,y+1),D)
 return im,d
def panel(d,box,accent):
 x,y,X,Y=box
 rect(d,box,SHADOW);d.rectangle((x+1,y+1,X-1,Y-1),outline=STEEL)
 rect(d,(x+2,y+2,X-2,Y-2),GLASS)
 line(d,(x+2,y+2,X-2,y+2),accent)
def polar(cx,cy,r,h):
 a=math.pi*h/6
 return (round(cx+r*math.sin(a)),round(cy-r*math.cos(a)))
def clock(d,h,accent):
 cx,cy=15,14
 d.ellipse((4,3,26,25),fill=SHADOW)
 d.ellipse((5,4,25,24),fill=EDGE)
 d.ellipse((6,5,24,23),fill="#a998cc")
 d.ellipse((7,6,23,22),fill="#131827")
 for tick in range(12):
  c=WHITE if tick%3==0 else STEEL
  line(d,(*polar(cx,cy,7 if tick%3==0 else 8,tick),*polar(cx,cy,8,tick)),c)
 # Clock face is always a clock, including daylight settings.
 line(d,(cx,cy,*polar(cx,cy,6,h)),GOLD,2)
 line(d,(cx,cy,cx,cy-8),WHITE)
 rect(d,(cx-1,cy-1,cx+1,cy+1),accent)
def sun(d,x,y):
 d.ellipse((x-3,y-3,x+3,y+3),fill=GOLD)
 for dx,dy in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(-1,-1),(1,-1),(-1,1)):
  line(d,(x+4*dx,y+4*dy,x+5*dx,y+5*dy),GOLD)
def weather(d):
 # Permanent combined atmospheric pictogram: sun behind cloud, rain and lightning.
 # Clear mode still looks like a weather station rather than a second time block.
 sun(d,10,11)
 d.ellipse((12,11,20,19),fill="#8eb5c8")
 d.ellipse((17,8,25,18),fill=WHITE)
 d.ellipse((22,12,28,19),fill="#adcbd8")
 rect(d,(13,15,27,19),"#b6d2df");line(d,(13,19,27,19),"#547f99")
 for x in (12,16,20):line(d,(x,21,x-2,24),BLUE,2)
 d.polygon([(25,20),(28,20),(25,23),(27,23),(22,27),(23,24),(21,24)],fill=GOLD)
def indicators(d,mode,count,accent,y=27):
 for i in range(count):
  x=6+i*(20//count)
  rect(d,(x,y,x+3,y+1),accent if i==mode else "#4b465c")
  if i==mode:line(d,(x,y,x+3,y),WHITE)
def instrument_top(is_time,accent):
 im,d=chassis(accent)
 if is_time:
  # Metal timing coil: concentric segmented rings and central shaft.
  d.ellipse((5,5,26,26),fill=SHADOW,outline=STEEL,width=2)
  d.ellipse((8,8,23,23),fill=MID,outline=accent,width=2)
  d.ellipse((11,11,20,20),fill=D,outline=STEEL)
  for i in range(8):
   h=i*1.5;line(d,(*polar(15.5,15.5,10,h),*polar(15.5,15.5,12,h)),HI,2)
  rect(d,(14,14,17,17),accent)
 else:
  # Weather sensor array: distinct crossed intake and four sensing cells.
  rect(d,(6,6,25,25),SHADOW)
  for x,y in ((7,7),(17,7),(7,17),(17,17)):
   rect(d,(x,y,x+7,y+7),STEEL);rect(d,(x+1,y+1,x+6,y+6),GLASS)
   for k in (2,4,6):line(d,(x+k,y+1,x+k,y+6),accent)
  rect(d,(15,6,16,25),EDGE);rect(d,(6,15,25,16),EDGE)
 return im
def instrument_side(is_time,accent):
 im,d=chassis(accent)
 rect(d,(6,6,25,25),SHADOW)
 if is_time:
  for x in (8,14,20):
   rect(d,(x,8,x+3,23),EDGE)
   line(d,(x+1,9,x+1,22),HI)
   rect(d,(x,17,x+3,19),accent)
  line(d,(7,6,24,6),STEEL);line(d,(7,25,24,25),STEEL)
 else:
  for y in (8,12,16,20):
   rect(d,(8,y,23,y+2),STEEL)
   line(d,(8,y+2,23,y+2),D)
   line(d,(10,y,15,y),accent)
  rect(d,(8,24,10,25),accent);rect(d,(12,24,23,25),EDGE)
 return im
def instrument_back(accent):
 im,d=chassis(accent);panel(d,(6,6,25,25),accent)
 for x in (9,18):
  rect(d,(x,10,x+5,17),STEEL);rect(d,(x+1,11,x+4,16),SHADOW)
  line(d,(x+2,13,x+3,13),accent)
 for x in (9,13,17,21):rect(d,(x,21,x+1,22),accent)
 return im

def block_piece(lo,hi,shown,outer):
 # Omitted internal faces. Auto UV uses block coordinates so the continuous
 # casing on the exterior does not stretch across thin border strips.
 return {"from":lo,"to":hi,"faces":{f:dict({"texture":"#"+tex},**({"cullface":f} if f in outer else {})) for f,tex in shown.items()}}
def recessed_model(obj,name,i):
 obj["parent"]="minecraft:block/block"
 obj["textures"]["trim"]=N+"block/"+name+"_trim"
 # Five baked cuboids, all inside the standard full-block collision volume.
 # Face plane at z=0.75; the frame is at z=0. No dynamic renderer.
 obj["elements"]=[
  block_piece([0,0,.75],[16,16,16],{f:f for f in faces},set(faces)-{"north"}),
  block_piece([0,0,0],[1,16,.75],{"north":"north","west":"west","up":"up","down":"down","east":"trim"},{"north","west","up","down"}),
  block_piece([15,0,0],[16,16,.75],{"north":"north","east":"east","up":"up","down":"down","west":"trim"},{"north","east","up","down"}),
  block_piece([1,0,0],[15,1,.75],{"north":"north","down":"down","up":"trim"},{"north","down"}),
  block_piece([1,15,0],[15,16,.75],{"north":"north","up":"up","down":"trim"},{"north","up"})]
 return obj
for name in names[:2]:
 is_time="time" in name;accent=VIOLET if is_time else TEAL;count=4 if is_time else 3
 save(instrument_top(is_time,accent),"block",name+"_top")
 save(instrument_side(is_time,accent),"block",name+"_side")
 save(instrument_back(accent),"block",name+"_back")
 trim=Image.new("RGBA",(32,32),LIP);dt=ImageDraw.Draw(trim);line(dt,(0,0,31,0),HI)
 save(trim,"block",name+"_trim")
 for i in range(count):
  im,d=chassis(accent)
  if is_time:
   clock(d,(6,12,6,12)[i],accent)
   # Distinguish day/night even at matching twelve-hour dial positions.
   rect(d,(5,26,26,28),SHADOW)
   indicators(d,i,count,GOLD if i<2 else VIOLET)
   rect(d,(27,11,28,18),GOLD if i<2 else "#889cff")
  else:
   panel(d,(4,4,28,28),accent);weather(d)
   # Mode-specific colored strip, permanent combined weather icon.
   rect(d,(5,5,7,25),(GOLD,BLUE,VIOLET)[i])
   indicators(d,i,count,(GOLD,BLUE,VIOLET)[i])
  save(im,"block",name+"_"+str(i))
  p=M/"block"/(name+"_"+str(i)+".json")
  put(p,recessed_model(load(p),name,i))

# Slim 32x64 phone textures (portrait, narrow bezel and technical status bar).
def phone(name,is_copy):
 im=Image.new("RGBA",(32,64),D);d=ImageDraw.Draw(im)
 rect(d,(1,1,30,62),MID);rect(d,(2,2,29,61),SHADOW)
 rect(d,(3,4,28,58),"#0d1d2b")
 line(d,(4,4,27,4),EDGE);line(d,(4,9,27,9),"#3c5370")
 rect(d,(5,6,11,7),TEAL);rect(d,(22,6,26,7),VIOLET)
 for y in (15,22,29,36,43,50):line(d,(5,y,26,y),"#192b3a")
 if is_copy:
  d.rectangle((7,17,21,33),outline=VIOLET,width=2)
  rect(d,(11,25,25,42),"#142c3c");d.rectangle((11,25,25,42),outline=TEAL,width=2)
  line(d,(15,33,21,33),WHITE,2);line(d,(18,30,18,36),WHITE,2)
 else:
  for x,y,col in ((11,22,VIOLET),(20,38,TEAL)):
   d.polygon([(x,y-5),(x+5,y-2),(x,y+1),(x-5,y-2)],fill=WHITE)
   d.polygon([(x-5,y-2),(x,y+1),(x,y+7),(x-5,y+4)],fill=EDGE)
   d.polygon([(x,y+1),(x+5,y-2),(x+5,y+4),(x,y+7)],fill=col)
  line(d,(18,17,24,17),TEAL);d.polygon([(25,17),(21,14),(21,20)],fill=TEAL)
  line(d,(7,45,13,45),VIOLET);d.polygon([(6,45),(10,42),(10,48)],fill=VIOLET)
 for x in (7,14,21):rect(d,(x,53,x+2,54),TEAL if x==14 else STEEL)
 rect(d,(11,60,20,60),STEEL)
 save(im,"item",name+"_front")
 back=Image.new("RGBA",(32,64),DARK);d=ImageDraw.Draw(back)
 rect(d,(1,1,30,62),MID);rect(d,(2,2,29,61),DARK)
 line(d,(2,2,29,2),STEEL);line(d,(2,61,29,61),EDGE)
 d.polygon([(16,24),(22,32),(16,40),(10,32)],outline=EDGE,width=2)
 rect(d,(15,30,17,33),TEAL if not is_copy else VIOLET)
 line(d,(7,54,24,54),LIP)
 save(back,"item",name+"_back")
def tile(name,suffix,base,light,shadow):
 im=Image.new("RGBA",(32,32),base);d=ImageDraw.Draw(im)
 line(d,(0,0,31,0),light);line(d,(0,0,0,31),light)
 line(d,(31,0,31,31),shadow);line(d,(0,31,31,31),shadow)
 save(im,"item",name+"_"+suffix)
def cube(lo,hi,material,over=None):
 return {"from":lo,"to":hi,"faces":{f:{"uv":[0,0,16,16],"texture":"#"+(over or {}).get(f,material)} for f in faces}}
for name in names[2:4]:
 phone(name,name.endswith("paster"))
 tile(name,"body",DARK,MID,D);tile(name,"metal","#443b54",STEEL,D);tile(name,"edge",EDGE,VIOLET,LIP)
 p=M/"item"/(name+".json");obj=load(p)
 # Phone ratio 7.0 : 14.0 : 0.68. One body, two tiny side keys.
 obj["elements"]=[
  cube([4.5,1,7.66],[11.5,15,8.34],"metal",{"north":"back","south":"front"}),
  cube([11.5,10,7.76],[11.62,11.7,8.24],"edge"),
  cube([4.38,9.8,7.78],[4.5,12,8.22],"body")]
 obj["display"]["gui"]={"rotation":[5,13,-9],"scale":[1.1,1.1,1.1]}
 put(p,obj)
name=names[4];p=M/"item"/(name+".json");obj=load(p)
tile(name,"body",DARK,MID,D);tile(name,"metal","#393145",STEEL,D)
tile(name,"grip",D,MID,SHADOW);tile(name,"edge",EDGE,VIOLET,LIP)
tile(name,"core",VIOLET,"#f3c4ff",EDGE)
# Uniform 0.86-wide shaft and 1.04-wide grip. No jaw, bulb or bulky tip.
obj["elements"]=[
 cube([7.57,0,7.57],[8.43,15.1,8.43],"body"),
 cube([7.48,.6,7.48],[8.52,5.7,8.52],"grip"),
 cube([7.5,0,7.5],[8.5,.5,8.5],"metal"),
 cube([7.49,5.7,7.49],[8.51,6.05,8.51],"edge"),
 cube([7.82,6.1,8.43],[8.18,14.85,8.49],"core"),
 cube([7.82,6.1,7.51],[8.18,14.85,7.57],"edge"),
 cube([7.67,15.1,7.67],[8.33,15.65,8.33],"metal"),
 cube([7.76,15.65,7.76],[8.24,16,8.24],"core")]
obj["display"]["gui"]={"rotation":[8,16,-42],"scale":[1.15,1.15,1.15]}
put(p,obj)
for name in names:
 if name in names[:2]:
  count=4 if "time" in name else 3
  for i in range(count):
   obj=load(M/"block"/(name+"_"+str(i)+".json"))
   assert len(obj["elements"])==5
   assert obj["elements"][0]["from"]==[0,0,.75]
   for tex in obj["textures"].values():assert (T/(tex.split(":")[1]+".png")).is_file()
 else:
  obj=load(M/"item"/(name+".json"))
  elems=obj["elements"]
  for e in elems:assert all(0<=a<b<=16 for a,b in zip(e["from"],e["to"]))
  dim=[max(e["to"][i] for e in elems)-min(e["from"][i] for e in elems) for i in range(3)]
  if name.endswith("wand"):assert dim[0]<=1.05 and dim[2]<=1.05 and dim[1]==16
  else:assert dim[2]<=.69 and dim[1]==14 and len(elems)==3
  for tex in obj["textures"].values():assert (T/(tex.split(":")[1]+".png")).is_file()
assert all(hashlib.sha256(p.read_bytes()).digest()==h for p,h in hashes.items())
print("V179_DISTINCT_INSTRUMENTS_RECESSED_BAKED_MODELS_SLIM_PHONE_WAND_PASS")
