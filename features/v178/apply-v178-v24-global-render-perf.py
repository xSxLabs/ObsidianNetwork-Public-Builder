#!/usr/bin/env python3
"""v24: conservative whole-mod client render hotpaths. No simulation changes."""
import json, os, re, math
from pathlib import Path
from PIL import Image
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
A=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
def edit(rel,old,new):
 p=J/rel;s=p.read_text("utf-8")
 # Generated Java differs in indentation across earlier injectors. Match
 # exact non-whitespace text and require a unique anchor, never a fuzzy edit.
 if s.count(old)==1:
  s=s.replace(old,new,1)
 else:
  pattern=re.compile(r"\s+".join(re.escape(part) for part in re.split(r"\s+",old.strip())))
  matches=list(pattern.finditer(s))
  assert len(matches)==1,("V24_SOURCE_DRIFT",rel,old[:100],len(matches))
  m=matches[0];s=s[:m.start()]+new+s[m.end():]
 p.write_text(s,"utf-8")

# NativeImage writes and GPU uploads only when the exact displayed pixels
# differ. All positional, claim, zoom and revision metadata still advances.
mini="client/V178MiniRaster.java"
edit(mini,"private static final int SIDE=19*16,UNKNOWN=0xff1c2530;",
 """private static final int SIDE=19*16,UNKNOWN=0xff1c2530;
 private static final int[] V24_PREVIOUS_PIXELS=new int[SIDE*SIDE];
 private static final boolean[] V24_X_BORDER=new boolean[SIDE];
 private static final int[][] V24_TINT=v24BuildTint();
 private static int[][] v24BuildTint(){
  int[][] lut=new int[6][768];
  for(int owner=1;owner<=3;owner++)for(int edge=0;edge<=1;edge++){
   int tint=owner==1?0x79b4ff:owner==2?0x6acaf2:0x7e94d5;
   int alpha=edge==1?175:78;
   int[] table=lut[(owner-1)*2+edge];
   for(int c=0;c<256;c++){
    table[c]=((c*(255-alpha)+((tint>>16)&255)*alpha)/255)<<16;
    table[256+c]=((c*(255-alpha)+((tint>>8)&255)*alpha)/255)<<8;
    table[512+c]=(c*(255-alpha)+(tint&255)*alpha)/255;
   }
  }
  return lut;
 }""")
edit(mini,"boolean[] b1883XBorder=new boolean[SIDE];",
 """boolean[] b1883XBorder=V24_X_BORDER;
   final boolean v24Fresh=!valid;
   boolean v24Changed=v24Fresh;""")
edit(mini,"img.setPixel(px,py,color);",
 """int v24Index=maskRow+px;
     if(v24Fresh||V24_PREVIOUS_PIXELS[v24Index]!=color){
      V24_PREVIOUS_PIXELS[v24Index]=color;
      img.setPixel(px,py,color);v24Changed=true;
     }""")
edit(mini,"texture.upload();","if(v24Changed)texture.upload();")
edit(mini,"""int tint=switch(owner){
    case 1->0x79b4ff;case 2->0x6acaf2;default->0x7e94d5;
   };
   // Subtle transparent fill; clear readable 1px equivalent chunk rims.
   int alpha=edge?175:78;
   int rr=(((color>>16)&255)*(255-alpha)+((tint>>16)&255)*alpha)/255;
   int gg=(((color>>8)&255)*(255-alpha)+((tint>>8)&255)*alpha)/255;
   int bb=((color&255)*(255-alpha)+(tint&255)*alpha)/255;
   return 0xff000000|(rr<<16)|(gg<<8)|bb;""",
 """int[] table=V24_TINT[(owner-1)*2+(edge?1:0)];
   return 0xff000000|table[(color>>16)&255]|table[256+((color>>8)&255)]|table[512+(color&255)];""")

terrain="client/V178TerrainMap.java"
edit(terrain,"final int diameter,side;","final int diameter,side;\n  int[] v24Pixels;")
edit(terrain,"cx=Integer.MIN_VALUE;revision=Integer.MIN_VALUE;",
 "v24Pixels=null;cx=Integer.MIN_VALUE;revision=Integer.MIN_VALUE;")
edit(terrain,"var img=texture.getPixels();\n   if(img==null)return;",
 """var img=texture.getPixels();
   if(img==null)return;
   final boolean v24Fresh=v24Pixels==null;
   if(v24Fresh)v24Pixels=new int[side*side];
   boolean v24Changed=v24Fresh;""")
