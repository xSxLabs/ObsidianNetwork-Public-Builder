#!/usr/bin/env python3
"""v15: shared shape-aware building operations and final user-requested visual tweaks."""
import os,json,hashlib
from pathlib import Path
from PIL import Image
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
A=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
T=A/"textures";M=A/"models"
def replace(s,a,b):
 assert s.count(a)==1,(a[:160],s.count(a))
 return s.replace(a,b,1)
def put(p,v):p.write_text(json.dumps(v,indent=2)+"\n","utf8")
# Existing uniform dark-purple armor material; preserve both front PNGs and
# all wand assets exactly. Only first-person phone transforms are changed.
names=("network_time_controller","network_weather_controller")
protected=list((T/"item").glob("network_building_wand*.png"))+[M/"item/network_building_wand.json"]
for name,count in zip(names,(4,3)):
 protected += [T/"block"/(name+"_"+str(i)+".png") for i in range(count)]+[T/"block"/(name+"_trim.png")]
hashes={p:hashlib.sha256(p.read_bytes()).digest() for p in protected}
with Image.open(T/"block/ctrl_armor.png") as source:
 casing=source.convert("RGBA").resize((32,32),Image.Resampling.BOX)
for name in names:
 for face in ("side","top","back"):
  casing.save(T/"block"/(name+"_"+face+".png"))
for name in ("network_exchanger","network_copy_paster"):
 p=M/"item"/(name+".json");obj=json.loads(p.read_text("utf8"))
 before=json.dumps(obj["elements"],sort_keys=True)
 for hand in ("righthand","lefthand"):
  # Minecraft mirrors the transform for the left hand itself.
  obj["display"]["firstperson_"+hand]={"rotation":[0,-18,0],
       "translation":[2.6,-1.8,-1.0],"scale":[.68,.68,.68]}
 assert json.dumps(obj["elements"],sort_keys=True)==before
 put(p,obj)
assert all(hashlib.sha256(p.read_bytes()).digest()==v for p,v in hashes.items())

