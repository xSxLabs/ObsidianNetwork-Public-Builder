#!/usr/bin/env python3
"""Native worldgen: 19 original test plots, 19 repaired siblings, grouped sites.
No retrogen, tick scans or placement commands. Native structure spawns and creative eggs."""
import os,json,random,gzip,struct
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]); D=R/"data/obsidiannetwork"; A=R/"assets/obsidiannetwork"
scope={}
exec(compile(gzip.decompress(Path(__file__).with_name("reactor-layout-core.py.gz").read_bytes()),"reactor-layout-core.py","exec"),scope)
buildings=scope["buildings"]; state=scope["state"]; AIR=scope["AIR"]; O="obsidiannetwork:"; M="minecraft:"
def put(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,indent=2)+"\n","utf8")
def java(rel,s):
 p=J/rel;assert not p.exists(),rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf8")
def edit(rel,a,b):
 p=J/rel;s=p.read_text("utf8");assert s.count(a)==1,(rel,a,s.count(a));p.write_text(s.replace(a,b,1),"utf8")
def tag(t,v):
 if t==1:return struct.pack(">b",v)
 if t==3:return struct.pack(">i",v)
 if t==5:return struct.pack(">f",v)
 if t==6:return struct.pack(">d",v)
 if t==8:
  a=v.encode("utf8");return struct.pack(">H",len(a))+a
 if t==9:
  a,items=v;return bytes([a])+struct.pack(">i",len(items))+b"".join(tag(a,i) for i in items)
 if t==10:return b"".join(bytes([a])+tag(8,k)+tag(a,val) for k,(a,val) in v.items())+b"\0"
 raise ValueError(t)
def encode(path,size,blocks,be,entities):
 pal=[AIR]+sorted(set(blocks.values())-{AIR});ix={s:i for i,s in enumerate(pal)}
 pp=[]
 for name,props in pal:
  q={"Name":(8,name)}
  if props:q["Properties"]=(10,{k:(8,v) for k,v in props})
  pp.append(q)
 bb=[]
 for y in range(size[1]):
  for z in range(size[2]):
   for x in range(size[0]):
    pos=(x,y,z);q={"pos":(9,(3,list(pos))),"state":(3,ix[blocks.get(pos,AIR)])}
    if pos in be:q["nbt"]=(10,be[pos])
    bb.append(q)
 data={"DataVersion":(3,4790),"size":(9,(3,size)),"palette":(9,(10,pp)),"blocks":(9,(10,bb)),"entities":(9,(10,entities))}
 path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(b"\x0a\x00\x00"+tag(10,data),mtime=0))
workers=["lab_white","hazmat_yellow","hazmat_orange","coat_black","coat_blue"]
# Native ZombieVillager types, structure-only natural spawning; no summon command.
anchor="   public static final DeferredItem<dev.obsidiannetwork.item.NetworkElytraItem> NETWORK_ELYTRA"
registrations=""
for k in workers:
 registrations+=f'''   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.entity.EntityType<?>,net.minecraft.world.entity.EntityType<dev.obsidiannetwork.reactor.ReactorWorker>> REACTOR_WORKER_{k.upper()} =
      ARMOR_VISUAL_ENTITIES.registerEntityType("zombified_reactor_worker_{k}",dev.obsidiannetwork.reactor.ReactorWorker::new,net.minecraft.world.entity.MobCategory.MONSTER,
       b->b.sized(.6F,1.95F).eyeHeight(1.74F).clientTrackingRange(8).updateInterval(3).noSummon().notInPeaceful());
'''
edit("ObsidianNetwork.java",anchor,registrations+anchor)
# Creative spawn eggs: no crafting recipe, loot drop or survival distribution.
egg_fields=""
egg_tab=""
for k in workers:
 egg_fields+=f'''   public static final DeferredItem<net.minecraft.world.item.SpawnEggItem> REACTOR_WORKER_EGG_{k.upper()} =
     ITEMS.registerItem("zombified_reactor_worker_{k}_spawn_egg",p->new net.minecraft.world.item.SpawnEggItem(p.spawnEgg(REACTOR_WORKER_{k.upper()}.get())));
'''
 egg_tab+=f"            output.accept((ItemLike)REACTOR_WORKER_EGG_{k.upper()}.get());\n"
