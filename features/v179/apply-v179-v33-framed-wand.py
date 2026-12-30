#!/usr/bin/env python3
"""Optional FramedBlocks 11.4 wand integration. No compile/link dependency.
Native blueprint data, native material list, guarded single-cell placement/undo."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def once(s,a,b):
 assert s.count(a)==1,(a[:160],s.count(a))
 return s.replace(a,b,1)
p=J/"building/V33FramedWand.java";assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.building;

import dev.obsidiannetwork.backpack.*;
import dev.obsidiannetwork.platform.MinecraftItemStackCodec;
import java.lang.reflect.Method;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.fml.ModList;

/** Only the recognized native single/double frame entities are copied.
 * Never copy arbitrary inventories, raw NBT, or third-party block entities. */
public final class V33FramedWand{
 private V33FramedWand(){}
 public record Payload(Object data,List<ItemStack> materials){
  public Payload{materials=materials.stream().map(ItemStack::copy).toList();}
 }
 public static boolean framed(BlockState s){
  return "framedblocks".equals(BuiltInRegistries.BLOCK.getKey(s.getBlock()).getNamespace());
 }
 // Lazy, once per JVM. Without FramedBlocks no class is ever resolved.
 private static final class Api{
  final Class<?> single,doubled;
  final Method write,apply,camos,copyable,materials,custom,isEmpty;
  Api()throws ReflectiveOperationException{
   String root="io.github.xfacthd.framedblocks.";
   single=Class.forName(root+"api.block.blockentity.FramedBlockEntity");
   doubled=Class.forName(root+"api.block.blockentity.FramedDoubleBlockEntity");
   Class<?> data=Class.forName(root+"api.blueprint.BlueprintData");
   Class<?> list=Class.forName(root+"api.camo.CamoList");
   Class<?> item=Class.forName(root+"common.item.FramedBlueprintItem");
   write=single.getMethod("writeToBlueprint");apply=single.getMethod("applyBlueprintData",data);
   custom=data.getMethod("customData");isEmpty=data.getMethod("isEmpty");
   camos=item.getMethod("getCamoContainers",data);
   copyable=item.getDeclaredMethod("canCopyAllCamos",list);copyable.setAccessible(true);
   materials=item.getDeclaredMethod("collectMaterials",data,list);materials.setAccessible(true);
  }
  boolean plain(BlockEntity be){return be!=null&&(be.getClass()==single||be.getClass()==doubled);}
 }
 private static final class Lazy{
  static final Api API=load();
  private static Api load(){
   if(!ModList.get().isLoaded("framedblocks"))return null;
   try{return new Api();}catch(ReflectiveOperationException|RuntimeException|LinkageError ex){
    System.err.println("[xSxLabs] Optional FramedBlocks wand compatibility unavailable: "+ex);return null;
   }
  }
 }
 public static Payload capture(Level w,BlockPos pos,BlockState state){
  if(!framed(state)||!state.getFluidState().isEmpty()||V179BuildingStates.mate(pos,state)!=null||V179BuildingStates.secondary(state))return null;
  Api a=Lazy.API;if(a==null)return null;
  BlockEntity be=w.getBlockEntity(pos);
  if(!a.plain(be))return null; // no chests, pot contents, doors or custom storage
  try{
   Object data=a.write.invoke(be);
   if((boolean)a.isEmpty.invoke(data)||((Optional<?>)a.custom.invoke(data)).isPresent())return null;
   Object list=a.camos.invoke(null,data);
   if(!(boolean)a.copyable.invoke(null,list))return null;
   Object raw=a.materials.invoke(null,data,list);
   if(!(raw instanceof List<?> items)||items.isEmpty()||items.size()>32)return null;
   var required=new ArrayList<ItemStack>();
   for(Object o:items){
    if(!(o instanceof ItemStack stack)||stack.isEmpty()||stack.getCount()>64)return null;
    required.add(stack.copy());
   }
   return new Payload(data,required);
  }catch(ReflectiveOperationException|RuntimeException|LinkageError ex){return null;}
 }
 public static boolean matches(Level w,BlockPos pos,Payload expected){
  Api a=Lazy.API;if(a==null||expected==null)return false;
  BlockEntity be=w.getBlockEntity(pos);if(!a.plain(be))return false;
  try{return expected.data().equals(a.write.invoke(be));}
  catch(ReflectiveOperationException|RuntimeException|LinkageError ex){return false;}
 }
 public static boolean apply(Level w,BlockPos pos,Payload payload){
  Api a=Lazy.API;if(a==null||payload==null)return false;
  BlockEntity be=w.getBlockEntity(pos);if(!a.plain(be))return false;
  try{a.apply.invoke(be,payload.data());be.setChanged();return matches(w,pos,payload);}
  catch(ReflectiveOperationException|RuntimeException|LinkageError ex){return false;}
 }

 // Stage all frame + camo materials on copies. No mutation until every
 // material is covered, including when both halves use the same material.
 // Backpacks are extracted via the same exact descriptor API as the wand.
 public static final class Payment{
  private final ServerPlayer player;
  private final ServerLevel world;
  private final Map<Integer,ItemStack> before=new LinkedHashMap<>(),after=new LinkedHashMap<>();
  private final V176BackpackEquipped.Located worn;
  private ItemStack wornBefore,wornAfter;
  private final MinecraftItemStackCodec codec;
  private Payment(ServerPlayer p,ServerLevel w){
   player=p;world=w;worn=V176BackpackEquipped.worn(p);codec=new MinecraftItemStackCodec(w.registryAccess());
  }
  private ItemStack live(int slot){return slot==36?player.getOffhandItem():player.getInventory().getItem(slot);}
  private void write(int slot,ItemStack s){if(slot==36)player.setItemInHand(InteractionHand.OFF_HAND,s);else player.getInventory().setItem(slot,s);}
  private ItemStack view(int slot){return after.getOrDefault(slot,live(slot));}
  private ItemStack edit(int slot){
   if(!before.containsKey(slot)){ItemStack original=live(slot).copy();before.put(slot,original);after.put(slot,original.copy());}
   return after.get(slot);
  }
  private boolean take(ItemStack wanted){
   int left=wanted.getCount();
   // Prefer the real offhand, then the 36 normal player inventory slots.
   for(int n=-1;n<36&&left>0;n++){
    int slot=n<0?36:n;ItemStack stack=view(slot);
    if(!stack.isEmpty()&&ItemStack.isSameItemSameComponents(stack,wanted)){
     int count=Math.min(left,stack.getCount());edit(slot).shrink(count);left-=count;
    }
   }
   if(left<=0)return true;
   var descriptor=codec.describe(wanted);
   if(worn!=null){
    ItemStack stack=wornAfter==null?worn.stack():wornAfter;
    long available=V176BackpackCells.count(stack,descriptor.key());
    if(available>0){
     if(wornAfter==null){wornBefore=stack.copy();wornAfter=stack.copy();}
     long amount=Math.min(left,available);
     if(V176BackpackCells.extract(world,wornAfter,descriptor,amount).accepted()!=amount)return false;
     left-= (int)amount;
    }
   }
   for(int n=-1;n<36&&left>0;n++){
    int slot=n<0?36:n;ItemStack stack=view(slot);
    if(!(stack.getItem() instanceof NetworkBackpackItem))continue;
    long amount=Math.min(left,V176BackpackCells.count(stack,descriptor.key()));
    if(amount<=0)continue;
    if(V176BackpackCells.extract(world,edit(slot),descriptor,amount).accepted()!=amount)return false;
    left-=(int)amount;
   }
   return left==0;
  }
  public static Payment prepare(ServerPlayer p,ServerLevel w,Payload payload){
   Payment result=new Payment(p,w);
   if(p.isCreative())return result;
   for(ItemStack required:payload.materials())if(!result.take(required))return null;
   return result;
  }
  public boolean commit(){
   for(var e:before.entrySet())if(!ItemStack.matches(live(e.getKey()),e.getValue()))return false;
   V176BackpackEquipped.Located current=null;
   if(wornAfter!=null){
    current=V176BackpackEquipped.worn(player);
    if(current==null||current.where()!=worn.where()||current.index()!=worn.index()||!ItemStack.matches(current.stack(),wornBefore))return false;
   }
   // Only commit after all live slots still equal their preflight snapshots.
   try{
    if(current!=null)current.persist(player,wornAfter);
    for(var e:after.entrySet())write(e.getKey(),e.getValue());
    player.getInventory().setChanged();return true;
   }catch(RuntimeException ex){
    for(var e:before.entrySet())write(e.getKey(),e.getValue());
    if(current!=null)current.persist(player,wornBefore);
    player.getInventory().setChanged();return false;
   }
  }
 }
}
''',"utf8")
def planner(s):
 a="   changes.add(new V179BuilderJobs.Change(dest,world.getBlockState(dest),placed,face));"
 return once(s,a,r'''   // Copy each framed source independently, not merely the clicked camo.
   if(kind==Kind.WAND&&V33FramedWand.framed(local)&&placed.getBlock()==local.getBlock()){
    var payload=V33FramedWand.capture(world,at,local);
    if(payload==null||!world.getBlockState(dest).isAir())continue;
    changes.add(new V179BuilderJobs.Change(dest,world.getBlockState(dest),local,face,payload));
   }else changes.add(new V179BuilderJobs.Change(dest,world.getBlockState(dest),placed,face));''')
edit("building/V179BuildingTool.java",planner)
def jobs(s):
 s=once(s,"public record Change(BlockPos pos,BlockState old,BlockState replacement,Direction face){}",r'''public record Change(BlockPos pos,BlockState old,BlockState replacement,Direction face,V33FramedWand.Payload framed){
  public Change(BlockPos pos,BlockState old,BlockState replacement,Direction face){this(pos,old,replacement,face,null);}
 }''')
 s=once(s,"reverse.add(new Change(c.pos(),c.replacement(),c.old(),c.face()));","reverse.add(new Change(c.pos(),c.replacement(),c.old(),c.face(),c.framed()));")
 # Preserve the payload in the actual history entry rather than the state-only
 # entry. All unrelated building tool changes still carry null.
 a="j.world.getBlockState(c.pos()),c.face()))"
 s=once(s,a,"j.world.getBlockState(c.pos()),c.face(),c.framed()))")
 s=once(s," private static boolean apply(Job j,Change c){",r''' // The regular building path deliberately never transfers block entity
 // contents. The recognized framed path has its own exact material owner.
 private static boolean applyFramed(Job j,Change c){
  ServerLevel w=j.world;ServerPlayer p=j.player;BlockPos pos=c.pos();
  if(!allowed(w,p,pos)||w.getBlockState(pos)!=c.old()){j.failure="Framed target changed or protected.";return false;}
  boolean undo=j.undo;
  if(undo){
   if(!c.replacement().isAir()||!V33FramedWand.matches(w,pos,c.framed())){j.failure="Framed block data changed.";return false;}
   if(CommonHooks.fireBlockBreak(w,p.gameMode(),p,pos,c.old()).isCanceled()){j.failure="Block break denied.";return false;}
  }else{
   if(!c.old().isAir()||!c.replacement().canSurvive(w,pos)||!w.isUnobstructed(c.replacement(),pos,CollisionContext.empty())){
    j.failure="Framed placement obstructed.";return false;
   }
  }
  if(xsxWorldBusy(w)){j.failure="World edit busy.";return false;}
  V33FramedWand.Payment payment=undo?null:V33FramedWand.Payment.prepare(p,w,c.framed());
  if(!undo&&payment==null){j.failure="Missing frame or camo materials.";return false;}
  if(!allowed(w,p,pos)||w.getBlockState(pos)!=c.old()||(undo&&!V33FramedWand.matches(w,pos,c.framed())))return false;
  boolean placed=false;
  w.captureBlockSnapshots=true;
  try{
   placed=w.setBlock(pos,c.replacement(),3);
   // Do not invoke setPlacedBy: FramedBlocks auto-apply could consume
   // offhand materials independently of our staged exact payment.
   if(placed&&!undo)placed=V33FramedWand.apply(w,pos,c.framed());
  }catch(RuntimeException ex){placed=false;}
  finally{w.captureBlockSnapshots=false;}
  List<BlockSnapshot> snapshots=List.copyOf(w.capturedBlockSnapshots);w.capturedBlockSnapshots.clear();
  boolean accepted=placed&&!snapshots.isEmpty();
  try{
   for(var snapshot:snapshots)if(!snapshot.getPos().equals(pos)){accepted=false;break;}
   if(accepted&&!undo&&EventHooks.onBlockPlace(p,snapshots.getFirst(),c.face()))accepted=false;
   if(accepted)accepted=allowed(w,p,pos)&&xsxHasEnergy(j)&&
     (undo?w.getBlockState(pos).isAir():w.getBlockState(pos).getBlock()==c.replacement().getBlock()&&V33FramedWand.matches(w,pos,c.framed()));
   if(accepted&&!undo)accepted=payment.commit();
  }catch(RuntimeException ex){restore(w,snapshots);throw ex;}
  if(!accepted){restore(w,snapshots);j.failure="Framed placement rejected.";return false;}
  if(undo&&!p.isCreative())for(ItemStack stack:c.framed().materials())p.getInventory().placeItemBackInInventory(stack.copy());
  w.markAndNotifyBlock(pos,w.getChunkAt(pos),c.old(),w.getBlockState(pos),3,512);
  return true;
 }
 private static boolean apply(Job j,Change c){
  if(c.framed()!=null)return applyFramed(j,c);''')
 return s
edit("building/V179BuilderJobs.java",jobs)
# Use the same native frame entity path for no-item double variants (for
# example two slabs), but only when the source can actually be captured.
# The general placement path must not treat framed blocks as free items.
def states(s):
 a="return !s.isAir()&&s.getDestroySpeed(w,pos)>=0&&s.getBlock().asItem() instanceof BlockItem;"
 return once(s,a,"return !s.isAir()&&s.getDestroySpeed(w,pos)>=0&&(s.getBlock().asItem() instanceof BlockItem||(V33FramedWand.framed(s)&&w.getBlockState(pos)==s&&V33FramedWand.capture(w,pos,s)!=null));")
edit("building/V179BuildingStates.java",states)
print("V33_FRAMED_WAND_OPTIONAL_NATIVE_BLUEPRINT_MATERIALS_HISTORY_SOURCE_PASS")
