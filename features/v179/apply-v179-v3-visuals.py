#!/usr/bin/env python3
"""V3: explicit front-facing 3D items, distinct rods and furnace visuals."""
import os,json,copy
from pathlib import Path
from PIL import Image,ImageDraw
A=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def read(p):return json.loads(p.read_text())
def put(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,indent=2)+"\n")
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
parents={"solid_fuel_generator":"solid_fuel_generator","storage_drive":"storage_drive_0",
 "network_controller":"network_controller","crafting_terminal":"crafting_terminal",
 "autocrafter":"autocrafter","template_creator":"template_creator","template_manager":"template_manager",
 "ore_refinery":"ore_refinery","electric_furnace":"electric_furnace","lava_generator":"lava_generator"}
# Models use the north (-Z) front. Rotate it toward the GUI camera (+Z).
def pose(x,y,z,scale,offset=(0,0,0)):
 return {"rotation":[x,y,z],"translation":list(offset),"scale":[scale]*3}
for name,parent in parents.items():
 assert (A/"models/block"/(parent+".json")).is_file(),parent
 model={"parent":"obsidiannetwork:block/"+parent,"gui_light":"front","display":{
  "gui":pose(12,180,0,.82),
  "firstperson_righthand":pose(8,160,0,.48,(0,2,0)),
  "firstperson_lefthand":pose(8,200,0,.48,(0,2,0)),
  "thirdperson_righthand":pose(65,180,0,.375,(0,2.5,0)),
  "thirdperson_lefthand":pose(65,180,0,.375,(0,2.5,0)),
  "ground":pose(0,0,0,.25,(0,3,0)),
  "fixed":pose(0,180,0,.75)}}
 put(A/"models/item"/(name+".json"),model)
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
# Make separate opaque machine fronts. Preserve existing frame pixels outside the inset.
tex=A/"textures/block/electric_furnace_front.png"
base=Image.open(tex).convert("RGBA")
assert base.size==(32,32)
for lit in (False,True):
 im=base.copy();d=ImageDraw.Draw(im)
 d.rectangle((6,6,25,25),fill=(27,29,37),outline=(105,109,124))
 # Small control panel above a large arched oven opening.
 d.rectangle((8,8,23,10),fill=(49,55,69))
 d.line((9,8,22,8),fill=(113,121,139))
 d.rectangle((10,9,13,9),fill=(93,221,130) if lit else (47,74,63))
 d.rectangle((20,9,22,9),fill=(145,151,164))
 d.polygon([(8,24),(8,16),(10,13),(13,12),(19,12),(22,13),(23,16),(23,24)],fill=(99,104,117))
 d.polygon([(10,22),(10,16),(12,14),(14,13),(18,13),(20,14),(21,16),(21,22)],fill=(12,13,20))
 d.rectangle((10,22,21,23),fill=(61,64,76))
 for y in (19,21):
  d.line((12,y,19,y),fill=(244,102,24) if lit else (50,43,43))
  if lit:d.line((14,y,17,y),fill=(255,207,79))
 d.line((9,24,22,24),fill=(130,136,150))
 im.save(tex.with_name("electric_furnace_front_on.png") if lit else tex)
m=read(A/"models/block/electric_furnace.json")
m["textures"]["front"]="obsidiannetwork:block/electric_furnace_front_on"
put(A/"models/block/electric_furnace_on.json",m)
states={}
for facing,y in (("north",0),("east",90),("south",180),("west",270)):
 for lit in (False,True):
  states["facing="+facing+",lit="+str(lit).lower()]={"model":"obsidiannetwork:block/electric_furnace"+("_on" if lit else "")}
  if y:states["facing="+facing+",lit="+str(lit).lower()]["y"]=y
put(A/"blockstates/electric_furnace.json",{"variants":states})
# The refinery shares the furnace block class; explicitly cover both lit values.
q=A/"blockstates/ore_refinery.json";old=read(q)["variants"]
put(q,{"variants":{k+",lit="+str(lit).lower():v for k,v in old.items() for lit in (False,True)}})
# Three sprites with separated parallel diagonal rods, metal end caps, green fuel cores.
# 32px transparent sprites keep nearest-neighbor pixel-art and do not use animation.
def rods(n):
 im=Image.new("RGBA",(32,32));d=ImageDraw.Draw(im)
 offsets={1:[0],2:[-3,3],4:[-7,-2,3,8]}[n]
 # Shorten the four rods so all caps remain inside the image.
 length=18 if n==1 else 16 if n==2 else 13
 for o in offsets:
  x=16-length//2+o;y=16+length//2+o
  ex=x+length;ey=y-length
  d.line((x,y,ex,ey),fill=(32,54,49),width=5)
  d.line((x,y,ex,ey),fill=(61,156,76),width=3)
  d.line((x+1,y,ex,ey+1),fill=(158,242,117),width=1)
  for cx,cy in ((x,y),(ex,ey)):
   d.polygon([(cx-2,cy),(cx,cy-2),(cx+2,cy),(cx,cy+2)],fill=(116,148,161))
   d.line((cx-1,cy-1,cx+1,cy+1),fill=(226,242,244),width=2)
 assert im.getbbox() and im.getbbox()[0]>0 and im.getbbox()[1]>0 and im.getbbox()[2]<32 and im.getbbox()[3]<32
 return im
for name,n in (("uranium_rod",1),("dual_uranium_rod",2),("quad_uranium_rod",4)):
 rods(n).save(A/"textures/item"/(name+".png"))
 put(A/"models/item"/(name+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+name}})
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
# Only update furnace blockstate when processing starts/stops. No per-frame work,
# scheduled scan, particles, or extra network updates during steady-state operation.
p=J/"refinery/V179OreRefineryBlock.java";s=p.read_text()
s=replace(s,".setValue(FACING,Direction.NORTH));}",".setValue(FACING,Direction.NORTH).setValue(BlockStateProperties.LIT,false));}")
s=replace(s,"{b.add(FACING);}","{b.add(FACING,BlockStateProperties.LIT);}")
p.write_text(s)
p=J/"refinery/V179OreRefineryBE.java";s=p.read_text()
s=replace(s,"if(!(level instanceof ServerLevel world)||be.inputMask==0)return;","if(!(level instanceof ServerLevel world))return;\n  if(be.inputMask==0){be.updateFurnaceLit(world,p,state,false);return;}")
s=replace(s,"if(be.energy<cost||!be.enabled(world,p))return;","if(be.energy<cost||!be.enabled(world,p)){be.updateFurnaceLit(world,p,state,false);return;}")
s=replace(s,"boolean changed=false;","boolean changed=false,working=false;")
s=replace(s,"if(be.progress[i]<BASE_TICKS){be.progress[i]+=work;changed=true;}","if(be.progress[i]<BASE_TICKS){be.progress[i]+=work;changed=true;working=true;}")
s=replace(s,"   changed=true;\n  }\n  if(changed)be.setChanged();","   changed=true;working=true;\n  }\n  if(changed)be.setChanged();\n  be.updateFurnaceLit(world,p,state,working);")
anchor=" @Override protected void saveAdditional(ValueOutput out){"
s=replace(s,anchor,''' private void updateFurnaceLit(ServerLevel w,BlockPos p,BlockState state,boolean lit){
  if(!furnace)return;
  var prop=net.minecraft.world.level.block.state.properties.BlockStateProperties.LIT;
  if(state.getValue(prop)!=lit)w.setBlock(p,state.setValue(prop,lit),2);
 }
'''+anchor)
p.write_text(s)
print("V179_V3_FRONT_ITEMS_FURNACE_RODS_PASS")
