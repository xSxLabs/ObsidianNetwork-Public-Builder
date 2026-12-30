#!/usr/bin/env python3
"""Powered hostile spawn inhibition, per-machine range card and spatial index."""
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
name="network_spawn_inhibitor"
ranges=(64,128,256,512,1000)
field="V179_SPAWN_INHIBITOR"
anchor="   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY ="
registry='''   public static final DeferredBlock<dev.obsidiannetwork.spawn.SpawnInhibitorBlock> V179_SPAWN_INHIBITOR =
     BLOCKS.registerBlock("network_spawn_inhibitor",dev.obsidiannetwork.spawn.SpawnInhibitorBlock::new,
        p->p.mapColor(MapColor.METAL).strength(4.0F,12.0F).requiresCorrectToolForDrops());
   public static final DeferredItem<BlockItem> V179_SPAWN_INHIBITOR_ITEM =
     ITEMS.registerSimpleBlockItem("network_spawn_inhibitor",V179_SPAWN_INHIBITOR);
'''
for r in ranges:
 registry+=f'''   public static final DeferredItem<net.minecraft.world.item.Item> V179_SPAWN_RANGE_{r} =
     ITEMS.registerItem("spawn_range_card_{r}",p->new dev.obsidiannetwork.spawn.SpawnRangeCard(p.stacksTo(1),{r}));
'''
edit("ObsidianNetwork.java",anchor,registry+anchor)
anchor="            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());"
edit("ObsidianNetwork.java",anchor,anchor+"\n            output.accept((ItemLike)V179_SPAWN_INHIBITOR_ITEM.get());"+"\n"+"\n".join(f"            output.accept((ItemLike)V179_SPAWN_RANGE_{r}.get());" for r in ranges))
anchor="   // V174_REACTOR_CONTROLLER_BE: only the controller owns runtime fuel/FE."
edit("registry/ModBlockEntities.java",anchor,'''   public static final DeferredHolder<BlockEntityType<?>,BlockEntityType<dev.obsidiannetwork.spawn.SpawnInhibitorBE>> V179_SPAWN_INHIBITOR =
     TYPES.register("network_spawn_inhibitor",()->new BlockEntityType(
       dev.obsidiannetwork.spawn.SpawnInhibitorBE::new,
       new Block[]{(Block)ObsidianNetwork.V179_SPAWN_INHIBITOR.get()}));
'''+anchor)
p=J/"registry/ModMenus.java";s=p.read_text("utf8")
m=re.search(r"(?m)^[ \t]*public static final .*?DeferredHolder<.*?MobChamberMenu>> V179_MOB_CHAMBER =",s);assert m
s=s[:m.start()]+'''   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.inventory.MenuType<?>,net.minecraft.world.inventory.MenuType<dev.obsidiannetwork.spawn.SpawnInhibitorMenu>> V179_SPAWN_INHIBITOR =
    TYPES.register("network_spawn_inhibitor",()->new net.minecraft.world.inventory.MenuType<>(
     dev.obsidiannetwork.spawn.SpawnInhibitorMenu::new,net.minecraft.world.flag.FeatureFlags.DEFAULT_FLAGS));
'''+s[m.start():];p.write_text(s,"utf8")

