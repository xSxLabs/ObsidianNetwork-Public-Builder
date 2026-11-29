#!/usr/bin/env python3
"""Autonomous mining in unloaded chunks. Persistent home, async rolling target."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/mining"
p=J/"V178MiningBuilderBE.java"
s=p.read_text("utf8")
def once(old,new):
    global s
    assert s.count(old)==1,("MINER_TICKET_DRIFT",old,s.count(old))
    s=s.replace(old,new,1)

once('if(!world.hasChunkAt(target))return "CHUNK UNLOADED";',
     'if(!world.hasChunkAt(target))return "LOADING TARGET CHUNK";')
# Keep home ticket for unfinished jobs, even when energy/redstone is paused.
# Keep output alive until buffered drops are exported. No new mining bypass.
anchor="public static void serverTick(Level level,BlockPos at,BlockState state,V178MiningBuilderBE machine){"
once(anchor,'''boolean autonomousActive(ServerLevel world){
  return owner!=null&&V178MiningShapeCard.validInWorld(bounds,world)
      &&V178Claims.mayMachineMine(world,worldPosition,owner)
      &&(cursor<bounds.volume()||occupiedSlots()>0);
 }
 public static void serverTick(Level level,BlockPos at,BlockState state,V178MiningBuilderBE machine){
  if(!(level instanceof ServerLevel world))return;
  boolean active=machine.autonomousActive(world);
  if(active)V178MiningChunkTickets.keepHome(world,at);
  else V178MiningChunkTickets.release(world,at);
  long before=machine.cursor;
  try{
   if(active)mineTick(level,at,state,machine);
   else if(machine.owner!=null)machine.output(world);
  }finally{
   if(machine.cursor!=before)machine.setChanged();
   if(!machine.autonomousActive(world))V178MiningChunkTickets.release(world,at);
   else if(machine.cursor>=machine.bounds.volume()||
      machine.energy.getAmountAsLong()<ENERGY_PER_BLOCK||
      (machine.redstoneMode!=0&&
       (machine.redstoneMode==1)!=world.hasNeighborSignal(at))||
      machine.occupiedSlots()>=27)
    V178MiningChunkTickets.releaseTarget(world,at);
  }
 }
 private static void mineTick(Level level,BlockPos at,BlockState state,V178MiningBuilderBE machine){''')
# Authorize before asking the chunk scheduler; never generate protected land.
m=re.search(r'if\(!world\.hasChunkAt\(target\)\)return;[^\n]*',s)
assert m and s.count("if(!world.hasChunkAt(target))return;")==1
s=s[:m.start()]+'''if(!V178Claims.mayMachineMine(world,target,machine.owner)){
     V178MiningChunkTickets.releaseTarget(world,at);return;
    }
    if(!V178MiningChunkTickets.ready(world,at,target))return;'''+s[m.end():]
# Acquire at insertion immediately, not just a future tick. Release on removal.
once('card=incoming.copyWithCount(1);cursor=0L;setChanged();',
     '''card=incoming.copyWithCount(1);cursor=0L;setChanged();
   if(player.level() instanceof ServerLevel world)V178MiningChunkTickets.keepHome(world,worldPosition);''')
once('card=ItemStack.EMPTY;bounds=null;cursor=0L;setChanged();',
     '''card=ItemStack.EMPTY;bounds=null;cursor=0L;setChanged();
   if(player.level() instanceof ServerLevel world)V178MiningChunkTickets.release(world,worldPosition);''')
m=re.search(r'(public void preRemoveSideEffects\([^)]*\)\s*\{)',s)
assert m
s=s[:m.end()]+'''
  if(getLevel() instanceof ServerLevel world)V178MiningChunkTickets.release(world,worldPosition);'''+s[m.end():]
assert "GLOBAL_MINER_TIME_BUDGET_NS=1_300_000L" in s
assert "V178Claims.mayMachineMine(world,target,machine.owner)" in s
assert "machine.effectivePickaxe(world)" in s
p.write_text(s,"utf8")

p=J/"V178MiningChunkTickets.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.mining;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.TicketType;
import net.minecraft.world.level.ChunkPos;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.common.world.chunk.TicketController;
import net.neoforged.neoforge.common.world.chunk.RegisterTicketControllersEvent;
import net.neoforged.neoforge.registries.RegisterEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;

/** Persistent home tickets, nonpersistent asynchronous target tickets.
 * Never call getChunk for a remote target. All access is on the server thread.
 * Claim tickets are completely separate. Shared target refs prevent one
 * builder from unloading a chunk still being mined by another.
 */
@EventBusSubscriber(modid="obsidiannetwork")
public final class V178MiningChunkTickets{
 private V178MiningChunkTickets(){}
 private static final int MAX_TARGET_CHUNKS=8,RADIUS=2;
 private static final TicketType TARGET=new TicketType(TicketType.NO_TIMEOUT,
     TicketType.FLAG_LOADING|TicketType.FLAG_SIMULATION|TicketType.FLAG_KEEP_DIMENSION_ACTIVE,false);
 private static final TicketController HOME=new TicketController(
     Identifier.fromNamespaceAndPath("obsidiannetwork","v178_miner_home"),(world,helper)->{
      State state=state(world);
      for(var entry:helper.getBlockTickets().entrySet()){
       BlockPos owner=entry.getKey();long home=ChunkPos.pack(owner);
       var normal=entry.getValue().normal().iterator();
       while(normal.hasNext()){
        long chunk=normal.nextLong();
        if(chunk!=home)helper.removeTicket(owner,chunk,false);
        else{state.homes.add(owner);state.validate.add(owner);}
       }
       var spawning=entry.getValue().naturalSpawning().iterator();
       while(spawning.hasNext())helper.removeTicket(owner,spawning.nextLong(),true);
      }
      for(var owner:helper.getEntityTickets().keySet())helper.removeAllTickets(owner);
     });
 private static final class State{
  final Set<BlockPos> homes=new HashSet<>();
  final ArrayDeque<BlockPos> validate=new ArrayDeque<>();
  final Map<BlockPos,Long> targets=new HashMap<>();
  final Map<Long,Integer> refs=new HashMap<>();
  long lastRequest=Long.MIN_VALUE;
 }
 private static final Map<ServerLevel,State> STATES=new WeakHashMap<>();
 private static State state(ServerLevel w){return STATES.computeIfAbsent(w,k->new State());}
 @SubscribeEvent public static void register(RegisterTicketControllersEvent e){e.register(HOME);}
 @SubscribeEvent public static void registerTypes(RegisterEvent e){
  e.register(Registries.TICKET_TYPE,h->h.register(
      Identifier.fromNamespaceAndPath("obsidiannetwork","v178_miner_target"),TARGET));
 }
 static void keepHome(ServerLevel w,BlockPos at){
  State s=state(w);
  if(s.homes.contains(at)||!w.hasChunkAt(at))return;
  // NeoForge forceChunk may synchronously load; only use on already loaded home.
  HOME.forceChunk(w,at,at.getX()>>4,at.getZ()>>4,true,false);
  s.homes.add(at.immutable());
 }
 static void releaseTarget(ServerLevel w,BlockPos at){
  State s=STATES.get(w);if(s==null)return;
  Long key=s.targets.remove(at);if(key==null)return;
  int left=s.refs.getOrDefault(key,1)-1;
  if(left>0)s.refs.put(key,left);
  else{
   s.refs.remove(key);
   w.getChunkSource().removeTicketWithRadius(TARGET,ChunkPos.unpack(key),RADIUS);
  }
 }
 static void release(ServerLevel w,BlockPos at){
  State s=STATES.get(w);if(s==null)return;
  releaseTarget(w,at);
  if(s.homes.remove(at))
   HOME.forceChunk(w,at,at.getX()>>4,at.getZ()>>4,false,false);
 }
 static boolean ready(ServerLevel w,BlockPos at,BlockPos target){
  long key=ChunkPos.pack(target);
  if(key==ChunkPos.pack(at)){
   releaseTarget(w,at);
   return w.hasChunkAt(target);
  }
  State s=state(w);Long previous=s.targets.get(at);
  if(previous==null||previous.longValue()!=key){
   releaseTarget(w,at);
   Integer refs=s.refs.get(key);
   if(refs==null){
    // At most one new remote request per dimension per tick, eight in flight.
    long tick=w.getGameTime();
    if(s.refs.size()>=MAX_TARGET_CHUNKS||s.lastRequest==tick)return false;
    s.lastRequest=tick;
    w.getChunkSource().addTicketWithRadius(TARGET,ChunkPos.unpack(key),RADIUS);
    s.refs.put(key,1);
   }else s.refs.put(key,refs+1);
   s.targets.put(at.immutable(),key);
  }
  // Nonblocking polling: no generation/IO wait on the mining thread.
  return w.hasChunkAt(target)&&w.areEntitiesActuallyLoadedAndTicking(ChunkPos.unpack(key));
 }
 @SubscribeEvent public static void validateRestored(ServerTickEvent.Post e){
  for(ServerLevel w:e.getServer().getAllLevels()){
   State s=STATES.get(w);if(s==null)continue;
   // Restore homes without forcing all target chunks during server startup.
   for(int i=0,n=Math.min(4,s.validate.size());i<n;i++){
    BlockPos at=s.validate.removeFirst();
    if(!s.homes.contains(at))continue;
    if(!w.hasChunkAt(at)){s.validate.addLast(at);continue;}
    if(!(w.getBlockEntity(at) instanceof V178MiningBuilderBE be)||!be.autonomousActive(w))
     release(w,at);
   }
  }
 }
 @SubscribeEvent public static void stopped(ServerStoppedEvent e){STATES.clear();}
}
''',"utf8")
src=p.read_text("utf8")
assert "getChunk(" not in src and "FLAG_PERSIST" not in src
assert "MAX_TARGET_CHUNKS=8" in src and "removeTicketWithRadius" in src
assert "V178MiningChunkTickets.ready(world,at,target)" in s
print("V178_AUTONOMOUS_MINER_PERSISTENT_HOME_ASYNC_ROLLING_TARGET_SOURCE_PASS")
