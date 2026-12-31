#!/usr/bin/env python3
"""v38: native locator registry, uncapped scanner activation and village workshop."""
import copy, gzip, json, os, struct
from pathlib import Path
from PIL import Image, ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]); D=R/"data/obsidiannetwork"; A=R/"assets/obsidiannetwork"
O="obsidiannetwork:"; M="minecraft:"
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def read(p):return json.loads(p.read_text("utf8"))
def edit(p,a,b):
 s=p.read_text("utf8");assert s.count(a)==1,(str(p),a,s.count(a));p.write_text(s.replace(a,b,1),"utf8")
def java(p,s):
 p=J/p;assert not p.exists(),p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf8")
# Native searches: four times original radius; nearby biome precision stays unchanged.
p=J/"building/V37LocatorNet.java"
edit(p," private static final java.util.WeakHashMap<ServerPlayer,Integer> cooldown=new java.util.WeakHashMap<>();\n private static final java.util.WeakHashMap<net.minecraft.server.MinecraftServer,Integer> global=new java.util.WeakHashMap<>();",''' private record Cached(String target,net.minecraft.resources.ResourceKey<net.minecraft.world.level.Level> dimension,BlockPos origin,int tick,BlockPos found){}
 private static final java.util.WeakHashMap<ServerPlayer,Cached> cache=new java.util.WeakHashMap<>();''')
edit(p,'''  Integer last=cooldown.get(p),busy=global.get(server);
  if(last!=null&&(long)now-last<200||busy!=null&&(long)now-busy<20){p.sendOverlayMessage(Component.literal("Scanner cooling down."));return;}
  cooldown.put(p,now);global.put(server,now);
  BlockPos found=null;''','''  BlockPos origin=p.blockPosition();
  Cached previous=cache.get(p);
  if(previous!=null&&previous.target().equals((item.structure?"s:":"b:")+id)&&previous.dimension().equals(w.dimension())&&previous.origin().equals(origin)&&(long)now-previous.tick()>=0&&(long)now-previous.tick()<20){
   NetworkBlueprintItem.write(p.getMainHandItem(),"xsx_locator_target",id.toString());
   show(p,item,id,previous.found());
   return;
  }
  BlockPos found=null;''')
edit(p,"p.blockPosition(),8,false","origin,32,false")
edit(p,"var result=w.findClosestBiome3d(h->h.is(key),p.blockPosition(),4096,64,64);","var result=w.findClosestBiome3d(h->h.is(key),origin,4096,64,64);\n    if(result==null)result=w.findClosestBiome3d(h->h.is(key),origin,16384,128,64);")
edit(p,'''  if(found==null){p.sendOverlayMessage(Component.literal("No "+(item.structure?"structure":"biome")+" within scan range."));return;}
  PacketDistributor.sendToPlayer(p,new Result(id.toString(),w.dimension().identifier().toString(),found));
 }''','''  cache.put(p,new Cached((item.structure?"s:":"b:")+id,w.dimension(),origin,now,found));
  show(p,item,id,found);
 }
 private static void show(ServerPlayer p,V37LocatorItem item,Identifier id,BlockPos found){
  if(found==null){p.sendOverlayMessage(Component.literal("No "+(item.structure?"structure":"biome")+" within scan range."));return;}
  PacketDistributor.sendToPlayer(p,new Result(id.toString(),p.level().dimension().identifier().toString(),found));
 }''')
# Preserve the existing native structure key and spacing. Give each other
# template a native structure key in the SAME weighted structure set.
pool=read(D/"worldgen/template_pool/reactor_facility.json")
base=read(D/"worldgen/structure/abandoned_reactor_facility.json")
sspath=D/"worldgen/structure_set/abandoned_reactor_facility.json"; ss=read(sspath)
all_ids=[]; groups={"single":[],"double":[],"triple":[]}; entries=[]
for i,row in enumerate(pool["elements"]):
 name=row["element"]["location"].split("/")[-1]
 ident="abandoned_reactor_facility" if i==0 else "reactor_facility/"+name
 sid=O+ident
 part=copy.deepcopy(base); part["start_pool"]=O+"reactor_facility/locate/"+name
 # Permit a root piece to enter native jigsaw assembly; no child pools exist.
 part["size"]=1; part["start_height"]={"absolute":0}
 put(D/"worldgen/template_pool/reactor_facility/locate"/(name+".json"),{"name":part["start_pool"],"fallback":M+"empty","elements":[dict(row,weight=1)]})
 put(D/"worldgen/structure"/(ident+".json"),part)
 entries.append({"structure":sid,"weight":row["weight"]});all_ids.append(sid)
 group="double" if name.startswith("site_2_") else "triple" if name.startswith("site_3_") else "single"
 groups[group].append(sid)
 if i==0:put(D/"tags/worldgen/structure/reactor_facility"/(name+".json"),{"replace":False,"values":[sid]})
