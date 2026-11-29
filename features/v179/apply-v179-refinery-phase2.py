#!/usr/bin/env python3
"""Refinery phase 2: bounded idle work, output backpressure, low-poly baked assets.
No tick-time renderer, particle emitter, world scan, or global machine list."""
import os,json,random,math
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
def edit(rel,old,new):
 p=J/rel;s=p.read_text("utf8")
 assert s.count(old)==1,("V179_PHASE2_ANCHOR",rel,old[:120],s.count(old))
 p.write_text(s.replace(old,new,1),"utf8")
be="refinery/V179OreRefineryBE.java"
edit(be,"private int energy,progress,redstone,active=-1;",
"""private int energy,progress,redstone,active=-1;
 // Transient hints only: persisted inventory remains authoritative.
 private int inputMask;
 private boolean inputDirty=true,outputBlocked;
 private long nextInputProbe;
 private void inventoryChanged(int i){
  if(i<9){
   if(stacks[i].isEmpty())inputMask&=~(1<<i);else inputMask|=1<<i;
   inputDirty=true;
  }else if(i<18)outputBlocked=false;
 }
 private void rebuildInventoryHints(){
  inputMask=0;inputDirty=true;outputBlocked=false;nextInputProbe=0;
  for(int i=0;i<9;i++)inventoryChanged(i);
 }
 // A cheap read-only preflight; real mutation is still atomic below.
 private boolean hasOutputRoom(ItemStack dust){
  int remaining=2;
  for(int i=9;i<18;i++){
   ItemStack s=stacks[i];
   if(s.isEmpty())return true;
   if(ItemStack.isSameItemSameComponents(s,dust))remaining-=Math.max(0,s.getMaxStackSize()-s.getCount());
   if(remaining<=0)return true;
  }
  return false;
 }""")
edit(be,"stacks[index]=stack;setChanged();","stacks[index]=stack;inventoryChanged(index);setChanged();")
edit(be,"@Override protected void onRootCommit(ItemStack old){setChanged();}",
"@Override protected void onRootCommit(ItemStack old){inventoryChanged(index);setChanged();}")
edit(be,"if(!(level instanceof ServerLevel world)||be.energy<ENERGY_COST||!be.enabled(world,p))return;",
"""if(!(level instanceof ServerLevel world)||be.energy<ENERGY_COST)return;
  // Empty powered machines perform no recipe, redstone or output scan.
  if(be.inputMask==0){be.reset();return;}
  if(!be.enabled(world,p))return;""")
edit(be,"if(world.getGameTime()%5L!=0L)return;\n   for(int i=0;i<9;i++){",
"""long now=world.getGameTime();
   if(!be.inputDirty&&now<be.nextInputProbe)return;
   be.inputDirty=false;
   // Retry invalid inputs after datapack changes; stagger across positions.
   be.nextInputProbe=now+80L+((p.getX()*31+p.getZ()*17+p.getY())&31);
   for(int i=0;i<9;i++){""")
edit(be,"if(be.active<0)return;\n  }\n  if(be.progress<BASE_TICKS){",
"""if(be.active<0)return;
  }
  // On a full output, wait for an actual inventory mutation instead of
  // opening a failed transaction and querying the recipe manager every 5 ticks.
  if(be.outputBlocked)return;
  if(be.progress<BASE_TICKS){""")
edit(be,"if(world.getGameTime()%5L!=0L)return;\n  if(V179RefineryMaterials.raw",
"""ItemStack resultStack=new ItemStack(be.activeMaterial.dust().get());
  if(!be.hasOutputRoom(resultStack)){be.outputBlocked=true;return;}
  if(V179RefineryMaterials.raw""")
