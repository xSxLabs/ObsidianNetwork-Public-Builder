#!/usr/bin/env python3
"""v17 visual-only: labeled cell families, original tier colors, readable XP bucket."""
import os,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
A=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
T=A/"textures/item"; M=A/"models/item"
tiers=("1k","4k","16k","64k","256k","512k","1m","2m","4m")
def read(p):return json.loads(p.read_text("utf8"))
def put(p,v):p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def image(p):
 with Image.open(p) as im:return im.convert("RGBA")
# Preserve the already accepted experience cell and terminal assets.
protected=[T/"experience_cell.png",A/"textures/block/experience_terminal_front.png",M/"experience_terminal.json"]
before={p:hashlib.sha256(p.read_bytes()).digest() for p in protected}
# 4x7 pixel font centered in the existing 28x8 display, using dark ink.
glyphs={
 "F":("1111","1000","1000","1110","1000","1000","1000"),
 "L":("1000","1000","1000","1000","1000","1000","1111"),
 "U":("1001","1001","1001","1001","1001","1001","0110"),
 "I":("1111","0110","0110","0110","0110","0110","1111"),
 "D":("1110","1001","1001","1001","1001","1001","1110"),
 "T":("1111","0110","0110","0110","0110","0110","0110"),
 "E":("1111","1000","1000","1110","1000","1000","1111"),
 "M":("1001","1111","1111","1001","1001","1001","1001"),
 "S":("0111","1000","1000","0110","0001","0001","1110"),
 "O":("0110","1001","1001","1001","1001","1001","0110"),
}
INK=(12,20,25,255);BLUE=(64,188,232,255)
def label(img,word,background):
 assert img.size==(64,64),img.size
 d=ImageDraw.Draw(img)
 d.rectangle((18,11,45,18),fill=background)
 start=18+(28-(len(word)*5-1))//2
 for i,char in enumerate(word):
  for y,row in enumerate(glyphs[char]):
   for x,bit in enumerate(row):
    if bit=="1":d.point((start+i*5+x,11+y),fill=INK)
# Read every original before mutating any texture. Inactive legacy variants
# receive the same ITEMS label; no item registry or model is added for them.
originals={p.stem.removeprefix("storage_cell_"):image(p) for p in sorted(T.glob("storage_cell_*.png"))}
assert set(tiers)<=set(originals)
for tier,base in originals.items():
 color=base.getpixel((18,13))
 assert color[3]==255 and base.getpixel((45,18))==color,(tier,color)
 item=base.copy();label(item,"ITEMS",color)
 item.save(T/("storage_cell_"+tier+".png"))
 if tier not in tiers:continue
 # Keep the exact tier color in the lower display and existing housing.
 # A blue FLUID heading plus tier-colored drop distinguish these cells.
 fluid=base.copy();label(fluid,"FLUID",BLUE)
 d=ImageDraw.Draw(fluid)
 # Clear the old item bars within the lower display only.
 d.rectangle((23,35,43,51),fill=base.getpixel((24,35)))
 # Reuse the same 9x13 drop silhouette; edge highlights use the tier hue.
 hi=tuple(min(255,v+65) for v in color[:3])+(255,)
 d.polygon([(32,34),(26,41),(26,45),(28,48),(32,50),(36,48),(38,45),(38,41)],fill=color,outline=hi)
 d.point((29,41),fill=hi);d.line((28,42,28,44),fill=hi)
 fluid.save(T/("fluid_cell_"+tier+".png"))
 assert fluid.getpixel((32,44))==color
# Dedicated tool-cell texture, no hoe/pickaxe overlay. Upper label only;
# the lower screen is blank, not an item icon or a tool silhouette.
tool=originals["64k"].copy()
label(tool,"TOOLS",tool.getpixel((18,13)))
d=ImageDraw.Draw(tool);d.rectangle((23,35,43,51),fill=tool.getpixel((24,35)))
tool.save(T/"equipment_cell_64k.png")
model=read(M/"equipment_cell_64k.json")
assert "layer1" in model["textures"],model
model["textures"]={"layer0":"obsidiannetwork:item/equipment_cell_64k"}
put(M/"equipment_cell_64k.json",model)
# Exact 16x16 pixel grid recovered from the user's lossless bucket reference.
# Keep the silhouette and all neutral metal pixels. Only the eight reddish
# palette entries are recolored to the existing Liquid Experience hue.
rows=(
 "................",
 ".....000000.....",
 "...0012223300...",
 "..014567755410..",
 "..046886787640..",
 "..009476674900..",
 "..0A39999BC120..",
 "..0AAAA332C120..",
 "..0AADA3321130..",
 "..03ADA3329130..",
 "..01ADA3321120..",
 "...0AAA332120...",
 "...03AA322120...",
 "....03A32120....",
 ".....000000.....",
 "................",
)
reference={
 ".":(0,0,0,0),"0":(78,78,78,255),"1":(132,132,132,255),
 "2":(163,163,163,255),"3":(179,179,179,255),"4":(133,46,35,255),
 "5":(144,48,35,255),"6":(173,51,37,255),"7":(153,49,36,255),
 "8":(197,55,38,255),"9":(74,38,34,255),"A":(221,221,221,255),
 "B":(150,49,36,255),"C":(122,44,35,255),"D":(255,255,255,255),
}
red=set("456789BC")
# Match the bright green of the registered XP fluid, preserving relative
# brightness of the reference liquid (including its dark drip and edges).
palette=dict(reference)
for c in red:
 palette[c]=tuple(round(v*reference[c][0]/197) for v in (114,208,56))+(255,)
bucket=Image.new("RGBA",(16,16))
assert len(rows)==16 and all(len(row)==16 for row in rows)
for y,row in enumerate(rows):
 for x,c in enumerate(row):
  bucket.putpixel((x,y),palette[c])
  if c not in red:assert bucket.getpixel((x,y))==reference[c]
assert hashlib.sha256(bucket.tobytes()).hexdigest()=="ae07a9527cf6304b709052bad95985422e32c898f7811b1d756e87cb80a8c15c"
bucket.save(T/"liquid_experience_bucket.png")
model=read(M/"liquid_experience_bucket.json")
model["textures"]={"layer0":"obsidiannetwork:item/liquid_experience_bucket"}
put(M/"liquid_experience_bucket.json",model)
# Keep old overlay path available to resource packs and the existing asset
# verifier, but remove its green rectangle; the final model never references it.
Image.new("RGBA",(16,16)).save(T/"liquid_experience_bucket_liquid.png")
assert all(hashlib.sha256(p.read_bytes()).digest()==v for p,v in before.items())
assert bucket.getpixel((0,0))[3]==0 and bucket.getpixel((5,10))==reference["D"]
print("V179_V17_CELL_TIER_COLORS_ITEMS_FLUID_TOOLS_LABELS_XP_BUCKET_VISUAL_ONLY_PASS")
