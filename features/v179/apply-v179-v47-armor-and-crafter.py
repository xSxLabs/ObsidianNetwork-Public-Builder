#!/usr/bin/env python3
"""New independent MK25-48 equipment, pixel art, animated visuals and fitted 3D attachments.
Preserve all MK1-24 assets and gameplay properties; extend standalone crafter throughput."""
import os,re,json,hashlib,shutil,random
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork/recipe"
def once(s,a,b):
 assert s.count(a)==1,(a[:160],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");n=fn(s);assert n!=s,rel;p.write_text(n,"utf8")
def dump(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def read(p):return json.loads(p.read_text("utf8"))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Name, shell, secondary panel, accent, helmet design, chest insignia, silhouette.
designs=[
("Tactical Ops","485334","1b241c","54e5f4","visor","harness","tactical"),
("SpecOps Pro","b4a78a","474439","d5c9ad","goggles","pouches","radio"),
("Flash Suit","b91e24","650b13","ffd431","eyes","bolt","speed"),
("Reverse Flash","e3bf16","25232c","ff383b","eyes","reverse","reverse"),
("Ant-Man Suit","303239","c62f35","d4d6df","redlens","segments","antenna"),
("Giant-Man","b9c1c8","252933","ec293c","mask","harness","heavy"),
("Batman Suit","20232b","101216","e9d46c","whiteeyes","bat","bat"),
("Nightwing","161d28","303747","2886ff","whiteeyes","bird","fins"),
("Superman Suit","24539c","a82228","f7cf45","face","diamond","cape"),
("Superman Black","22262b","111419","c5ced3","face","diamond","cloak"),
("Kryptonian","d4dbde","bca35d","37ebfa","visor","shield","crest"),
("Man of Steel","25487e","481b29","ec3a4d","mask","diamond","guard"),
("Sci-Fi Elite","e3e8ed","3b4b59","4bf3f6","wide","core","halo"),
("Starforce","172b65","3978b7","8de8ff","wide","star","flight"),
("Void Ranger","272034","100e1d","ae4bff","slit","runes","hood"),
("Quantum","e4e6e7","41474e","ffb339","visor","core","reactor"),
("Mecha","4a4f53","181c20","e8bb25","goggles","hazard","mecha"),
("Cyber Legion","10282e","090e15","06e5f0","slit","circuit","cyber"),
("Alien Hive","48265b","170d24","ea70ff","alien","runes","spikes"),
("Xenomorph","202923","111716","a7f230","alien","rib","dome"),
("Predator","857050","2a2420","d2bd90","mask","net","hunter"),
("Eldritch","39204b","1c122b","d077ff","triple","eye","eldritch"),
("Celestial","e8e7de","c3a35a","ffe69a","whiteeyes","star","wings"),
("Void Lord","22132f","0b0812","b63aff","triple","runes","horns")]
parts=("helmet","chestplate","leggings","boots")
protected={p:digest(p) for p in A.rglob("*") if p.is_file() and re.search(r'power_armor_(?:visual_|firstperson_)?mk(?:[1-9]|1[0-9]|2[0-4])(?:[_.]|$)',p.name)}
def rgb(h):return tuple(int(h[i:i+2],16) for i in (0,2,4))
def shade(c,f):return tuple(max(0,min(255,round(x*f))) for x in c)+(255,)
def flat_art(tier,style,legging=False):
 name,shell,secondary,accent,visor,mark,shape=style
 base,sub,lit=map(rgb,(shell,secondary,accent)); rng=random.Random(47500+tier)
 im=Image.new("RGBA",(64,32));d=ImageDraw.Draw(im)
 # Standard humanoid UVs, full panel faces, authored details, not a recolor.
 def panel(x,y,w,h,kind):
  for yy in range(h):
   for xx in range(w):
    edge=xx==0 or yy==0 or xx==w-1 or yy==h-1
    color=sub if edge else base
    if shape in ("tactical","radio","hunter") and not edge:
     color=(base,base,sub)[((xx//2+yy//3+tier+rng.randrange(3))%3)]
    d.point((x+xx,y+yy),shade(color,(.78 if edge else 1.03)+rng.uniform(-.10,.10)))
  if h>4:
   d.line((x+1,y+1,x+w-2,y+1),fill=shade(base,1.28))
   if kind!="helmet":d.line((x+1,y+h-2,x+w-2,y+h-2),fill=shade(sub,.7))
  if kind in ("arm","leg") and h>=9:
   d.rectangle((x+1,y+4,x+w-2,y+6),fill=shade(sub,1.15))
   if shape in ("speed","reverse","flight","cyber","wings","horns","spikes","eldritch"):
    d.line((x+1,y+2,x+1,y+h-3),fill=shade(lit,.95))
   elif shape in ("heavy","mecha","halo","reactor"):
    d.point((x+w-2,y+2),fill=shade(lit,1.1))
    d.point((x+w-2,y+h-3),fill=shade(lit,.9))
 def cube(u,v,w,h,dep,kind):
  panel(u+dep,v,w,dep,kind)
  panel(u+dep+w,v,w,dep,kind)
  for x,ww in ((u,dep),(u+dep,w),(u+dep+w,dep),(u+2*dep+w,w)):
   panel(x,v+dep,ww,h,kind)
 cube(0,0,8,8,8,"helmet")
 cube(16,16,8,12,4,"body")
 cube(40,16,4,12,4,"arm")
 cube(0,16,4,12,4,"leg")
 # Distinct head face shapes (8x8 front).
 x,y=8,8
 def rect(a,b,c,e,color):d.rectangle((x+a,y+b,x+c,y+e),fill=shade(color,1))
 def line(coords,color):d.line([(x+a,y+b) for a,b in coords],fill=shade(color,1))
 dark=(9,12,17);white=(230,241,247)
 if visor in ("visor","wide","slit"):
  rect(0,2,7,4 if visor!="slit" else 3,dark)
  rect(1,3,6,3,lit)
  if visor=="wide":rect(1,2,6,2,lit);rect(2,4,5,4,lit)
 elif visor in ("goggles","redlens","eyes","whiteeyes","triple"):
  rect(0,2,7,4,dark)
  rect(1,2,2,3,lit if visor!="whiteeyes" else white)
  rect(5,2,6,3,lit if visor!="whiteeyes" else white)
  if visor=="triple":rect(3,1,4,1,lit)
 elif visor=="face":
  rect(1,1,6,7,(195,148,113));rect(1,0,6,2,sub)
  rect(1,3,2,3,dark);rect(5,3,6,3,dark);rect(3,6,4,6,(116,64,56))
 elif visor=="alien":
  line([(0,1),(2,2),(3,4)],lit);line([(7,1),(5,2),(4,4)],lit)
  rect(2,5,5,6,dark);rect(3,6,4,6,lit)
 else:
  rect(1,2,6,3,dark);rect(2,2,2,3,lit);rect(5,2,5,3,lit)
  rect(2,5,5,7,sub)
 if visor!="face":
  if shape in ("antenna","heavy","mecha","hunter"):rect(2,5,5,6,sub);line([(2,6),(5,6)],lit)
  if shape in ("bat","fins"):rect(2,5,5,7,(154,113,90))
 # Accent material swatch for real geometry; no per-frame texture generation.
 d.rectangle((32,0,63,15),fill=shade(lit,.85))
 for yy in range(0,16,3):d.line((32,yy,63,yy),fill=shade(lit,1.15))
 # Individually drawn chest symbols.
 x,y=20,20
 rect(0,0,7,11,base);rect(0,0,7,1,sub);rect(0,10,7,11,sub)
 rect(0,2,0,9,sub);rect(7,2,7,9,sub)
 marks={
 "harness":["10000001","01000010","00100100","00011000","00011000"],
 "pouches":["01100110","01100110","01100110","00000000","01111110"],
 "bolt":["00011000","00110000","01111100","00011000","00110000"],
 "reverse":["00110000","00011000","00111110","00110000","01100000"],
 "segments":["01111110","00100100","01111110","00100100","01111110"],
 "bat":["10000001","11011011","11111111","01111110","00100100"],
 "bird":["11000011","01100110","00111100","00011000","00000000"],
 "diamond":["00111100","01100110","01111010","00101100","00011000"],
 "shield":["01111110","01011010","01011010","00100100","00011000"],
 "core":["00111100","01000010","01011010","01000010","00111100"],
 "star":["00011000","01011010","00111100","00111100","01000010"],
 "runes":["01000010","01100110","00111100","01011010","01000010"],
 "hazard":["11001100","10011001","00110011","01100110","11001100"],
 "circuit":["10011001","11011011","01011010","01111110","01000010"],
 "rib":["01111110","01011010","01111110","01011010","01111110"],
 "net":["01010101","10101010","01010101","10101010","01010101"],
 "eye":["00111100","01000010","01111110","01011010","00111100"]}
 for yy,row in enumerate(marks[mark]):
  for xx,v in enumerate(row):
   if v=="1":rect(xx,yy+3,xx,yy+3,lit)
 if legging:
  # Legging plate and articulated knee details.
  for yy in (23,27):d.line((4,yy,7,yy),fill=shade(sub,1.15))
 return im
# V48: preserve the actual hand-authored MK1-24 material relief at native
# resolution; add individual face plates, chest marks and segmented limbs.
# Every pixel is resolved at build time, never during rendering.
def art(tier,style,legging=False):
 name,shell,secondary,accent,visor,mark,shape=style
 base,sub,lit=map(rgb,(shell,secondary,accent))
 flat=flat_art(tier,style,legging)
 # Pair different established panel layouts with the requested silhouette.
 refs=(6,14,2,17,4,18,7,10,12,5,16,3,22,11,19,15,24,9,21,8,13,20,23,1)
 ref=refs[tier-25]
 folder="humanoid_leggings" if legging else "humanoid"
 key="power_armor"+(f"_mk{ref}" if ref>1 else "")
 legacy=Image.open(A/f"textures/entity/equipment/{folder}/{key}.png").convert("RGBA")
 assert legacy.size==(64,32)
 # Classify each reference pixel by luminance and local contrast, preserving
 # its mechanical seams, raised bevels, shadows, highlights and rivets.
 def luminance(p):return (.299*p[0]+.587*p[1]+.114*p[2])/255
 def mix(a,b,t):return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))
 def material(p,primary,secondary,highlight):
  v=luminance(p);hi=max(p[:3])/255;lo=min(p[:3])/255
  if hi<.24:return shade(secondary,.55+hi*1.4)
  if lo>.72:return shade(highlight,.78+.32*v)
  # Chromatic panels versus dark alloy: retain the texture's high-frequency relief.
  c=primary if hi-lo>.20 or v>.42 else secondary
  f=.52+.95*hi+.26*v
  return shade(c,f)
 out=Image.new("RGBA",(64,32)); d=ImageDraw.Draw(out)
 for y in range(32):
  for x in range(64):
   p=legacy.getpixel((x,y));q=flat.getpixel((x,y))
   if p[3]:
    out.putpixel((x,y),material(p,base,sub,mix(base,lit,.48)))
   elif q[3]:
    out.putpixel((x,y),shade(q[:3],.85))
 # A fitted helmet face: use the reference helmet's real relief and overlay
 # only the eyes/visor, never replace the entire face with a flat rectangle.
 for y in range(8,16):
  for x in range(8,16):
   q=flat.getpixel((x,y));p=legacy.getpixel((x,y))
   if not q[3]:continue
   if q[:3] in (lit,(230,241,247),(9,12,17),(195,148,113),(154,113,90),(116,64,56)):
    out.putpixel((x,y),shade(q[:3],.94+.12*luminance(p)))
 # Individual plate patterns, with directional lighting rather than noise.
 # The front chest remains the original shaded mechanical breastplate.
 # Draw each insignia as inlaid metal or a recessed circuit.
 for y in range(23,28):
  for x in range(20,28):
   if flat.getpixel((x,y))[:3]==lit:
    old=out.getpixel((x,y))
    out.putpixel((x,y),shade(mix(lit,old[:3],.16),1.12 if y<25 else .84))
 # Style-specific surface treatment on visible limb and torso faces.
 # These are one-pixel seams in the original atlas, not additional geometry.
 def pixel(x,y,c,f=1):
  if out.getpixel((x,y))[3]:d.point((x,y),fill=shade(c,f))
 for u in (0,40):
  for face in range(4):
   x=u+face*4
   if shape in ("tactical","radio","hunter"):
    for j in range(3):
     pixel(x+1,21+j*3,sub,.78);pixel(x+2,22+j*3,base,1.25)
    pixel(x+2,29,lit,.72)
   elif shape in ("speed","reverse","fins","cape","cloak","flight"):
    for j in range(8):
     pixel(x+1+(j//3)%2,22+j,lit,.85+(.25 if j<3 else 0))
   elif shape in ("spikes","dome","eldritch","horns"):
    for j in range(3):
     pixel(x+1,22+j*3,lit,.68);pixel(x+2,23+j*3,base,1.18)
   else:
    for j in (21,25,29):
     pixel(x+1,j,base,1.35);pixel(x+2,j+1,sub,.65)
    pixel(x+2,24,lit,.9)
 # Fixed material palette for extra geometry: brushed shell, dark seams,
 # highlighted edges, accents. Existing UVs and cuboid count are unchanged.
 for y in range(16):
  for x in range(32,64):
   f=.72+.32*((x+y)%5)/4
   c=sub if y in (0,7,15) or x in (32,63) else (lit if y in (2,8) else base)
   d.point((x,y),fill=shade(c,f))
 return out
# Model extras, in humanoid coordinates. Each set has its own silhouette.
# (parent,x,y,z,w,h,d,angle about Z). Head and torso are fitted, not entities.
def extras(shape):
 def pair(parent,x,y,z,w,h,d,r=0):
  return [(parent,x,y,z,w,h,d,r),(parent,-x-w,y,z,w,h,d,-r)]
 if shape=="wings":
  return sum((pair("body",3+i*1.7,1+i*1.2,3,9-i,1.5,1,-.65+i*.1) for i in range(5)),[])
 if shape=="horns":
  return pair("head",3,-10,-1,2,5,2,-.42)+pair("head",5,-13,-1,1.6,4,1.6,-.62)+pair("body",4,0,-1,3,3,5,-.25)
 if shape=="bat":return pair("head",3,-12,-1,1.5,5,2,-.08)+[("body",-4,1,3,8,14,.65,0)]
 if shape in ("cape","cloak"):return [("body",-4,0,3,8,14 if shape=="cape" else 12,.8,0)]
 if shape in ("speed","reverse"):return pair("head",4,-6,-1,1.8,3,1.3,-.65 if shape=="speed" else .65)
 if shape=="antenna":return pair("head",3,-10,0,1,4,1,-.22)
 if shape=="tactical":return [("head",-4,-9,-4,8,1,8,0),("body",-3,3,-3,6,5,1,0)]
 if shape=="radio":return [("body",3,0,2,2,7,2,0),("body",3,-4,2,1,5,1,0)]
 if shape=="heavy":return pair("body",4,0,-3,3,4,6)
 if shape=="fins":return pair("head",3,-10,1,1.5,4,1.5,-.4)
 if shape=="crest":return [("head",-1,-10,-3,2,3,7,0),("body",-2,1,-3,4,3,1,0)]
 if shape=="guard":return pair("body",3.5,0,-2,2.5,4,5,-.12)
 if shape=="halo":return [("head",-4,-8,-5,8,2,1,0)]+pair("body",4,0,-2,2,3,4)
 if shape=="flight":return pair("body",2,0,3,3,8,2,-.2)
 if shape=="hood":return [("head",-4.6,-9,-4.5,9.2,2,9,0),("body",-4,1,3,8,9,.8,0)]
 if shape=="reactor":return pair("body",2,3,2.5,2,8,2)
 if shape=="mecha":return pair("body",4,0,-3,4,4,6)+pair("body",2,2,3,3,8,3)
 if shape=="cyber":return pair("head",4,-5,0,1,4,2)+pair("body",2,1,3,2,6,1)
 if shape=="spikes":return pair("head",3,-10,1,2,5,2,-.4)+pair("body",4,-1,-2,3,4,4,-.45)
 if shape=="dome":return [("head",-4,-8,2,8,5,5,0),("body",-2,1,3,4,10,2,0)]
 if shape=="hunter":return [("head",3,-5,-2,2,3,5,0)]+pair("body",3,1,3,2,7,2)
 if shape=="eldritch":return pair("head",3,-10,-1,2,4,2,-.5)+pair("body",4,0,-2,3,4,5,-.2)
 raise AssertionError(shape)
# Clone the existing registrations exactly, rather than change stats or IDs.
def clone(s,pattern):
 found=list(re.finditer(pattern,s,re.M|re.S));assert found,pattern
 for m in reversed(found):
  a=m.group();new="".join("\n"+a.replace("MK24",f"MK{t}").replace("mk24",f"mk{t}") for t in range(25,49))
  s=s[:m.end()]+new+s[m.end():]
 return s
def reg(s):
 s=clone(s,r'^[ \t]*public static final DeferredItem<dev\.obsidiannetwork\.powerarmor\.PowerArmorItem> POWER_ARMOR_MK24_(?:HELMET|CHESTPLATE|LEGGINGS|BOOTS)\s*=.*?^\s*\)\);')
 s=clone(s,r'^[ \t]*output\.accept\(\(ItemLike\)POWER_ARMOR_MK24_(?:HELMET|CHESTPLATE|LEGGINGS|BOOTS)\.get\(\)\);')
 s=clone(s,r'^[ \t]*public static final net\.neoforged\.neoforge\.registries\.DeferredHolder<net\.minecraft\.world\.entity\.EntityType<\?>,\s*net\.minecraft\.world\.entity\.EntityType<dev\.obsidiannetwork\.powerarmor\.PowerArmorVisualEntity>> ARMOR_VISUAL_ENTITY_MK24\s*=.*?\.noSave\(\)\);')
 return s
edit("ObsidianNetwork.java",reg)
# Creative tab only: complete sets, preserving all unrelated item entries.
def sort_creative_armor(s):
 pattern=re.compile(r'^[ \t]*output\.accept\(\s*\(ItemLike\)\s*(POWER_ARMOR_(?:MK(\d+)_)?(HELMET|CHESTPLATE|LEGGINGS|BOOTS))\.get\(\)\s*\);[ \t]*$',re.M)
 matches=list(pattern.finditer(s))
 expected=[(tier,part) for tier in range(1,49) for part in ("HELMET","CHESTPLATE","LEGGINGS","BOOTS")]
 keys=[(int(m.group(2) or 1),m.group(3)) for m in matches]
 assert len(keys)==192 and set(keys)==set(expected),("creative armor entries",len(keys),sorted(set(expected)-set(keys)))
 entries=dict(zip(keys,(m.group() for m in matches)))
 for m in reversed(matches[1:]):
  end=m.end()
  if s[end:end+1]=="\n":end+=1
  s=s[:m.start()]+s[end:]
 first=matches[0]
 s=s[:first.start()]+"\n".join(entries[key] for key in expected)+s[first.end():]
 actual=[(int(m.group(2) or 1),m.group(3)) for m in pattern.finditer(s)]
 assert actual==expected,"creative armor order"
 print("V47_CREATIVE_ARMOR_MK1_TO_MK48_SET_ORDER_192_PASS")
 return s
p=J/"ObsidianNetwork.java"
p.write_text(sort_creative_armor(p.read_text("utf8")),"utf8")
def tiers(s):
 pat=r'^[ \t]*if\(slot==[0-3]&&stack\.is\(dev\.obsidiannetwork\.ObsidianNetwork\.POWER_ARMOR_MK24_\w+\.get\(\)\)\)return 24;'
 ms=list(re.finditer(pat,s,re.M));assert len(ms)==4,len(ms)
 for m in reversed(ms):
  a=m.group();s=s[:m.end()]+"".join("\n"+a.replace("MK24",f"MK{t}").replace("return 24;",f"return {t};") for t in range(25,49))+s[m.end():]
 return s
edit("powerarmor/PowerArmorRuntime.java",tiers)
for rel in ("powerarmor/PowerArmorSuitWorld.java","powerarmor/PowerArmorRecall.java","powerarmor/PowerArmorExitSequence650.java"):
 def cases(s):
  pat=r'^[ \t]*case 24\s*->\s*[^;\n]*ARMOR_VISUAL_ENTITY_MK24\.get\(\);'
  m=list(re.finditer(pat,s,re.M));assert m,rel
  for mm in reversed(m):
   a=mm.group();s=s[:mm.end()]+"".join("\n"+a.replace("case 24",f"case {t}").replace("MK24",f"MK{t}") for t in range(25,49))+s[mm.end():]
  return s
 edit(rel,cases)
edit("client/PowerArmorGeoRenderers.java",lambda s:clone(s,r'^[ \t]*event\.registerEntityRenderer\(ObsidianNetwork\.ARMOR_VISUAL_ENTITY_MK24\.get\(\),\s*ctx\s*->\s*new com\.geckolib\.renderer\.GeoEntityRenderer<>\(\s*ctx,ObsidianNetwork\.ARMOR_VISUAL_ENTITY_MK24\.get\(\)\)\);'))
edit("powerarmor/PowerArmorAttributes.java",lambda s:clone(s,r'^[ \t]*event\.put\(ObsidianNetwork\.ARMOR_VISUAL_ENTITY_MK24\.get\(\),vanillaStandBase\);'))
# Raise only tier range guards. Do not alter base armor stats or unrelated limits.
for folder in ("client","powerarmor","compat"):
 for p in (J/folder).glob("*.java"):
  s=p.read_text("utf8")
  n=re.sub(r'(\b(?:tier|suitTier|mk)\s*(?:<=|>)\s*)24\b',r'\g<1>48',s)
  if n!=s:p.write_text(n,"utf8")
# V46 crash: PowerArmorFirstPersonArms used the V25 cached 25-entry
# identifier array even after the supported tier guard became 48.
def firstperson(s):
 s=once(s,"new net.minecraft.resources.Identifier[25]","new net.minecraft.resources.Identifier[49]")
 s=once(s,"for(int i=1;i<=24;i++)ids[i]=","for(int i=1;i<ids.length;i++)ids[i]=")
 s=once(s,"if(tier<1||tier>48)return;","if(tier<1||tier>=V25_ARM_TEXTURES.length)return;")
 assert "V25_ARM_TEXTURES[tier]" in s
 return s
edit("client/PowerArmorFirstPersonArms.java",firstperson)
# 24 distinct expensive recipes: original MK24 pattern with unused dye pairs.
used=set()
for p in D.glob("power_armor*helmet.json"):
 v=read(p);key=v.get("key",{});used.add((key.get("D"),key.get("E")))
dyes=["white","orange","magenta","light_blue","yellow","lime","pink","gray","light_gray","cyan","purple","blue","brown","green","red","black"]
pairs=[("minecraft:"+x+"_dye","minecraft:"+y+"_dye") for x in dyes for y in dyes if x!=y and ("minecraft:"+x+"_dye","minecraft:"+y+"_dye") not in used]
assert len(pairs)>=24
langfiles={p:read(p) for p in (A/"lang").glob("*.json") if p.name in ("en_us.json","de_de.json")}
ap=R/"data/apotheosis/data_maps/item/loot_category_overrides.json";apoth=read(ap)
for tier,style in enumerate(designs,25):
 name=style[0];key=f"power_armor_mk{tier}";vkey=f"power_armor_visual_mk{tier}"
 body=art(tier,style);legs=art(tier,style,True)
 body.save(A/f"textures/entity/equipment/humanoid/{key}.png")
 legs.save(A/f"textures/entity/equipment/humanoid_leggings/{key}.png")
 # First-person player texture uses the native 64x64 arm UV; keep same UV convention as MK24.
 fp=Image.new("RGBA",(64,64))
 arm=body.crop((40,16,56,32));fp.paste(arm,(40,16))
 fp.paste(arm.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(32,48))
 fp.save(A/f"textures/entity/power_armor_firstperson_mk{tier}.png")
 dump(A/f"equipment/{key}.json",{"layers":{"humanoid":[{"texture":"obsidiannetwork:"+key}],"humanoid_leggings":[{"texture":"obsidiannetwork:"+key}]}})
 for part in parts:
  ident=f"{key}_{part}"
  # Explicit icon mask from native armor item; match the bespoke body panel art.
  old=Image.open(A/f"textures/item/power_armor_mk24_{part}.png").convert("RGBA")
  icon=Image.new("RGBA",old.size);d=ImageDraw.Draw(icon)
  base,sub,lit=map(rgb,style[1:4])
  for yy in range(old.height):
   for xx in range(old.width):
    q=old.getpixel((xx,yy))
    if q[3]:
     hi=max(q[:3])/255;lo=min(q[:3])/255
     c=lit if lo>.72 else (base if hi>.35 else sub)
     d.point((xx,yy),fill=shade(c,.55+.70*hi))
  if part=="helmet":
   # Project the actual front face onto the icon, preserving silhouette.
   for yy in range(5):
    for xx in range(6):
     if 0<=5+xx<old.width and 0<=4+yy<old.height and old.getpixel((5+xx,4+yy))[3]:
      d.point((5+xx,4+yy),fill=body.getpixel((9+xx,9+yy)))
  icon.save(A/f"textures/item/{ident}.png")
  for folder in ("models/item","items"):
   oldp=A/f"{folder}/power_armor_mk24_{part}.json"
   (A/f"{folder}/{ident}.json").write_text(oldp.read_text("utf8").replace("mk24",f"mk{tier}"),"utf8")
  recipe=read(D/f"power_armor_mk24_{part}.json");recipe["key"]["D"],recipe["key"]["E"]=pairs[tier-25]
  recipe["result"]["id"]="obsidiannetwork:"+ident
  dump(D/f"{ident}.json",recipe)
  for data in langfiles.values():data["item.obsidiannetwork."+ident]=f"Power Armor MK{tier} {name} {part.capitalize()}"
  apoth["values"]["obsidiannetwork:"+ident]="apotheosis:"+part
 atlas=Image.open(A/"textures/entity/power_armor_visual_mk24.png").convert("RGBA")
 # Preserve all hidden inner/animation UVs but recolor outer metallic material.
 for yy in range(atlas.height):
  for xx in range(atlas.width):
   q=atlas.getpixel((xx,yy))
   if q[3]:
    c=rgb(style[1]) if q[0]>q[2]+30 and q[1]>q[2]+20 else rgb(style[2])
    if min(q[:3])>165:c=rgb(style[3])
    atlas.putpixel((xx,yy),shade(c,.65+.45*max(q[:3])/255))
 atlas.paste(body,(0,0))
 # Only replace mapped outer-leg texels; animation's inner hardware remains.
 atlas.paste(legs.crop((0,16,16,32)),(0,48))
 ImageDraw.Draw(atlas).rectangle((112,112,127,127),fill=shade(rgb(style[3]),1))
 atlas.save(A/f"textures/entity/{vkey}.png")
 model=read(A/"geckolib/models/entity/power_armor_visual_mk24.geo.json")
 geo=model["minecraft:geometry"][0];geo["description"]["identifier"]="geometry."+vkey
 geo["description"]["visible_bounds_width"]=5 if tier==47 else 3.5
 geo["description"]["visible_bounds_height"]=4.5
 idx={b["name"]:b for b in geo["bones"]}
 for i,(parent,x,y,z,ww,hh,dd,rot) in enumerate(extras(style[-1])):
  py=25 if parent=="head" else 24
  origin=[x,py-y-hh,z]
  idx["helmet" if parent=="head" else "spine"].setdefault("cubes",[]).append({"origin":origin,"size":[ww,hh,dd],"pivot":[x+ww/2,py-y-hh/2,z+dd/2],"rotation":[0,0,-round(rot*57.29578,4)],"uv":{side:{"uv":[112,112],"uv_size":[1,1]} for side in ("north","south","east","west","up","down")},"inflate":0})
 dump(A/f"geckolib/models/entity/{vkey}.geo.json",model)
 # Same animation tracks and bone names, plus static child geometry.
 shutil.copyfile(A/"geckolib/animations/entity/power_armor_visual_mk24.animation.json",A/f"geckolib/animations/entity/{vkey}.animation.json")
for p,data in langfiles.items():dump(p,data)
dump(ap,apoth)
# Client-side fitted extras with actual equipment-model extension. One model
# per original armor model / tier / slot; no per-frame model bake or particles.
java=r'''package dev.obsidiannetwork.client;
import java.util.*;
import net.minecraft.client.model.Model;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.*;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.client.resources.model.EquipmentClientInfo;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.extensions.common.IClientItemExtensions;
import net.neoforged.neoforge.client.extensions.common.RegisterClientExtensionsEvent;
import dev.obsidiannetwork.ObsidianNetwork;

@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V47ArmorAppearance{
 private V47ArmorAppearance(){}
 @SubscribeEvent public static void register(RegisterClientExtensionsEvent event){
'''
for tier in range(25,49):
 for slot,part in ((0,"HELMET"),(1,"CHESTPLATE")):
  java+=f"  event.registerItem(new Extension({tier},{slot}),ObsidianNetwork.POWER_ARMOR_MK{tier}_{part}.get());\n"
java+=r''' }
 private static final class Extension implements IClientItemExtensions{
  private final int tier,slot;
  private final Map<HumanoidModel<?>,Fitted> cache=new IdentityHashMap<>();
  Extension(int tier,int slot){this.tier=tier;this.slot=slot;}
  @Override public Model getHumanoidArmorModel(ItemStack stack,EquipmentClientInfo.LayerType layer,Model original){
   if(!(original instanceof HumanoidModel<?> model))return original;
   return cache.computeIfAbsent(model,m->new Fitted(bake(tier,slot),m,slot));
  }
 }
 private static final class Fitted extends HumanoidModel<HumanoidRenderState>{
  private final HumanoidModel original;
  private final int slot;
  Fitted(ModelPart root,HumanoidModel original,int slot){super(root);this.original=original;this.slot=slot;}
  @SuppressWarnings("unchecked") @Override public void setupAnim(HumanoidRenderState state){
   original.setupAnim(state);
   root().loadPose(original.root().storePose());
   head.loadPose(original.head.storePose());hat.loadPose(original.hat.storePose());
   body.loadPose(original.body.storePose());
   leftArm.loadPose(original.leftArm.storePose());rightArm.loadPose(original.rightArm.storePose());
   leftLeg.loadPose(original.leftLeg.storePose());rightLeg.loadPose(original.rightLeg.storePose());
   head.visible=slot==0;hat.visible=false;
   body.visible=slot==1;leftArm.visible=slot==1;rightArm.visible=slot==1;
   leftLeg.visible=false;rightLeg.visible=false;
  }
 }
 private static ModelPart bake(int tier,int slot){
  MeshDefinition mesh=HumanoidModel.createMesh(new CubeDeformation(.75F),0F);
  PartDefinition root=mesh.getRoot();
  switch(tier){
'''
def fl(n):return str(float(n))+"F"
for tier,style in enumerate(designs,25):
 java+=f"   case {tier} -> {{\n"
 for i,(parent,x,y,z,ww,hh,dd,rot) in enumerate(extras(style[-1])):
  slot=0 if parent=="head" else 1
  # Rotate each block about its center, with no custom texture pass.
  xyz=[x+ww/2,y+hh/2,z+dd/2]
  dims=[-ww/2,-hh/2,-dd/2,ww,hh,dd]
  java+=f'    if(slot=={slot})root.getChild("{parent}").addOrReplaceChild("xsx_detail_{i}",CubeListBuilder.create().texOffs(32,0).addBox('+",".join(map(fl,dims))+"),PartPose.offsetAndRotation("+",".join(map(fl,xyz+[0,0,rot]))+"));\n"
 java+="   }\n"
java+=r'''   default -> {}
  }
  return LayerDefinition.create(mesh,64,32).bakeRoot();
 }
}
'''
(J/"client/V47ArmorAppearance.java").write_text(java,"utf8")
assert all(digest(p)==h for p,h in protected.items()),"legacy armor asset modified"
assert len({digest(A/f"textures/entity/equipment/humanoid/power_armor_mk{t}.png") for t in range(25,49)})==24
# Verify the full cached index domain has an actual first-person texture.
for t in range(1,49):
 p=A/f"textures/entity/power_armor_firstperson_mk{t}.png"
 assert p.is_file(),("missing first-person armor texture",t)
 with Image.open(p) as im: assert im.size==(64,64),(t,im.size)
print("V47_FIRSTPERSON_ARM_TEXTURE_CACHE_MK1_TO_MK48_PASS")
# Real standalone 16-program autocrafter. Preserve the existing 0..16 speed
# scheduling and FE cost per craft at 16. At 64, four complete atomic crafts
# per server tick, bounded by a dimension-wide time budget.
def crafter(s):
 s=once(s,"Math.min(16,be.stacks[SPEED].getCount())","Math.min(64,be.stacks[SPEED].getCount())")
 s=once(s,"int cost=200+25*speed;","int cost=200+25*Math.min(16,speed);")
 s=once(s,"private long nextWork;","private long nextWork;\n private int v47Credit;\n private static long v47Tick=Long.MIN_VALUE,v47Deadline;\n private static ServerLevel v47Level;")
 old="for(int j=0;j<16;j++){int r=(be.cursor+j)%16;if(be.craft(w,r,cost)){be.cursor=(r+1)%16;be.nextWork=w.getGameTime()+Math.max(1,20/(1+speed));return;}}"
 new=r'''if(speed>16){
   if(v47Level!=w||v47Tick!=w.getGameTime()){v47Level=w;v47Tick=w.getGameTime();v47Deadline=System.nanoTime()+1_300_000L;}
   be.v47Credit=Math.min(64,be.v47Credit+speed);
   int completed=0;
   while(be.v47Credit>=16&&completed<4&&be.energy>=cost){
    if(System.nanoTime()>=v47Deadline){be.nextWork=w.getGameTime()+1;return;}
    boolean done=false;
    for(int j=0;j<16;j++){int r=(be.cursor+j)%16;if(be.craft(w,r,cost)){be.cursor=(r+1)%16;done=true;break;}}
    if(!done){be.v47Credit=0;break;}
    be.v47Credit-=16;completed++;
   }
   if(completed>0){be.nextWork=w.getGameTime()+1;return;}
  }else{
   be.v47Credit=0;
   '''+old+'''
  }'''
 return once(s,old,new)
edit("standalone/StandaloneCrafterBE.java",crafter)
print("V47_MK25_48_96_ITEMS_INDEPENDENT_TEXTURES_WINGS_HORNS_STANDALONE_CRAFTER_SOURCE_PASS")

# Creative-only exhibition command. Existing suit lifecycle is intentionally
# not used: these are normal armor stands with the actual registered items.
display=r'''package dev.obsidiannetwork.powerarmor;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;
import dev.obsidiannetwork.ObsidianNetwork;

public final class V48ArmorDisplay {
 private V48ArmorDisplay(){}
 public static int spawn(ServerPlayer player,int group){
  if(!player.isCreative()||group<0||group>2)return 0;
  int first=group==2?25:1;
  int count=group==0?48:24;
  var level=player.level();
  int dir=Math.floorMod(Math.round(player.getYRot()/90F),4);
  int[] dx={0,-1,0,1},dz={1,0,-1,0};
  int fx=dx[dir],fz=dz[dir],rx=-fz,rz=fx;
  double bx=Math.floor(player.getX())+.5+fx*4, bz=Math.floor(player.getZ())+.5+fz*4;
  double y=Math.floor(player.getY());
  List<ArmorStand> stands=new ArrayList<>(count);
  for(int i=0;i<count;i++){
   int tier=i+first;
   double x=bx+rx*(i*2-(count-1)),z=bz+rz*(i*2-(count-1));
   ArmorStand stand=new ArmorStand(level,x,y,z);
   if(!level.hasChunkAt(stand.blockPosition())||!level.noCollision(stand)){
    player.sendSystemMessage(Component.literal("Armor display: need "+(count*2)+" blocks of clear, loaded space."));
    return 0;
   }
   stand.setYRot(dir*90F+180F);
   stand.setYBodyRot(dir*90F+180F);
   stand.setYHeadRot(dir*90F+180F);
   stand.setNoGravity(true);
   stand.setShowArms(true);
   stand.setNoBasePlate(true);
   stand.addTag(tier<=24?"xsxlabs_mk1_24_display":"xsxlabs_mk25_48_display");
   switch(tier){
'''
for tier in range(1,49):
 prefix="POWER_ARMOR" if tier==1 else f"POWER_ARMOR_MK{tier}"
 display+=f"    case {tier} -> {{\n"
 for slot,part in (("HEAD","HELMET"),("CHEST","CHESTPLATE"),("LEGS","LEGGINGS"),("FEET","BOOTS")):
  display+=f"     stand.setItemSlot(EquipmentSlot.{slot},new ItemStack(ObsidianNetwork.{prefix}_{part}.get()));\n"
 display+="    }\n"
display+=r'''    default -> throw new IllegalStateException("Invalid display tier");
   }
   stands.add(stand);
  }
  List<ArmorStand> added=new ArrayList<>(count);
  for(ArmorStand stand:stands){
   if(!level.addFreshEntity(stand)){
    for(ArmorStand previous:added)previous.discard();
    player.sendSystemMessage(Component.literal("Armor display: spawning failed, row rolled back."));
    return 0;
   }
   added.add(stand);
  }
  player.sendSystemMessage(Component.literal("Displayed "+count+" complete suits: MK"+first+" through MK"+(first+count-1)+"."));
  return count;
 }
}
'''
(J/"powerarmor/V48ArmorDisplay.java").write_text(display,"utf8")
edit("powerarmor/PowerArmorCommands.java",lambda s:once(s,'Commands.literal("powerarmor")','Commands.literal("powerarmor").then(Commands.literal("display").requires(src->src.getEntity() instanceof net.minecraft.server.level.ServerPlayer p&&p.isCreative()).executes(c->V48ArmorDisplay.spawn(c.getSource().getPlayerOrException(),0)).then(Commands.literal("1").executes(c->V48ArmorDisplay.spawn(c.getSource().getPlayerOrException(),1))).then(Commands.literal("2").executes(c->V48ArmorDisplay.spawn(c.getSource().getPlayerOrException(),2))))'))
assert display.count("stand.setItemSlot(")==192
assert display.count("case ")==48
assert "int count=group==0?48:24;" in display
assert "i*2-(count-1)" in display
print("V49_ARMOR_DISPLAY_COMMAND_ALL_48_AND_TWO_GROUPS_PASS")