edit(terrain,"img.setPixel(xx,yy,color);",
 """int v24Index=yy*side+xx;
     if(v24Fresh||v24Pixels[v24Index]!=color){
      v24Pixels[v24Index]=color;
      img.setPixel(xx,yy,color);v24Changed=true;
     }""")
edit(terrain,"texture.upload();","if(v24Changed)texture.upload();")

# JARVIS: skip the nearby entity query entirely if no enabled HUD feature
# consumes it. Keep exact distance, scan interval, colors, marker cap and
# player/hostile semantics. A changed settings mask or world invalidates scan.
hud="client/V178JarvisHud.java"
edit(hud,"private static final int SCAN_PERIOD=10;",
 """private static final int SCAN_PERIOD=10;
 private static int v24ScanFlags=-1,v24ScanRadius=-1;
 private static java.lang.ref.WeakReference<net.minecraft.world.level.Level> v24ScanWorld=
     new java.lang.ref.WeakReference<>(null);""")
edit(hud,"long tick=p.level().getGameTime();",
 """long tick=p.level().getGameTime();
  boolean radar=on("hud_radar"), hostileMarkers=radar&&on("hud_hostiles");
  boolean playerMarkers=radar&&on("hud_players");
  boolean wantHostiles=hostileMarkers||on("hud_distance")||on("hud_warnings");
  int flags=(hostileMarkers?1:0)|(playerMarkers?2:0)|(wantHostiles?4:0)
     |(on("hud_energy")?8:0)|(on("hud_integrity")?16:0)|(on("hud_health")?32:0);
  int wantedRadius=V177JarvisSettings.radius;""")
edit(hud,"&&p.level().dimension()==scanDimension",
 """&&p.level().dimension()==scanDimension&&v24ScanWorld.get()==p.level()
      &&flags==v24ScanFlags&&wantedRadius==v24ScanRadius""")
edit(hud,"scanDimension=p.level().dimension();",
 """scanDimension=p.level().dimension();
  v24ScanWorld=new java.lang.ref.WeakReference<>(p.level());
  v24ScanFlags=flags;v24ScanRadius=wantedRadius;""")
edit(hud,"final int radius=V177JarvisSettings.radius;","final int radius=wantedRadius;")
edit(hud,"ArrayList<Dot> found=new ArrayList<>(24);",
 """ArrayList<Dot> found=(hostileMarkers||playerMarkers)?new ArrayList<>(24):null;""")
edit(hud,"for(Entity entity:p.level().getEntities(p,p.getBoundingBox().inflate(radius),\n           e->e instanceof Monster||e instanceof Player)){",
 """if(wantHostiles||playerMarkers)
  for(Entity entity:p.level().getEntities(p,p.getBoundingBox().inflate(radius),
           e->(wantHostiles&&e instanceof Monster)||(playerMarkers&&e instanceof Player))){""")
edit(hud,'if((hostile&&on("hud_hostiles"))||(!hostile&&on("hud_players"))){',
 "if(found!=null&&((hostile&&hostileMarkers)||(!hostile&&playerMarkers))){")
edit(hud,"dots=List.copyOf(found);","dots=found==null?List.of():List.copyOf(found);")

# Optional Curios bridge: resolve the method once instead of reflective class
# and method discovery for each visible player every frame; read inventory live.
bag="client/V176BackpackWornRenderer.java"
edit(bag,"private V176BackpackWornRenderer(){}",
 """private V176BackpackWornRenderer(){}
 private static java.lang.reflect.Method v24CuriosFind;
 private static boolean v24CuriosResolved;""")
edit(bag,'''var cls=Class.forName("dev.obsidiannetwork.client.V176BackpackWornCurios");
     Object item=cls.getMethod("find",LivingEntity.class).invoke(null,player);''',
 '''if(!v24CuriosResolved){
      v24CuriosResolved=true;
      var cls=Class.forName("dev.obsidiannetwork.client.V176BackpackWornCurios");
      v24CuriosFind=cls.getMethod("find",LivingEntity.class);
     }
     if(v24CuriosFind==null)return ItemStack.EMPTY;
     Object item=v24CuriosFind.invoke(null,player);''')

