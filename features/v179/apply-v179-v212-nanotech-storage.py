#!/usr/bin/env python3
"""v21.2: persistent player-owned nano suit vault, independent of classic world suits."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
p=J/"powerarmor/V179NanotechVault.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.powerarmor;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import java.util.*;

/** The player save owns parked power armor or the previous normal armor,
 * never both. No inventory item, station, stand or Curios slot is needed.
 * The animation is cosmetic; the actual move occurs synchronously at its end.
 */
@EventBusSubscriber(modid="obsidiannetwork")
public final class V179NanotechVault {
 private V179NanotechVault(){}
 public record Vault(List<ItemStack> stored,List<ItemStack> previous){
  public static final Vault EMPTY=new Vault(List.of(),List.of());
  public static final MapCodec<Vault> CODEC=RecordCodecBuilder.mapCodec(i->i.group(
   ItemStack.OPTIONAL_CODEC.listOf().optionalFieldOf("stored",List.of()).forGetter(Vault::stored),
   ItemStack.OPTIONAL_CODEC.listOf().optionalFieldOf("previous",List.of()).forGetter(Vault::previous)
  ).apply(i,Vault::new));
  public Vault{
   stored=copy(stored);previous=copy(previous);
   if((!stored.isEmpty()&&stored.size()!=4)||(!previous.isEmpty()&&previous.size()!=4)
      ||(!stored.isEmpty()&&!previous.isEmpty()))throw new IllegalArgumentException("Invalid Arc Reactor vault");
  }
 }
 private static java.util.function.Supplier<AttachmentType<Vault>> TYPE;
 static void register(DeferredRegister<AttachmentType<?>> types){
  TYPE=types.register("nanotech_vault",()->AttachmentType.builder(()->Vault.EMPTY)
    .serialize(Vault.CODEC).copyOnDeath().build());
 }
 private record Pending(PowerArmorVisualEntity visual,boolean deploy,int tier,int deadline,Vec3 start){}
 private static final Map<UUID,Pending> ACTIVE=new HashMap<>();
 private static List<ItemStack> copy(List<ItemStack> s){return s.stream().map(ItemStack::copy).toList();}
 private static Vault vault(ServerPlayer p){return p.hasData(TYPE)?p.getData(TYPE):Vault.EMPTY;}
 private static void set(ServerPlayer p,Vault v){p.setData(TYPE,v);V179NanotechSettings.markStored(p,!v.stored().isEmpty());}
 public static boolean stored(ServerPlayer p){return !vault(p).stored().isEmpty();}
 public static boolean previous(ServerPlayer p){return !vault(p).previous().isEmpty();}
 public static boolean busy(ServerPlayer p){return ACTIVE.containsKey(p.getUUID());}
 public static List<ItemStack> storedSnapshot(ServerPlayer p){return copy(vault(p).stored());}
 private static void say(ServerPlayer p,String s){p.sendOverlayMessage(Component.literal(s));}
 private static List<ItemStack> worn(ServerPlayer p){
  var result=new ArrayList<ItemStack>(4);
  for(var slot:PowerArmorRuntime.SLOTS)result.add(p.getItemBySlot(slot).copy());
  return result;
 }
 private static int tier(List<ItemStack> s){
  if(s.size()!=4)return 0;
  int t=PowerArmorRuntime.tier(s.get(0),0);
  if(t<=0)return 0;
  for(int i=0;i<4;i++)if(s.get(i).getCount()!=1||PowerArmorRuntime.tier(s.get(i),i)!=t)return 0;
  return t;
 }
 private static boolean normal(List<ItemStack> s){
  if(s.size()!=4)return false;
  for(var stack:s)if(stack.getItem() instanceof PowerArmorItem)return false;
  return true;
 }
 private static List<ItemStack> emptyArmor(){return List.of(ItemStack.EMPTY,ItemStack.EMPTY,ItemStack.EMPTY,ItemStack.EMPTY);}
 private static void wear(ServerPlayer p,List<ItemStack> s){
  for(int i=0;i<4;i++)p.setItemSlot(PowerArmorRuntime.SLOTS[i],s.get(i).copy());
 }
 private static boolean matches(ServerPlayer p,List<ItemStack> s){
  for(int i=0;i<4;i++)if(!ItemStack.matches(p.getItemBySlot(PowerArmorRuntime.SLOTS[i]),s.get(i)))return false;
  return true;
 }
 private static boolean otherBusy(ServerPlayer p){
  return PowerArmorSuitWorld.xsxClassicBusy(p)||PowerArmorExitSequence650.xsxClassicBusy(p)
    ||PowerArmorEntrySequence655.xsxClassicBusy(p)||PowerArmorRecall.xsxClassicBusy(p);
 }
 /** If a player switches back, never strand a parked suit. Redeploy first.
  * While worn, migrate the previous normal equipment to the classic backup.
  */
 public static boolean allowMode(ServerPlayer p,boolean nano){
  if(busy(p)||otherBusy(p)){say(p,"Wait for the armor animation to finish.");return false;}
  if(nano)return true;
  if(stored(p)){say(p,"Deploy the Arc Reactor suit with V or R before selecting Classic.");return false;}
  if(previous(p)){
   if(!PowerArmorRuntime.full(p)){say(p,"Equip the full suit or recover your previous armor first.");return false;}
   var backup=ArmorLoadoutData.get(p.level().getServer());
   if(backup.has(p)||!backup.save(p,vault(p).previous())){say(p,"Existing armor backup must be resolved first.");return false;}
   set(p,Vault.EMPTY);
  }
  return true;
 }
 /** Retract the latest actual stacks (including energy changes during animation).
  * Existing classic backups are migrated exactly once when entering nano mode.
  * Subsequent nano transitions keep both armor ownership states in player NBT.
  */
 public static boolean retractNow(ServerPlayer p){
  Vault before=vault(p);
  if(!before.stored().isEmpty())return false;
  var suit=worn(p);
  if(tier(suit)==0)return false;
  var saved=ArmorLoadoutData.get(p.level().getServer());
  var old=saved.get(p);
  if(old!=null&&!before.previous().isEmpty())return false;
  var prior=old!=null?copy(old.previous()):before.previous().isEmpty()?emptyArmor():copy(before.previous());
  if(!normal(prior))return false;
  // Both slot ownership and attachment are updated on the server thread.
  // The cosmetic entity never receives items.
  try{
   wear(p,emptyArmor());
   if(!matches(p,emptyArmor())){wear(p,suit);return false;}
   set(p,new Vault(suit,List.of()));
   wear(p,prior);
   if(!matches(p,prior)){set(p,before);wear(p,suit);return false;}
  }catch(RuntimeException failure){set(p,before);wear(p,suit);return false;}
  if(old!=null)saved.finish(p);
  V179NanotechSettings.markReactor(p);
  return true;
 }
 public static boolean deployNow(ServerPlayer p){
  Vault before=vault(p);
  var suit=before.stored();
  var prior=worn(p);
  if(tier(suit)==0||!normal(prior)||ArmorLoadoutData.get(p.level().getServer()).has(p))return false;
  try{
   wear(p,emptyArmor());
   if(!matches(p,emptyArmor())){wear(p,prior);return false;}
   set(p,new Vault(List.of(),prior));
   wear(p,suit);
   if(!matches(p,suit)){set(p,before);wear(p,prior);return false;}
  }catch(RuntimeException failure){set(p,before);wear(p,prior);return false;}
  V179NanotechSettings.markReactor(p);
  return true;
 }
 /** Preserve the existing recovery behavior: normal armor can be recovered
  * after death or manually removing the suit, only with all slots empty.
  */
 public static int recover(ServerPlayer p){
  if(busy(p)||!previous(p)||!matches(p,emptyArmor()))return 0;
  var v=vault(p);
  if(!normal(v.previous()))return 0;
  wear(p,v.previous());
  if(!matches(p,v.previous())){wear(p,emptyArmor());return 0;}
  set(p,Vault.EMPTY);say(p,"Original armor recovered from Arc Reactor.");return 1;
 }
 public static int toggle(ServerPlayer p){
  if(!p.isAlive()||p.isSpectator()||busy(p)||otherBusy(p))return 0;
  boolean deploy=stored(p);
  int tier=deploy?tier(vault(p).stored()):tier(worn(p));
  if(tier==0){say(p,"No complete Power Armor available in the Arc Reactor.");return 0;}
  if(deploy&&(!normal(worn(p))||ArmorLoadoutData.get(p.level().getServer()).has(p))){
   say(p,"Resolve your current armor before deploying the stored suit.");return 0;
  }
  var type=PowerArmorExitSequence650.typeForEntry655(tier);
  if(type==null)return 0;
  var visual=new PowerArmorVisualEntity(type,p.level());
  visual.setPos(p.getX(),p.getY(),p.getZ());
  visual.setYRot(p.getYRot());visual.setYBodyRot(p.getYRot());visual.setYHeadRot(p.getYRot());
  visual.noPhysics=true;
  visual.begin(deploy);visual.xsxNanotech(true);visual.setExitOwner654(p.getUUID());
  visual.beginPhase(deploy?9:7);
  if(!p.level().addFreshEntity(visual))return 0;
  V179NanotechSettings.markReactor(p);
  ACTIVE.put(p.getUUID(),new Pending(visual,deploy,tier,p.tickCount+(deploy?40:64),p.position()));
  say(p,deploy?"Nanotech deployment":"Nanotech retraction");
  return 1;
 }
 @SubscribeEvent public static void tick(PlayerTickEvent.Post e){
  if(!(e.getEntity() instanceof ServerPlayer p))return;
  Pending job=ACTIVE.get(p.getUUID());
  if(job==null)return;
  if(!p.isAlive()||p.isSpectator()||job.visual().isRemoved()||job.visual().level()!=p.level()
      ||(job.deploy()?tier(vault(p).stored()):tier(worn(p)))!=job.tier()){
   cancel(p);return;
  }
  // Same brief movement hold as the established classic cinematic.
  // Never change the player's invisibility flag or hide the player renderer.
  p.setDeltaMovement(Vec3.ZERO);
  if(p.position().distanceToSqr(job.start())>.000001D)p.setPos(job.start().x,job.start().y,job.start().z);
  job.visual().setYRot(p.getYRot());job.visual().setYBodyRot(p.getYRot());job.visual().setYHeadRot(p.getYRot());
  if(p.tickCount<job.deadline())return;
  ACTIVE.remove(p.getUUID());
  boolean done=job.deploy()?deployNow(p):retractNow(p);
  job.visual().discard();
  say(p,done?(job.deploy()?"Power Armor engaged.":"Power Armor stored in Arc Reactor."):"Nanotech action cancelled. Armor retained.");
 }
 private static void cancel(ServerPlayer p){
  var job=ACTIVE.remove(p.getUUID());if(job!=null&&!job.visual().isRemoved())job.visual().discard();
 }
 @SubscribeEvent public static void logout(PlayerEvent.PlayerLoggedOutEvent e){if(e.getEntity() instanceof ServerPlayer p)cancel(p);}
 @SubscribeEvent public static void clone(PlayerEvent.Clone e){if(e.getOriginal() instanceof ServerPlayer p)cancel(p);}
 @SubscribeEvent public static void stopped(ServerStoppedEvent e){ACTIVE.clear();}
}
''',"utf8")
# Register the vault through the proven v21.1 attachment registry.
def settings(s):
 s=once(s," public static void register(IEventBus bus){TYPES.register(bus);}"," public static void register(IEventBus bus){V179NanotechVault.register(TYPES);TYPES.register(bus);}")
 s=once(s,"  int old=flags(p),next=(old&2)|(nano?1:0);","  if(!V179NanotechVault.allowMode(p,nano))return 0;\n  int old=flags(p),next=(old&~1)|(nano?1:0);")
 s=once(s," public static boolean nanotech(Player p){return (flags(p)&1)!=0;}",r''' public static boolean nanotech(Player p){return (flags(p)&1)!=0;}
 public static boolean storedVisual(Player p){return (flags(p)&4)!=0;}
 public static void markStored(ServerPlayer p,boolean stored){
  int old=flags(p),next=stored?(old|4):(old&~4);
  if(next!=old)p.setData(STATE,next);
 }''')
 s=once(s,"if(e.getEntity() instanceof ServerPlayer p)check(p);","if(e.getEntity() instanceof ServerPlayer p){check(p);markStored(p,V179NanotechVault.stored(p));}")
 return s
edit("powerarmor/V179NanotechSettings.java",settings)
# Guard every existing world-suit intake and recall against simultaneous
# transitions; classic code is unchanged when no nano state is present.
def world(s):
 s=once(s," public static int exit(ServerPlayer player){"," public static boolean xsxClassicBusy(ServerPlayer p){return ACTIVE.containsKey(p.getUUID());}\n public static int exit(ServerPlayer player){\n  if(V179NanotechSettings.nanotech(player)||V179NanotechVault.stored(player))return V179NanotechVault.toggle(player);")
 s=once(s," public static boolean recallEquip(ArmorStand stand,ServerPlayer player){"," public static boolean recallEquip(ArmorStand stand,ServerPlayer player){\n  if(V179NanotechVault.stored(player)||V179NanotechVault.previous(player)||V179NanotechVault.busy(player))return false;")
 s=once(s,"  if(!(actor instanceof ServerPlayer player))return;","  if(!(actor instanceof ServerPlayer player))return;\n  if(V179NanotechVault.stored(player)||V179NanotechVault.previous(player)||V179NanotechVault.busy(player))return;")
 return s
edit("powerarmor/PowerArmorSuitWorld.java",world)
edit("powerarmor/PowerArmorExitSequence650.java",lambda s:once(s," public static boolean committing(ServerPlayer p){"," public static boolean xsxClassicBusy(ServerPlayer p){return PENDING.containsKey(p.getUUID())||COMMITTING.contains(p.getUUID());}\n public static boolean committing(ServerPlayer p){"))
def entry(s):
 s=once(s," public static boolean committing(ServerPlayer p){"," public static boolean xsxClassicBusy(ServerPlayer p){return OPEN.containsKey(p.getUUID())||CLOSING.containsKey(p.getUUID())||COMMITTING.contains(p.getUUID());}\n public static boolean committing(ServerPlayer p){")
 s=once(s," public static void request(ArmorStand stand,ServerPlayer p){"," public static void request(ArmorStand stand,ServerPlayer p){\n  if(V179NanotechVault.stored(p)||V179NanotechVault.previous(p)||V179NanotechVault.busy(p))return;")
 return s
edit("powerarmor/PowerArmorEntrySequence655.java",entry)
edit("powerarmor/PowerArmorRecall.java",lambda s:once(s," public static int request(ServerPlayer player){"," public static boolean xsxClassicBusy(ServerPlayer p){return ACTIVE.containsKey(p.getUUID())||DOCKING.containsKey(p.getUUID());}\n public static int request(ServerPlayer player){\n  if(V179NanotechVault.stored(player))return V179NanotechVault.toggle(player);\n  if(V179NanotechVault.previous(player)||V179NanotechVault.busy(player))return 0;"))
edit("powerarmor/PowerArmorCommands.java",lambda s:once(s," public static int recover(ServerPlayer p){"," public static int recover(ServerPlayer p){\n  if(V179NanotechVault.previous(p))return V179NanotechVault.recover(p);"))
# Existing action IDs 0/3, payloads and user visibility preferences remain
# identical. Only the visible name changes when the suit is inside the reactor.
def wheel(s):
 return once(s,'i==12?"WHEEL SETTINGS":ACTIONS[i];','i==12?"WHEEL SETTINGS":xsxArmorActionLabel(i);')
def wheel_labels(s):
 s=wheel(s)
 pos=s.rfind("}")
 return s[:pos]+r'''
 private static String xsxArmorActionLabel(int i){
  var p=net.minecraft.client.Minecraft.getInstance().player;
  if(p!=null&&dev.obsidiannetwork.powerarmor.V179NanotechSettings.nanotech(p)){
   boolean parked=dev.obsidiannetwork.powerarmor.V179NanotechSettings.storedVisual(p);
   if(i==0)return parked?"DEPLOY ARMOR":"RETRACT ARMOR";
   if(i==3&&parked)return "DEPLOY ARMOR";
  }
  return ACTIONS[i];
 }
'''+s[pos:]
edit("client/NetworkActionWheelClient.java",wheel_labels)
# Player renderer: never cancel skin for a nano visual, even if another
# old visual is nearby. Suppress only vanilla armor layers, at submission.
def render(s):
 s=once(s," private static final ContextKey<Boolean> HIDE=new ContextKey<>(",''' private static final ContextKey<Boolean> NANO=new ContextKey<>(
   Identifier.fromNamespaceAndPath("obsidiannetwork","v212_nano_armor_only"));
 private static final ContextKey<Boolean> HIDE=new ContextKey<>(''')
 s=once(s,"    boolean hide=false;","    boolean hide=false,nano=false;")
 a=s.index("     for(var visual:visuals){");b=s.index("\n    }\n    state.setRenderData(HIDE,hide);",a)
 s=s[:a]+'''     for(var visual:visuals){
      if(visual.xsxNanotech())nano=true;else hide=true;
     }
'''+s[b:]
 s=once(s,"    state.setRenderData(HIDE,hide);","    state.setRenderData(NANO,nano);\n    state.setRenderData(HIDE,hide&&!nano);")
 s=once(s,"  if(e.getRenderState().getRenderDataOrDefault(HIDE,false))e.setCanceled(true);",'''  var state=e.getRenderState();
  if(state.getRenderDataOrDefault(NANO,false)){
   state.headEquipment=net.minecraft.world.item.ItemStack.EMPTY;
   state.chestEquipment=net.minecraft.world.item.ItemStack.EMPTY;
   state.legsEquipment=net.minecraft.world.item.ItemStack.EMPTY;
   state.feetEquipment=net.minecraft.world.item.ItemStack.EMPTY;
   return; // never cancel the player/skin for Nanotech
  }
  if(state.getRenderDataOrDefault(HIDE,false))e.setCanceled(true);''')
 return s
edit("client/PowerArmorExitRender659.java",render)
# The original 2.20px depth is too close to the skin's 2px front
# (including jacket overlay and generated item thickness). Shift forward
# about one pixel, and put the armored version in front of the breastplate.
edit("client/V179ArcReactorClient.java",lambda s:once(s,"   pose.translate(0F,5.0F/16F,(armored?-3.65F:-2.20F)/16F);","   pose.translate(0F,5.0F/16F,(armored?-5.0F:-3.35F)/16F);"))
# Loaded world roundtrip with exact named/damaged stacks and previous armor.
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
anchor='System.out.println("V179_V21_NEW_FEATURES_LOADED_WORLD_PASS");'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+r'''
      {
       var slotsNano=dev.obsidiannetwork.powerarmor.PowerArmorRuntime.SLOTS;
       var originalNano=new java.util.ArrayList<ItemStack>();
       for(var slot:slotsNano)originalNano.add(player18.getItemBySlot(slot).copy());
       var previousNano=java.util.List.of(new ItemStack(net.minecraft.world.item.Items.IRON_HELMET),new ItemStack(net.minecraft.world.item.Items.IRON_CHESTPLATE),ItemStack.EMPTY,ItemStack.EMPTY);
       var suitNano=new java.util.ArrayList<ItemStack>();
       var suffixNano=new String[]{"helmet","chestplate","leggings","boots"};
       var backupNano=dev.obsidiannetwork.powerarmor.ArmorLoadoutData.get(w.getServer());
       if(backupNano.has(player18))throw new IllegalStateException("Nanotech test backup already occupied");
       for(int i=0;i<4;i++){
        var stackNano=new ItemStack(net.minecraft.core.registries.BuiltInRegistries.ITEM.getOptional(net.minecraft.resources.Identifier.parse("obsidiannetwork:power_armor_"+suffixNano[i])).orElseThrow());
        stackNano.set(net.minecraft.core.component.DataComponents.CUSTOM_NAME,net.minecraft.network.chat.Component.literal("Nano exact "+i));
        suitNano.add(stackNano);player18.setItemSlot(slotsNano[i],stackNano.copy());
       }
       if(!backupNano.save(player18,previousNano))throw new IllegalStateException("Nanotech test backup save");
       if(!dev.obsidiannetwork.powerarmor.V179NanotechVault.retractNow(player18)||backupNano.has(player18))
        throw new IllegalStateException("Nanotech migration failed");
       for(int n=0;n<3;n++){
        var parkedNano=dev.obsidiannetwork.powerarmor.V179NanotechVault.storedSnapshot(player18);
        var nanoCodec=dev.obsidiannetwork.powerarmor.V179NanotechVault.Vault.CODEC.codec();
        var nanoOps=w.registryAccess().createSerializationContext(net.minecraft.nbt.NbtOps.INSTANCE);
        var nanoEncoded=nanoCodec.encodeStart(nanoOps,new dev.obsidiannetwork.powerarmor.V179NanotechVault.Vault(parkedNano,java.util.List.of())).getOrThrow();
        var nanoDecoded=nanoCodec.parse(nanoOps,nanoEncoded).getOrThrow();
        for(int i=0;i<4;i++)if(!ItemStack.matches(nanoDecoded.stored().get(i),parkedNano.get(i)))throw new IllegalStateException("Nanotech persistent codec changed stack");

        if(parkedNano.size()!=4)throw new IllegalStateException("Nanotech vault missing");
        for(int i=0;i<4;i++){
         if(!ItemStack.matches(parkedNano.get(i),suitNano.get(i))||!ItemStack.matches(player18.getItemBySlot(slotsNano[i]),previousNano.get(i)))
          throw new IllegalStateException("Nanotech exact stored/normal restore failed "+i);
        }
        if(dev.obsidiannetwork.powerarmor.V179NanotechVault.retractNow(player18))throw new IllegalStateException("Nanotech duplicate retract");
        if(!dev.obsidiannetwork.powerarmor.V179NanotechVault.deployNow(player18)||dev.obsidiannetwork.powerarmor.V179NanotechVault.stored(player18))
         throw new IllegalStateException("Nanotech deploy failed");
        for(int i=0;i<4;i++)if(!ItemStack.matches(player18.getItemBySlot(slotsNano[i]),suitNano.get(i)))throw new IllegalStateException("Nanotech exact deploy failed");
        if(dev.obsidiannetwork.powerarmor.V179NanotechVault.deployNow(player18))throw new IllegalStateException("Nanotech duplicate deploy");
        if(n<2&&!dev.obsidiannetwork.powerarmor.V179NanotechVault.retractNow(player18))throw new IllegalStateException("Nanotech repeat retract");
       }
       if(!dev.obsidiannetwork.powerarmor.V179NanotechVault.allowMode(player18,false)||!backupNano.has(player18))
        throw new IllegalStateException("Nanotech to Classic backup migration failed");
       backupNano.finish(player18);
       for(int i=0;i<4;i++)player18.setItemSlot(slotsNano[i],originalNano.get(i));
       System.out.println("V179_V212_NANOTECH_VAULT_EXACT_ROUNDTRIP_CLASSIC_MIGRATION_PASS");
      }
''',1)
p.write_text(s,"utf8")
print("V179_V212_PERSISTENT_NANOTECH_VAULT_VISIBLE_SKIN_REACTOR_OFFSET_SOURCE_PASS")