assert len(entries)==114 and sum(x["weight"] for x in entries)==228
assert all(len(x)==38 for x in groups.values())
ss["structures"]=entries
# More frequent natural placements; one weighted attempt per cell as before.
ss["placement"]["spacing"]=24;ss["placement"]["separation"]=8
put(sspath,ss)
for k,values in dict(groups,reactor_facilities=all_ids).items():
 put(D/"tags/worldgen/structure"/(k+".json"),{"replace":False,"values":values})
p=J/"reactor/ReactorWorker.java"
edit(p,''' private static final ResourceKey<net.minecraft.world.level.levelgen.structure.Structure> FACILITY=
   ResourceKey.create(Registries.STRUCTURE,Identifier.parse("obsidiannetwork:abandoned_reactor_facility"));''',''' private static final net.minecraft.tags.TagKey<net.minecraft.world.level.levelgen.structure.Structure> FACILITY=
   net.minecraft.tags.TagKey.create(Registries.STRUCTURE,Identifier.parse("obsidiannetwork:reactor_facilities"));''')
# Village workshop: genuine villagers, three POIs, five data-driven trade sets
# per profession. All IDs for offered mod items are resolved from generated
# item assets, not guessed at runtime.
def item(*choices):
 for k in choices:
  if (A/"items"/(k+".json")).is_file():return O+k
 raise RuntimeError("Missing registered item asset: "+repr(choices))
prof=[
 ("network_technician","Network Technician","storage_drive",(52,114,160)),
 ("network_engineer","Network Engineer","template_creator",(131,76,158)),
 ("network_nuclear_engineer","Network Nuclear Engineer","reactor_controller",(180,137,38))]
def sale(cost,count,*ids):return (M+"emerald",cost,item(*ids),count)
def buy(cost,*ids):return (item(*ids),cost,M+"emerald",1)
# Use known v37 items with existing assets and select compatible aliases when needed.
trade_rows=[
 [[sale(4,4,"item_cable","network_cable","cable"),sale(5,4,"fluid_cable","network_fluid_cable")],
  [sale(10,1,"item_importer","importer","network_importer"),sale(10,1,"item_exporter","exporter","network_exporter")],
  [sale(16,1,"storage_cell_1k","item_storage_cell_1k","storage_cell_4k"),sale(18,1,"storage_drive")],
  [sale(24,1,"storage_cell_16k","storage_cell_4k","storage_cell_64k"),sale(20,1,"wireless_range_upgrade_1")],
  [sale(40,1,"storage_cell_64k","storage_cell_256k","storage_cell_16k"),sale(32,1,"wireless_range_upgrade_2")]],
 [[sale(6,1,"template_creator"),sale(6,1,"network_biome_scanner")],
  [sale(12,1,"network_structure_scanner"),sale(12,1,"crafting_terminal")],
  [sale(18,1,"ore_refinery","network_ore_refinery","template_manager"),sale(22,1,"network_controller")],
  [sale(28,1,"network_copy_paster"),sale(24,1,"energy_cell","network_energy_cell","storage_drive")],
  [sale(40,1,"template_manager","network_controller"),sale(36,1,"network_copy_paster")]],
 [[buy(8,"raw_uranium"),sale(4,2,"raw_uranium")],
  [sale(8,1,"uranium_rod"),sale(10,1,"reactor_casing","reactor_wall","reactor_controller")],
  [sale(16,1,"dual_uranium_rod"),sale(16,2,"powerbank_casing","powerbank_wall","powerbank_controller")],
  [sale(28,1,"quad_uranium_rod"),sale(24,1,"reactor_controller")],
  [sale(40,1,"powerbank_controller"),sale(28,1,"quad_uranium_rod")]]]