edit(be,"ItemResource dust=ItemResource.of(new ItemStack(be.activeMaterial.dust().get()));","ItemResource dust=ItemResource.of(resultStack);")
edit(be,"active=-1;activeMaterial=null;progress=0;setChanged();",
"active=-1;activeMaterial=null;progress=0;inputDirty=true;outputBlocked=false;setChanged();")
edit(be,"else progress=Math.max(0,Math.min(BASE_TICKS,in.getIntOr(\"refineryProgress\",0)));",
"else progress=Math.max(0,Math.min(BASE_TICKS,in.getIntOr(\"refineryProgress\",0)));\n  rebuildInventoryHints();")
edit(be,"if(!out.isEmpty())setChanged();return out;","if(!out.isEmpty()){inventoryChanged(i);setChanged();}return out;")
edit(be,"stacks[i]=ItemStack.EMPTY;setChanged();return out;","stacks[i]=ItemStack.EMPTY;inventoryChanged(i);setChanged();return out;")
edit(be,"stacks[i]=stack.copy();setChanged();","stacks[i]=stack.copy();inventoryChanged(i);setChanged();")
edit(be,"Arrays.fill(stacks,ItemStack.EMPTY);reset();setChanged();","Arrays.fill(stacks,ItemStack.EMPTY);rebuildInventoryHints();reset();setChanged();")
# All 24 dusts retain original IDs, color palette and 16px resolution;
# shaped granular texture rather than a flat polygon, with unique silhouettes.
def dust_images():
 paths=sorted((R/"textures/item").glob("refined_*_dust.png"))
 assert len(paths)==24,len(paths)
 for p in paths:
  old=Image.open(p).convert("RGBA")
  rgb=old.getpixel((8,10))[:3]
  rng=random.Random(p.stem)
  im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
  tops=[12,10,9,8,7,6,5,6,7,8,9,11]
  tops=[max(4,min(12,y+rng.choice((-1,0,0,1)))) for y in tops]
  def shade(v):return tuple(max(0,min(255,c+v)) for c in rgb)+(255,)
  for k,top in enumerate(tops):
   x=k+2
   for y in range(top,14):
    if (x in (2,13) and y>=13) or (x in (2,13) and y==top and rng.randrange(2)==0):continue
    light=20-(y-top)*5+(7-x)*2+rng.choice((-18,-9,0,9,18))
    if y==13:light-=25
    if y==top:light+=22
    d.point((x,y),fill=shade(light))
  for x,y in ((1,12),(14,12),(3,14),(11,14)):
   d.point((x,y),fill=shade(rng.randrange(-25,15)))
  assert im.getchannel("A").getbbox() is not None
  im.save(p)
def model():
 tex=R/"textures/block"
 for face in ("side","top","front"):
  im=Image.new("RGBA",(32,32),(40,35,53,255));d=ImageDraw.Draw(im)
  d.rectangle((0,0,31,31),outline=(23,21,34,255))
  d.rectangle((1,1,30,30),outline=(123,92,165,255),width=2)
  d.rectangle((4,4,27,27),fill=(56,49,70,255),outline=(77,66,96,255))
  for x,y in ((2,2),(28,2),(2,28),(28,28)):
   d.rectangle((x,y,x+1,y+1),fill=(174,166,195,255))
  if face=="front":
   d.rectangle((5,5,26,26),fill=(15,23,31,255),outline=(92,107,125,255))
   for x in (11,21):
    d.ellipse((x-5,8,x+5,18),fill=(81,94,112,255),outline=(167,181,199,255))
    for a in range(0,360,60):
     xx=x+round(math.cos(math.radians(a))*4);yy=13+round(math.sin(math.radians(a))*4)
     d.rectangle((xx-1,yy-1,xx+1,yy+1),fill=(133,146,163,255))
    d.rectangle((x-1,12,x+1,14),fill=(33,43,56,255))
   d.rectangle((7,22,24,24),fill=(30,45,57,255),outline=(86,104,123,255))
   d.line((8,23,18,23),fill=(89,194,211,255))
  else:
   for y in (8,12,16,20,24):
    d.rectangle((6,y,25,y+1),fill=(28,27,40,255))
    d.line((7,y,24,y),fill=(110,81,149,255))
  im.save(tex/("ore_refinery_"+face+".png"))
 # Recessed front face, four narrow frame pieces. Exactly 5 cuboids,
 # no alpha blending, no block-entity renderer, no per-frame animation.
 names=("north","south","east","west","up","down")
 def part(lo,hi,fs,front=False):
  x,y,z=lo;X,Y,Z=hi
  uv={"north":[16-X,16-Y,16-x,16-y],"south":[x,16-Y,X,16-y],
      "west":[z,16-Y,Z,16-y],"east":[16-Z,16-Y,16-z,16-y],
      "up":[x,z,X,Z],"down":[x,16-Z,X,16-z]}
  faces={}
  for f in fs:
   t="#front" if front and f=="north" else "#top" if f=="up" else "#side"
   faces[f]={"texture":t,"uv":uv[f]}
   axis,coord={"north":(2,0),"south":(2,16),"east":(0,16),"west":(0,0),"up":(1,16),"down":(1,0)}[f]
   if (lo if f in ("north","west","down") else hi)[axis]==coord:faces[f]["cullface"]=f
  return {"from":lo,"to":hi,"faces":faces}
 elements=[part([0,0,2],[16,16,16],names,True),
           part([0,0,0],[16,2,2],("north","east","west","down","up")),
           part([0,14,0],[16,16,2],("north","east","west","down","up")),
           part([0,2,0],[2,14,2],("north","west","east")),
           part([14,2,0],[16,14,2],("north","west","east"))]
 data={"parent":"minecraft:block/block","textures":{f:"obsidiannetwork:block/ore_refinery_"+f for f in ("side","top","front")},
       "elements":elements}
 data["textures"]["particle"]=data["textures"]["side"]
 (R/"models/block/ore_refinery.json").write_text(json.dumps(data,indent=2)+"\n","utf8")
dust_images();model()
print("V179_REFINERY_IDLE_MASK_OUTPUT_BACKPRESSURE_24_DUSTS_22_BAKED_FACES_PASS")