add("spawn/SpawnRangeCard.java",r'''package dev.obsidiannetwork.spawn;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.TooltipDisplay;
public final class SpawnRangeCard extends Item{
 private final int radius;
 public SpawnRangeCard(Properties p,int radius){super(p);this.radius=radius;}
 public static int radius(ItemStack stack){return stack.getItem() instanceof SpawnRangeCard c?c.radius:0;}
 @Override public void appendHoverText(ItemStack s,TooltipContext ctx,TooltipDisplay d,Consumer<Component> text,TooltipFlag f){
  text.accept(Component.literal("Maximum radius: "+radius+" blocks"));
  text.accept(Component.literal("Maximum draw: "+SpawnInhibitorBE.cost(radius)+" FE/t"));
  text.accept(Component.literal("Install in a Network Spawn Inhibitor"));
 }
}
''')
add("spawn/SpawnInhibitorBlock.java",r'''package dev.obsidiannetwork.spawn;
import com.mojang.serialization.MapCodec;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.BlockHitResult;
public final class SpawnInhibitorBlock extends BaseEntityBlock{
 private static final MapCodec<SpawnInhibitorBlock> CODEC=simpleCodec(SpawnInhibitorBlock::new);
 public SpawnInhibitorBlock(Properties p){
  super(p);registerDefaultState(stateDefinition.any().setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH).setValue(BlockStateProperties.LIT,false));
 }
 @Override protected MapCodec<? extends BaseEntityBlock> codec(){return CODEC;}
 @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> b){b.add(BlockStateProperties.HORIZONTAL_FACING,BlockStateProperties.LIT);}
 @Override public BlockState getStateForPlacement(BlockPlaceContext ctx){return defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING,ctx.getHorizontalDirection().getOpposite());}
 @Override public RenderShape getRenderShape(BlockState s){return RenderShape.MODEL;}
 @Override public BlockEntity newBlockEntity(BlockPos p,BlockState s){return new SpawnInhibitorBE(p,s);}
 @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level l,BlockState s,BlockEntityType<T> t){
  return l.isClientSide()?null:createTickerHelper(t,ModBlockEntities.V179_SPAWN_INHIBITOR.get(),SpawnInhibitorBE::tick);
 }
 private InteractionResult open(Level l,BlockPos p,Player player){
  if(l.isClientSide())return InteractionResult.SUCCESS;
  if(!(player instanceof ServerPlayer sp)||!(l.getBlockEntity(p) instanceof SpawnInhibitorBE be)||!be.stillValid(sp))return InteractionResult.FAIL;
  sp.openMenu(new SimpleMenuProvider((id,inv,user)->new SpawnInhibitorMenu(id,inv,be),Component.translatable("block.obsidiannetwork.network_spawn_inhibitor")));
  return InteractionResult.SUCCESS;
 }
 @Override protected InteractionResult useWithoutItem(BlockState s,Level l,BlockPos p,Player player,BlockHitResult hit){return open(l,p,player);}
 @Override protected InteractionResult useItemOn(ItemStack stack,BlockState s,Level l,BlockPos p,Player player,net.minecraft.world.InteractionHand hand,BlockHitResult hit){
  return hand==net.minecraft.world.InteractionHand.MAIN_HAND?open(l,p,player):InteractionResult.PASS;
 }
}
''')
add("spawn/SpawnInhibitorBE.java",r'''package dev.obsidiannetwork.spawn;
import dev.obsidiannetwork.claims.V178Claims;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Container;
import net.minecraft.world.Containers;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.storage.*;
import net.neoforged.neoforge.transfer.energy.EnergyHandler;
import net.neoforged.neoforge.transfer.transaction.*;
public final class SpawnInhibitorBE extends BlockEntity implements Container{
 public static final int CAPACITY=2_000_000,MIN_RADIUS=64,MAX_RADIUS=1000,LEASE=20;
 private ItemStack card=ItemStack.EMPTY;
 private int energy,radius=64;
 private boolean enabled=true;
 private long activeUntil=Long.MIN_VALUE,nextCheck=Long.MIN_VALUE;
 private final SnapshotJournal<Integer> journal=new SnapshotJournal<>(){
  @Override protected Integer createSnapshot(){return energy;}
  @Override protected void revertToSnapshot(Integer old){energy=old;}
  @Override protected void onRootCommit(Integer old){if(old!=energy)setChanged();}
 };
 private final EnergyHandler port=new EnergyHandler(){
  @Override public long getAmountAsLong(){return energy;}
  @Override public long getCapacityAsLong(){return CAPACITY;}
  @Override public int insert(int amount,TransactionContext tx){
   int n=Math.max(0,Math.min(amount,CAPACITY-energy));
   if(n>0){journal.updateSnapshots(tx);energy+=n;}return n;
  }
  @Override public int extract(int amount,TransactionContext tx){return 0;}
 };
 public SpawnInhibitorBE(BlockPos p,BlockState s){super(ModBlockEntities.V179_SPAWN_INHIBITOR.get(),p,s);}
 public EnergyHandler energyPort(){return port;}
 public int energy(){return energy;}
 public int maxRadius(){return SpawnRangeCard.radius(card);}
 public int radius(){return maxRadius()==0?0:Math.clamp(radius,MIN_RADIUS,maxRadius());}
 public static int cost(int radius){return radius<=0?0:(int)((20L*radius*radius+4095L)/4096L);}
 public boolean enabled(){return enabled;}
 public boolean active(ServerLevel w){return enabled&&radius()>0&&!isRemoved()&&activeUntil>w.getGameTime();}
 private void lit(ServerLevel w,boolean value){
  BlockState s=w.getBlockState(worldPosition);
  if(s.getBlock() instanceof SpawnInhibitorBlock&&s.getValue(BlockStateProperties.LIT)!=value)
   w.setBlock(worldPosition,s.setValue(BlockStateProperties.LIT,value),2);
 }
 private void invalidate(){
  activeUntil=Long.MIN_VALUE;nextCheck=Long.MIN_VALUE;
  if(level instanceof ServerLevel w){SpawnInhibitorIndex.remove(w,this);lit(w,false);}
 }
 public boolean action(Player p,int id){
  if(!stillValid(p))return false;
  if(id==0){enabled=!enabled;invalidate();setChanged();return true;}
  int delta=switch(id){case 1->-64;case 2->-16;case 3->-1;case 4->1;case 5->16;case 6->64;default->0;};
  if(delta==0||maxRadius()==0)return false;
  int next=Math.clamp(radius()+delta,MIN_RADIUS,maxRadius());
  if(next==radius())return false;
  radius=next;invalidate();setChanged();return true;
 }
 public static void tick(Level l,BlockPos pos,BlockState s,SpawnInhibitorBE be){
  if(!(l instanceof ServerLevel w))return;
  long now=w.getGameTime();
  if(now<be.nextCheck)return;
  be.nextCheck=now+LEASE;
  int r=be.radius(),draw=cost(r)*LEASE;
  if(!be.enabled||r==0||be.energy<draw){
   be.activeUntil=Long.MIN_VALUE;SpawnInhibitorIndex.remove(w,be);be.lit(w,false);return;
  }
  // Prepay a bounded one-second lease; no per-spawn or per-block energy debit.
  be.energy-=draw;be.activeUntil=now+LEASE;be.setChanged();
  SpawnInhibitorIndex.add(w,be);be.lit(w,true);
 }
 @Override public void setRemoved(){
  if(level instanceof ServerLevel w)SpawnInhibitorIndex.remove(w,this);
  activeUntil=Long.MIN_VALUE;nextCheck=Long.MIN_VALUE;super.setRemoved();
 }
 @Override protected void saveAdditional(ValueOutput out){
  super.saveAdditional(out);out.putInt("inhibitorEnergy",energy);out.putInt("inhibitorRadius",radius);out.putBoolean("inhibitorEnabled",enabled);
  if(!card.isEmpty())out.store("inhibitorCard",ItemStack.CODEC,card);
 }
 @Override protected void loadAdditional(ValueInput in){
  super.loadAdditional(in);energy=Math.clamp(in.getIntOr("inhibitorEnergy",0),0,CAPACITY);
  card=in.read("inhibitorCard",ItemStack.CODEC).orElse(ItemStack.EMPTY);
  if(SpawnRangeCard.radius(card)==0)card=ItemStack.EMPTY;
  else card.setCount(1);
  radius=Math.clamp(in.getIntOr("inhibitorRadius",64),MIN_RADIUS,Math.max(MIN_RADIUS,maxRadius()));
  enabled=in.getBooleanOr("inhibitorEnabled",true);activeUntil=Long.MIN_VALUE;nextCheck=Long.MIN_VALUE;
 }
 @Override public void preRemoveSideEffects(BlockPos p,BlockState s){
  if(level instanceof ServerLevel w){
   SpawnInhibitorIndex.remove(w,this);
   if(!card.isEmpty())Containers.dropItemStack(w,p.getX()+.5,p.getY()+.5,p.getZ()+.5,card);
  }
  card=ItemStack.EMPTY;activeUntil=Long.MIN_VALUE;super.preRemoveSideEffects(p,s);
 }
 @Override public int getContainerSize(){return 1;}
 @Override public boolean isEmpty(){return card.isEmpty();}
 @Override public ItemStack getItem(int i){return i==0?card:ItemStack.EMPTY;}
 @Override public boolean canPlaceItem(int i,ItemStack s){return i==0&&SpawnRangeCard.radius(s)>0;}
 @Override public ItemStack removeItem(int i,int n){
  if(i!=0||n<=0||card.isEmpty())return ItemStack.EMPTY;
  ItemStack result=card.split(n);invalidate();setChanged();return result;
 }
 @Override public ItemStack removeItemNoUpdate(int i){
  if(i!=0)return ItemStack.EMPTY;ItemStack result=card;card=ItemStack.EMPTY;invalidate();setChanged();return result;
 }
 @Override public void setItem(int i,ItemStack s){
  if(i!=0||(!s.isEmpty()&&!canPlaceItem(i,s)))return;
  int old=maxRadius();card=s.copy();if(!card.isEmpty())card.setCount(1);
  if(old!=maxRadius())radius=Math.max(MIN_RADIUS,maxRadius());
  invalidate();setChanged();
 }
 @Override public void clearContent(){removeItemNoUpdate(0);}
 @Override public boolean stillValid(Player p){
  return !isRemoved()&&level instanceof ServerLevel w&&p.level()==w&&!p.isSpectator()&&p.getAbilities().mayBuild&&w.hasChunkAt(worldPosition)
   &&w.getBlockEntity(worldPosition)==this&&p.distanceToSqr(worldPosition.getX()+.5,worldPosition.getY()+.5,worldPosition.getZ()+.5)<=64
   &&w.mayInteract(p,worldPosition)&&V178Claims.mayModify(w,worldPosition,p.getUUID());
 }
 public int status(){return !enabled?0:maxRadius()==0?1:level instanceof ServerLevel w&&active(w)?3:2;}
}
''')
add("spawn/SpawnInhibitorIndex.java",r'''package dev.obsidiannetwork.spawn;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.*;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.MobSpawnEvent;
import net.neoforged.neoforge.event.entity.living.FinalizeSpawnEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.level.LevelEvent;
/** One entry per active device, independent of radius; at most 9 coarse
 * buckets per spawn attempt. No forced chunks, block scans or entity scans. */
@EventBusSubscriber(modid="obsidiannetwork")
public final class SpawnInhibitorIndex{
 private static final Map<ServerLevel,Map<Long,Set<SpawnInhibitorBE>>> LEVELS=new IdentityHashMap<>();
 private static long key(int x,int z){return ((long)x<<32)|(z&0xffffffffL);}
 private static int bucket(int coordinate){return Math.floorDiv(coordinate,1024);}
 private static long key(BlockPos p){return key(bucket(p.getX()),bucket(p.getZ()));}
 static void add(ServerLevel w,SpawnInhibitorBE be){
  LEVELS.computeIfAbsent(w,k->new HashMap<>()).computeIfAbsent(key(be.getBlockPos()),k->Collections.newSetFromMap(new IdentityHashMap<>())).add(be);
 }
 static void remove(ServerLevel w,SpawnInhibitorBE be){
  var buckets=LEVELS.get(w);if(buckets==null)return;
  long k=key(be.getBlockPos());var devices=buckets.get(k);if(devices==null)return;
  devices.remove(be);if(devices.isEmpty())buckets.remove(k);
  if(buckets.isEmpty())LEVELS.remove(w);
 }
 public static boolean blocks(ServerLevel w,BlockPos p){
  var buckets=LEVELS.get(w);if(buckets==null)return false;
  int bx=bucket(p.getX()),bz=bucket(p.getZ());
  for(int x=bx-1;x<=bx+1;x++)for(int z=bz-1;z<=bz+1;z++){
   var devices=buckets.get(key(x,z));if(devices==null)continue;
   for(var be:devices){
    if(!be.active(w))continue;
    BlockPos at=be.getBlockPos();long dx=(long)p.getX()-at.getX(),dz=(long)p.getZ()-at.getZ();
    long r=be.radius();if(dx*dx+dz*dz<=r*r&&w.hasChunkAt(at)&&w.getBlockEntity(at)==be)return true;
   }
  }
  return false;
 }
 private static boolean hostile(EntityType<?> type,EntitySpawnReason reason){
  if(type.getCategory()!=MobCategory.MONSTER)return false;
  // Explicit item/command spawns and existing entities are not removed.
  return switch(reason){case COMMAND,SPAWN_ITEM_USE,DISPENSER,BUCKET,LOAD,DIMENSION_TRAVEL,BREEDING,CONVERSION->false;default->true;};
 }
 @SubscribeEvent(priority=EventPriority.LOWEST) public static void placement(MobSpawnEvent.SpawnPlacementCheck e){
  if(e.getLevel() instanceof ServerLevel w&&hostile(e.getEntityType(),e.getSpawnType())&&blocks(w,e.getPos()))
   e.setResult(MobSpawnEvent.SpawnPlacementCheck.Result.FAIL);
 }
 @SubscribeEvent(priority=EventPriority.LOWEST) public static void position(MobSpawnEvent.PositionCheck e){
  if(e.getLevel() instanceof ServerLevel w&&hostile(e.getEntity().getType(),e.getSpawnType())&&blocks(w,e.getEntity().blockPosition()))
   e.setResult(MobSpawnEvent.PositionCheck.Result.FAIL);
 }
 @SubscribeEvent(priority=EventPriority.LOWEST) public static void finish(FinalizeSpawnEvent e){
  if(e.getLevel() instanceof ServerLevel w&&hostile(e.getEntity().getType(),e.getSpawnType())&&blocks(w,e.getEntity().blockPosition()))
   e.setSpawnCancelled(true);
 }
 @SubscribeEvent public static void unload(LevelEvent.Unload e){if(e.getLevel() instanceof ServerLevel w)LEVELS.remove(w);}
 @SubscribeEvent public static void stop(ServerStoppedEvent e){LEVELS.clear();}
}
''')
add("spawn/SpawnInhibitorCapabilities.java",r'''package dev.obsidiannetwork.spawn;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.capabilities.*;
@EventBusSubscriber(modid="obsidiannetwork")
public final class SpawnInhibitorCapabilities{
 @SubscribeEvent public static void register(RegisterCapabilitiesEvent e){
  e.registerBlockEntity(Capabilities.Energy.BLOCK,ModBlockEntities.V179_SPAWN_INHIBITOR.get(),(be,side)->be.energyPort());
 }
}
''')
add("spawn/SpawnInhibitorMenu.java",r'''package dev.obsidiannetwork.spawn;
import dev.obsidiannetwork.registry.ModMenus;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.inventory.*;
import net.minecraft.world.item.ItemStack;
public final class SpawnInhibitorMenu extends AbstractContainerMenu{
 private final SpawnInhibitorBE machine;
 private final ContainerData data;
 public SpawnInhibitorMenu(int id,Inventory inv){this(id,inv,null);}
 public SpawnInhibitorMenu(int id,Inventory inv,SpawnInhibitorBE be){
  super(ModMenus.V179_SPAWN_INHIBITOR.get(),id);machine=be;
  Container container=be==null?new SimpleContainer(1):be;
  addSlot(new Slot(container,0,12,36){
   @Override public boolean mayPlace(ItemStack s){return SpawnRangeCard.radius(s)>0;}
   @Override public boolean mayPickup(Player p){return SpawnInhibitorMenu.this.stillValid(p);}
   @Override public int getMaxStackSize(){return 1;}
  });
  for(int row=0;row<3;row++)for(int col=0;col<9;col++)addSlot(new Slot(inv,col+9+row*9,8+18*col,139+row*18));
  for(int col=0;col<9;col++)addSlot(new Slot(inv,col,8+18*col,197));
  data=be==null?new SimpleContainerData(6):new ContainerData(){
   public int get(int i){return switch(i){
    case 0->be.energy()&65535;case 1->be.energy()>>>16;case 2->be.radius();case 3->be.maxRadius();
    case 4->be.status();case 5->be.enabled()?1:0;default->0;};}
   public void set(int i,int v){}
   public int getCount(){return 6;}
  };addDataSlots(data);
 }
 public int energy(){return (data.get(0)&65535)|((data.get(1)&65535)<<16);}
 public int radius(){return data.get(2);}
 public int cap(){return data.get(3);}
 public int status(){return data.get(4);}
 public boolean enabled(){return data.get(5)!=0;}
 @Override public boolean stillValid(Player p){return machine==null||machine.stillValid(p);}
 @Override public boolean clickMenuButton(Player p,int id){
  if(machine==null||!stillValid(p)||!machine.action(p,id))return false;
  broadcastChanges();return true;
 }
 @Override public ItemStack quickMoveStack(Player p,int i){
  if(!stillValid(p)||i<0||i>=slots.size())return ItemStack.EMPTY;
  Slot slot=slots.get(i);if(!slot.hasItem()||!slot.mayPickup(p))return ItemStack.EMPTY;
  ItemStack live=slot.getItem(),copy=live.copy();
  if(i==0){if(!moveItemStackTo(live,1,slots.size(),true))return ItemStack.EMPTY;}
  else if(SpawnRangeCard.radius(live)==0||!moveItemStackTo(live,0,1,false))return ItemStack.EMPTY;
  if(live.getCount()==copy.getCount())return ItemStack.EMPTY;
  if(live.isEmpty())slot.set(ItemStack.EMPTY);else slot.setChanged();
  slot.onTake(p,live);return copy;
 }
}
''')
add("client/SpawnInhibitorScreen.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.spawn.*;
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
public final class SpawnInhibitorScreen extends AbstractContainerScreen<SpawnInhibitorMenu>{
 private static final String[] STATUS={"Disabled","Insert Range Card","Insufficient FE","Active - hostile spawns blocked"};
 private final Button[] range=new Button[6];private Button toggle;
 public SpawnInhibitorScreen(SpawnInhibitorMenu m,Inventory i,Component t){super(m,i,t,224,221);inventoryLabelY=128;}
 @SubscribeEvent public static void screens(RegisterMenuScreensEvent e){e.register(ModMenus.V179_SPAWN_INHIBITOR.get(),SpawnInhibitorScreen::new);}
 private Button button(String label,int id,int x,int y,int w){
  return addRenderableWidget(Button.builder(Component.literal(label),b->{if(minecraft!=null&&minecraft.gameMode!=null)minecraft.gameMode.handleInventoryButtonClick(menu.containerId,id);}).bounds(leftPos+x,topPos+y,w,20).build());
 }
 @Override protected void init(){
  super.init();String[] labels={"-64","-16","-1","+1","+16","+64"};
  for(int i=0;i<6;i++)range[i]=button(labels[i],i+1,8+i*35,77,33);
  toggle=button("Enabled",0,8,102,208);refresh();
 }
 private void refresh(){
  for(int i=0;i<6;i++)range[i].active=menu.cap()>0&&(i<3?menu.radius()>64:menu.radius()<menu.cap());
  toggle.setMessage(Component.literal(menu.enabled()?"Enabled - click to disable":"Disabled - click to enable"));
 }
 @Override protected void containerTick(){super.containerTick();refresh();}
 private static void slot(GuiGraphicsExtractor g,int x,int y){g.fill(x-1,y-1,x+17,y+17,0xff665a80);g.fill(x,y,x+16,y+16,0xff101721);}
 @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float dt){
  int x=leftPos,y=topPos;g.fill(x-1,y-1,x+225,y+222,0xff78629b);g.fill(x,y,x+224,y+221,0xff172735);
  slot(g,x+12,y+36);
  for(int i=0;i<27;i++)slot(g,x+8+18*(i%9),y+139+18*(i/9));
  for(int i=0;i<9;i++)slot(g,x+8+18*i,y+197);
  g.fill(x+8,y+66,x+216,y+71,0xff080f19);
  g.fill(x+8,y+66,x+8+(int)(208L*menu.energy()/SpawnInhibitorBE.CAPACITY),y+71,0xffbe84fa);
 }
 @Override protected void extractLabels(GuiGraphicsExtractor g,int mx,int my){
  g.text(font,title,8,7,0xffd7b3ff);
  int state=Math.clamp(menu.status(),0,3);
  g.text(font,STATUS[state],8,20,state==3?0xff83eda9:0xffe8c5a3);
  g.text(font,"Radius: "+menu.radius()+" / "+menu.cap()+" blocks",36,36,0xffdce8f1);
  g.text(font,"Draw: "+SpawnInhibitorBE.cost(menu.radius())+" FE/t",36,47,0xffa1eaff);
  g.text(font,menu.energy()+" / "+SpawnInhibitorBE.CAPACITY+" FE",8,56,0xffd3c7ec);
  g.text(font,playerInventoryTitle,8,128,0xffddc6ff);
 }
}
''')
# Same controller housing; only the shield display is unique.
for active in (False,True):
 suffix="_on" if active else "_off"
 front=Image.open(A/"textures/block/network_time_controller_0.png").convert("RGBA")
 d=ImageDraw.Draw(front);d.rectangle((4,4,27,27),fill="#14222e",outline="#738ba0")
 col="#73efd0" if active else "#52677b"
 d.polygon([(16,7),(24,10),(23,19),(16,25),(9,19),(8,10)],fill="#203e46",outline=col)
 d.rectangle((11,11,21,20),fill="#152430")
 d.rectangle((12,12,14,14),fill=col);d.rectangle((18,12,20,14),fill=col)
 d.line((12,19,20,11),fill=col,width=2)
 front.save(A/"textures/block"/(name+suffix+".png"))
 model=read(A/"models/block/network_time_controller_0.json")
 model["textures"]["north"]="obsidiannetwork:block/"+name+suffix
 put(A/"models/block"/(name+suffix+".json"),model)
put(A/"blockstates"/(name+".json"),{"variants":{f"facing={f},lit={str(on).lower()}":{"model":"obsidiannetwork:block/"+name+("_on" if on else "_off"),**({"y":angle} if angle else {})} for on in (False,True) for f,angle in (("north",0),("east",90),("south",180),("west",270))}})
put(A/"models/item"/(name+".json"),{"parent":"obsidiannetwork:block/"+name+"_off"})
put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
put(D/"loot_table/blocks"/(name+".json"),{"type":"minecraft:block","pools":[{"rolls":1,"entries":[{"type":"minecraft:item","name":"obsidiannetwork:"+name}]}]})
put(D/"recipe"/(name+".json"),{"type":"minecraft:crafting_shaped","pattern":["ODO","RER","OCO"],"key":{"O":"minecraft:obsidian","D":"minecraft:diamond","R":"minecraft:redstone_block","E":"minecraft:ender_eye","C":"minecraft:comparator"},"result":{"id":"obsidiannetwork:"+name,"count":1}})
tag=R/"data/minecraft/tags/block/mineable/pickaxe.json";v=read(tag);v["values"].append("obsidiannetwork:"+name);put(tag,v)
colors=["#78dfbf","#6bc9f4","#ae9bf4","#f3bb6d","#f47d9f"]
prev="minecraft:paper"
for radius,col in zip(ranges,colors):
 ident=f"spawn_range_card_{radius}"
 im=Image.new("RGBA",(32,32));d=ImageDraw.Draw(im)
 d.rounded_rectangle((3,2,28,29),radius=2,fill="#2a3447",outline=col,width=2)
 d.rectangle((6,6,25,24),fill="#121e2b",outline="#607486")
 d.ellipse((8,8,23,23),outline=col,width=1);d.ellipse((12,12,19,19),outline=col,width=1);d.point((15,15),fill=col)
 d.line((15,8,15,23),fill=col);d.line((8,15,23,15),fill=col)
 d.line((8,27,23,27),fill=col)
 im.save(A/"textures/item"/(ident+".png"))
 put(A/"models/item"/(ident+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+ident}})
 put(A/"items"/(ident+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+ident}})
 material="minecraft:redstone" if radius==64 else "minecraft:diamond" if radius<=256 else "minecraft:diamond_block" if radius==512 else "minecraft:netherite_ingot"
 put(D/"recipe"/(ident+".json"),{"type":"minecraft:crafting_shaped","pattern":["IRI","RCR","IRI"],"key":{"I":"minecraft:iron_ingot","R":material,"C":prev},"result":{"id":"obsidiannetwork:"+ident,"count":1}})
 prev="obsidiannetwork:"+ident
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=read(p);v["block.obsidiannetwork."+name]="Network Spawn Inhibitor"
 for r in ranges:v[f"item.obsidiannetwork.spawn_range_card_{r}"]=f"Spawn Range Card - {r} Blocks"
 put(p,v)
assert [((20*r*r+4095)//4096) for r in ranges]==[20,80,320,1280,4883]
assert "getEntities(" not in (J/"spawn/SpawnInhibitorIndex.java").read_text()
print("V31_POWERED_HOSTILE_SPAWN_INHIBITOR_RANGE_CARDS_64_TO_1000_SPATIAL_INDEX_SOURCE_PASS")
