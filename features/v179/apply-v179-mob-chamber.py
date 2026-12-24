#!/usr/bin/env python3
"""v18 digital mob chamber: real loot tables, isolated output ports, no world mobs."""
import os,json,re
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def read(p):return json.loads(p.read_text("utf8"))
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def add(rel,s):
 p=J/rel;assert not p.exists(),rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf8")
def edit(rel,a,b):
 p=J/rel;s=p.read_text("utf8");assert s.count(a)==1,(rel,a[:100],s.count(a));p.write_text(s.replace(a,b,1),"utf8")
anchor="   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY ="
edit("ObsidianNetwork.java",anchor,'''   public static final DeferredBlock<dev.obsidiannetwork.mobchamber.MobChamberBlock> V179_MOB_CHAMBER =
     BLOCKS.registerBlock("network_mob_chamber",dev.obsidiannetwork.mobchamber.MobChamberBlock::new,
        p->p.mapColor(MapColor.METAL).strength(0.1F,12.0F).noOcclusion());
   public static final DeferredItem<BlockItem> V179_MOB_CHAMBER_ITEM =
     ITEMS.registerSimpleBlockItem("network_mob_chamber",V179_MOB_CHAMBER);
   public static final DeferredItem<dev.obsidiannetwork.mobchamber.MobCellItem> V179_MOB_CELL =
     ITEMS.registerItem("mob_cell",p->new dev.obsidiannetwork.mobchamber.MobCellItem(p.stacksTo(64)));
   public static final DeferredItem<net.minecraft.world.item.Item> V179_MOB_CHAMBER_LOOTING =
     ITEMS.registerItem("mob_chamber_looting_upgrade",p->new dev.obsidiannetwork.mobchamber.MobChamberUpgrade(p.stacksTo(1),false));
   public static final DeferredItem<net.minecraft.world.item.Item> V179_MOB_CHAMBER_BEHEADING =
     ITEMS.registerItem("mob_chamber_beheading_upgrade",p->new dev.obsidiannetwork.mobchamber.MobChamberUpgrade(p.stacksTo(1),true));
'''+anchor)
anchor="            output.accept((ItemLike)V179_EXPERIENCE_CELL.get());"
edit("ObsidianNetwork.java",anchor,anchor+"\n"+"\n".join("            output.accept((ItemLike)"+f+".get());" for f in ("V179_MOB_CHAMBER_ITEM","V179_MOB_CELL","V179_MOB_CHAMBER_LOOTING","V179_MOB_CHAMBER_BEHEADING")))
anchor="   // V174_REACTOR_CONTROLLER_BE: only the controller owns runtime fuel/FE."
edit("registry/ModBlockEntities.java",anchor,'''   public static final DeferredHolder<BlockEntityType<?>,BlockEntityType<dev.obsidiannetwork.mobchamber.MobChamberBE>> V179_MOB_CHAMBER =
     TYPES.register("network_mob_chamber",()->new BlockEntityType(
       dev.obsidiannetwork.mobchamber.MobChamberBE::new,
       new Block[]{(Block)ObsidianNetwork.V179_MOB_CHAMBER.get()}));
'''+anchor)
p=J/"registry/ModMenus.java";s=p.read_text("utf8")
m=re.search(r"(?m)^[ \t]*public static final .*?DeferredHolder<.*?ExperienceTerminalMenu>> V179_EXPERIENCE_TERMINAL =",s);assert m
s=s[:m.start()]+'''   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.inventory.MenuType<?>,net.minecraft.world.inventory.MenuType<dev.obsidiannetwork.mobchamber.MobChamberMenu>> V179_MOB_CHAMBER =
    TYPES.register("network_mob_chamber",()->new net.minecraft.world.inventory.MenuType<>(
     dev.obsidiannetwork.mobchamber.MobChamberMenu::new,net.minecraft.world.flag.FeatureFlags.DEFAULT_FLAGS));
'''+s[m.start():];p.write_text(s,"utf8")