# Immutable enum arrays shared only by enhanced for loops. Never expose or
# mutate cached arrays. All six faces still processed in their original order.
direction_loop=re.compile(r"(\bfor\s*\(\s*(?:var|(?:net\.minecraft\.core\.)?Direction)\s+\w+\s*:\s*)(?:net\.minecraft\.core\.)?Direction\.values\(\)")
total=0
for rel in ("client/EnergyCableInputRenderer.java","client/render/CableFacadeRenderer.java",
 "client/render/ConduitBundleRenderer.java","client/NetworkVisionClient.java",
 "client/V173WorldGhostRenderer.java"):
 p=J/rel;s=p.read_text("utf-8")
 s,count=direction_loop.subn(lambda m:m.group(1)+"V24_RENDER_DIRECTIONS",s)
 if count:
  cls=re.search(r"\bclass\s+"+re.escape(p.stem)+r"\b[^{]*\{",s)
  assert cls,rel
  s=s[:cls.end()]+"\n private static final net.minecraft.core.Direction[] V24_RENDER_DIRECTIONS=net.minecraft.core.Direction.values();\n"+s[cls.end():]
  p.write_text(s,"utf-8");total+=count
  print("V24_DIRECTION_LOOP",rel,count)
assert total>=3,("V24_RENDER_LOOP_COUNT",total)

# Model pruning for the two costliest held tools. Only remove a face if its
# entire rectangle touches the opposite opaque face(s) of another cuboid,
# exactly at the same plane. No tolerance, no rotations, no outer-face or UV
# rewriting, no block model changes. Preserve at least one face per element.
DIR={"north":(2,-1,0,1),"south":(2,1,0,1),"west":(0,-1,1,2),
     "east":(0,1,1,2),"down":(1,-1,0,2),"up":(1,1,0,2)}
OPPOSITE={"north":"south","south":"north","west":"east","east":"west","down":"up","up":"down"}
def covered(e,face,es,opaque):
 axis,sign,u,v=DIR[face]
 plane=e["from" if sign<0 else "to"][axis]
 x0,y0=e["from"][u],e["from"][v];x1,y1=e["to"][u],e["to"][v]
 if x1<=x0 or y1<=y0:return False
 rects=[]
 for o in es:
  if o is e:continue
  low,high=o["from"],o["to"]
  if (low[axis] if sign>0 else high[axis])!=plane:continue
  if high[axis]<=low[axis] or not opaque[id(o)].get(OPPOSITE[face],False):continue
  a,b,c,d=max(x0,low[u]),min(x1,high[u]),max(y0,low[v]),min(y1,high[v])
  if a<b and c<d:rects.append((a,b,c,d))
 if not rects:return False
 xs=sorted({x0,x1}|{x for rect in rects for x in rect[:2]})
 ys=sorted({y0,y1}|{y for rect in rects for y in rect[2:]})
 return all(any(l<=(a+b)/2<=h and s<=(c+d)/2<=t for l,h,s,t in rects)
            for a,b in zip(xs,xs[1:]) for c,d in zip(ys,ys[1:]))
def prune(name,minimum):
 p=A/"models/item"/(name+".json")
 d=json.loads(p.read_text("utf-8"));es=d["elements"]
 assert all("rotation" not in e and e["faces"] for e in es),name
 images={};opaque={}
 for e in es:
  opaque[id(e)]={}
  for f,info in e["faces"].items():
   ref=d["textures"][info["texture"][1:]]
   assert ref.startswith("obsidiannetwork:"),ref
   path=ref.split(":",1)[1]
   if path not in images:
    with Image.open(A/"textures"/(path+".png")) as img:
     images[path]=img.convert("RGBA").getchannel("A")
   im=images[path];uv=info.get("uv")
   # Conservative two-texel guard around each explicit atlas UV rectangle.
   if im.getextrema()==(255,255):ok=True
   elif uv:
    a,b,c,g=uv;w,h=im.size
    box=(max(0,math.floor(min(a,c)*w/16)-2),max(0,math.floor(min(b,g)*h/16)-2),
         min(w,math.ceil(max(a,c)*w/16)+2),min(h,math.ceil(max(b,g)*h/16)+2))
    ok=im.crop(box).getextrema()==(255,255)
   else:ok=False
   opaque[id(e)][f]=ok
 before=sum(len(e["faces"]) for e in es)
 plans=[]
 for e in es:
  hidden=[f for f in e["faces"] if opaque[id(e)][f] and covered(e,f,es,opaque)]
  plans.append(hidden[:len(e["faces"])-1])
 for e,hidden in zip(es,plans):
  for f in hidden:del e["faces"][f]
  assert e["faces"]
 after=sum(len(e["faces"]) for e in es)
 assert before-after>=minimum,(name,before,after)
 p.write_text(json.dumps(d,ensure_ascii=False,separators=(",",":"))+"\n","utf-8")
 print("V24_HIDDEN_TOOL_FACES",name,before,after,"saved",before-after)
prune("multitool",300)
prune("hammer",1)
print("V24_GLOBAL_RENDER_EXACT_PIXEL_AND_MODEL_PASS")