# General item-backed block states. Copy only state/geometry, never block-entity
# payload, redstone power, machine progress, growth or stored resources.
helper=J/"building/V179BuildingStates.java"
assert not helper.exists()
helper.write_text(r'''package dev.obsidiannetwork.building;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Container;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.*;
import net.neoforged.neoforge.capabilities.Capabilities;

/** Shared state-only planner; no shape/class whitelist, no inventory copying. */
public final class V179BuildingStates {
 private static final Direction[] SIDES=Direction.values();
 private static final Set<String> GEOMETRY=Set.of("facing","horizontal_facing","axis","half","shape","type","rotation","face","attachment","hinge","part","north","east","south","west","up","down","layers","candles","pickles","eggs","flower_amount","segment_amount","vertical_direction","thickness","orientation","hanging","attached","inverted","open");
 private static final Set<String> AUTO_CONNECTIONS=Set.of("north","east","south","west","up","down","shape");
 private static final Set<String> COUNTS=Set.of("layers","candles","pickles","eggs","flower_amount","segment_amount");
 private V179BuildingStates(){}
 public static boolean supported(Level w,BlockPos pos,BlockState s){
  return !s.isAir()&&s.getDestroySpeed(w,pos)>=0&&s.getBlock().asItem() instanceof BlockItem;
 }
 private static <T extends Comparable<T>> BlockState copyProperty(BlockState dest,BlockState source,Property<T> prop){
  return dest.hasProperty(prop)?dest.setValue(prop,source.getValue(prop)):dest;
 }
 public static BlockState placement(BlockState source){
  BlockState result=source.getBlock().defaultBlockState();
  for(Property<?> prop:source.getProperties())if(GEOMETRY.contains(prop.getName()))
   result=copyProperty(result,source,prop);
  // A newly placed chest starts single; vanilla joins valid adjacent chests.
  if(result.hasProperty(BlockStateProperties.CHEST_TYPE))
   result=result.setValue(BlockStateProperties.CHEST_TYPE,ChestType.SINGLE);
  // Never create free water, charges, loot, or machine/plant progress.
  return result;
 }
 public static int units(BlockState s){
  if(s.isAir())return 0;
  if(s.hasProperty(BlockStateProperties.SLAB_TYPE)&&s.getValue(BlockStateProperties.SLAB_TYPE)==SlabType.DOUBLE)return 2;
  for(Property<?> prop:s.getProperties())if(prop instanceof IntegerProperty ip&&COUNTS.contains(ip.getName()))
   return Math.max(1,s.getValue(ip));
  return 1;
 }
 /** Neighbour-driven connections can legitimately change as a job builds its
  * next cell. Undo still checks block identity and every non-connection state. */
 public static boolean undoMatches(BlockState expected,BlockState actual){
  if(expected==actual)return true;
  if(expected.getBlock()!=actual.getBlock())return false;
  Block b=expected.getBlock();
  boolean connections=b instanceof net.minecraft.world.level.block.FenceBlock
    ||b instanceof net.minecraft.world.level.block.WallBlock
    ||b instanceof net.minecraft.world.level.block.IronBarsBlock
    ||b instanceof net.minecraft.world.level.block.StairBlock;
  for(Property<?> prop:expected.getProperties()){
   if(connections&&AUTO_CONNECTIONS.contains(prop.getName()))continue;
   if(prop==BlockStateProperties.CHEST_TYPE)continue;
   if(!Objects.equals(expected.getValue(prop),actual.getValue(prop)))return false;
  }
  return true;
 }
 public static boolean secondary(BlockState s){
  return (s.hasProperty(BlockStateProperties.DOUBLE_BLOCK_HALF)&&s.getValue(BlockStateProperties.DOUBLE_BLOCK_HALF)==DoubleBlockHalf.UPPER)
      ||(s.hasProperty(BlockStateProperties.BED_PART)&&s.getValue(BlockStateProperties.BED_PART)==BedPart.HEAD);
 }
 public static BlockPos primary(BlockPos pos,BlockState s){
  if(s.hasProperty(BlockStateProperties.DOUBLE_BLOCK_HALF)&&secondary(s))return pos.below();
  if(s.hasProperty(BlockStateProperties.BED_PART)&&secondary(s))
   return pos.relative(s.getValue(BlockStateProperties.HORIZONTAL_FACING).getOpposite());
  return pos;
 }
 public static BlockPos mate(BlockPos pos,BlockState s){
  if(s.hasProperty(BlockStateProperties.DOUBLE_BLOCK_HALF))return pos.above();
  if(s.hasProperty(BlockStateProperties.BED_PART))return pos.relative(s.getValue(BlockStateProperties.HORIZONTAL_FACING));
  return null;
 }
 public static BlockState mateState(BlockState s){
  if(s.hasProperty(BlockStateProperties.DOUBLE_BLOCK_HALF))return s.setValue(BlockStateProperties.DOUBLE_BLOCK_HALF,DoubleBlockHalf.UPPER);
  if(s.hasProperty(BlockStateProperties.BED_PART))return s.setValue(BlockStateProperties.BED_PART,BedPart.HEAD);
  return Blocks.AIR.defaultBlockState();
 }
 public static boolean matchingMate(BlockPos pos,BlockState s,BlockPos other,BlockState actual){
  return actual.getBlock()==s.getBlock()&&secondary(actual)&&primary(other,actual).equals(pos);
 }
 // Called server-side only for removals/exchanges (including undo).
 // Opaque third-party block entities must equal a fresh instance: fail closed
 // if hidden resources, configuration or inaccessible inventory might be lost.
 public static boolean emptyForExchange(ServerLevel w,BlockPos pos,BlockState state){
  if(!state.getFluidState().isEmpty())return false;
  BlockEntity be=w.getBlockEntity(pos);
  if(be==null)return !state.hasBlockEntity();
  try{
   var saved=be.saveWithoutMetadata(w.registryAccess());
   if(saved.contains("LootTable")||saved.contains("loot_table")||saved.contains("lootTable"))return false;
   if(be instanceof Container c&&!c.isEmpty())return false;
   if(!(state.getBlock() instanceof EntityBlock factory))return false;
   BlockEntity fresh=factory.newBlockEntity(pos,state);
   if(fresh==null||!saved.equals(fresh.saveWithoutMetadata(w.registryAccess())))return false;
   // Also check live NeoForge sided/unsided item capabilities. Bound the
   // exceptional work for huge or virtual inventories; never extract.
   var seen=Collections.newSetFromMap(new IdentityHashMap<Object,Boolean>());
   int remaining=256;
   for(int side=-1;side<SIDES.length;side++){
    var handler=w.getCapability(Capabilities.Item.BLOCK,pos,side<0?null:SIDES[side]);
    if(handler==null||!seen.add(handler))continue;
    int size=handler.size();
    if(size<0||size>remaining)return false;
    remaining-=size;
    for(int slot=0;slot<size;slot++)if(handler.getAmountAsInt(slot)>0)return false;
   }
   return true;
  }catch(RuntimeException ex){return false;}
 }
}
''',"utf8")
p=J/"building/V179BuildingTool.java";s=p.read_text("utf8")
s=replace(s,'  BlockState sample=world.getBlockState(hit);\n  if(!V179BuilderJobs.supported(world,hit,sample)){tell(p,"Unsupported block: use ordinary full blocks.");return InteractionResult.FAIL;}',
'''  BlockState sample=world.getBlockState(hit);
  BlockPos root=V179BuildingStates.primary(hit,sample);
  if(!V179BuilderJobs.allowed(world,p,root))return InteractionResult.FAIL;
  hit=root;sample=world.getBlockState(hit);
  if(!V179BuilderJobs.supported(world,hit,sample)){tell(p,"Unsupported or unbreakable block.");return InteractionResult.FAIL;}''')