add("mobchamber/MobCellItem.java",r'''package dev.obsidiannetwork.mobchamber;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.claims.V178Claims;
import java.util.function.Consumer;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.*;
/** Stores ONLY a type ID. No equipment, inventory, passengers, UUID or entity NBT. */
public final class MobCellItem extends Item {
 private static final String KEY="xsx_mob_type";
 private static final net.minecraft.tags.TagKey<EntityType<?>> BLACKLIST=net.minecraft.tags.TagKey.create(net.minecraft.core.registries.Registries.ENTITY_TYPE,Identifier.parse("obsidiannetwork:mob_chamber_blacklist"));
 public MobCellItem(Properties p){super(p);}
 public static String id(ItemStack s){
  if(!s.is(ObsidianNetwork.V179_MOB_CELL.get()))return "";
  var data=s.get(DataComponents.CUSTOM_DATA);
  return data==null?"":data.copyTag().getStringOr(KEY,"");
 }
 public static boolean allowedType(EntityType<?> type){
  return type!=null&&type!=EntityType.PLAYER&&type!=EntityType.ENDER_DRAGON&&type!=EntityType.WITHER&&type.getDefaultLootTable().isPresent()
   &&!type.builtInRegistryHolder().is(BLACKLIST);
 }
 public static EntityType<?> type(ItemStack s){
  if(!s.is(ObsidianNetwork.V179_MOB_CELL.get())||s.getCount()!=1)return null;
  String stored=id(s);if(stored.isEmpty())return null;
  var id=Identifier.tryParse(stored);
  if(id==null)return null;
  var result=BuiltInRegistries.ENTITY_TYPE.getOptional(id).orElse(null);
  return allowedType(result)?result:null;
 }
 public static ItemStack filled(EntityType<?> type){
  if(!allowedType(type))throw new IllegalArgumentException("Unsupported mob type");
  var s=new ItemStack(ObsidianNetwork.V179_MOB_CELL.get());
  var tag=new CompoundTag();tag.putString(KEY,BuiltInRegistries.ENTITY_TYPE.getKey(type).toString());
  s.set(DataComponents.CUSTOM_DATA,CustomData.of(tag));
  s.set(DataComponents.MAX_STACK_SIZE,1);
  return s;
 }
 public static InteractionResult capture(ItemStack empty,Player player,LivingEntity target,InteractionHand hand){
  if(!player.isShiftKeyDown()||!empty.is(ObsidianNetwork.V179_MOB_CELL.get())||!id(empty).isEmpty())return InteractionResult.PASS;
  if(player.level().isClientSide())return InteractionResult.SUCCESS;
  if(!(player instanceof ServerPlayer sp)||!(player.level() instanceof ServerLevel w)||sp.isSpectator()||
      !(target instanceof Mob mob)||!target.isAlive()||target.isRemoved()||target.level()!=w||
      player.getItemInHand(hand)!=empty||empty.isEmpty()||player.distanceToSqr(target)>64D||
      !allowedType(target.getType())||target.isPassenger()||target.isVehicle()||
      (mob instanceof TamableAnimal pet&&pet.isTame())||
      (target instanceof net.minecraft.world.Container c&&!c.isEmpty())||
      !V178Claims.mayModify(w,target.blockPosition(),sp.getUUID())){
   if(player instanceof ServerPlayer server)server.sendOverlayMessage(Component.literal("This mob cannot be captured."));
   return InteractionResult.FAIL;
  }
  // Check modded inventories too. Never silently destroy stored cargo.
  try{
   var items=target.getCapability(net.neoforged.neoforge.capabilities.Capabilities.Item.ENTITY);
   if(items!=null){
    if(items.size()>256)return InteractionResult.FAIL;
    for(int i=0;i<items.size();i++)if(items.getAmountAsLong(i)>0)return InteractionResult.FAIL;
   }
  }catch(RuntimeException ex){return InteractionResult.FAIL;}
  // Empty stack of 64 can be used one at a time; filled cells cannot stack.
  // Require a real free inventory slot before consuming a mob or an empty cell.
  ItemStack result=filled(target.getType());
  if(empty.getCount()==1)player.setItemInHand(hand,result);
  else{
   int free=player.getInventory().getFreeSlot();
   if(free<0){sp.sendOverlayMessage(Component.literal("Make room for a filled Mob Cell."));return InteractionResult.FAIL;}
   player.getInventory().setItem(free,result);empty.shrink(1);
  }
  target.discard(); // no kill, drop, experience orb or copied equipment
  player.getInventory().setChanged();
  sp.sendOverlayMessage(Component.literal("Captured: ").append(target.getType().getDescription()));
  return InteractionResult.SUCCESS;
 }
 @Override public InteractionResult interactLivingEntity(ItemStack stack,Player player,LivingEntity target,InteractionHand hand){
  return capture(stack,player,target,hand);
 }
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay d,Consumer<Component> text,TooltipFlag flag){
  EntityType<?> type=type(s);
  if(type!=null)text.accept(Component.literal("Stored Mob: ").append(type.getDescription()));
  else if(id(s).isEmpty())text.accept(Component.literal("Shift + Right Click a mob to capture"));
  else text.accept(Component.literal("Unavailable Mob: "+id(s)));
 }
}
''')
# Entity interaction before mob-specific behavior (villager trades, mounting).
add("mobchamber/MobCellCaptureEvents.java",r'''package dev.obsidiannetwork.mobchamber;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.InteractionResult;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
@EventBusSubscriber(modid="obsidiannetwork")
public final class MobCellCaptureEvents {
 private MobCellCaptureEvents(){}
 @SubscribeEvent(priority=net.neoforged.bus.api.EventPriority.LOWEST) public static void interact(PlayerInteractEvent.EntityInteract e){
  if(e.getTarget() instanceof LivingEntity target&&e.getItemStack().getItem() instanceof MobCellItem){
   var result=MobCellItem.capture(e.getItemStack(),e.getEntity(),target,e.getHand());
   if(result!=InteractionResult.PASS){e.setCancellationResult(result);e.setCanceled(true);}
  }
 }
 @SubscribeEvent(priority=net.neoforged.bus.api.EventPriority.LOWEST) public static void specific(PlayerInteractEvent.EntityInteractSpecific e){
  if(e.getTarget() instanceof LivingEntity target&&e.getItemStack().getItem() instanceof MobCellItem){
   var result=MobCellItem.capture(e.getItemStack(),e.getEntity(),target,e.getHand());
   if(result!=InteractionResult.PASS){e.setCancellationResult(result);e.setCanceled(true);}
  }
 }
}
''')
add("mobchamber/MobChamberUpgrade.java",r'''package dev.obsidiannetwork.mobchamber;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.TooltipDisplay;
public final class MobChamberUpgrade extends Item {
 private final boolean beheading;
 public MobChamberUpgrade(Properties p,boolean beheading){super(p);this.beheading=beheading;}
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay d,Consumer<Component> text,TooltipFlag flag){
  text.accept(Component.literal(beheading?"10% chance for a matching mob head":"Applies Looting III to the simulated kill"));
  text.accept(Component.literal("Max installed: 1 per Mob Chamber"));
  text.accept(Component.literal("Compatible with all other Mob Chamber upgrades"));
 }
}
''')
add("mobchamber/MobChamberLoot.java",r'''package dev.obsidiannetwork.mobchamber;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.*;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.*;
import net.minecraft.world.item.*;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.level.storage.loot.*;
import net.minecraft.world.level.storage.loot.parameters.*;
import net.neoforged.neoforge.common.util.FakePlayerFactory;
import com.mojang.authlib.GameProfile;
/** Evaluate the current entity loot table with a temporary, NOT world-added
 * mob and a dedicated fake attacker. No AI, death, equipment drop or XP orb. */
public final class MobChamberLoot {
 private MobChamberLoot(){}
 private static final GameProfile ACTOR=new GameProfile(UUID.fromString("7ca27931-b8b9-4c13-9c45-3d33b689593a"),"xSxMobChamber");
 public record Batch(List<ItemStack> items,int xp){}
 public static final int MAX_BATCH=128;
 public static final int HEAD_CHANCE=10; // percent per completed simulation
 public static Batch roll(ServerLevel w,BlockPos pos,EntityType<?> type,boolean looting,boolean beheading){
  if(!MobCellItem.allowedType(type))throw new IllegalArgumentException("Unsupported mob");
  // create() constructs context only. NEVER call spawn/addFreshEntity/finalizeSpawn/tick/die.
  if(!(type.create(w,EntitySpawnReason.COMMAND) instanceof Mob mob))
   throw new IllegalArgumentException("Not a mob");
  var key=mob.getLootTable().orElseThrow();
  var actor=FakePlayerFactory.get(w,ACTOR);
  var old=actor.getMainHandItem();var oldPos=actor.position();
  var sword=new ItemStack(Items.IRON_SWORD);
  if(looting)sword.enchant(w.registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getOrThrow(Enchantments.LOOTING),3);
  var out=new ArrayList<ItemStack>();
  try{
   actor.setPos(pos.getX()+.5,pos.getY()+.5,pos.getZ()+.5);
   actor.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND,sword);
   mob.setPos(pos.getX()+.5,pos.getY()+.5,pos.getZ()+.5);
   var params=new LootParams.Builder(w)
    .withParameter(LootContextParams.THIS_ENTITY,mob)
    .withParameter(LootContextParams.ORIGIN,Vec3.atCenterOf(pos))
    .withParameter(LootContextParams.DAMAGE_SOURCE,w.damageSources().playerAttack(actor))
    .withParameter(LootContextParams.ATTACKING_ENTITY,actor)
    .withParameter(LootContextParams.DIRECT_ATTACKING_ENTITY,actor)
    .withParameter(LootContextParams.LAST_DAMAGE_PLAYER,actor)
    .create(LootContextParamSets.ENTITY);
   w.getServer().reloadableRegistries().getLootTable(key).getRandomItems(params,0L,stack->{
    if(stack.isEmpty())return;
    if(out.size()>=MAX_BATCH)throw new IllegalStateException("Oversized mob loot batch");
    out.add(stack.copy());
   });
   if(beheading&&w.getRandom().nextInt(100)<HEAD_CHANCE){
    var head=head(type);if(!head.isEmpty())out.add(head);
   }
   int xp=mob.getExperienceReward(w,actor);
   if(xp<0||xp>MobChamberBE.TANK_CAPACITY/dev.obsidiannetwork.fluidcell.LiquidExperience.MB_PER_XP)
    throw new IllegalStateException("Experience reward exceeds chamber capacity");
   return new Batch(List.copyOf(out),xp);
  }finally{
   actor.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND,old);
   actor.setPos(oldPos.x,oldPos.y,oldPos.z);
  }
 }
 public static ItemStack head(EntityType<?> type){
  if(type==EntityType.SKELETON)return new ItemStack(Items.SKELETON_SKULL);
  if(type==EntityType.WITHER_SKELETON)return new ItemStack(Items.WITHER_SKELETON_SKULL);
  if(type==EntityType.ZOMBIE||type==EntityType.HUSK||type==EntityType.DROWNED)return new ItemStack(Items.ZOMBIE_HEAD);
  if(type==EntityType.CREEPER)return new ItemStack(Items.CREEPER_HEAD);
  if(type==EntityType.PIGLIN)return new ItemStack(Items.PIGLIN_HEAD);
  // Support actual registered mod head/skull items, not arbitrary player heads.
  var id=BuiltInRegistries.ENTITY_TYPE.getKey(type);
  for(String suffix:new String[]{"_head","_skull"}){
   var item=BuiltInRegistries.ITEM.getOptional(Identifier.fromNamespaceAndPath(id.getNamespace(),id.getPath()+suffix)).orElse(null);
   if(item instanceof BlockItem b&&b.getBlock() instanceof net.minecraft.world.level.block.AbstractSkullBlock)return new ItemStack(item);
  }
  return ItemStack.EMPTY;
 }
}
''')
# Reuse the already compiled directional entity block/open menu API.
s=(J/"refinery/V179OreRefineryBlock.java").read_text("utf8")
s=s.replace("package dev.obsidiannetwork.refinery;","package dev.obsidiannetwork.mobchamber;").replace("V179OreRefinery","MobChamber").replace("V179_ORE_REFINERY","V179_MOB_CHAMBER")
s=s.replace("Ore Refinery","Network Mob Chamber").replace("block.obsidiannetwork.ore_refinery","block.obsidiannetwork.network_mob_chamber")
s=s.replace('be.isFurnace()?"block.obsidiannetwork.electric_furnace":"block.obsidiannetwork.network_mob_chamber"','"block.obsidiannetwork.network_mob_chamber"')
assert "isFurnace()" not in s, "Mob Chamber must not inherit furnace UI logic"
# Existing refinery interaction and redstone mode controls are preserved.
s=s.replace("::serverTick","::tick")
anchor=" @Override public BlockEntity newBlockEntity"
# The actual refinery method may use Nullable annotation; insert before final brace.
s=s.rstrip()[:-1]+r'''
 @Override public void setPlacedBy(Level l,BlockPos p,BlockState state,net.minecraft.world.entity.LivingEntity by,ItemStack stack){
  super.setPlacedBy(l,p,state,by,stack);
  if(l instanceof ServerLevel&&l.getBlockEntity(p) instanceof MobChamberBE be){
   var data=stack.get(net.minecraft.core.component.DataComponents.CUSTOM_DATA);
   if(data!=null)be.restorePortable(data.copyTag());
  }
 }
}
'''
assert "MobChamberBE" in s and "MobChamberMenu" in s
add("mobchamber/MobChamberBlock.java",s)

