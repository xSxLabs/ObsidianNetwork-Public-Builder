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
def is_legacy_armor_asset(p):
 if not p.is_file() or not p.name.startswith("power_armor"):return False
 m=re.search(r'_mk(\d+)',p.name)
 return not m or int(m.group(1))<=24
protected={p:digest(p) for p in A.rglob("*") if is_legacy_armor_asset(p)}
protected.update({p:digest(p) for p in D.glob("power_armor*") if is_legacy_armor_asset(p)})
def rgb(h):return tuple(int(h[i:i+2],16) for i in (0,2,4))
def shade(c,f):return tuple(max(0,min(255,round(x*f))) for x in c)+(255,)
# The reference-specific high-resolution art is isolated from registrations.
exec(compile(Path(__file__).with_name("v49-armor-reference-art.py").read_text("utf8"),"v49-armor-reference-art.py","exec"))
# Model extras, in humanoid coordinates. Each set has its own silhouette.
# (parent,x,y,z,w,h,d,angle about Z). Head and torso are fitted, not entities.
def previous_extras(shape):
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
# Small static fitted plates, not animated meshes. Attach shoulder pads to
# the existing arm parts so no new runtime pose update is needed.
def extras(shape):
 def pair(parent,x,y,z,w,h,d,r=0):
  return [(parent,x,y,z,w,h,d,r),(parent,-x-w,y,z,w,h,d,-r)]
 base=previous_extras(shape)
 if shape=="wings":
  # Five long tapered-looking feathers per side, following the reference.
  base=sum((pair("body",3+i*.65,-1.5+i*2.15,3.1,10-i*1.2,1.25,.85,-.77+i*.21) for i in range(5)),[])
 elif shape=="horns":
  base=pair("head",3,-9.5,-.8,2,4,2,-.55)+pair("head",5.2,-12,-.8,1.5,3.2,1.5,-.9)+pair("body",4,-.8,-2.4,3,2.5,5,-.3)
 elif shape=="dome":
  base=[("head",-4,-8,1.8,8,4.75,6.5,0),("head",-3.6,-7.5,7,7.2,3.5,2.25,0),("body",-2,1,3,4,10,2,0)]
 elif shape=="hunter":
  base=pair("head",3.8,-5.5,1.8,1.25,6,1.5,-.18)+pair("head",3.9,-5.2,3.8,1.3,5.5,1.5,-.12)
 elif shape=="spikes":
  base=pair("head",3,-9.5,.8,1.8,4.5,1.8,-.52)+pair("body",4,-1.5,-1.5,2.5,4,3.5,-.6)
 elif shape=="bat":
  base=pair("head",3.1,-12.1,-.3,1.2,4.7,1.5,-.07)+[("body",-4,1,3,8,14,.65,0)]
 elif shape=="hood":
  base=[("head",-4.55,-9.0,-4.4,9.1,1.6,8.8,0),("body",-4,1,3,8,9,.8,0)]
 elif shape=="heavy":
  base=pair("body",3.7,0,-2.6,2.2,3.1,5.2,-.08)
 elif shape=="mecha":
  base=pair("body",2,2,3,3,8,3)+pair("body",4.1,.1,-2.7,2.5,3.1,5.4)
 if shape not in ("speed","reverse","fins","cape","cloak","cyber","hood"):
  w=4.8 if shape in ("heavy","mecha","halo","wings","guard") else 4.2
  h=2.1 if shape in ("heavy","mecha","halo") else 1.65
  base += [("left_arm",-1.1,-2.25,-2.35,w,h,4.7,0),("right_arm",1.1-w,-2.25,-2.35,w,h,4.7,0)]
 assert len(base)<=12,(shape,len(base))
 return base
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
 fp=Image.new("RGBA",(64*S,64*S))
 arm=body.crop((40*S,16*S,56*S,32*S));fp.paste(arm,(40*S,16*S))
 fp.paste(arm.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(32*S,48*S))
 fp.save(A/f"textures/entity/power_armor_firstperson_mk{tier}.png")
 dump(A/f"equipment/{key}.json",{"layers":{"humanoid":[{"texture":"obsidiannetwork:"+key}],"humanoid_leggings":[{"texture":"obsidiannetwork:"+key}]}})
 for part in parts:
  ident=f"{key}_{part}"
  # Explicit icon mask from native armor item; match the bespoke body panel art.
  old=Image.open(A/f"textures/item/power_armor_mk24_{part}.png").convert("RGBA")
  icon=Image.new("RGBA",old.size);d=ImageDraw.Draw(icon)
  base,sub,lit=map(rgb,(LOOKS[tier-25][0],LOOKS[tier-25][1],LOOKS[tier-25][3]))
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
      d.point((5+xx,4+yy),fill=body.getpixel(((9+xx)*S+S//2,(9+yy)*S+S//2)))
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
    c=rgb(LOOKS[tier-25][0]) if q[0]>q[2]+30 and q[1]>q[2]+20 else rgb(LOOKS[tier-25][1])
    if min(q[:3])>165:c=rgb(LOOKS[tier-25][3])
    atlas.putpixel((xx,yy),shade(c,.65+.45*max(q[:3])/255))
 atlas=atlas.resize((256,256),Image.Resampling.NEAREST)
 atlas.paste(body.resize((128,64),Image.Resampling.BOX),(0,0))
 # Keep original normalized Gecko UV positions and inner hardware.
 atlas.paste(legs.crop((0,16*S,16*S,32*S)).resize((32,32),Image.Resampling.BOX),(0,96))
 # Four static material swatches for the extra geometry, in the existing
 # 128-unit atlas UV grid. Match wings/horns/capes rather than tint everything.
 detail_colors=[rgb(LOOKS[tier-25][3]),rgb(LOOKS[tier-25][0]),rgb(LOOKS[tier-25][2]),rgb(LOOKS[tier-25][1])]
 if tier==33:detail_colors[1]=(139,19,29)
 if tier==34:detail_colors[1]=(15,17,22)
 for index,color in enumerate(detail_colors):
  xx=224+index*8
  ImageDraw.Draw(atlas).rectangle((xx,224,xx+7,231),fill=shade(color,1.02))
 atlas.save(A/f"textures/entity/{vkey}.png")
 model=read(A/"geckolib/models/entity/power_armor_visual_mk24.geo.json")
 geo=model["minecraft:geometry"][0];geo["description"]["identifier"]="geometry."+vkey
 geo["description"]["visible_bounds_width"]=5 if tier==47 else 3.5
 geo["description"]["visible_bounds_height"]=4.5
 idx={b["name"]:b for b in geo["bones"]}
 for i,(parent,x,y,z,ww,hh,dd,rot) in enumerate(extras(style[-1])):
  if parent in ("left_arm","right_arm"):
   bone=idx[parent];px,py,pz=bone["pivot"]
   origin=[px-x-ww,py-y-hh,pz+z]
  else:
   py=25 if parent=="head" else 24
   bone=idx["helmet" if parent=="head" else "spine"]
   origin=[x,py-y-hh,z]
  material=2 if parent in ("left_arm","right_arm") else 1
  if style[-1] in ("wings","horns","spikes","eldritch") and parent not in ("left_arm","right_arm"):material=0
  if style[-1] in ("bat","hood") and parent=="body":material=3
  uvx=112+material*4
  bone.setdefault("cubes",[]).append({"origin":origin,"size":[ww,hh,dd],"pivot":[origin[0]+ww/2,origin[1]+hh/2,origin[2]+dd/2],"rotation":[0,0,-round(rot*57.29578,4)],"uv":{side:{"uv":[uvx,112],"uv_size":[1,1]} for side in ("north","south","east","west","up","down")},"inflate":0})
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
 with Image.open(p) as im: assert im.size==((64,64) if t<=24 else (64*S,64*S)),(t,im.size)
print("V47_FIRSTPERSON_ARM_TEXTURE_CACHE_MK1_TO_MK48_PASS")
for t in range(25,49):
 for layer in ("humanoid","humanoid_leggings"):
  with Image.open(A/f"textures/entity/equipment/{layer}/power_armor_mk{t}.png") as im:
   assert im.size==(256,128),(t,layer,im.size)
   assert len(im.getcolors(im.width*im.height))>32,(t,layer,"insufficient relief")
 assert len(extras(designs[t-25][-1]))<=12
print("V49_REFERENCE_ART_24_NATIVE_UV_SETS_LEGACY_SHA256_UNCHANGED_PASS")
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