s=replace(s,'  BlockState replacement=sample;\n  if(kind==Kind.EXCHANGER){','  BlockState replacement=V179BuildingStates.placement(sample);\n  if(kind==Kind.EXCHANGER){') if s.count('  BlockState replacement=sample;\n  if(kind==Kind.EXCHANGER){')==1 else s.replace('  BlockState replacement=sample;\n  if(kind==Kind.EXCHANGER){','  BlockState replacement=V179BuildingStates.placement(sample);\n  if(kind==Kind.EXCHANGER){')
assert s.count('  BlockState replacement=V179BuildingStates.placement(sample);')==2
s=s.replace('replacement=V177SchematicStore.toState(target);','replacement=V179BuildingStates.placement(V177SchematicStore.toState(target));')
assert s.count('replacement=V179BuildingStates.placement(V177SchematicStore.toState(target));')==2
# Use same block rather than requiring exact neighbor-generated connections;
# retain each individual sampled shape for Wand, not just the first hit.
s=replace(s,'   if(!allowed.test(at)||world.getBlockState(at)!=sample)continue;',
'''   if(!allowed.test(at))continue;
   BlockState local=world.getBlockState(at);
   if(local.getBlock()!=sample.getBlock()||V179BuildingStates.secondary(local))continue;''')
s=replace(s,'   changes.add(new V179BuilderJobs.Change(dest,world.getBlockState(dest),replacement,face));',
'''   BlockState placed=kind==Kind.WAND?V179BuildingStates.placement(local):replacement;
   BlockPos mate=V179BuildingStates.mate(dest,placed);
   if(mate!=null&&!allowed.test(mate))continue;
   changes.add(new V179BuilderJobs.Change(dest,world.getBlockState(dest),placed,face));''')
# For copy selections, require complete paired blocks; serialized palette
# contains states only. Secondary halves are placed by the atomic job.
s=replace(s,'     String key=state.isAir()?"minecraft:air":V177SchematicStore.serialize(state);',
'''     if(!state.isAir()){
      BlockPos root=V179BuildingStates.primary(at,state);
      BlockState primary=world.hasChunkAt(root)?world.getBlockState(root):state;
      BlockPos mate=V179BuildingStates.mate(root,primary);
      if(mate!=null){
       if(!insideCopy(origin,sx,sy,sz,root)||!insideCopy(origin,sx,sy,sz,mate)||
          !V179BuilderJobs.allowed(world,p,root)||!V179BuilderJobs.allowed(world,p,mate)||
          !V179BuildingStates.matchingMate(root,primary,mate,world.getBlockState(mate))){
        tell(p,"Include both parts of paired blocks.");return InteractionResult.FAIL;
       }
      }
     }
     String key=state.isAir()?"minecraft:air":V177SchematicStore.serialize(state);''')