add("mobchamber/MobChamberBE.java",r'''package dev.obsidiannetwork.mobchamber;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.claims.V178Claims;
import dev.obsidiannetwork.fluidcell.LiquidExperience;
import dev.obsidiannetwork.registry.ModBlockEntities;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.*;
import net.neoforged.neoforge.transfer.*;
import net.neoforged.neoforge.transfer.energy.EnergyHandler;
import net.neoforged.neoforge.transfer.fluid.FluidResource;
import net.neoforged.neoforge.transfer.item.*;
import net.neoforged.neoforge.transfer.transaction.*;
/** One logical batch: 27 output slots + XP reservoir + FE in a native root.
 * Retain blocked rolls across saves; never re-roll because an output is full. */
public final class MobChamberBE extends BlockEntity implements WorldlyContainer {
 public static final int OUTPUT=27,CELL=27,SPEED=28,LOOTING=29,BEHEADING=30,SLOTS=31;
 public static final int TANK_CAPACITY=64_000,ENERGY_CAPACITY=500_000,ENERGY_COST=4000,BASE_TICKS=200;
 private final ItemStack[] stacks=new ItemStack[SLOTS];
 private final PortSlot[] ports=new PortSlot[OUTPUT];
 private final ResourceHandler<ItemResource> items;
 private int energy,xp,progress,redstone,status;
 private long nextAttempt=0;
 private MobChamberLoot.Batch pending;
 private String active="";
 private ItemStack cachedCell=ItemStack.EMPTY;
 private EntityTypeCache cachedType;
 private record EntityTypeCache(net.minecraft.world.entity.EntityType<?> type,String id){}
 private EntityTypeCache cellType(){
  ItemStack current=stacks[CELL];
  if(cachedType==null||cachedCell!=current){cachedCell=current;cachedType=new EntityTypeCache(MobCellItem.type(current),MobCellItem.id(current));}
  return cachedType;
 }
 // Bound the expensive loot-table evaluations globally across chambers,
 // not just individually. No world or entity-list scans.
 private static long budgetTick=Long.MIN_VALUE;
 private static int rollsThisTick;
 private static long rollDeadline;
 private static boolean budget(ServerLevel w){
  long tick=w.getServer().getTickCount();
  if(tick!=budgetTick){budgetTick=tick;rollsThisTick=0;rollDeadline=System.nanoTime()+2_000_000L;}
  if(rollsThisTick>=8||(rollsThisTick>0&&System.nanoTime()>=rollDeadline))return false;
  rollsThisTick++;return true;
 }
 private final SnapshotJournal<Integer> energyJournal=new SnapshotJournal<>(){
  @Override protected Integer createSnapshot(){return energy;}
  @Override protected void revertToSnapshot(Integer old){energy=old;}
  @Override protected void onRootCommit(Integer old){if(old!=energy)setChanged();}
 };
 private final SnapshotJournal<Integer> xpJournal=new SnapshotJournal<>(){
  @Override protected Integer createSnapshot(){return xp;}
  @Override protected void revertToSnapshot(Integer old){xp=old;}
  @Override protected void onRootCommit(Integer old){if(old!=xp){setChanged();if(xp<old)nextAttempt=0;}}
 };
 private final EnergyHandler energyPort=new EnergyHandler(){
  @Override public long getAmountAsLong(){return energy;}
  @Override public long getCapacityAsLong(){return ENERGY_CAPACITY;}
  @Override public int insert(int amount,TransactionContext tx){
   int n=Math.max(0,Math.min(amount,ENERGY_CAPACITY-energy));
   if(n>0){energyJournal.updateSnapshots(tx);energy+=n;}return n;
  }
  @Override public int extract(int amount,TransactionContext tx){return 0;}
 };
 private final ResourceHandler<FluidResource> fluidPort=new ResourceHandler<>(){
  private FluidResource resource(){return FluidResource.of(LiquidExperience.SOURCE.get());}
  @Override public int size(){return 1;}
  @Override public FluidResource getResource(int i){Objects.checkIndex(i,1);return xp>0?resource():FluidResource.EMPTY;}
  @Override public long getAmountAsLong(int i){Objects.checkIndex(i,1);return xp;}
  @Override public boolean isValid(int i,FluidResource r){Objects.checkIndex(i,1);return resource().equals(r);}
  @Override public long getCapacityAsLong(int i,FluidResource r){Objects.checkIndex(i,1);return r.isEmpty()||isValid(i,r)?TANK_CAPACITY:0;}
  @Override public int insert(int i,FluidResource r,int n,TransactionContext tx){Objects.checkIndex(i,1);return 0;}
  @Override public int extract(int i,FluidResource r,int n,TransactionContext tx){
   if(!isValid(i,r)||n<=0)return 0;
   int moved=Math.min(xp,n);if(moved>0){xpJournal.updateSnapshots(tx);xp-=moved;}return moved;
  }
 };
 private final class PortSlot extends ItemStackResourceHandler {
  final int index;PortSlot(int i){index=i;}
  @Override protected ItemStack getStack(){return stacks[index];}
  @Override protected void setStack(ItemStack s){stacks[index]=s;}
  @Override protected void onRootCommit(ItemStack old){setChanged();nextAttempt=0;}
  @Override protected boolean isValid(ItemResource r){return !r.isEmpty();}
  @Override public int insert(int i,ItemResource r,int amount,TransactionContext tx){return 0;}
  int produce(ItemResource r,int amount,TransactionContext tx){return super.insert(0,r,amount,tx);}
 }
 public MobChamberBE(BlockPos p,BlockState state){
  super(ModBlockEntities.V179_MOB_CHAMBER.get(),p,state);
  Arrays.fill(stacks,ItemStack.EMPTY);for(int i=0;i<OUTPUT;i++)ports[i]=new PortSlot(i);
  items=new CombinedResourceHandler<ItemResource>(ports);
 }
 public EnergyHandler energy(){return energyPort;}
 public ResourceHandler<ItemResource> items(){return items;}
 public ResourceHandler<FluidResource> fluids(){return fluidPort;}
 public int energyStored(){return energy;}
 public int xpStored(){return xp;}
 public int progressTicks(){return progress;}
 public int redstoneMode(){return redstone;}
 public int statusCode(){return status;}
 public void cycleRedstone(){redstone=(redstone+1)%3;nextAttempt=0;setChanged();}
 public String status(){return "Mob Chamber | "+energy+" FE | "+xp+" mB XP";}
 public static boolean accepts(int slot,ItemStack s){
  return switch(slot){
   case CELL->MobCellItem.type(s)!=null;
   case SPEED->s.is(ObsidianNetwork.SPEED_UPGRADE.get());
   case LOOTING->s.is(ObsidianNetwork.V179_MOB_CHAMBER_LOOTING.get());
   case BEHEADING->s.is(ObsidianNetwork.V179_MOB_CHAMBER_BEHEADING.get());
   default->false;
  };
 }
 private int speed(){return accepts(SPEED,stacks[SPEED])?Math.min(64,stacks[SPEED].getCount()):0;}
 private void resetPlan(){pending=null;active="";progress=0;nextAttempt=0;setChanged();}
 public void wake(){nextAttempt=0;cachedType=null;setChanged();}
 private boolean outputHasRoom(){
  for(int i=0;i<OUTPUT;i++)if(stacks[i].isEmpty()||stacks[i].getCount()<stacks[i].getMaxStackSize())return true;
  return false;
 }
 public static void tick(Level l,BlockPos p,BlockState state,MobChamberBE be){
  if(!(l instanceof ServerLevel w))return;
  long now=w.getGameTime();if(now<be.nextAttempt)return;
  var cell=be.cellType();var type=cell.type();
  if(type==null){if(!be.active.isEmpty()||be.pending!=null||be.progress!=0)be.resetPlan();be.status=0;be.nextAttempt=now+20;return;}
  String id=cell.id();
  if(!id.equals(be.active)){be.resetPlan();be.active=id;be.setChanged();}
  if(be.energy<ENERGY_COST){be.status=1;be.nextAttempt=now+10;return;}
  if(be.redstone!=0&&w.hasNeighborSignal(p)!=(be.redstone==1)){be.status=2;be.nextAttempt=now+10;return;}
  if(be.xp>=TANK_CAPACITY||!be.outputHasRoom()){be.status=3;be.nextAttempt=now+20;return;}
  be.status=4;
  if(be.pending==null){
   be.progress=Math.min(BASE_TICKS,be.progress+1+be.speed());
   if(now%20==0)be.setChanged();
   if(be.progress<BASE_TICKS)return;
   if(!budget(w)){be.nextAttempt=now+1+Math.floorMod(p.hashCode(),4);return;}
   try{be.pending=MobChamberLoot.roll(w,p,type,accepts(LOOTING,be.stacks[LOOTING]),accepts(BEHEADING,be.stacks[BEHEADING]));be.setChanged();}
   catch(RuntimeException failed){be.status=5;be.nextAttempt=now+200;return;}
  }
  if(!MobCellItem.allowedType(type)){be.status=5;be.nextAttempt=now+200;return;}
  if(!be.commitPending()){be.status=3;be.nextAttempt=now+20;return;}
  be.progress=0;be.pending=null;be.nextAttempt=now+1;be.setChanged();
 }
 private boolean commitPending(){
  if(pending==null||energy<ENERGY_COST)return false;
  int liquid=pending.xp()*LiquidExperience.MB_PER_XP;
  if(liquid>TANK_CAPACITY-xp)return false;
  try(var tx=Transaction.openRoot()){
   for(ItemStack stack:pending.items()){
    int remain=stack.getCount();ItemResource r=ItemResource.of(stack);
    // Merge first, then use empty slots; fewer partial stacks.
    for(int phase=0;phase<2&&remain>0;phase++)for(int i=0;i<OUTPUT&&remain>0;i++){
     if((phase==0)==stacks[i].isEmpty())continue;
     remain-=ports[i].produce(r,remain,tx);
    }
    if(remain!=0)return false;
   }
   xpJournal.updateSnapshots(tx);xp+=liquid;
   energyJournal.updateSnapshots(tx);energy-=ENERGY_COST;
   tx.commit();return true;
  }
 }
 public void restorePortable(CompoundTag data){
  // Only scalar contents are portable through the block loot; items drop separately.
  energy=Math.clamp(data.getIntOr("xsx_chamber_energy",0),0,ENERGY_CAPACITY);
  xp=Math.clamp(data.getIntOr("xsx_chamber_xp",0),0,TANK_CAPACITY);wake();
 }
 @Override protected void saveAdditional(ValueOutput out){
  super.saveAdditional(out);
  out.putInt("chamberEnergy",energy);out.putInt("chamberXp",xp);
  out.putInt("chamberProgress",progress);out.putInt("chamberRedstone",redstone);
  out.putString("chamberActive",active);
  for(int i=0;i<SLOTS;i++)if(!stacks[i].isEmpty())out.store("chamberSlot"+i,ItemStack.CODEC,stacks[i]);
  if(pending!=null){
   out.putBoolean("chamberPending",true);out.putInt("chamberPendingXp",pending.xp());
   out.store("chamberPendingItems",ItemStack.CODEC.listOf(),pending.items());
  }
 }
 @Override protected void loadAdditional(ValueInput in){
  super.loadAdditional(in);
  energy=Math.clamp(in.getIntOr("chamberEnergy",0),0,ENERGY_CAPACITY);
  xp=Math.clamp(in.getIntOr("chamberXp",0),0,TANK_CAPACITY);
  progress=Math.clamp(in.getIntOr("chamberProgress",0),0,BASE_TICKS);
  redstone=Math.clamp(in.getIntOr("chamberRedstone",0),0,2);
  active=in.getStringOr("chamberActive","");
  for(int i=0;i<SLOTS;i++)stacks[i]=in.read("chamberSlot"+i,ItemStack.CODEC).orElse(ItemStack.EMPTY);
  pending=null;
  if(in.getBooleanOr("chamberPending",false)&&active.equals(MobCellItem.id(stacks[CELL]))){
   var list=in.read("chamberPendingItems",ItemStack.CODEC.listOf()).orElse(List.of());
   int earned=in.getIntOr("chamberPendingXp",-1);
   if(list.size()<=MobChamberLoot.MAX_BATCH+1&&earned>=0&&earned<=TANK_CAPACITY/LiquidExperience.MB_PER_XP)
    pending=new MobChamberLoot.Batch(List.copyOf(list),earned);
  }
  nextAttempt=0;status=0;cachedType=null;cachedCell=ItemStack.EMPTY;
 }
 @Override public void preRemoveSideEffects(BlockPos p,BlockState state){
  if(level instanceof ServerLevel w)for(int i=0;i<SLOTS;i++)if(!stacks[i].isEmpty()){
   Containers.dropItemStack(w,p.getX()+.5,p.getY()+.5,p.getZ()+.5,stacks[i]);stacks[i]=ItemStack.EMPTY;
  }
  // Block loot copies energy and XP before/after this hook; do not clear the scalars.
  super.preRemoveSideEffects(p,state);
 }
 @Override public int getContainerSize(){return SLOTS;}
 @Override public boolean isEmpty(){for(var s:stacks)if(!s.isEmpty())return false;return true;}
 @Override public ItemStack getItem(int i){return stacks[i];}
 @Override public ItemStack removeItem(int i,int n){
  if(n<=0)return ItemStack.EMPTY;ItemStack out=stacks[i].split(n);
  if(!out.isEmpty()){if(i==CELL)resetPlan();wake();}return out;
 }
 @Override public ItemStack removeItemNoUpdate(int i){
  ItemStack out=stacks[i];stacks[i]=ItemStack.EMPTY;if(i==CELL)resetPlan();wake();return out;
 }
 @Override public void setItem(int i,ItemStack s){
  if(!s.isEmpty()&&(i<OUTPUT||!accepts(i,s)||s.getCount()>(i==SPEED?64:1)))return;
  if(i==CELL&&!ItemStack.matches(stacks[i],s))resetPlan();
  stacks[i]=s.copy();wake();
 }
 @Override public boolean canPlaceItem(int i,ItemStack s){return accepts(i,s);}
 private static final int[] OUTPUT_SLOTS=java.util.stream.IntStream.range(0,OUTPUT).toArray();
 @Override public int[] getSlotsForFace(net.minecraft.core.Direction side){return OUTPUT_SLOTS.clone();}
 @Override public boolean canPlaceItemThroughFace(int i,ItemStack stack,net.minecraft.core.Direction side){return false;}
 @Override public boolean canTakeItemThroughFace(int i,ItemStack stack,net.minecraft.core.Direction side){return i>=0&&i<OUTPUT;}
 @Override public boolean stillValid(Player p){
  return !isRemoved()&&level instanceof ServerLevel w&&w.getBlockEntity(worldPosition)==this&&!p.isSpectator()
   &&p.distanceToSqr(worldPosition.getX()+.5,worldPosition.getY()+.5,worldPosition.getZ()+.5)<=64
   &&V178Claims.mayModify(w,worldPosition,p.getUUID());
 }
 @Override public void clearContent(){Arrays.fill(stacks,ItemStack.EMPTY);cachedType=null;resetPlan();wake();}
}
''')
add("mobchamber/MobChamberCapabilities.java",r'''package dev.obsidiannetwork.mobchamber;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.capabilities.*;
@EventBusSubscriber(modid="obsidiannetwork")
public final class MobChamberCapabilities {
 @SubscribeEvent public static void register(RegisterCapabilitiesEvent e){
  e.registerBlockEntity(Capabilities.Item.BLOCK,ModBlockEntities.V179_MOB_CHAMBER.get(),(be,side)->be.items());
  e.registerBlockEntity(Capabilities.Fluid.BLOCK,ModBlockEntities.V179_MOB_CHAMBER.get(),(be,side)->be.fluids());
  e.registerBlockEntity(Capabilities.Energy.BLOCK,ModBlockEntities.V179_MOB_CHAMBER.get(),(be,side)->be.energy());
 }
}
''')
add("mobchamber/MobChamberMenu.java",r'''package dev.obsidiannetwork.mobchamber;
import dev.obsidiannetwork.registry.ModMenus;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.inventory.*;
import net.minecraft.world.item.ItemStack;
public final class MobChamberMenu extends AbstractContainerMenu {
 private final MobChamberBE machine;
 private final ContainerData data;
 public MobChamberMenu(int id,Inventory inv){this(id,inv,null);}
 public MobChamberMenu(int id,Inventory inv,MobChamberBE be){
  super(ModMenus.V179_MOB_CHAMBER.get(),id);machine=be;
  Container c=be==null?new SimpleContainer(MobChamberBE.SLOTS):be;
  data=be==null?new SimpleContainerData(6):new ContainerData(){
   public int get(int i){return switch(i){case 0->be.energyStored()&65535;case 1->be.energyStored()>>>16;case 2->be.xpStored()&65535;
    case 3->be.progressTicks();case 4->be.redstoneMode();case 5->be.statusCode();default->0;};}
   public void set(int i,int v){}
   public int getCount(){return 6;}
  };
  for(int i=0;i<MobChamberBE.SLOTS;i++){
   int index=i,x=i<27?8+18*(i%9):190+((i-27)%2)*40,y=i<27?82+18*(i/9):35+((i-27)/2)*37;
   addSlot(new Slot(c,i,x,y){
    @Override public boolean mayPlace(ItemStack s){return MobChamberBE.accepts(index,s);}
    @Override public boolean mayPickup(Player p){return MobChamberMenu.this.stillValid(p);}
    @Override public int getMaxStackSize(){return index<27||index==MobChamberBE.SPEED?64:1;}
    @Override public void setChanged(){super.setChanged();if(machine!=null)machine.wake();}
   });
  }
  for(int row=0;row<3;row++)for(int col=0;col<9;col++)addSlot(new Slot(inv,col+9+row*9,8+18*col,153+row*18));
  for(int col=0;col<9;col++)addSlot(new Slot(inv,col,8+18*col,211));
  addDataSlots(data);
 }
 public int energy(){return (data.get(0)&65535)|((data.get(1)&65535)<<16);}
 public int xp(){return data.get(2)&65535;}
 public int progress(){return data.get(3);}
 public int redstone(){return data.get(4);}
 public int status(){return data.get(5);}
 @Override public boolean stillValid(Player p){return machine==null||machine.stillValid(p);}
 @Override public boolean clickMenuButton(Player p,int id){if(id!=0||machine==null||!stillValid(p))return false;machine.cycleRedstone();return true;}
 @Override public ItemStack quickMoveStack(Player p,int i){
  if(!stillValid(p)||i<0||i>=slots.size())return ItemStack.EMPTY;
  Slot slot=slots.get(i);if(!slot.hasItem()||!slot.mayPickup(p))return ItemStack.EMPTY;
  ItemStack live=slot.getItem(),copy=live.copy();
  if(i<MobChamberBE.SLOTS){if(!moveItemStackTo(live,MobChamberBE.SLOTS,slots.size(),true))return ItemStack.EMPTY;}
  else{
   int dest=-1;for(int k=27;k<31;k++)if(MobChamberBE.accepts(k,live)){dest=k;break;}
   if(dest<0||!moveItemStackTo(live,dest,dest+1,false))return ItemStack.EMPTY;
  }
  if(live.getCount()==copy.getCount())return ItemStack.EMPTY;
  if(live.isEmpty())slot.set(ItemStack.EMPTY);else slot.setChanged();
  if(machine!=null)machine.wake();
  slot.onTake(p,live);return copy;
 }
}
''')
add("client/MobChamberScreen.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.mobchamber.*;
import dev.obsidiannetwork.registry.ModMenus;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class MobChamberScreen extends AbstractContainerScreen<MobChamberMenu>{
 private static final String[] STATES={"Insert a Mob Cell","Not enough FE","Redstone paused","Output blocked","Simulating","Unsupported mob loot"};
 private static final String[] MODES={"Ignore","High","Low"};
 private Button redstone;
 private int lastEnergy=-1,lastXp=-1,lastRedstone=-1;
 private String energy="",xp="";
 public MobChamberScreen(MobChamberMenu m,Inventory i,Component t){super(m,i,t,272,235);inventoryLabelY=142;}
 @SubscribeEvent public static void register(RegisterMenuScreensEvent e){e.register(ModMenus.V179_MOB_CHAMBER.get(),MobChamberScreen::new);}
 @Override protected void init(){
  super.init();lastRedstone=-1;
  redstone=addRenderableWidget(Button.builder(Component.literal("Ignore"),b->{if(minecraft!=null&&minecraft.gameMode!=null)minecraft.gameMode.handleInventoryButtonClick(menu.containerId,0);}).bounds(leftPos+187,topPos+113,75,20).build());
 }
 @Override protected void containerTick(){
  super.containerTick();
  int e=menu.energy(),x=menu.xp(),r=Math.clamp(menu.redstone(),0,2);
  if(lastEnergy!=e){lastEnergy=e;energy=String.format(java.util.Locale.ROOT,"%,d / 500,000 FE",e);}
  if(lastXp!=x){lastXp=x;xp=String.format(java.util.Locale.ROOT,"%,d / 64,000 mB XP",x);}
  if(lastRedstone!=r){lastRedstone=r;redstone.setMessage(Component.literal(MODES[r]));}
 }
 private static void slot(GuiGraphicsExtractor g,int x,int y){g.fill(x-1,y-1,x+17,y+17,0xff665a80);g.fill(x,y,x+16,y+16,0xff101721);}
 private static void bar(GuiGraphicsExtractor g,int x,int y,int value,int max,int color){
  g.fill(x,y,x+162,y+5,0xff080f19);g.fill(x,y,x+(int)(162L*Math.clamp(value,0,max)/max),y+5,color);
 }
 @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float delta){
  int x=leftPos,y=topPos;g.fill(x-1,y-1,x+273,y+236,0xff74608e);g.fill(x,y,x+272,y+235,0xff182333);
  for(int i=0;i<27;i++)slot(g,x+8+18*(i%9),y+82+18*(i/9));
  for(int i=0;i<4;i++)slot(g,x+190+40*(i%2),y+35+37*(i/2));
  for(int i=0;i<27;i++)slot(g,x+8+18*(i%9),y+153+18*(i/9));
  for(int i=0;i<9;i++)slot(g,x+8+18*i,y+211);
  bar(g,x+8,y+34,menu.energy(),MobChamberBE.ENERGY_CAPACITY,0xffba7cf2);
  bar(g,x+8,y+52,menu.xp(),MobChamberBE.TANK_CAPACITY,0xff91dd54);
  bar(g,x+8,y+66,menu.progress(),MobChamberBE.BASE_TICKS,0xff58d8ea);
 }
 @Override protected void extractLabels(GuiGraphicsExtractor g,int mx,int my){
  g.text(font,title,8,6,0xffd3b2ff);
  g.text(font,energy,8,22,0xffd3c7ec);g.text(font,xp,8,41,0xffb5e892);
  g.text(font,STATES[Math.clamp(menu.status(),0,STATES.length-1)],8,58,0xffaedce3);
  g.text(font,"Mob",190,24,0xffddc6ff);g.text(font,"Speed",230,24,0xffddc6ff);
  g.text(font,"Looting",183,61,0xffddc6ff);g.text(font,"Heads",230,61,0xffddc6ff);
  g.text(font,"Output",8,73,0xffddc6ff);g.text(font,"Redstone",187,102,0xffddc6ff);
  g.text(font,playerInventoryTitle,8,142,0xffddc6ff);
 }
}
''')
# Assets: same exact baked geometry/casing as final controller. New front
# only; existing time/weather controller textures are never rewritten.
name="network_mob_chamber"
base=read(A/"models/block/network_time_controller_0.json")
base["textures"]["north"]="obsidiannetwork:block/"+name+"_front"
front=Image.open(A/"textures/block/network_time_controller_0.png").convert("RGBA")
d=ImageDraw.Draw(front)
d.rectangle((4,4,27,27),fill="#141e29",outline="#7f5ea8",width=1)
d.rectangle((6,6,25,24),outline="#45596f")
# Pixelated mob face in a containment display, circuit traces and status strip.
d.rectangle((9,8,22,21),fill="#527b56",outline="#93c68d")
d.rectangle((10,9,21,12),fill="#75a771")
d.rectangle((11,13,13,15),fill="#101e24");d.rectangle((18,13,20,15),fill="#101e24")
d.rectangle((14,16,17,18),fill="#233c34");d.rectangle((13,19,18,20),fill="#233c34")
for x in (7,24):d.line((x,10,x,21),fill="#aa75df")
for x in (9,13,17,21):d.rectangle((x,25,x+2,26),fill="#9ce25d")
front.save(A/"textures/block"/(name+"_front.png"))
put(A/"models/block"/(name+".json"),base)
put(A/"blockstates"/(name+".json"),{"variants":{"facing="+f:{"model":"obsidiannetwork:block/"+name,**({"y":angle} if angle else {})} for f,angle in (("north",0),("east",90),("south",180),("west",270))}})
item=read(A/"models/item/cell_terminal.json");item["parent"]="obsidiannetwork:block/"+name
put(A/"models/item"/(name+".json"),item)
put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
# Survival self-drop retains exact XP and FE via scalar block-entity data.
# Actual inventory is dropped once by preRemoveSideEffects, not copied.
put(D/"loot_table/blocks"/(name+".json"),{"type":"minecraft:block","pools":[{"rolls":1,"entries":[{"type":"minecraft:item","name":"obsidiannetwork:"+name,"functions":[{"function":"minecraft:copy_custom_data","source":"block_entity","ops":[{"source":"chamberXp","target":"xsx_chamber_xp","op":"replace"},{"source":"chamberEnergy","target":"xsx_chamber_energy","op":"replace"}]}]}]}]})
tag=R/"data/minecraft/tags/block/mineable/pickaxe.json";v=read(tag);v["values"].append("obsidiannetwork:"+name);put(tag,v)
put(D/"tags/entity_type/mob_chamber_blacklist.json",{"replace":False,"values":["minecraft:ender_dragon","minecraft:wither",{"id":"#c:bosses","required":False}]})
# Mob Cell matches existing physical Cell silhouette. Neutral purple label.
im=Image.open(A/"textures/item/storage_cell_64k.png").convert("RGBA")
assert im.size==(64,64)
d=ImageDraw.Draw(im);d.rectangle((18,11,45,18),fill="#b38ae4");d.rectangle((23,35,43,51),fill=im.getpixel((24,35)))
glyphs={"M":("1001","1111","1111","1001","1001","1001","1001"),"O":("0110","1001","1001","1001","1001","1001","0110"),"B":("1110","1001","1001","1110","1001","1001","1110")}
for i,c in enumerate("MOB"):
 for y,row in enumerate(glyphs[c]):
  for x,b in enumerate(row):
   if b=="1":d.point((25+i*5+x,11+y),fill="#171421")
im.save(A/"textures/item/mob_cell.png")
# Dedicated upgrade cards in a common dark-violet frame, sword vs skull.
for ident,beheading in (("mob_chamber_looting_upgrade",False),("mob_chamber_beheading_upgrade",True)):
 im=Image.new("RGBA",(32,32));d=ImageDraw.Draw(im)
 d.rounded_rectangle((3,2,28,29),radius=2,fill="#35263f",outline="#9674b5",width=2)
 d.rectangle((6,6,25,24),fill="#131c29",outline="#584575")
 if beheading:
  d.rectangle((10,9,21,19),fill="#e0dbea");d.rectangle((12,12,14,14),fill="#252034");d.rectangle((17,12,19,14),fill="#252034")
  d.rectangle((13,19,18,22),fill="#e0dbea");d.line((15,20,15,22),fill="#645777")
 else:
  d.polygon([(20,8),(23,8),(23,11),(12,22),(9,19)],fill="#b7e9f1",outline="#5f8ca0")
  d.line((8,16,15,23),fill="#d4a7fc",width=2);d.line((8,24,11,21),fill="#d4a7fc",width=2)
  for x in (19,22,25):d.line((x,23,x,26),fill="#dfc0ff")
 d.line((7,27,24,27),fill="#9d77c9");im.save(A/"textures/item"/(ident+".png"))
for ident in ("mob_cell","mob_chamber_looting_upgrade","mob_chamber_beheading_upgrade"):
 put(A/"models/item"/(ident+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+ident}})
 put(A/"items"/(ident+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+ident}})
# Distinct shaped recipes; no consuming filled cells as ingredients.
for ident,pattern,key,count in (
 ("mob_cell",["IGI","EPE","IGI"],{"I":"minecraft:iron_ingot","G":"minecraft:glass","E":"minecraft:emerald","P":"minecraft:ender_pearl"},4),
 (name,["ODO","RER","OCO"],{"O":"minecraft:obsidian","D":"minecraft:diamond_block","R":"minecraft:redstone_block","E":"minecraft:ender_eye","C":"minecraft:comparator"},1),
 ("mob_chamber_looting_upgrade",["EDE","RSR","EDE"],{"E":"minecraft:emerald","D":"minecraft:diamond","R":"minecraft:redstone","S":"minecraft:gold_block"},1),
 ("mob_chamber_beheading_upgrade",["ISI","RDR","ISI"],{"I":"minecraft:iron_block","S":"minecraft:skeleton_skull","R":"minecraft:redstone_block","D":"minecraft:diamond"},1)):
 put(D/"recipe"/(ident+".json"),{"type":"minecraft:crafting_shaped","pattern":pattern,"key":key,"result":{"id":"obsidiannetwork:"+ident,"count":count}})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=read(p);v.update({
 "block.obsidiannetwork.network_mob_chamber":"Network Mob Chamber",
 "item.obsidiannetwork.mob_cell":"Mob Cell",
 "item.obsidiannetwork.mob_chamber_looting_upgrade":"Mob Chamber Looting Upgrade",
 "item.obsidiannetwork.mob_chamber_beheading_upgrade":"Mob Chamber Beheading Upgrade"
 });put(p,v)
assert all(base["textures"][face]==read(A/"models/block/network_time_controller_0.json")["textures"][face] for face in ("south","east","west","up","down","trim"))
# Test the compiled native BE, menus/ports and actual loaded loot table.
# Reuse the existing loaded-world refinery test environment (no new fixture).
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
anchor="   var w=(ServerLevel)h.getLevel();"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+r'''
   {
    // Real Mob Cell capture via the actual server item interaction. Use a
    // dedicated CI FakePlayer, never a logged-in player or a shared actor.
    var p18=h.absolutePos(new BlockPos(3,1,3));
    var player18=net.neoforged.neoforge.common.util.FakePlayerFactory.get(w,
       new com.mojang.authlib.GameProfile(java.util.UUID.fromString("b384db82-555a-49e3-abce-c887af51cd23"),"xSxMobTest"));
    player18.setPos(p18.getX()+.5,p18.getY()+.5,p18.getZ()+.5);
    player18.setShiftKeyDown(true);
    var cow18=net.minecraft.world.entity.EntityType.COW.create(w,net.minecraft.world.entity.EntitySpawnReason.COMMAND);
    if(cow18==null)throw new IllegalStateException("capture fixture");
    cow18.setPos(p18.getX()+.5,p18.getY()+.5,p18.getZ()+.5);
    player18.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND,new ItemStack(ObsidianNetwork.V179_MOB_CELL.get()));
    var hand18=player18.getMainHandItem();
    var result18=dev.obsidiannetwork.mobchamber.MobCellItem.capture(hand18,player18,cow18,net.minecraft.world.InteractionHand.MAIN_HAND);
    var filled18=player18.getMainHandItem().copy();
    if(result18!=net.minecraft.world.InteractionResult.SUCCESS||!cow18.isRemoved()||
       filled18.getMaxStackSize()!=1||dev.obsidiannetwork.mobchamber.MobCellItem.type(filled18)!=net.minecraft.world.entity.EntityType.COW)
     throw new IllegalStateException("real capture did not convert exactly one cell");
    player18.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND,ItemStack.EMPTY);
    player18.setShiftKeyDown(false);
    w.setBlock(p18,ObsidianNetwork.V179_MOB_CHAMBER.get().defaultBlockState(),3);
    if(!(w.getBlockEntity(p18) instanceof dev.obsidiannetwork.mobchamber.MobChamberBE chamber18))
     throw new IllegalStateException("mob chamber block entity missing");
    var speed18=new ItemStack(ObsidianNetwork.SPEED_UPGRADE.get(),64);
    var looting18=new ItemStack(ObsidianNetwork.V179_MOB_CHAMBER_LOOTING.get());
    var head18=new ItemStack(ObsidianNetwork.V179_MOB_CHAMBER_BEHEADING.get());
    chamber18.setItem(27,filled18);chamber18.setItem(28,speed18);
    chamber18.setItem(29,looting18);chamber18.setItem(30,head18);
    if(chamber18.getContainerSize()!=31||chamber18.items().size()!=27||chamber18.fluids().size()!=1||
       !ItemStack.matches(chamber18.getItem(29),looting18)||!ItemStack.matches(chamber18.getItem(30),head18))
     throw new IllegalStateException("independent mob upgrades / output shape");
    if(!dev.obsidiannetwork.mobchamber.MobChamberLoot.head(net.minecraft.world.entity.EntityType.ZOMBIE).is(Items.ZOMBIE_HEAD))
     throw new IllegalStateException("beheading mapping");
    var itemPort18=w.getCapability(Capabilities.Item.BLOCK,p18,net.minecraft.core.Direction.NORTH);
    var fluidPort18=w.getCapability(Capabilities.Fluid.BLOCK,p18,net.minecraft.core.Direction.NORTH);
    var fe18=w.getCapability(Capabilities.Energy.BLOCK,p18,net.minecraft.core.Direction.NORTH);
    if(itemPort18==null||fluidPort18==null||fe18==null)throw new IllegalStateException("mob chamber automation capability missing");
    try(var tx=Transaction.openRoot()){
     if(fe18.insert(8000,tx)!=8000||
        itemPort18.insert(ItemResource.of(new ItemStack(Items.DIAMOND)),1,tx)!=0)
      throw new IllegalStateException("FE/input-only policy");
     tx.commit();
    }
    // Four accelerated ticks = one cow simulation. Native loot table yields
    // raw beef and actual mob experience. No spawned entity is needed.
    var state18=w.getBlockState(p18);
    for(int k=0;k<4;k++)dev.obsidiannetwork.mobchamber.MobChamberBE.tick(w,p18,state18,chamber18);
    if(chamber18.energyStored()!=4000||chamber18.xpStored()<=0||
       !ItemStack.matches(chamber18.getItem(27),filled18)||
       !ItemStack.matches(chamber18.getItem(28),speed18)||
       !ItemStack.matches(chamber18.getItem(29),looting18)||!ItemStack.matches(chamber18.getItem(30),head18))
     throw new IllegalStateException("simulation energy/XP/upgrade conservation");
    int beef18=0;
    for(int k=0;k<27;k++)if(chamber18.getItem(k).is(Items.BEEF))beef18+=chamber18.getItem(k).getCount();
    if(beef18<=0)throw new IllegalStateException("real cow loot table not evaluated");
    int beforeXp18=chamber18.xpStored();
    var resource18=net.neoforged.neoforge.transfer.fluid.FluidResource.of(dev.obsidiannetwork.fluidcell.LiquidExperience.SOURCE.get());
    try(var tx=Transaction.openRoot()){
     if(fluidPort18.extract(resource18,beforeXp18,tx)!=beforeXp18)throw new IllegalStateException("native XP extraction rejected");
    }
    if(chamber18.xpStored()!=beforeXp18)throw new IllegalStateException("XP rollback failed");
    try(var tx=Transaction.openRoot()){
     if(fluidPort18.extract(resource18,beforeXp18,tx)!=beforeXp18||
        itemPort18.extract(ItemResource.of(new ItemStack(Items.BEEF)),beef18,tx)!=beef18)
      throw new IllegalStateException("native item/fluid extraction failed");
     tx.commit();
    }
    if(chamber18.xpStored()!=0)throw new IllegalStateException("XP extraction lost conservation");
    // Native transaction rollback with full loot slots; pending batch is not
    // rerolled and FE/XP remain unchanged. Use CI-only reflection to construct
    // the otherwise unreachable full-inventory fixture.
    try{
     var f=chamber18.getClass().getDeclaredField("stacks");f.setAccessible(true);
     var slots18=(ItemStack[])f.get(chamber18);
     for(int k=0;k<27;k++)slots18[k]=new ItemStack(Items.COBBLESTONE,64);
     slots18[26]=new ItemStack(Items.BEEF,63);
     var pendingField=chamber18.getClass().getDeclaredField("pending");pendingField.setAccessible(true);
     var batch18=new dev.obsidiannetwork.mobchamber.MobChamberLoot.Batch(java.util.List.of(new ItemStack(Items.BEEF,2)),3);
     pendingField.set(chamber18,batch18);
     var commit=chamber18.getClass().getDeclaredMethod("commitPending");commit.setAccessible(true);
     if((Boolean)commit.invoke(chamber18)||slots18[26].getCount()!=63||chamber18.energyStored()!=4000||chamber18.xpStored()!=0||pendingField.get(chamber18)!=batch18)
      throw new IllegalStateException("blocked batch lost items or spent energy");
     slots18[25]=ItemStack.EMPTY;
     if(!(Boolean)commit.invoke(chamber18)||slots18[26].getCount()!=64||!slots18[25].is(Items.BEEF)||slots18[25].getCount()!=1||
        chamber18.energyStored()!=0||chamber18.xpStored()!=60)
      throw new IllegalStateException("blocked batch failed exact resume");
     chamber18.saveWithoutMetadata(w.registryAccess());
     // The actual block drop is tested with its loaded loot table, not a
     // hand-written expected NBT tag. Verify portable fluid and FE fields.
     var drops=net.minecraft.world.level.block.Block.getDrops(state18,w,p18,chamber18,null,new ItemStack(Items.IRON_PICKAXE));
     var dropped=drops.stream().filter(stack->stack.is(ObsidianNetwork.V179_MOB_CHAMBER_ITEM.get())).findFirst().orElseThrow();
     var data18=dropped.get(net.minecraft.core.component.DataComponents.CUSTOM_DATA);
     if(data18==null||data18.copyTag().getIntOr("xsx_chamber_xp",-1)!=60)
      throw new IllegalStateException("mob chamber dropped block lost liquid XP");
     chamber18.clearContent();
     w.setBlock(p18,net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(),3);
    }catch(ReflectiveOperationException ex){throw new IllegalStateException("mob chamber CI fixture",ex);}
    System.out.println("V179_MOB_CHAMBER_REAL_CAPTURE_LOOT_UPGRADES_ATOMIC_PORTS_AND_DROP_PASS");
   }
''',1)
p.write_text(s,"utf8")
print("V179_V18_MOB_CHAMBER_NATIVE_LOOT_27_SLOT_XP_TANK_SEPARATE_UPGRADES_CONTROLLER_STYLE_PASS")