edit("ObsidianNetwork.java",anchor,egg_fields+anchor)
edit("ObsidianNetwork.java","            output.accept((ItemLike)V179_BAKED_BREAD.get());",egg_tab+"            output.accept((ItemLike)V179_BAKED_BREAD.get());")
# 26.1 controls sunlight combustion through the BURN_IN_DAYLIGHT entity tag.
# Preserve other undead behaviour, but never add workers to that tag.
for t in ("undead","zombies","sensitive_to_smite","inverted_healing_and_harm","ignores_poison_and_regen"):
 put(R/"data/minecraft/tags/entity_type"/(t+".json"),{"replace":False,"values":[O+"zombified_reactor_worker_"+k for k in workers]})
for k in workers:
 ident="zombified_reactor_worker_"+k+"_spawn_egg"
 put(A/"items"/(ident+".json"),{"model":{"type":"minecraft:model","model":"minecraft:item/zombie_villager_spawn_egg"}})

java("reactor/ReactorWorker.java",r'''package dev.obsidiannetwork.reactor;
import dev.obsidiannetwork.ObsidianNetwork;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.zombie.Zombie;
import net.minecraft.world.entity.monster.zombie.ZombieVillager;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.event.entity.RegisterSpawnPlacementsEvent;
import net.minecraft.world.entity.SpawnPlacementTypes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
/** A structure-bound native zombie villager. No added ticking or scans. */
@EventBusSubscriber(modid="obsidiannetwork")
public final class ReactorWorker extends ZombieVillager{
 public ReactorWorker(EntityType<? extends ZombieVillager> type,Level level){super(type,level);}
 private static final ResourceKey<net.minecraft.world.level.levelgen.structure.Structure> FACILITY=
   ResourceKey.create(Registries.STRUCTURE,Identifier.parse("obsidiannetwork:abandoned_reactor_facility"));
 private static boolean workerSpawn(EntityType<ReactorWorker> type,ServerLevelAccessor access,EntitySpawnReason reason,BlockPos pos,RandomSource random){
  if(!Monster.checkAnyLightMonsterSpawnRules(type,access,reason,pos,random))return false;
  if(reason!=EntitySpawnReason.NATURAL)return false;
  if(!(access instanceof ServerLevel w)||!w.hasChunkAt(pos))return false;
  if(!w.structureManager().getStructureWithPieceAt(pos,h->h.is(FACILITY)).isValid())return false;
  return w.getEntitiesOfClass(ReactorWorker.class,new net.minecraft.world.phys.AABB(pos).inflate(16,8,16),e->e.isAlive()).size()<8;
 }
 @SubscribeEvent public static void spawnPlacements(RegisterSpawnPlacementsEvent e){
'''+ "\n".join("  e.register(ObsidianNetwork.REACTOR_WORKER_"+k.upper()+".get(),SpawnPlacementTypes.ON_GROUND,Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,ReactorWorker::workerSpawn,RegisterSpawnPlacementsEvent.Operation.REPLACE);" for k in workers)+r'''
 }

 @SubscribeEvent public static void attributes(EntityAttributeCreationEvent e){
'''+ "\n".join("  e.put(ObsidianNetwork.REACTOR_WORKER_"+k.upper()+".get(),Zombie.createAttributes().build());" for k in workers)+r'''
 }
}
''')
java("client/V37ReactorWorkerRenderer.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.ObsidianNetwork;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.ZombieVillagerRenderer;
import net.minecraft.client.renderer.entity.state.ZombieVillagerRenderState;
import net.minecraft.resources.Identifier;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V37ReactorWorkerRenderer extends ZombieVillagerRenderer{
 private final Identifier texture;
 public V37ReactorWorkerRenderer(EntityRendererProvider.Context c,String skin){
  super(c);texture=Identifier.parse("obsidiannetwork:textures/entity/reactor_worker/"+skin+".png");
  // The uniform is part of the worker texture, not a random profession layer.
  // Keep vanilla renderer layers; the base uniform is supplied by this renderer.
 }
 @Override public Identifier getTextureLocation(ZombieVillagerRenderState state){return texture;}
 @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers e){
'''+ "\n".join('  e.registerEntityRenderer(ObsidianNetwork.REACTOR_WORKER_'+k.upper()+'.get(),c->new V37ReactorWorkerRenderer(c,"'+k+'"));' for k in workers)+r'''
 }
}
''')
# Original pixel-art zombie-villager uniforms; no borrowed textures.
for i,(k,cloth) in enumerate(zip(workers,[(214,216,211),(206,170,42),(205,111,35),(44,48,54),(40,80,126)])):
 im=Image.new("RGBA",(64,64),(0,0,0,0));dr=ImageDraw.Draw(im);rng=random.Random(700+i)
 # Broad UV regions for villager head, nose, body, arms and legs.
 def paint(rect,color):
  x0,y0,x1,y1=rect
  for y in range(y0,y1):
   for x in range(x0,x1):
    q=rng.randint(-13,13);dr.point((x,y),fill=tuple(max(0,min(255,v+q)) for v in color)+(255,))
 paint((0,0,32,18),(92,122,69) if i in (0,3,4) else cloth)
 paint((0,18,18,38),(49,51,48));paint((16,18,40,39),cloth)
 paint((40,16,64,40),cloth);paint((0,40,64,64),cloth)
 dr.rectangle((10,11,15,12),fill=(65,55,40));dr.point((10,11),fill=(224,74,53));dr.point((15,11),fill=(224,74,53))
 if i in (1,2):
  dr.rectangle((8,9,15,13),fill=(38,51,54));dr.line((9,10,14,10),fill=(110,167,161));dr.rectangle((10,14,13,16),fill=(66,69,65))
 else:
  dr.line((25,21,25,33),fill=(79,87,89));dr.rectangle((29,23,32,26),fill=(210,215,216))
 dr.rectangle((27,26,31,30),fill=(225,190,32));dr.point((29,28),fill=(25,26,22))
 for p in [(28,27),(28,29),(30,29)]:dr.point(p,fill=(25,26,22))
 dr.line((22,32,34,32),fill=(37,41,42));dr.line((42,31,54,31),fill=(37,41,42))
 for j in range(10):
  x=rng.randrange(18,36);y=rng.randrange(21,37);dr.point((x,y),fill=(96,73,54))
 out=A/"textures/entity/reactor_worker"/(k+".png");out.parent.mkdir(parents=True,exist_ok=True);im.save(out)
for lang in ("en_us","de_de"):
 path=A/"lang"/(lang+".json");d=json.loads(path.read_text("utf8"))
 for k in workers:
  d["entity.obsidiannetwork.zombified_reactor_worker_"+k]="Zombified Reactor Worker"
  d["item.obsidiannetwork.zombified_reactor_worker_"+k+"_spawn_egg"]="Reactor Worker Spawn Egg ("+k.replace("_"," ").title()+")"
 put(path,d)
def entry(item,weight=1,min_count=1,max_count=1):
 e={"type":"minecraft:item","name":item,"weight":weight}
 if min_count!=1 or max_count!=1:e["functions"]=[{"function":"minecraft:set_count","count":{"type":"minecraft:uniform","min":min_count,"max":max_count}}]
 return e
def pool(entries,condition=None):
 p={"rolls":1,"entries":entries}
 if condition:p["conditions"]=condition
 return p
kill=[{"condition":"minecraft:killed_by_player"}]
def chance(item,percent,lo=1,hi=1):
 return pool([entry(item,1,lo,hi)],kill+[{"condition":"minecraft:random_chance","chance":percent}])
# Ultra-rare group has exactly 112 / 100000 total odds; no Looting modifier.
rare=[entry(O+"wireless_range_upgrade_"+str(t),wt) for t,wt in [(1,20),(2,10),(3,10),(4,10)]]
rare += [entry(M+"netherite_ingot",30),entry(M+"nether_star",20),entry(O+"storage_cell_4m",10),entry(O+"multitool",1),entry(O+"hammer",1),{"type":"minecraft:empty","weight":99888}]
assert sum(e["weight"] for e in rare)==100000
loot={"type":"minecraft:entity","pools":[pool([entry(M+"rotten_flesh",1,0,2)]),chance(O+"raw_uranium",.65,1,3),chance(O+"uranium_rod",.15),chance(O+"dual_uranium_rod",.05),chance(O+"quad_uranium_rod",.01),pool(rare,kill)]}
for k in workers:put(D/"loot_table/entities"/("zombified_reactor_worker_"+k+".json"),loot)
# Copy exact tested templates, with deterministic repairs and storage-room additions.
def namespace_be(be):
 out={}
 for pos,data in be.items():
  n=dict(data)
  if "LootTable" in n:n["LootTable"]=(8,n["LootTable"][1].replace("xsxlabs_reactor_test:",O))
  out[pos]=n
 return out
def free_inside(b,blocks):
 bw=scope["configs"][b.i][2];bd=scope["configs"][b.i][3]
 return [(x,1,z) for x in range(5,bw+3) for z in range(8,bd+5)
  if blocks.get((x,1,z),AIR)==AIR and blocks.get((x,2,z),AIR)==AIR and blocks.get((x,0,z),AIR)!=AIR]
def variant(b,repaired):
 blocks=dict(b.b);be=namespace_be(b.be);rng=random.Random(58127+b.i)
 if repaired:
  bw,bd=scope["configs"][b.i][2:4]
  missing=[]
  # Refill ~30% of lost original roof/wall positions, not door openings.
  for x in range(4,bw+4):
   for z in range(6,bd+6):
    if blocks.get((x,6,z),AIR)==AIR:missing.append(((x,6,z),state("bricks")))
    if x in (4,bw+3) or z in (6,bd+5):
     for y in (3,4,5):
      if blocks.get((x,y,z),AIR)==AIR and not (z==6 and x in [4+q for q in b.doorxs]):
       missing.append(((x,y,z),state("gray_concrete")))
  # Restore missing upper fence bars without closing the gates.
  for x in range(b.w):
   for z in range(b.d):
    if blocks.get((x,1,z),AIR)[0]==M+"stone_bricks" and blocks.get((x,3,z),AIR)[0]==M+"iron_bars" and blocks.get((x,4,z),AIR)==AIR:
     missing.append(((x,4,z),blocks[x,3,z]))
  rng.shuffle(missing)
  for pos,st in missing[:round(.30*len(missing))]:blocks[pos]=st
 # Additional non-operational server-room fragments in selected facilities.
 if b.i in (2,8,10,11,13,17,18):
  additions=["storage_drive","crafting_terminal","template_creator","network_controller"]
  if not repaired:additions=additions[:2+(b.i%3)]
  candidates=free_inside(b,blocks);rng.shuffle(candidates)
  # Keep the controller isolated: no loaded cells and no energy source or connection.
  for kind in additions:
   pos=next((p for p in candidates if all(not blocks.get((p[0]+dx,1,p[2]+dz),AIR)[0].startswith(O) for dx,dz in [(1,0),(-1,0),(0,1),(0,-1)])),None)
   if pos is None:break
   candidates.remove(pos);blocks[pos]=state(O+kind)
 # No reactor/powerbank controller or loaded cell, even in repaired version.
 assert not any(st[0] in (O+"reactor_controller",O+"powerbank_controller") or "storage_cell" in st[0] for st in blocks.values())
 candidates=free_inside(b,blocks);rng.shuffle(candidates)
 count=rng.randint(3,8);assert len(candidates)>=count
 entities=[]
 for i,(x,y,z) in enumerate(candidates[:count]):
  ident=O+"zombified_reactor_worker_"+workers[(b.i+i)%5]
  entities.append({"pos":(9,(6,[x+.5,float(y),z+.5])),"blockPos":(9,(3,[x,y,z])),"nbt":(10,{"id":(8,ident),"PersistenceRequired":(1,1),"Tags":(9,(8,["xsxlabs_reactor_worker"]))})})
 return ((b.w,b.h,b.d),blocks,be,entities)
variants=[]
for b in buildings:
 put(D/"loot_table/chests"/(b.id+".json"),b.loot())
 for repaired in (False,True):
  ident=b.id+("_weathered" if repaired else "_ruined")
  v=variant(b,repaired);variants.append((ident,v))
  encode(D/"structure/reactor_facility"/(ident+".nbt"),list(v[0]),*v[1:])
put(D/"loot_table/barrels/maintenance.json",scope["barrel"])
assert len(variants)==38
# Composite single-template sites avoid recursive jigsaw expansion and ensure
# exact per-site distribution. At most 3 plots, arranged in an L shape.
def combine(vs):
 w,h,d=vs[0][0];offsets=[(0,0)]
 if len(vs)>=2:offsets.append((w+4,0))
 if len(vs)>=3:offsets.append((0,d+4))
 blocks={};be={};ents=[];W=H=L=0
 for (size,bb,nb,ee),(ox,oz) in zip(vs,offsets):
  W=max(W,ox+size[0]);H=max(H,size[1]);L=max(L,oz+size[2])
  blocks.update({(x+ox,y,z+oz):st for (x,y,z),st in bb.items()})
  be.update({(x+ox,y,z+oz):v for (x,y,z),v in nb.items()})
  for e in ee:
   x,y,z=e["pos"][1][1];bx,by,bz=e["blockPos"][1][1]
   ents.append(dict(e,pos=(9,(6,[x+ox,y,z+oz])),blockPos=(9,(3,[bx+ox,by,bz+oz]))))
 # Connect front access paths by a three-wide paved shared approach.
 if len(vs)>1:
  for x in range(W):
   for z in range(L):
    if (x,0,z) not in blocks and (z in (0,1,2) or x in (w,w+1,w+2)):
     blocks[x,0,z]=state("stone_bricks")
 assert W<=96 and L<=96
 return ([W,H,L],blocks,be,ents)
elements=[]
def pool_entry(id,weight):
 return {"weight":weight,"element":{"element_type":"minecraft:single_pool_element","location":O+"reactor_facility/"+id,"processors":"minecraft:empty","projection":"rigid"}}
for i,(ident,v) in enumerate(variants):
 elements.append(pool_entry(ident,3))
 for count,weight in ((2,2),(3,1)):
  others=[v]+[variants[(i+13*j)%38][1] for j in range(1,count)]
  name="site_"+str(count)+"_"+str(i).zfill(2)
  encode(D/"structure/reactor_facility"/(name+".nbt"),*combine(others))
  elements.append(pool_entry(name,weight))
assert len(elements)==114 and sum(e["weight"] for e in elements)==228
put(D/"worldgen/template_pool/reactor_facility.json",{"name":O+"reactor_facility","fallback":"minecraft:empty","elements":elements})
put(D/"tags/worldgen/biome/has_structure/reactor_facility.json",{"replace":False,"values":[M+x for x in ("plains","sunflower_plains","forest","birch_forest","dark_forest","taiga","old_growth_pine_taiga","old_growth_spruce_taiga","savanna","savanna_plateau","desert","snowy_plains","meadow","cherry_grove","windswept_hills","windswept_forest")]})
put(D/"worldgen/structure/abandoned_reactor_facility.json",{"type":"minecraft:jigsaw","biomes":"#"+O+"has_structure/reactor_facility","step":"surface_structures","spawn_overrides":{"monster":{"bounding_box":"piece","spawns":[{"type":O+"zombified_reactor_worker_"+k,"weight":10,"minCount":1,"maxCount":3} for k in workers]}},"terrain_adaptation":"beard_thin","start_pool":O+"reactor_facility","size":0,"start_height":{"absolute":-1},"project_start_to_heightmap":"WORLD_SURFACE_WG","max_distance_from_center":96,"use_expansion_hack":False})
put(D/"worldgen/structure_set/abandoned_reactor_facility.json",{"structures":[{"structure":O+"abandoned_reactor_facility","weight":1}],"placement":{"type":"minecraft:random_spread","spacing":34,"separation":8,"salt":194875301}})
print("V37_REACTOR_38_LAYOUTS_114_SITE_TEMPLATES_60_40_20_WEIGHT_NO_RETROGEN_SOURCE_PASS")
