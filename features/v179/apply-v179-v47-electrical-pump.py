#!/usr/bin/env python3
"""V47 pump: bounded 64x64x64 search, transient chunk tickets and one fluid.
Preserve legacy block id, water saves, energy, speed upgrades and output port."""
import os,json,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
def once(s,a,b):
 assert s.count(a)==1,(a[:180],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");n=fn(s);assert n!=s,rel;p.write_text(n,"utf8")
(J/"pump/V47PumpTickets.java").write_text(r'''package dev.obsidiannetwork.pump;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.level.ChunkPos;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.registries.RegisterEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V47PumpTickets{
 private V47PumpTickets(){}
 private static final int RADIUS=2,MAX_CHUNKS=4;
 private static final TicketType TARGET=new TicketType(TicketType.NO_TIMEOUT,TicketType.FLAG_LOADING|TicketType.FLAG_KEEP_DIMENSION_ACTIVE,false);
 private record Lease(long chunk,long refreshed){}
 private static final class State{
  final Map<BlockPos,Lease> leases=new HashMap<>();
  final Map<Long,Integer> refs=new HashMap<>();
  long requestTick=Long.MIN_VALUE,scanTick=Long.MIN_VALUE;
  int remaining;
 }
 private static final Map<ServerLevel,State> STATES=new WeakHashMap<>();
 private static State state(ServerLevel w){return STATES.computeIfAbsent(w,k->new State());}
 @SubscribeEvent public static void register(RegisterEvent e){
  e.register(Registries.TICKET_TYPE,h->h.register(Identifier.fromNamespaceAndPath("obsidiannetwork","v47_pump_target"),TARGET));
 }
 static void release(ServerLevel w,BlockPos at){
  State s=STATES.get(w);if(s==null)return;
  Lease lease=s.leases.remove(at);if(lease==null)return;
  long key=lease.chunk();
  int refs=s.refs.getOrDefault(key,1)-1;
  if(refs>0)s.refs.put(key,refs);
  else{s.refs.remove(key);w.getChunkSource().removeTicketWithRadius(TARGET,ChunkPos.unpack(key),RADIUS);}
 }
 static boolean ready(ServerLevel w,BlockPos at,BlockPos target){
  long key=ChunkPos.pack(target);
  if(key==ChunkPos.pack(at)){release(w,at);return w.hasChunkAt(target);}
  State s=state(w);Lease old=s.leases.get(at);long now=w.getGameTime();
  if(old==null||old.chunk()!=key){
   release(w,at);
   if(w.hasChunkAt(target))return true;
   Integer refs=s.refs.get(key);
   if(refs==null){
    if(s.refs.size()>=MAX_CHUNKS||s.requestTick==now)return false;
    s.requestTick=now;
    w.getChunkSource().addTicketWithRadius(TARGET,ChunkPos.unpack(key),RADIUS);
    s.refs.put(key,1);
   }else s.refs.put(key,refs+1);
  }
  s.leases.put(at.immutable(),new Lease(key,now));
  return w.hasChunkAt(target);
 }
 static int scanBudget(ServerLevel w){
  State s=state(w);long now=w.getGameTime();
  if(s.scanTick!=now){s.scanTick=now;s.remaining=4096;}
  int n=Math.min(1024,s.remaining);s.remaining-=n;return n;
 }
 @SubscribeEvent public static void cleanup(ServerTickEvent.Post e){
  for(ServerLevel w:e.getServer().getAllLevels()){
   State s=STATES.get(w);if(s==null||s.leases.isEmpty())continue;
   long now=w.getGameTime();
   var expired=new ArrayList<BlockPos>();
   for(var entry:s.leases.entrySet())if(now-entry.getValue().refreshed()>40)expired.add(entry.getKey());
   for(var at:expired)release(w,at);
  }
 }
 @SubscribeEvent public static void stopped(ServerStoppedEvent e){STATES.clear();}
}
''',"utf8")
def be(s):
 s=once(s,"private int water=0;",r'''private int water=0;
 private net.minecraft.world.level.material.Fluid fluid=net.minecraft.world.level.material.Fluids.WATER;
 private BlockPos source=null;
 private int scanChunk=0,scanOffset=0;
 private long retryAt=0L;
 public String guiFluid(){
  var id=BuiltInRegistries.FLUID.getKey(fluid);
  return water<=0?"EMPTY":id==null?"FLUID":id.getPath().replace('_',' ').toUpperCase(java.util.Locale.ROOT);
 }''')
 s=once(s,'return "Electric Water Pump | "+energy','return "Electrical Pump | "+energy')
 a=s.index(" private static boolean hasSource(")
 b=s.index(" private final net.neoforged.neoforge.transfer.transaction.SnapshotJournal<Long>",a)
 s=s[:a]+r''' private boolean compatible(FluidState f){
  return f.isSource()&&!f.isEmpty()&&(water==0||fluid==f.getType());
 }
 // Only vanilla water is renewable. For all other fluids, require an actual
 // removable liquid source, not a fluid held inside another solid block.
 private boolean usableSource(ServerLevel w,BlockPos at,FluidState f){
  if(!compatible(f))return false;
  if(f.getType()==net.minecraft.world.level.material.Fluids.WATER)return true;
  BlockState state=w.getBlockState(at);
  return !state.hasBlockEntity()&&state.getBlock()==f.createLegacyBlock().getBlock();
 }
 private boolean drainSource(ServerLevel w){
  if(source==null||!w.hasChunkAt(source))return false;
  FluidState f=w.getFluidState(source);
  if(!usableSource(w,source,f)||f.getType()!=fluid){source=null;return false;}
  if(fluid==net.minecraft.world.level.material.Fluids.WATER)return true;
  BlockPos at=source;
  source=null;
  // A successful world mutation is required before committing any FE or mB.
  return w.setBlock(at,net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(),3);
 }
 private boolean useSource(ServerLevel w,BlockPos here){
  if(source!=null){
   if(V47PumpTickets.ready(w,here,source)){
    FluidState f=w.getFluidState(source);
    if(usableSource(w,source,f)){fluid=f.getType();return true;}
    source=null;
   }else return false;
  }
  // Prefer adjacent sources. Water is renewable; other sources are drained.
  for(Direction side:Direction.values()){
   BlockPos at=here.relative(side);
   if(w.hasChunkAt(at)){
    FluidState f=w.getFluidState(at);
    if(usableSource(w,at,f)){source=at.immutable();fluid=f.getType();return true;}
   }
  }
  long now=w.getGameTime();
  if(now<retryAt)return false;
  int minX=here.getX()-32,minZ=here.getZ()-32;
  int minY=Math.max(w.getMinY(),here.getY()-32),maxY=Math.min(w.getMaxY(),here.getY()+31);
  int maxX=here.getX()+31,maxZ=here.getZ()+31;
  int cx0=minX>>4,cz0=minZ>>4,nx=(maxX>>4)-cx0+1,nz=(maxZ>>4)-cz0+1;
  int budget=V47PumpTickets.scanBudget(w);
  var at=new BlockPos.MutableBlockPos();
  while(budget>0&&scanChunk<nx*nz){
   int cx=cx0+scanChunk%nx,cz=cz0+scanChunk/nx;
   int x0=Math.max(minX,cx<<4),x1=Math.min(maxX,(cx<<4)+15);
   int z0=Math.max(minZ,cz<<4),z1=Math.min(maxZ,(cz<<4)+15);
   int width=x1-x0+1,depth=z1-z0+1,area=width*depth;
   if(!V47PumpTickets.ready(w,here,new BlockPos(x0,minY,z0)))return false;
   int volume=area*Math.max(0,maxY-minY+1);
   while(scanOffset<volume&&budget-->0){
    int i=scanOffset++,xz=i%area;
    at.set(x0+xz%width,minY+i/area,z0+xz/width);
    FluidState f=w.getFluidState(at);
    if(usableSource(w,at,f)){source=at.immutable();fluid=f.getType();return true;}
   }
   if(scanOffset>=volume){scanChunk++;scanOffset=0;V47PumpTickets.release(w,here);}
  }
  if(scanChunk>=nx*nz){scanChunk=0;scanOffset=0;retryAt=now+200L;V47PumpTickets.release(w,here);}
  return false;
 }
 public static void tick(Level level,BlockPos pos,BlockState state,ElectricWaterPumpBlockEntity be){
  if(!(level instanceof ServerLevel world))return;
  if(world.getGameTime()%40L==0L)world.sendBlockUpdated(pos,state,state,3);
  if(be.energy<200L||be.water>=MAX_WATER){be.drawing=false;V47PumpTickets.release(world,pos);return;}
  if(!be.useSource(world,pos)){be.drawing=false;return;}
  if(world.getGameTime()%20L!=0L)return;
  int batches=Math.min(1+be.speedLevel(),(MAX_WATER-be.water)/1000);
  batches=(int)Math.min((long)batches,be.energy/200L);
  if(batches<=0){be.drawing=false;V47PumpTickets.release(world,pos);return;}
  int completed=0;
  for(int i=0;i<batches;i++){
   if(i>0&&!be.useSource(world,pos))break;
   if(!be.drainSource(world))break;
   be.energy-=200L;
   be.water+=1000;
   completed++;
  }
  be.drawing=completed>0;
  if(completed>0){be.setChanged();V47PumpTickets.release(world,pos);}
 }
 @Override public void setRemoved(){
  if(level instanceof ServerLevel w)V47PumpTickets.release(w,worldPosition);
  super.setRemoved();
 }
'''+s[b:]
 s=once(s,"FluidResource.of(net.minecraft.world.level.material.Fluids.WATER)","FluidResource.of(fluid)")
 s=once(s,'out.putLong("pumpEnergy",energy);out.putInt("pumpWater",water);',r'''out.putLong("pumpEnergy",energy);out.putInt("pumpWater",water);
  var id=BuiltInRegistries.FLUID.getKey(fluid);
  if(id!=null)out.putString("pumpFluid",id.toString());''')
 s=once(s,'water=Math.max(0,Math.min(MAX_WATER,in.getIntOr("pumpWater",0)));',r'''water=Math.max(0,Math.min(MAX_WATER,in.getIntOr("pumpWater",0)));
  var id=net.minecraft.resources.Identifier.tryParse(in.getStringOr("pumpFluid","minecraft:water"));
  fluid=id==null?net.minecraft.world.level.material.Fluids.EMPTY:BuiltInRegistries.FLUID.getOptional(id).orElse(net.minecraft.world.level.material.Fluids.EMPTY);
  if(fluid==net.minecraft.world.level.material.Fluids.EMPTY){water=0;fluid=net.minecraft.world.level.material.Fluids.WATER;}
  source=null;scanChunk=0;scanOffset=0;retryAt=0;''')
 return s
edit("pump/ElectricWaterPumpBlockEntity.java",be)
edit("pump/ElectricWaterPumpBlock.java",lambda s:once(s,"xSxLabs Water Pump @","xSxLabs Electrical Pump @"))
edit("powerarmor/PowerArmorExitKeyClient.java",lambda s:once(s,"xSxLabs Water Pump @","xSxLabs Electrical Pump @"))
def gui(s):
 s=once(s,"ELECTRIC WATER PUMP","ELECTRICAL PUMP")
 # B436's GUI is subsequently smoothed: match the existing label rather
 # than replacing its live/smoothed value expression.
 s,n=re.subn(r'"WATER\s*"(?=\s*\+[^;\n]*pump\.guiWaterCapacity\(\))','pump.guiFluid()+"  "',s)
 assert n==1,("pump GUI fluid label",n)
 return s
edit("client/V174MachineScreen.java",gui)
for p in (R/"assets/obsidiannetwork/lang").glob("*.json"):
 v=json.loads(p.read_text("utf8"));changed=False
 for k in ("block.obsidiannetwork.electric_water_pump","item.obsidiannetwork.electric_water_pump"):
  if k in v:v[k]="Electrical Pump";changed=True
 if changed:p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
# 24 -> 29 chunks: 68.5% of previous random-spread density.
p=R/"data/obsidiannetwork/worldgen/structure_set/abandoned_reactor_facility.json"
v=json.loads(p.read_text("utf8"));assert v["placement"]["spacing"]==24,v
v["placement"]["spacing"]=29
p.write_text(json.dumps(v,indent=2)+"\n","utf8")
source=(J/"pump/ElectricWaterPumpBlockEntity.java").read_text("utf8")
assert "if(fluid==net.minecraft.world.level.material.Fluids.WATER)return true;" in source
assert "if(!be.drainSource(world))break;" in source
assert source.index("if(!be.drainSource(world))break;")<source.index("be.water+=1000;")
assert "be.water+=1000*batches;" not in source
print("V50_PUMP_WATER_RENEWABLE_OTHER_SOURCE_DRAIN_BEFORE_CREDIT_PASS")
print("V47_ELECTRICAL_PUMP_TRANSIENT_CHUNKS_64_CUBED_STRUCTURE_SPACING_SOURCE_PASS")