for (ident,label,block,color),levels in zip(prof,trade_rows):
 assert (A/"blockstates"/(block+".json")).exists(),block
 for level,trades in enumerate(levels,1):
  values=[]
  for i,(want,wcount,give,gcount) in enumerate(trades):
   tid=ident+"/level_"+str(level)+"/offer_"+str(i+1);values.append(O+tid)
   put(D/"villager_trade"/(tid+".json"),{"wants":{"id":want,"count":wcount},"gives":{"id":give,"count":gcount},"max_uses":max(2,12-2*level),"xp":[2,5,10,15,20][level-1],"reputation_discount":0.05})
  tagid=ident+"/level_"+str(level)
  put(D/"tags/villager_trade"/(tagid+".json"),{"replace":False,"values":values})
  put(D/"trade_set"/(tagid+".json"),{"trades":"#"+O+tagid,"amount":len(values),"allow_duplicates":False})
 for loc in ("en_us","de_de"):
  p=A/"lang"/(loc+".json");lang=read(p);lang["entity.obsidiannetwork.villager."+ident]=label;put(p,lang)
 # Transparent profession clothing overlay; leave skin and nose untouched.
 im=Image.new("RGBA",(64,64),(0,0,0,0));dr=ImageDraw.Draw(im)
 for rect in [(16,20,39,38),(40,20,63,36),(0,40,31,47)]:
  dr.rectangle(rect,fill=color+(255,))
 dr.rectangle((21,21,34,24),fill=(34,40,52,255));dr.line((27,25,27,37),fill=(220,226,231,255),width=1)
 dr.rectangle((30,25,34,28),fill=(48,48,52,255));dr.point((32,26),fill=(124,245,203,255))
 dr.line((18,34,37,34),fill=(38,45,53,255),width=2)
 for kind in ("villager","zombie_villager"):
  out=A/"textures/entity"/kind/"profession"/(ident+".png");out.parent.mkdir(parents=True,exist_ok=True);im.save(out)
  put(out.with_suffix(".png.mcmeta"),{"villager":{"hat":"none"}})