s=replace(s,' private List<V179BuilderJobs.Change> pastePlan(',' private static boolean insideCopy(BlockPos origin,long sx,long sy,long sz,BlockPos p){\n  return (long)p.getX()-origin.getX()>=0&&(long)p.getX()-origin.getX()<sx&&(long)p.getY()-origin.getY()>=0&&(long)p.getY()-origin.getY()<sy&&(long)p.getZ()-origin.getZ()>=0&&(long)p.getZ()-origin.getZ()<sz;\n }\n private List<V179BuilderJobs.Change> pastePlan(')
s=replace(s,'    if(state.isAir())continue;\n    int mx=', '    if(state.isAir()||V179BuildingStates.secondary(state))continue;\n    state=V179BuildingStates.placement(state);\n    int mx=')
s=replace(s,'    changes.add(new V179BuilderJobs.Change(at,world.getBlockState(at),state,face));',
'''    BlockPos mate=V179BuildingStates.mate(at,state);
    if(mate!=null&&(!allowed.test(mate)||!world.getBlockState(mate).isAir()))continue;
    changes.add(new V179BuilderJobs.Change(at,world.getBlockState(at),state,face));''')
s=replace(s,'  BlockState sample=world.getBlockState(hit);\n  if(!V179BuilderJobs.supported(world,hit,sample))return List.of();',
'''  BlockState sample=world.getBlockState(hit);
  hit=V179BuildingStates.primary(hit,sample);
  if(!loaded.test(hit))return List.of();
  sample=world.getBlockState(hit);
  if(!V179BuilderJobs.supported(world,hit,sample))return List.of();''')
# A clicked upper half is canonicalized on both client and server. Sample
# equality is not required for connected fences/walls/stairs.
p.write_text(s,"utf8")

