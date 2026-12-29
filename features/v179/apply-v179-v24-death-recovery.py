#!/usr/bin/env python3
"""v24: recover the exact death drops with the original owned suit.
Only the real server death-drop collection is moved, not a second inventory copy.
Classic/Recall share the existing verified finishEntering transaction.
"""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def edit(rel,a,b):
 p=J/rel;s=p.read_text("utf8")
 assert s.count(a)==1,(rel,a[:130],s.count(a))
 p.write_text(s.replace(a,b,1),"utf8")
p=J/"powerarmor/V24DeathRecovery.java";assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.powerarmor;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.*;
import java.util.function.Supplier;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.event.entity.player.AttackEntityEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

@EventBusSubscriber(modid="obsidiannetwork")
public final class V24DeathRecovery {
 private V24DeathRecovery(){}
 public static final String TAG="xsxlabs_power_armor_death_recovery";
 private static final int OFFHAND=36,ANY=-1;
 public record Entry(int slot,ItemStack stack){
  static final Codec<Entry> CODEC=RecordCodecBuilder.create(i->i.group(
   Codec.INT.fieldOf("slot").forGetter(Entry::slot),
   ItemStack.OPTIONAL_CODEC.fieldOf("stack").forGetter(Entry::stack)
  ).apply(i,Entry::new));
  public Entry{stack=stack.copy();}
 }
 public record Cargo(List<Entry> entries){
  static final Cargo EMPTY=new Cargo(List.of());
  static final MapCodec<Cargo> CODEC=Entry.CODEC.listOf().optionalFieldOf("items",List.of())
     .xmap(Cargo::new,Cargo::entries);
  public Cargo{entries=entries.stream().filter(e->!e.stack().isEmpty())
     .map(e->new Entry(e.slot(),e.stack())).toList();}
 }
 // Same persistent attachment codec on the real suit and on the player.
 // Player attachment is used only for delivery overflow, not a second grave.
 private static Supplier<AttachmentType<Cargo>> TYPE;
 static void register(DeferredRegister<AttachmentType<?>> types){
  TYPE=types.register("armor_death_cargo",()->AttachmentType.builder(()->Cargo.EMPTY)
    .serialize(Cargo.CODEC).copyOnDeath().build());
 }
 private record Snapshot(List<ItemStack> armor,List<ItemStack> inventory){}
 // Ephemeral matching hints; no items are owned by these copies.
 private static final Map<ServerPlayer,Snapshot> DYING=new WeakHashMap<>();
 private static Snapshot snapshot(ServerPlayer p){
  var armor=new ArrayList<ItemStack>(4);
  for(var slot:PowerArmorRuntime.SLOTS)armor.add(p.getItemBySlot(slot).copy());
  var slots=new ArrayList<ItemStack>(37);
  for(int i=0;i<36;i++)slots.add(p.getInventory().getItem(i).copy());
  slots.add(p.getOffhandItem().copy());
  return new Snapshot(List.copyOf(armor),List.copyOf(slots));
 }
 public static boolean recoveryStand(ArmorStand stand){
  return stand.entityTags().contains(TAG);
 }
 static void attach(ArmorStand stand,Cargo cargo){stand.setData(TYPE,cargo);}
 @SubscribeEvent(priority=EventPriority.LOWEST)
 public static void death(LivingDeathEvent e){
  if(!(e.getEntity() instanceof ServerPlayer p))return;
  DYING.remove(p);
  if(PowerArmorRuntime.full(p)&&!V179NanotechVault.stored(p))DYING.put(p,snapshot(p));
 }
 @SubscribeEvent(priority=EventPriority.LOWEST)
 public static void drops(LivingDropsEvent e){
  if(!(e.getEntity() instanceof ServerPlayer p))return;
  Snapshot before=DYING.remove(p);
  if(before!=null)capture(p,before,e.getDrops());
 }
 private static boolean capture(ServerPlayer p,Snapshot before,Collection<ItemEntity> drops){
  if(drops.isEmpty())return false; // keepInventory and other drop suppression
  // Require all four exact worn stacks to be present in the authoritative
  // drops. Never synthesize missing armor kept by another mod or vanishing.
  var armorDrops=new ArrayList<ItemEntity>(4);
  for(ItemStack wanted:before.armor()){
   ItemEntity match=null;
   for(ItemEntity d:drops)if(!armorDrops.contains(d)&&ItemStack.matches(wanted,d.getItem())){match=d;break;}
   if(match==null)return false;
   armorDrops.add(match);
  }
  var cargo=new ArrayList<Entry>();
  boolean[] used=new boolean[37];
  for(ItemEntity d:drops){
   ItemStack stack=d.getItem();
   if(stack.isEmpty()||armorDrops.contains(d))continue;
   int hint=ANY;
   for(int i=0;i<37;i++)if(!used[i]&&ItemStack.matches(stack,before.inventory().get(i))){
    hint=i;used[i]=true;break;
   }
   cargo.add(new Entry(hint,stack));
  }
  var backup=ArmorLoadoutData.get(p.level().getServer());
  var prior=backup.get(p);
  var nano=V179NanotechVault.deathPrevious(p);
  // An inconsistent pair of old backups is not safe to merge automatically.
  if(prior!=null&&!nano.isEmpty())return false;
  if(prior!=null)for(ItemStack stack:prior.previous())if(!stack.isEmpty())cargo.add(new Entry(ANY,stack));
  for(ItemStack stack:nano)if(!stack.isEmpty())cargo.add(new Entry(ANY,stack));
  var suit=armorDrops.stream().map(d->d.getItem().copy()).toList();
  ArmorStand stand=PowerArmorSuitWorld.xsxSpawnDeathRecovery(p,suit,new Cargo(cargo));
  if(stand==null)return false; // untouched vanilla drops on spawn refusal
  // Commit only after the real owner entity and all its persistent cargo exist.
  // Do not spawn any ItemEntity from the captured event.
  drops.clear();
  if(prior!=null)backup.finish(p);
  if(!nano.isEmpty())V179NanotechVault.finishDeathPrevious(p);
  V179NanotechSettings.deathClassic(p);
  PowerArmorRecall.rememberLastWorn(p,stand);
  p.sendSystemMessage(Component.literal("Power Armor recovery saved at "+stand.blockPosition().toShortString()+". Use Armor Recall or return to your suit."));
  return true;
 }
 @SubscribeEvent public static void protect(AttackEntityEvent e){
  if(e.getTarget() instanceof ArmorStand stand&&recoveryStand(stand))e.setCanceled(true);
 }
 // Called after the original equipment transfer verified all four pieces and
 // cleared them from the source stand. Transfer the cargo to a single player
 // attachment before the real stand is discarded, then deliver available stock.
 static void onEngaged(ArmorStand stand,ServerPlayer p){
  if(!recoveryStand(stand))return;
  if(!PowerArmorSuitWorld.v5Owns(stand,p)||!PowerArmorRuntime.full(p))return;
  var saved=stand.getData(TYPE);
  var merged=new ArrayList<Entry>();
  if(p.hasData(TYPE))merged.addAll(p.getData(TYPE).entries());
  merged.addAll(saved.entries());
  p.setData(TYPE,new Cargo(merged));stand.setData(TYPE,Cargo.EMPTY);
  V179NanotechSettings.deathClassic(p);
  flush(p);
  p.sendOverlayMessage(Component.literal(p.getData(TYPE).entries().isEmpty()
     ?"Power Armor: death inventory recovered.":"Power Armor: remaining items secured until inventory space is available."));
 }
 private static int fit(ItemStack target,ItemStack source){
  if(target.isEmpty())return Math.min(source.getCount(),source.getMaxStackSize());
  if(!ItemStack.isSameItemSameComponents(target,source))return 0;
  return Math.min(source.getCount(),Math.max(0,target.getMaxStackSize()-target.getCount()));
 }
 private static void put(Inventory inv,int slot,ItemStack source){
  ItemStack old=inv.getItem(slot);int n=fit(old,source);
  if(n<=0)return;
  if(old.isEmpty())inv.setItem(slot,source.copyWithCount(n));
  else old.grow(n);
  source.shrink(n);
 }
 private static void restoreHint(ServerPlayer p,Entry e,ItemStack left){
  if(e.slot()>=0&&e.slot()<36)put(p.getInventory(),e.slot(),left);
  else if(e.slot()==OFFHAND){
   ItemStack old=p.getOffhandItem();int n=fit(old,left);
   if(n>0){
    if(old.isEmpty())p.setItemInHand(InteractionHand.OFF_HAND,left.copyWithCount(n));
    else old.grow(n);
    left.shrink(n);
   }
  }
 }
 private static void flush(ServerPlayer p){
  if(!p.hasData(TYPE))return;
  Cargo cargo=p.getData(TYPE);if(cargo.entries().isEmpty())return;
  var left=new ArrayList<Entry>();
  // First pass restores all original positions before using arbitrary empty
  // slots, so an early unmatched item cannot occupy a later hotbar position.
  for(Entry e:cargo.entries()){
   ItemStack stack=e.stack().copy();
   restoreHint(p,e,stack);
   if(!stack.isEmpty())left.add(new Entry(e.slot(),stack));
  }
  var rest=new ArrayList<Entry>();
  Inventory inv=p.getInventory();
  for(Entry e:left){
   ItemStack stack=e.stack().copy();
   for(int i=0;i<36&&!stack.isEmpty();i++)if(!inv.getItem(i).isEmpty())put(inv,i,stack);
   for(int i=0;i<36&&!stack.isEmpty();i++)if(inv.getItem(i).isEmpty())put(inv,i,stack);
   if(!stack.isEmpty())rest.add(new Entry(e.slot(),stack));
  }
  long originalCount=0,remainingCount=0;
  for(Entry e:cargo.entries())originalCount+=e.stack().getCount();
  for(Entry e:rest)remainingCount+=e.stack().getCount();
  if(originalCount!=remainingCount){p.setData(TYPE,new Cargo(rest));inv.setChanged();}
 }
 // CI uses real ItemStacks, actual world owner entity, native recall entry
 // and original-slot/overflow delivery. No fake item entities are world-added.
 public static void regression(ServerLevel w,BlockPos at){
  var player=net.neoforged.neoforge.common.util.FakePlayerFactory.get(w,
    new com.mojang.authlib.GameProfile(UUID.fromString("b4b3a0de-ec4b-4a47-bc3f-70333e8d2402"),"ArmorRecoveryTest"));
  var backup=ArmorLoadoutData.get(w.getServer());
  player.setPos(at.getX()+.5,at.getY()+.5,at.getZ()+.5);
  var drops=new ArrayList<ItemEntity>();
  var armor=new ArrayList<ItemStack>();
  String[] names={"helmet","chestplate","leggings","boots"};
  var inv=player.getInventory();
  try{
   for(int i=0;i<36;i++)inv.setItem(i,ItemStack.EMPTY);
   player.setItemInHand(InteractionHand.OFF_HAND,ItemStack.EMPTY);
   for(int i=0;i<4;i++){
    ItemStack stack=new ItemStack(net.minecraft.core.registries.BuiltInRegistries.ITEM.getOptional(
      net.minecraft.resources.Identifier.parse("obsidiannetwork:power_armor_"+names[i])).orElseThrow());
    stack.set(net.minecraft.core.component.DataComponents.CUSTOM_NAME,Component.literal("Recovery exact "+i));
    armor.add(stack.copy());player.setItemSlot(PowerArmorRuntime.SLOTS[i],stack);
    drops.add(new ItemEntity(w,player.getX(),player.getY(),player.getZ(),stack.copy()));
   }
   ItemStack diamond=new ItemStack(net.minecraft.world.item.Items.DIAMOND,3);
   ItemStack gold=new ItemStack(net.minecraft.world.item.Items.GOLD_INGOT,7);
   ItemStack torch=new ItemStack(net.minecraft.world.item.Items.TORCH,5);
   inv.setItem(0,diamond.copy());inv.setItem(35,gold.copy());player.setItemInHand(InteractionHand.OFF_HAND,torch.copy());
   for(ItemStack stack:List.of(diamond,gold,torch))drops.add(new ItemEntity(w,player.getX(),player.getY(),player.getZ(),stack.copy()));
   if(V179NanotechSettings.select(player,true)==0||!V179NanotechSettings.nanotech(player))throw new IllegalStateException("Death test mode");
   ItemStack prior=new ItemStack(net.minecraft.world.item.Items.IRON_HELMET);
   if(!backup.save(player,List.of(prior,ItemStack.EMPTY,ItemStack.EMPTY,ItemStack.EMPTY)))throw new IllegalStateException("Death test backup");
   Snapshot before=snapshot(player);
   // Missing real armor must refuse without deleting any drop.
   var incomplete=new ArrayList<>(drops);incomplete.remove(0);
   if(capture(player,before,incomplete)||incomplete.size()!=6||!backup.has(player))
    throw new IllegalStateException("Death missing-drop guard");
   for(int i=0;i<4;i++)player.setItemSlot(PowerArmorRuntime.SLOTS[i],ItemStack.EMPTY);
   for(int i=0;i<36;i++)inv.setItem(i,ItemStack.EMPTY);
   player.setItemInHand(InteractionHand.OFF_HAND,ItemStack.EMPTY);
   if(!capture(player,before,drops)||!drops.isEmpty()||backup.has(player)
      ||V179NanotechSettings.nanotech(player)||V179NanotechSettings.modular(player))
    throw new IllegalStateException("Death exact cargo capture / Classic reset");
   var locations=PowerArmorRecallIndex.get(w.getServer()).owned(player.getUUID());
   if(locations.size()!=1)throw new IllegalStateException("Death suit recall index");
   var stand=(ArmorStand)w.getEntity(locations.get(0).suitUUID());
   if(stand==null||!recoveryStand(stand)||stand.getData(TYPE).entries().size()!=4)
    throw new IllegalStateException("Death suit exact cargo");
   for(int i=1;i<36;i++)inv.setItem(i,new ItemStack(net.minecraft.world.item.Items.COBBLESTONE,64));
   if(!PowerArmorSuitWorld.recallEquip(stand,player)||!stand.isRemoved())
    throw new IllegalStateException("Death suit recall transfer");
   for(int i=0;i<4;i++)if(!ItemStack.matches(player.getItemBySlot(PowerArmorRuntime.SLOTS[i]),armor.get(i)))
    throw new IllegalStateException("Death armor components");
   if(!ItemStack.matches(inv.getItem(0),diamond)||!ItemStack.matches(player.getOffhandItem(),torch)
     ||player.getData(TYPE).entries().size()!=2||!inv.getItem(35).is(net.minecraft.world.item.Items.COBBLESTONE))
    throw new IllegalStateException("Death slot recovery or overflow");
   inv.setItem(1,ItemStack.EMPTY);inv.setItem(2,ItemStack.EMPTY);flush(player);
   if(!ItemStack.matches(inv.getItem(1),gold)||!ItemStack.matches(inv.getItem(2),prior)
      ||!player.getData(TYPE).entries().isEmpty())throw new IllegalStateException("Death overflow recovery");
   flush(player);
   if(!ItemStack.matches(inv.getItem(1),gold)||!ItemStack.matches(inv.getItem(2),prior))
    throw new IllegalStateException("Death inventory delivered twice");
   System.out.println("V179_V24_DEATH_RECOVERY_REAL_STAND_EXACT_ITEMS_OVERFLOW_PASS");
  }finally{
   backup.finish(player);
   for(var loc:PowerArmorRecallIndex.get(w.getServer()).owned(player.getUUID())){
    var entity=w.getEntity(loc.suitUUID());if(entity!=null)entity.discard();
   }
   for(int i=0;i<4;i++)player.setItemSlot(PowerArmorRuntime.SLOTS[i],ItemStack.EMPTY);
   for(int i=0;i<36;i++)inv.setItem(i,ItemStack.EMPTY);
   player.setItemInHand(InteractionHand.OFF_HAND,ItemStack.EMPTY);player.setData(TYPE,Cargo.EMPTY);
   V179NanotechSettings.deathClassic(player);
  }
 }
 @SubscribeEvent public static void overflow(PlayerTickEvent.Post e){
  if(e.getEntity() instanceof ServerPlayer p&&p.isAlive()&&!p.isSpectator()
     &&p.tickCount%20==0&&p.hasData(TYPE)&&!p.getData(TYPE).entries().isEmpty())flush(p);
 }
 @SubscribeEvent public static void clone(PlayerEvent.Clone e){
  if(e.getOriginal() instanceof ServerPlayer p)DYING.remove(p);
 }
 @SubscribeEvent public static void logout(PlayerEvent.PlayerLoggedOutEvent e){
  if(e.getEntity() instanceof ServerPlayer p)DYING.remove(p);
 }
}
''',"utf8")
# Existing attachment register, no new event bus or sync of large inventories.
edit("powerarmor/V179NanotechSettings.java",
 "public static void register(IEventBus bus){V179NanotechVault.register(TYPES);V179ArcReactor.register(TYPES);TYPES.register(bus);}",
 "public static void register(IEventBus bus){V179NanotechVault.register(TYPES);V179ArcReactor.register(TYPES);V24DeathRecovery.register(TYPES);TYPES.register(bus);}")
edit("powerarmor/V179NanotechSettings.java"," public static boolean modular(Player p){",
 """ public static void deathClassic(ServerPlayer p){
  int old=flags(p),next=old&~(1|4|8|32);
  if(old!=next)p.setData(STATE,next);
 }
 public static boolean modular(Player p){""")
edit("powerarmor/V179NanotechVault.java"," public static boolean stored(ServerPlayer p){",
 """ static List<ItemStack> deathPrevious(ServerPlayer p){return copy(vault(p).previous());}
 static void finishDeathPrevious(ServerPlayer p){
  Vault v=vault(p);set(p,new Vault(v.stored(),List.of()));
 }
 public static boolean stored(ServerPlayer p){""")
# Spawn the same vanilla world owner used by normal exit. No terrain clearing,
# no station required; clamp a void death into the valid build height.
edit("powerarmor/PowerArmorSuitWorld.java"," private static ArmorStand spawn(",
r''' static ArmorStand xsxSpawnDeathRecovery(ServerPlayer p,List<ItemStack> suit,V24DeathRecovery.Cargo cargo){
  if(suit.size()!=4)return null;
  int tier=PowerArmorRuntime.tier(suit.get(0),0);
  if(tier<=0)return null;
  for(int i=1;i<4;i++)if(PowerArmorRuntime.tier(suit.get(i),i)!=tier)return null;
  net.minecraft.server.level.ServerLevel level=p.level();
  double y=Math.max(level.getMinY()+1D,Math.min(level.getMinY()+level.getHeight()-2D,p.getY()));
  BlockPos pos=BlockPos.containing(p.getX(),y,p.getZ());
  if(!level.hasChunkAt(pos)||!level.isInWorldBounds(pos))return null;
  ArmorStand stand=new ArmorStand(level,p.getX(),y,p.getZ());
  float yaw=p.getYRot();stand.setYRot(yaw);stand.setYBodyRot(yaw);stand.setYHeadRot(yaw);
  stand.addTag(MARKER);stand.addTag(owner(p));stand.addTag(V24DeathRecovery.TAG);
  stand.setInvulnerable(true);stand.setNoGravity(true);stand.setShowArms(true);stand.setNoBasePlate(true);
  for(int i=0;i<4;i++)stand.setItemSlot(PowerArmorRuntime.SLOTS[i],suit.get(i).copy());
  V24DeathRecovery.attach(stand,cargo);
  if(!level.addFreshEntity(stand))return null;
  return stand;
 }
 private static ArmorStand spawn(''')
# The exact v23 bytecode has this message immediately after successful
# verification and the final discard, distinct from every rollback discard.
edit("powerarmor/PowerArmorSuitWorld.java",
 '  stand.discard();\n  player.sendSystemMessage(Component.literal(\n   "Power Armor engaged. Press the configurable Exit key to leave."));',
 '  V24DeathRecovery.onEngaged(stand,player);\n  stand.discard();\n  player.sendSystemMessage(Component.literal(\n   "Power Armor engaged. Press the configurable Exit key to leave."));')
# Run within existing real loaded-world fixture after the other v24 mob checks.
test=J/"build103/V179RefineryGameTests.java"
a='     System.out.println("V179_V24_CHAMBER_BOSS_DROPS_PASS");'
edit("build103/V179RefineryGameTests.java",a,a+"\n     dev.obsidiannetwork.powerarmor.V24DeathRecovery.regression(w,p18);")
# Source checks keep the capture ordered and death-mode behavior isolated.
s=p.read_text("utf8")
assert s.index("if(stand==null)return false")<s.index("drops.clear()")
assert "if(match==null)return false" in s and "if(drops.isEmpty())return false" in s
assert "copyOnDeath()" in s and "p.setData(TYPE,new Cargo(merged));stand.setData(TYPE,Cargo.EMPTY)" in s
print("V179_V24_DEATH_RECOVERY_EXACT_DROPS_PERSISTENT_CARGO_CLASSIC_SOURCE_PASS")