poitag=R/"data/minecraft/tags/point_of_interest_type/acquirable_job_site.json"
old=read(poitag) if poitag.exists() else {"replace":False,"values":[]}
old["values"]+= [O+x[0] for x in prof if O+x[0] not in old["values"]];put(poitag,old)
java("village/V38Professions.java",r'''package dev.obsidiannetwork.village;
import com.google.common.collect.ImmutableSet;
import it.unimi.dsi.fastutil.ints.Int2ObjectOpenHashMap;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.ai.village.poi.PoiType;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.item.trading.TradeSet;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.registries.RegisterEvent;
import java.util.Set;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V38Professions {
 private static final String[] IDS={"network_technician","network_engineer","network_nuclear_engineer"};
 private static final String[] BLOCKS={"storage_drive","template_creator","reactor_controller"};
 private static Identifier id(String path){return Identifier.fromNamespaceAndPath("obsidiannetwork",path);}
 @SubscribeEvent public static void register(RegisterEvent e){
  e.register(Registries.POINT_OF_INTEREST_TYPE,helper->{
   for(int i=0;i<IDS.length;i++){
    var block=BuiltInRegistries.BLOCK.getValue(id(BLOCKS[i]));
    helper.register(id(IDS[i]),new PoiType(Set.copyOf(block.getStateDefinition().getPossibleStates()),1,1));
   }
  });
  e.register(Registries.VILLAGER_PROFESSION,helper->{
   for(String name:IDS){
    var poi=ResourceKey.create(Registries.POINT_OF_INTEREST_TYPE,id(name));
    var levels=new Int2ObjectOpenHashMap<ResourceKey<TradeSet>>();
    for(int i=1;i<=5;i++)levels.put(i,ResourceKey.create(Registries.TRADE_SET,id(name+"/level_"+i)));
    helper.register(id(name),new VillagerProfession(Component.translatable("entity.obsidiannetwork.villager."+name),h->h.is(poi),h->h.is(poi),ImmutableSet.of(),ImmutableSet.of(),null,levels));
   }
  });
 }
}
''')
# Add one actual jigsaw building to each live village house pool without
# overwriting vanilla or other mods' data. Accessors avoid reflection.
java("mixin/V38VillagePoolAccessor.java",r'''package dev.obsidiannetwork.mixin;
import com.mojang.datafixers.util.Pair;
import it.unimi.dsi.fastutil.objects.ObjectArrayList;
import java.util.List;
import net.minecraft.world.level.levelgen.structure.pools.StructurePoolElement;
import net.minecraft.world.level.levelgen.structure.pools.StructureTemplatePool;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Mutable;
import org.spongepowered.asm.mixin.gen.Accessor;
@Mixin(StructureTemplatePool.class)
public interface V38VillagePoolAccessor {
 @Accessor("rawTemplates") List<Pair<StructurePoolElement,Integer>> xsx$raw();
 @Mutable @Accessor("rawTemplates") void xsx$raw(List<Pair<StructurePoolElement,Integer>> list);
 @Accessor("templates") ObjectArrayList<StructurePoolElement> xsx$templates();
 @Accessor("maxSize") void xsx$maxSize(int value);
}
''')
mix=R/"obsidiannetwork.mixins.json";config=read(mix);assert "V38VillagePoolAccessor" not in config["mixins"];config["mixins"].append("V38VillagePoolAccessor");put(mix,config)
java("village/V38VillagePools.java",r'''package dev.obsidiannetwork.village;
import dev.obsidiannetwork.mixin.V38VillagePoolAccessor;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.levelgen.structure.pools.StructureTemplatePool;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.server.ServerAboutToStartEvent;
import com.mojang.datafixers.util.Pair;
import java.util.ArrayList;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V38VillagePools{
 private static final String[] TYPES={"plains","desert","savanna","snowy","taiga"};
 @SubscribeEvent public static void append(ServerAboutToStartEvent e){
  var registry=e.getServer().registryAccess().lookupOrThrow(Registries.TEMPLATE_POOL);
  var source=registry.get(ResourceKey.create(Registries.TEMPLATE_POOL,Identifier.parse("obsidiannetwork:network_village_workshop"))).orElseThrow().value();
  var entry=((V38VillagePoolAccessor)(Object)source).xsx$raw().get(0).getFirst();
  for(String type:TYPES){
   var holder=registry.get(ResourceKey.create(Registries.TEMPLATE_POOL,Identifier.parse("minecraft:village/"+type+"/houses")));
   if(holder.isEmpty())continue;
   var pool=(V38VillagePoolAccessor)(Object)holder.get().value();
   if(pool.xsx$raw().stream().anyMatch(p->p.getFirst()==entry||p.getFirst().toString().contains("obsidiannetwork:network_village_workshop")))continue;
   var raw=new ArrayList<>(pool.xsx$raw());
   raw.add(Pair.of(entry,3));pool.xsx$raw(raw);
   for(int i=0;i<3;i++)pool.xsx$templates().add(entry);
   pool.xsx$maxSize(-1);
  }
 }
}
''')
# Reuse v37's tested NBT encoder, not its generation side effects.
src=Path(__file__).with_name("apply-v179-v37-reactor-facilities.py").read_text("utf8")
AIR=(M+"air",())
scope={"struct":struct,"gzip":gzip,"AIR":AIR}
exec(src[src.index("def tag("):src.index('workers=["lab_white"')],scope)
def state(name,**props):return (name if ":" in name else M+name,tuple(sorted(props.items())))
blocks={};be={};entities=[];W,H,L=13,7,11
def b(x,y,z,name,**props):blocks[(x,y,z)]=state(name,**props)
for x in range(W):
 for z in range(L):
  b(x,0,z,"polished_andesite")
  if 1<=z<=9 and 1<=x<=11:
   b(x,5,z,"smooth_stone")
   b(x,6,z,"smooth_stone_slab",type="bottom",waterlogged="false")
   for y in range(1,5):
    if x in (1,11) or z in (1,9):
     if z==1 and x in (6,7) and y in (1,2):continue
     b(x,y,z,"light_blue_stained_glass" if y in (2,3) and ((x+z)%3!=0) else "gray_concrete")
for x in (3,6,9):
 b(x,0,0,"stone_bricks");b(x,4,5,"sea_lantern")
for x,(_,_,work,_) in zip((3,6,9),prof):
 b(x,1,8,O+work)
 b(x,1,3,"blue_bed",part="foot",facing="south",occupied="false")
 b(x,1,4,"blue_bed",part="head",facing="south",occupied="false")
