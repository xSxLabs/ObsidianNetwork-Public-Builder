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
import com.mojang.serialization.Codec;
import com.mojang.serialization.JsonOps;
import com.google.gson.JsonParser;
import java.nio.charset.StandardCharsets;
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
  final Class<?> single,doubled,doubleBlock,adjustableData;
  final Method write,apply,camos,behaviour,frameItem,extra,modifierCost,canConvert,camoEmpty,camoDrop,consumeCamo,custom,isEmpty,block;
  final Object config;
  final Object[] modifiers;
  final Codec<Object> codec;
  Api()throws ReflectiveOperationException{
   String root="io.github.xfacthd.framedblocks.";
   single=Class.forName(root+"api.block.blockentity.FramedBlockEntity");
   doubled=Class.forName(root+"api.block.blockentity.FramedDoubleBlockEntity");
   doubleBlock=Class.forName(root+"api.block.IFramedDoubleBlock");
   adjustableData=Class.forName(root+"common.data.component.AdjustableDoubleBlockData");
   Class<?> data=Class.forName(root+"api.blueprint.BlueprintData");
   Class<?> list=Class.forName(root+"api.camo.CamoList");
   Class<?> item=Class.forName(root+"common.item.FramedBlueprintItem");
   write=single.getMethod("writeToBlueprint");apply=single.getMethod("applyBlueprintData",data);
   custom=data.getMethod("customData");isEmpty=data.getMethod("isEmpty");block=data.getMethod("block");
   codec=(Codec<Object>)data.getField("CODEC").get(null);
   camos=item.getMethod("getCamoContainers",data);
   // Use only public native API. Private reflection across mod modules
   // previously made every filled frame fail closed if access was denied.
   Class<?> behavior=Class.forName(root+"api.blueprint.BlueprintCopyBehaviour");
   Class<?> camo=Class.forName(root+"api.camo.CamoContainer");
   Class<?> modifier=Class.forName(root+"api.block.blockentity.FrameModifier");
   Class<?> cfg=Class.forName(root+"api.util.ConfigView$Server");
   behaviour=item.getMethod("getBehaviour",Block.class);
   frameItem=behavior.getMethod("getBlockItem",data);
   extra=behavior.getMethod("getAdditionalConsumedMaterials",data);
   modifierCost=modifier.getMethod("collectForBlueprint",behavior,data,List.class);
   modifiers=modifier.getEnumConstants();
   canConvert=camo.getMethod("canTriviallyConvertToItemStack");
   camoEmpty=camo.getMethod("isEmpty");
   camoDrop=Class.forName(root+"api.camo.CamoContainerHelper").getMethod("dropCamo",camo);
   consumeCamo=cfg.getMethod("shouldConsumeCamoItem");
   config=cfg.getField("INSTANCE").get(null);
  }
  boolean plain(BlockEntity be){
   if(be==null)return false;
   Class<?> cls=be.getClass();
   if(cls==single||cls==doubled)return true;
   // Native geometric double-frame subclasses, not inventory/storage
   // subclasses. Custom blueprint data is still rejected below.
   return doubled.isInstance(be)&&cls.getName().startsWith("io.github.xfacthd.framedblocks.common.blockentity.doubled.")
      &&!(be instanceof net.minecraft.world.Container);
  }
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
  if(!framed(state))return null;
  if(!state.getFluidState().isEmpty()||V179BuildingStates.mate(pos,state)!=null||V179BuildingStates.secondary(state)){
   diagnose(w,"waterlogged or multi-cell frame rejected: "+BuiltInRegistries.BLOCK.getKey(state.getBlock()));return null;
  }
  Api a=Lazy.API;if(a==null)return null;
  BlockEntity be=w.getBlockEntity(pos);
  if(!a.plain(be)){diagnose(w,"unsupported frame entity "+(be==null?"missing":be.getClass().getName()));return null;}
  try{
   Payload result=payload(a,a.write.invoke(be),state);
   if(result==null)diagnose(w,"native blueprint/material data rejected for "+BuiltInRegistries.BLOCK.getKey(state.getBlock()));
   return result;
  }catch(ReflectiveOperationException|RuntimeException|LinkageError ex){
   diagnose(w,"native frame capture failed: "+ex+(ex.getCause()==null?"":" / "+ex.getCause()));return null;
  }
 }
 private static final Set<String> REPORTED=java.util.concurrent.ConcurrentHashMap.newKeySet();
 private static void diagnose(Level w,String reason){
  if(!w.isClientSide()&&REPORTED.size()<32&&REPORTED.add(reason))System.err.println("[xSxLabs] Framed wand: "+reason);
 }
 public static boolean doubleFrame(BlockState state){
  if(!framed(state))return false;
  Api a=Lazy.API;return a!=null&&a.doubleBlock.isInstance(state.getBlock());
 }
 // Adjustable double frames legitimately carry one native geometry component.
 // Never accept unrelated custom data or arbitrary inventory components.
 private static boolean safeCustom(Api a,Object data,BlockState state)throws ReflectiveOperationException{
  var custom=(Optional<?>)a.custom.invoke(data);
  if(custom.isEmpty())return true;
  if(!doubleFrame(state)||!(custom.get() instanceof net.minecraft.core.component.TypedDataComponent<?> component)
     ||component.value().getClass()!=a.adjustableData)return false;
  int height=(int)a.adjustableData.getMethod("firstHeight").invoke(component.value());
  return height>=1&&height<=15;
 }
 private static Payload payload(Api a,Object data,BlockState state)throws ReflectiveOperationException{
   if((boolean)a.isEmpty.invoke(data)||a.block.invoke(data)!=state.getBlock())
    throw new IllegalArgumentException("blueprint block mismatch");
   if(!safeCustom(a,data,state))throw new IllegalArgumentException("unsupported custom blueprint component");
   Object list=a.camos.invoke(null,data);
   if(doubleFrame(state)){
    int count=0;for(Object ignored:(Iterable<?>)list)count++;
    if(count!=2)throw new IllegalArgumentException("double frame must contain two camo entries, got "+count);
   }
   Object behavior=a.behaviour.invoke(null,state.getBlock());
   var required=new ArrayList<ItemStack>();
   Object frame=a.frameItem.invoke(behavior,data);
   // These two native double-block variants are assembled from two single
   // frames. Resolve the constituent frame explicitly rather than treating
   // the double block's own item as a prerequisite for eligibility.
   String id=BuiltInRegistries.BLOCK.getKey(state.getBlock()).getPath();
   if(doubleFrame(state)&&(id.equals("framed_double_slab")||id.equals("framed_double_panel"))){
    String singleId=id.equals("framed_double_slab")?"framed_slab":"framed_panel";
    Block part=BuiltInRegistries.BLOCK.getValue(net.minecraft.resources.Identifier.parse("framedblocks:"+singleId));
    if(part!=null&&!part.defaultBlockState().isAir())frame=new ItemStack(part,2);
   }
   if(!(frame instanceof ItemStack frameStack)||frameStack.isEmpty())
    throw new IllegalArgumentException("no native frame material for "+id);
   required.add(frameStack.copy());
   // Native DoubleSlab/DoublePanel behaviours return two matching single
   // frames. Preserve both camo materials, even if their item IDs match.
   boolean consume=true;
   try{consume=(boolean)a.consumeCamo.invoke(a.config);}
   catch(ReflectiveOperationException|RuntimeException ex){if(!state.hasBlockEntity())return null;}
   for(Object camo:(Iterable<?>)list){
    if((boolean)a.camoEmpty.invoke(camo))continue;
    if(!(boolean)a.canConvert.invoke(camo))throw new IllegalArgumentException("camo cannot be converted safely: "+camo.getClass().getName());
    if(consume){
     Object drop=a.camoDrop.invoke(null,camo);
     if(!(drop instanceof ItemStack stack)||stack.isEmpty())throw new IllegalArgumentException("camo item missing: "+camo.getClass().getName());
     required.add(stack.copy());
    }
   }
   for(Object mod:a.modifiers)a.modifierCost.invoke(mod,behavior,data,required);
   Object extras=a.extra.invoke(behavior,data);
   if(!(extras instanceof List<?> extraItems))return null;
   for(Object o:extraItems){
    if(!(o instanceof ItemStack stack)||stack.isEmpty())return null;
    required.add(stack.copy());
   }
   if(required.size()>32||required.stream().anyMatch(s->s.isEmpty()||s.getCount()>64))return null;
   return new Payload(data,required);
 }
 public static String encode(Level w,Payload payload){
  if(payload==null||Lazy.API==null)return "";
  try{
   var ops=w.registryAccess().createSerializationContext(JsonOps.INSTANCE);
   String json=Lazy.API.codec.encodeStart(ops,payload.data()).getOrThrow().toString();
   String encoded=Base64.getUrlEncoder().withoutPadding().encodeToString(json.getBytes(StandardCharsets.UTF_8));
   return encoded.length()<=8192?encoded:"";
  }catch(RuntimeException|LinkageError ex){return "";}
 }
 public static Payload decode(Level w,BlockState state,String raw){
  if(!framed(state)||raw.isEmpty()||raw.length()>8192||Lazy.API==null)return null;
  try{
   String json=new String(Base64.getUrlDecoder().decode(raw),StandardCharsets.UTF_8);
   var ops=w.registryAccess().createSerializationContext(JsonOps.INSTANCE);
   Object data=Lazy.API.codec.parse(ops,JsonParser.parseString(json)).getOrThrow();
   return payload(Lazy.API,data,state);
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
  public static Payment prepare(ServerPlayer p,ServerLevel w,List<ItemStack> materials){
   Payment result=new Payment(p,w);
   if(p.isCreative())return result;
   for(ItemStack required:materials)if(!result.take(required))return null;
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
 s=once(s,a,r'''   // Copy each framed source independently, not merely the clicked camo.
   if(kind==Kind.WAND&&V33FramedWand.framed(local)&&placed.getBlock()==local.getBlock()){
    var payload=V33FramedWand.capture(world,at,local);
    if(payload==null||!world.getBlockState(dest).isAir())continue;
    changes.add(new V179BuilderJobs.Change(dest,world.getBlockState(dest),local,face,payload));
   }else if(kind==Kind.EXCHANGER&&(V33FramedWand.framed(local)||V33FramedWand.framed(replacement))){
    var oldPayload=V33FramedWand.framed(local)?V33FramedWand.capture(world,at,local):null;
    var newPayload=V33FramedWand.framed(replacement)?V33FramedWand.decode(world,replacement,read(tool,"framed_replacement")):null;
    if(V33FramedWand.framed(local)&&oldPayload==null||V33FramedWand.framed(replacement)&&newPayload==null)continue;
    if(local==replacement&&Objects.equals(oldPayload==null?null:oldPayload.data(),newPayload==null?null:newPayload.data()))continue;
    changes.add(new V179BuilderJobs.Change(dest,local,placed,face,newPayload,oldPayload));
   }else changes.add(new V179BuilderJobs.Change(dest,world.getBlockState(dest),placed,face));''')
 # Store selected data on the actual tool, not a transient per-player map.
 s=once(s,'   write(tool,"replacement",V177SchematicStore.serialize(sample));',r'''   String framed="";
   if(V33FramedWand.framed(sample)){
    framed=V33FramedWand.encode(world,V33FramedWand.capture(world,hit,sample));
    if(framed.isEmpty()){tell(p,"This framed block cannot be copied safely.");return InteractionResult.FAIL;}
   }
   write(tool,"framed_replacement",framed);
   write(tool,"replacement",V177SchematicStore.serialize(sample));''')
 # Preserve full framed geometry rather than the generic placement whitelist.
 a='V179BuildingStates.placement(V177SchematicStore.toState(target)),'
 assert s.count(a)==2,("look-relative exchanger target",s.count(a))
 s=s.replace(a,'(V33FramedWand.framed(V177SchematicStore.toState(target))?V177SchematicStore.toState(target):V179BuildingStates.placement(V177SchematicStore.toState(target))),')
 s=once(s,'if(!V179BuilderJobs.supported(world,hit,replacement)){tell(p,"Selected replacement is unsupported.");', 'if(!(V33FramedWand.framed(replacement)?V33FramedWand.decode(world,replacement,read(tool,"framed_replacement"))!=null:V179BuilderJobs.supported(world,hit,replacement))){tell(p,"Selected replacement is unsupported.");')
 s=once(s,'if(replacement==sample){tell(p,"Target already matches the selected block.");','if(replacement==sample&&!V33FramedWand.framed(sample)){tell(p,"Target already matches the selected block.");')
 s=once(s,'if(replacement==sample||!V179BuilderJobs.supported(world,hit,replacement))return List.of();','if(!V33FramedWand.framed(replacement)&&(replacement==sample||!V179BuilderJobs.supported(world,hit,replacement)))return List.of();')
 # Extend existing palette entries with a URL-safe codec payload. Same overall
 # 32KiB plan cap and cell cap; legacy state-only plans remain readable.
 s=once(s,'     String key=state.isAir()?"minecraft:air":V177SchematicStore.serialize(state);',r'''     String key=state.isAir()?"minecraft:air":V177SchematicStore.serialize(state);
     if(V33FramedWand.framed(state)){
      String encoded=V33FramedWand.encode(world,V33FramedWand.capture(world,at,state));
      if(encoded.isEmpty()){tell(p,"Selection contains unsupported framed data.");return InteractionResult.FAIL;}
      key+="~"+encoded;
     }''')
 s=once(s,'   var states=new BlockState[keys.length];','   var states=new BlockState[keys.length];\n   var framed=new V33FramedWand.Payload[keys.length];')
 s=once(s,'    if(keys[k].length()>1024)return List.of();\n    states[k]=V177SchematicStore.toState(keys[k]);',r'''    String[] parts=keys[k].split("~",2);
    if(parts[0].length()>1024)return List.of();
    states[k]=V177SchematicStore.toState(parts[0]);
    if(parts.length==2){
     framed[k]=V33FramedWand.decode(world,states[k],parts[1]);
     if(framed[k]==null)return List.of();
    }else if(V33FramedWand.framed(states[k]))return List.of();''')
 s=once(s,'    state=V179BuildingStates.placement(state);','    if(framed[index]==null)state=V179BuildingStates.placement(state);')
 s=once(s,'if(!allowed.test(at)||!V179BuilderJobs.supported(world,at,state)||!world.getBlockState(at).isAir())continue;','if(!allowed.test(at)||(framed[index]==null&&!V179BuilderJobs.supported(world,at,state))||!world.getBlockState(at).isAir())continue;')
 s=once(s,'    changes.add(new V179BuilderJobs.Change(at,world.getBlockState(at),state,face));','    changes.add(new V179BuilderJobs.Change(at,world.getBlockState(at),state,face,framed[index]));')
 # A native frame is never normalized into a default single-material block.
 s=once(s,"   BlockState placed=kind==Kind.WAND?(offhand==null?V179BuildingStates.placement(local):V179BuildingStates.xsxWandOrientation(offhand,local)):replacement;",
   "   BlockState placed=kind==Kind.WAND?(V33FramedWand.framed(local)?local:offhand==null?V179BuildingStates.placement(local):V179BuildingStates.xsxWandOrientation(offhand,local)):replacement;")
 # A framed source always copies its own geometry and camos, even with
 # one of its constituent slabs or a camo material in the offhand.
 s=once(s,"BlockState offhand=kind==Kind.WAND?xsxWandOffhand(p.getOffhandItem()):null;",
   "BlockState offhand=kind==Kind.WAND&&!V33FramedWand.framed(sample)?xsxWandOffhand(p.getOffhandItem()):null;")
 return s
edit("building/V179BuildingTool.java",planner)
def jobs(s):
 s=once(s,"public record Change(BlockPos pos,BlockState old,BlockState replacement,Direction face){}",r'''public record Change(BlockPos pos,BlockState old,BlockState replacement,Direction face,V33FramedWand.Payload framed,V33FramedWand.Payload oldFramed){
  public Change(BlockPos pos,BlockState old,BlockState replacement,Direction face){this(pos,old,replacement,face,null,null);}
  public Change(BlockPos pos,BlockState old,BlockState replacement,Direction face,V33FramedWand.Payload framed){this(pos,old,replacement,face,framed,null);}
 }''')
 s=once(s,"reverse.add(new Change(c.pos(),c.replacement(),c.old(),c.face()));","reverse.add(new Change(c.pos(),c.replacement(),c.old(),c.face(),c.oldFramed(),c.framed()));")
 # Preserve the payload in the actual history entry rather than the state-only
 # entry. All unrelated building tool changes still carry null.
 a="j.world.getBlockState(c.pos()),c.face()))"
 s=once(s,a,"j.world.getBlockState(c.pos()),c.face(),c.framed(),c.oldFramed()))")
 s=once(s," private static boolean apply(Job j,Change c){",r''' // The regular building path deliberately never transfers block entity
 // contents. The recognized framed path has its own exact material owner.
 private static boolean applyFramed(Job j,Change c){
  ServerLevel w=j.world;ServerPlayer p=j.player;BlockPos pos=c.pos();
  if(!allowed(w,p,pos)||w.getBlockState(pos)!=c.old()){j.failure="Framed target changed or protected.";return false;}
  boolean oldFrame=c.oldFramed()!=null,newFrame=c.framed()!=null;
  boolean exchange=!c.old().isAir(),removing=c.replacement().isAir();
  if(oldFrame!=V33FramedWand.framed(c.old())||newFrame!=V33FramedWand.framed(c.replacement()))return false;
  if(exchange){
   if(oldFrame?!V33FramedWand.matches(w,pos,c.oldFramed()):
      c.old().hasBlockEntity()||!c.old().getFluidState().isEmpty()||V179BuildingStates.mate(pos,c.old())!=null||V179BuildingStates.secondary(c.old()))return false;
   if(CommonHooks.fireBlockBreak(w,p.gameMode(),p,pos,c.old()).isCanceled()){j.failure="Block break denied.";return false;}
  }
  if(!removing&&(V179BuildingStates.mate(pos,c.replacement())!=null||V179BuildingStates.secondary(c.replacement())||
     (!newFrame&&(c.replacement().hasBlockEntity()||!c.replacement().getFluidState().isEmpty()))||
     !c.replacement().canSurvive(w,pos)||!w.isUnobstructed(c.replacement(),pos,CollisionContext.empty()))){
   j.failure="Framed placement obstructed or unsupported.";return false;
  }
  if(xsxWorldBusy(w)){j.failure="World edit busy.";return false;}
  List<ItemStack> cost=removing?List.of():newFrame?c.framed().materials():List.of(new ItemStack(c.replacement().getBlock().asItem(),V179BuildingStates.units(c.replacement())));
  List<ItemStack> refund=!exchange?List.of():oldFrame?c.oldFramed().materials():List.of(new ItemStack(c.old().getBlock().asItem(),V179BuildingStates.units(c.old())));
  if(cost.stream().anyMatch(ItemStack::isEmpty)||refund.stream().anyMatch(ItemStack::isEmpty))return false;
  V33FramedWand.Payment payment=V33FramedWand.Payment.prepare(p,w,cost);
  if(payment==null){j.failure="Missing frame or camo materials.";return false;}
  if(!allowed(w,p,pos)||w.getBlockState(pos)!=c.old()||(oldFrame&&!V33FramedWand.matches(w,pos,c.oldFramed())))return false;
  boolean placed=false;
  w.captureBlockSnapshots=true;
  try{
   // Force a real snapshot when exchanging two identical frame states with
   // different camo data. No vanilla loot is spawned by setBlock.
   boolean cleared=c.old()!=c.replacement()||w.setBlock(pos,net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(),3);
   placed=cleared&&w.setBlock(pos,c.replacement(),3);
   if(placed&&newFrame)placed=V33FramedWand.apply(w,pos,c.framed());
  }catch(RuntimeException ex){placed=false;}
  finally{w.captureBlockSnapshots=false;}
  List<BlockSnapshot> snapshots=List.copyOf(w.capturedBlockSnapshots);w.capturedBlockSnapshots.clear();
  boolean accepted=placed&&!snapshots.isEmpty();
  try{
   for(var snapshot:snapshots)if(!snapshot.getPos().equals(pos)){accepted=false;break;}
   if(accepted&&!removing&&EventHooks.onBlockPlace(p,snapshots.getFirst(),c.face()))accepted=false;
   if(accepted)accepted=allowed(w,p,pos)&&xsxHasEnergy(j)&&
     (removing?w.getBlockState(pos).isAir():w.getBlockState(pos).getBlock()==c.replacement().getBlock()&&(!newFrame||V33FramedWand.matches(w,pos,c.framed())));
   if(accepted)accepted=payment.commit();
  }catch(RuntimeException ex){restore(w,snapshots);throw ex;}
  if(!accepted){restore(w,snapshots);j.failure="Framed placement rejected.";return false;}
  if(!p.isCreative())for(ItemStack stack:refund)p.getInventory().placeItemBackInInventory(stack.copy());
  w.markAndNotifyBlock(pos,w.getChunkAt(pos),c.old(),w.getBlockState(pos),3,512);
  return true;
 }
 private static boolean apply(Job j,Change c){
  if(c.framed()!=null||c.oldFramed()!=null)return applyFramed(j,c);''')
 return s
edit("building/V179BuilderJobs.java",jobs)
# Use the same native frame entity path for no-item double variants (for
# example two slabs), but only when the source can actually be captured.
# The general placement path must not treat framed blocks as free items.
def states(s):
 a="return !s.isAir()&&s.getDestroySpeed(w,pos)>=0&&s.getBlock().asItem() instanceof BlockItem;"
 return once(s,a,"return !s.isAir()&&s.getDestroySpeed(w,pos)>=0&&(s.getBlock().asItem() instanceof BlockItem||(V33FramedWand.framed(s)&&w.getBlockState(pos)==s&&V33FramedWand.capture(w,pos,s)!=null));")
edit("building/V179BuildingStates.java",states)
print("V33_FRAMED_WAND_EXCHANGER_COPY_PASTE_OPTIONAL_NATIVE_CODEC_MATERIALS_HISTORY_SOURCE_PASS")