p=J/"building/V179BuilderJobs.java";s=p.read_text("utf8")
a=s.index(" // First-stage tools only touch ordinary full cubes")
b=s.index(" public static boolean enqueue",a)
s=s[:a]+''' public static boolean supported(net.minecraft.world.level.Level w,BlockPos pos,BlockState s){
  return V179BuildingStates.supported(w,pos,s);
 }
'''+s[b:]
# Reserve the actual number of items represented by a state. All material is
# reserved from one real stack/cell; if insufficient, skip without loss.
s=replace(s,'  var inv=p.getInventory();\n  for(int i=0;i<inv.getContainerSize();i++){','  int amount=wanted.getCount();\n  var inv=p.getInventory();\n  for(int i=0;i<inv.getContainerSize();i++){')
s=replace(s,'if(!s.isEmpty()&&ItemStack.isSameItemSameComponents(s,wanted))','if(s.getCount()>=amount&&ItemStack.isSameItemSameComponents(s,wanted))')
s=replace(s,'inv.getItem(slot)!=s||s.isEmpty()||!ItemStack.isSameItemSameComponents(s,wanted))return false;s.shrink(1);','inv.getItem(slot)!=s||s.getCount()<amount||!ItemStack.isSameItemSameComponents(s,wanted))return false;s.shrink(amount);')
s=replace(s,'V176BackpackCells.count(original,descriptor.key())>0','V176BackpackCells.count(original,descriptor.key())>=amount') if s.count('V176BackpackCells.count(original,descriptor.key())>0')==1 else s.replace('V176BackpackCells.count(original,descriptor.key())>0','V176BackpackCells.count(original,descriptor.key())>=amount')
assert s.count('V176BackpackCells.count(original,descriptor.key())>=amount')==2
s=replace(s,'V176BackpackCells.extract(j.world,updated,descriptor,1).accepted()==1','V176BackpackCells.extract(j.world,updated,descriptor,amount).accepted()==amount') if s.count('V176BackpackCells.extract(j.world,updated,descriptor,1).accepted()==1')==1 else s.replace('V176BackpackCells.extract(j.world,updated,descriptor,1).accepted()==1','V176BackpackCells.extract(j.world,updated,descriptor,amount).accepted()==amount')
assert s.count('V176BackpackCells.extract(j.world,updated,descriptor,amount).accepted()==amount')==2
s=replace(s,'if(access.extract(k,resource,1,tx)==1)','if(access.extract(k,resource,amount,tx)==amount)')
# Record the final actual primary state after the normal neighbor updates.
s=replace(s,'try{if(apply(j,c)){j.moved++;j.done.add(c);}}','try{if(apply(j,c)){j.moved++;j.done.add(new Change(c.pos(),c.old(),j.world.getBlockState(c.pos()),c.face()));}}')
s=replace(s,"  int budget=PER_TICK;\n  while(budget>0&&!JOBS.isEmpty()){","  int budget=PER_TICK;\n  long deadline=System.nanoTime()+1_300_000L;\n  while(budget>0&&!JOBS.isEmpty()&&System.nanoTime()<deadline){")
a=s.index(" private static boolean apply(Job j,Change c){")
s=s[:a]+r''' private static boolean apply(Job j,Change c){
  ServerLevel w=j.world;ServerPlayer p=j.player;BlockPos pos=c.pos();
  if(!allowed(w,p,pos)){j.failure="Target protected.";return false;}
  BlockState live=w.getBlockState(pos);
  if(live!=c.old()){
   if(!j.undo||!V179BuildingStates.undoMatches(c.old(),live)){j.failure="Target changed.";return false;}
   c=new Change(pos,live,c.replacement(),c.face());
  }
  if(c.old()==c.replacement())return false;
  boolean exchange=!c.old().isAir(),removing=c.replacement().isAir();
  if(removing&&(!j.undo||!exchange))return false;
  if((exchange&&V179BuildingStates.secondary(c.old()))||(!removing&&V179BuildingStates.secondary(c.replacement())))return false;
  if(!removing&&!supported(w,pos,c.replacement())){j.failure="Unsupported replacement.";return false;}
  if(exchange&&(!supported(w,pos,c.old())||!V179BuildingStates.emptyForExchange(w,pos,c.old()))){
   j.failure="Empty the block inventory or stored data first.";return false;}
  BlockPos oldMate=exchange?V179BuildingStates.mate(pos,c.old()):null;
  BlockPos newMate=removing?null:V179BuildingStates.mate(pos,c.replacement());
  BlockState air=net.minecraft.world.level.block.Blocks.AIR.defaultBlockState();
  // One logical item, one atomic operation for doors, beds and tall plants.
  // Validate all affected cells before any mutation, including claim boundaries.
  LinkedHashMap<BlockPos,BlockState> before=new LinkedHashMap<>(),after=new LinkedHashMap<>();
  before.put(pos,c.old());after.put(pos,c.replacement());
  if(oldMate!=null){
   if(!allowed(w,p,oldMate))return false;
   BlockState actual=w.getBlockState(oldMate);
   if(!V179BuildingStates.matchingMate(pos,c.old(),oldMate,actual)||!V179BuildingStates.emptyForExchange(w,oldMate,actual))return false;
   before.put(oldMate,actual);after.put(oldMate,air);
  }
  if(newMate!=null){
   if(!allowed(w,p,newMate))return false;
   BlockState actual=w.getBlockState(newMate);
   if(!before.containsKey(newMate)&&!actual.isAir()){j.failure="Paired placement obstructed.";return false;}
   before.putIfAbsent(newMate,actual);after.put(newMate,V179BuildingStates.mateState(c.replacement()));
  }
  for(var cell:after.entrySet()){
   BlockPos at=cell.getKey();BlockState old=before.get(at),next=cell.getValue();
   if(old==next)continue;
   if(!next.isAir()&&!w.isUnobstructed(next,at,CollisionContext.empty())){
    j.failure="Placement obstructed.";return false;}
   if(!old.isAir()&&CommonHooks.fireBlockBreak(w,p.gameMode(),p,at,old).isCanceled()){
    j.failure="Block break denied.";return false;}
  }
  if(!removing&&!c.replacement().canSurvive(w,pos)){j.failure="Missing placement support.";return false;}
  if(w.captureBlockSnapshots||!w.capturedBlockSnapshots.isEmpty()){
   j.failure="World edit busy.";return false;}
  var required=c.replacement().getBlock().asItem();
  int amount=V179BuildingStates.units(c.replacement());
  if(!removing&&j.missing.contains(required))return false;
  try(var tx=Transaction.openRoot()){
   BooleanSupplier material=removing?()->true:reserve(j,new ItemStack(required,amount),tx);
   if(material==null){if(amount==1)j.missing.add(required);j.failure="Missing replacement materials.";return false;}
   // Recheck the whole footprint and empty inventories after external events.
   for(var cell:before.entrySet()){
    if(!allowed(w,p,cell.getKey())||w.getBlockState(cell.getKey())!=cell.getValue())return false;
    if(!cell.getValue().isAir()&&!V179BuildingStates.emptyForExchange(w,cell.getKey(),cell.getValue()))return false;
   }
   int edits=0;boolean placed=true;
   w.captureBlockSnapshots=true;
   try{
    for(var cell:after.entrySet())if(before.get(cell.getKey())!=cell.getValue()){
     edits++;
     if(!w.setBlock(cell.getKey(),cell.getValue(),3)){placed=false;break;}
    }
    if(placed&&!removing&&newMate==null&&c.old().getBlock()!=c.replacement().getBlock())
     c.replacement().getBlock().setPlacedBy(w,pos,c.replacement(),p,new ItemStack(required));
   }catch(RuntimeException ex){
    w.captureBlockSnapshots=false;
    var failed=List.copyOf(w.capturedBlockSnapshots);w.capturedBlockSnapshots.clear();
    restore(w,failed);throw ex;
   }finally{w.captureBlockSnapshots=false;}
   List<BlockSnapshot> snapshots=List.copyOf(w.capturedBlockSnapshots);w.capturedBlockSnapshots.clear();
   boolean accepted=placed&&snapshots.size()==edits;
   try{
    if(accepted)for(var cell:after.entrySet()){
     if(w.getBlockState(cell.getKey())!=cell.getValue()||
        (!cell.getValue().isAir()&&!cell.getValue().canSurvive(w,cell.getKey()))){accepted=false;break;}
    }
    if(accepted)for(var snapshot:snapshots){
     BlockPos at=snapshot.getPos();
     if(!after.containsKey(at)||!allowed(w,p,at)||before.get(at)==after.get(at)){accepted=false;break;}
     if(!w.getBlockState(at).isAir()&&EventHooks.onBlockPlace(p,snapshot,c.face())){accepted=false;break;}
    }
    if(accepted)for(var cell:after.entrySet())if(w.getBlockState(cell.getKey())!=cell.getValue()){accepted=false;break;}
    if(accepted)accepted=material.getAsBoolean();
   }catch(RuntimeException ex){restore(w,snapshots);throw ex;}
   if(!accepted){restore(w,snapshots);j.failure="Block placement rejected.";return false;}
   tx.commit();p.getInventory().setChanged();
   // No entity data is copied; the newly created BE is the default instance.
   // Refund one item per pair, or the exact number of layers/slabs/eggs.
   if(exchange&&!p.isCreative())
    p.getInventory().placeItemBackInInventory(new ItemStack(c.old().getBlock().asItem(),V179BuildingStates.units(c.old())));
   for(var cell:after.entrySet())if(before.get(cell.getKey())!=cell.getValue())
    w.markAndNotifyBlock(cell.getKey(),w.getChunkAt(cell.getKey()),before.get(cell.getKey()),cell.getValue(),3,512);
   return true;
  }
 }
}
'''
p.write_text(s,"utf8")
# Regression contracts: exact stock reservation, no full-block whitelist, no
# copied BE payload, protected/empty checks precede setBlock, shared budgets.
assert "PER_TICK=16" in s and "if(JOBS.isEmpty())return;" in s
assert "isCollisionShapeFullBlock" not in s and "getSimpleName()" not in s
assert "V179BuildingStates.emptyForExchange" in s and "V179BuildingStates.units" in s
assert s.index("Empty the block inventory")<s.index("w.setBlock(cell.getKey()")
assert "snapshots.size()==edits" in s and "restore(w,snapshots)" in s and "tx.commit()" in s
print("V179_SHARED_GENERAL_BLOCK_STATES_EMPTY_INVENTORY_GUARD_PAIRED_PLACEMENT_FINAL_STYLE_PASS")