for x,(ident,_,_,_) in zip((3,6,9),prof):
 entities.append({"pos":(9,(6,[x+.5,1.,6.5])),"blockPos":(9,(3,[x,1,6])),"nbt":(10,{"id":(8,M+"villager"),"VillagerData":(10,{"type":(8,M+"plains"),"profession":(8,O+ident),"level":(3,1)}),"VillagerDataFinalized":(1,1),"Xp":(3,1),"PersistenceRequired":(1,1)})})
b(6,1,0,"jigsaw",orientation="north_up")
be[(6,1,0)]={"id":(8,M+"jigsaw"),"name":(8,M+"house"),"target":(8,M+"empty"),"pool":(8,M+"empty"),"final_state":(8,M+"air"),"joint":(8,"rollable"),"selection_priority":(3,0),"placement_priority":(3,0)}
scope["encode"](D/"structure/network_village_workshop.nbt",[W,H,L],blocks,be,entities)
put(D/"worldgen/template_pool/network_village_workshop.json",{"name":O+"network_village_workshop","fallback":M+"empty","elements":[{"weight":1,"element":{"element_type":M+"single_pool_element","location":O+"network_village_workshop","processors":M+"empty","projection":"rigid"}}]})
# Vanilla villages are multi-piece structures. Expose the actual workshop
# piece through a literal under the existing vanilla locate structure command.
java("village/V38WorkshopLocate.java",r'''package dev.obsidiannetwork.village;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import java.util.HashSet;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V38WorkshopLocate {
 public static final String ID="obsidiannetwork:network_village_workshop";
 @SubscribeEvent public static void register(RegisterCommandsEvent e){
  e.getDispatcher().register(Commands.literal("locate").then(Commands.literal("structure").then(
   Commands.literal(ID).executes(ctx->{
    var source=ctx.getSource();
    var origin=BlockPos.containing(source.getPosition());
    var result=find(source.getLevel(),origin);
    if(result==null){source.sendFailure(Component.literal("No Network Village Workshop found in search area."));return 0;}
    int distance=(int)Math.hypot(result.getX()-origin.getX(),result.getZ()-origin.getZ());
    source.sendSuccess(()->Component.literal("The nearest located Network Village Workshop is at ["+result.getX()+", "+result.getY()+", "+result.getZ()+"] ("+distance+" blocks away)"),false);
    return distance;
   }))));
 }
 public static BlockPos find(ServerLevel level,BlockPos origin){
  var registry=level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
  var villages=registry.get(TagKey.create(Registries.STRUCTURE,Identifier.parse("minecraft:village")));
  if(villages.isEmpty())return null;
  var generator=level.getChunkSource().getGenerator();
  var visited=new HashSet<Long>();
  BlockPos best=null;long bestDistance=Long.MAX_VALUE;
  // Bounded, on-demand search of village starts; no full terrain generation.
  // Search the centre first, then rings of independent village query origins.
  for(int ring=0;ring<=4;ring++){
   for(int dx=-ring;dx<=ring;dx++)for(int dz=-ring;dz<=ring;dz++){
    if(Math.max(Math.abs(dx),Math.abs(dz))!=ring)continue;
    var result=generator.findNearestMapStructure(level,villages.get(),origin.offset(dx*640,0,dz*640),8,false);
    if(result==null)continue;
    var pos=result.getFirst();int cx=pos.getX()>>4,cz=pos.getZ()>>4;
    long packed=((long)cx<<32)^(cz&0xffffffffL);
    if(!visited.add(packed))continue;
    var chunk=level.getChunk(cx,cz,ChunkStatus.STRUCTURE_STARTS);
    var start=chunk.getStartForStructure(result.getSecond().value());
    if(start==null||!start.isValid())continue;
    for(var piece:start.getPieces()){
     if(!(piece instanceof PoolElementStructurePiece pool)||!pool.getElement().toString().contains(ID))continue;
     var candidate=piece.getBoundingBox().getCenter();
     long x=(long)candidate.getX()-origin.getX(),z=(long)candidate.getZ()-origin.getZ(),d=x*x+z*z;
     if(d<bestDistance){best=candidate;bestDistance=d;}
    }
   }
   if(best!=null&&ring>=1)return best;
  }
  return best;
 }
}
''')

assert len(entities)==3 and len(trade_rows)==3 and all(len(x)==5 for x in trade_rows)
print("V38_SCANNER_4X_NO_COOLDOWN_114_LOCATABLE_SITES_3_VILLAGER_PROFESSIONS_SOURCE_PASS")
