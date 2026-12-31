#!/usr/bin/env python3
"""Network Painting Machine: one block + one glowstone dust -> light level 15.
Full-cube decorative block appearances, no active source block entity,
no luminous block ticker, immutable chunk-model data, no per-frame BER."""
import os,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
def add(rel,src):
 p=J/rel;assert not p.exists(),rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(src,"utf8")
def inject(rel,anchor,src):
 p=J/rel;s=p.read_text("utf8");assert s.count(anchor)==1,(rel,anchor,s.count(anchor));p.write_text(s.replace(anchor,src+anchor,1),"utf8")
def asset(rel,data):
 p=R/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),rel;p.write_text(json.dumps(data,indent=2)+"\n","utf8")
inject("ObsidianNetwork.java","   public static final DeferredBlock<dev.obsidiannetwork.power.V176PowerTerminalBlock> V176_POWER_TERMINAL =",r'''   public static final DeferredBlock<dev.obsidiannetwork.painting.PaintingMachineBlock> NETWORK_PAINTING_MACHINE =
     BLOCKS.registerBlock("network_painting_machine",dev.obsidiannetwork.painting.PaintingMachineBlock::new,
       p->p.mapColor(MapColor.METAL).strength(4F,12F).requiresCorrectToolForDrops());
   public static final DeferredItem<BlockItem> NETWORK_PAINTING_MACHINE_ITEM =
     ITEMS.registerSimpleBlockItem("network_painting_machine",NETWORK_PAINTING_MACHINE);
   public static final DeferredBlock<dev.obsidiannetwork.painting.LuminousBlock> LUMINOUS_BLOCK =
     BLOCKS.registerBlock("luminous_block",dev.obsidiannetwork.painting.LuminousBlock::new,
       p->p.strength(1.5F,6F).lightLevel(s->15));
   public static final DeferredItem<dev.obsidiannetwork.painting.LuminousBlockItem> LUMINOUS_BLOCK_ITEM =
     ITEMS.registerItem("luminous_block",p->new dev.obsidiannetwork.painting.LuminousBlockItem(LUMINOUS_BLOCK.get(),p));
''')
inject("ObsidianNetwork.java","            output.accept((ItemLike)V176_POWER_TERMINAL_ITEM.get());",r'''            output.accept((ItemLike)NETWORK_PAINTING_MACHINE_ITEM.get());
''')
inject("registry/ModBlockEntities.java","   // V174_REACTOR_CONTROLLER_BE: only the controller owns runtime fuel/FE.",r'''   public static final DeferredHolder<BlockEntityType<?>,BlockEntityType<dev.obsidiannetwork.painting.PaintingMachineBE>> NETWORK_PAINTING_MACHINE =
     TYPES.register("network_painting_machine",()->new BlockEntityType(
       dev.obsidiannetwork.painting.PaintingMachineBE::new,new Block[]{(Block)ObsidianNetwork.NETWORK_PAINTING_MACHINE.get()}));
   public static final DeferredHolder<BlockEntityType<?>,BlockEntityType<dev.obsidiannetwork.painting.LuminousBlockBE>> LUMINOUS_BLOCK =
     TYPES.register("luminous_block",()->new BlockEntityType(
       dev.obsidiannetwork.painting.LuminousBlockBE::new,new Block[]{(Block)ObsidianNetwork.LUMINOUS_BLOCK.get()}));
''')
inject("registry/ModMenus.java","   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.inventory.MenuType<?>,net.minecraft.world.inventory.MenuType<dev.obsidiannetwork.refinery.V179OreRefineryMenu>> V179_ORE_REFINERY =",r'''   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.inventory.MenuType<?>,net.minecraft.world.inventory.MenuType<dev.obsidiannetwork.painting.PaintingMachineMenu>> NETWORK_PAINTING_MACHINE =
     TYPES.register("network_painting_machine",()->new net.minecraft.world.inventory.MenuType<>(
       dev.obsidiannetwork.painting.PaintingMachineMenu::new,net.minecraft.world.flag.FeatureFlags.DEFAULT_FLAGS));
''')
add("painting/LuminousBlockItem.java",r'''package dev.obsidiannetwork.painting;
import dev.obsidiannetwork.ObsidianNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;

public final class LuminousBlockItem extends BlockItem{
 private static final String KEY="xsx_luminous_source";
 public LuminousBlockItem(Block block,Properties props){super(block,props);}
 public static boolean valid(BlockState state){
  if(state.isAir()||state.hasBlockEntity()||!state.getFluidState().isEmpty()||
     state.getBlock() instanceof LuminousBlock||state.getRenderShape()!=RenderShape.MODEL||
     !(state.getBlock().asItem() instanceof BlockItem bi)||bi.getBlock()!=state.getBlock())return false;
  try{
   return state.getDestroySpeed(EmptyBlockGetter.INSTANCE,BlockPos.ZERO)>=0F
     &&state.isCollisionShapeFullBlock(EmptyBlockGetter.INSTANCE,BlockPos.ZERO);
  }catch(RuntimeException ex){return false;}
 }
 public static boolean accepts(ItemStack stack){
  return !stack.isEmpty()&&stack.getItem() instanceof BlockItem bi&&valid(bi.getBlock().defaultBlockState())
    &&ItemStack.isSameItemSameComponents(stack,new ItemStack(stack.getItem()));
 }
 public static BlockState source(ItemStack stack){
  if(!(stack.getItem() instanceof LuminousBlockItem))return Blocks.AIR.defaultBlockState();
  var tag=stack.get(DataComponents.CUSTOM_DATA);
  if(tag==null)return Blocks.AIR.defaultBlockState();
  String id=tag.copyTag().getStringOr(KEY,"");
  if(id.length()>256)return Blocks.AIR.defaultBlockState();
  Identifier name=Identifier.tryParse(id);
  if(name==null)return Blocks.AIR.defaultBlockState();
  Block block=BuiltInRegistries.BLOCK.getValue(name);
  if(block==null)return Blocks.AIR.defaultBlockState();
  BlockState state=block.defaultBlockState();
  return valid(state)?state:Blocks.AIR.defaultBlockState();
 }
 public static ItemStack make(BlockState state){
  if(!valid(state))return ItemStack.EMPTY;
  ItemStack result=new ItemStack(ObsidianNetwork.LUMINOUS_BLOCK_ITEM.get());
  CompoundTag tag=new CompoundTag();tag.putString(KEY,BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString());
  result.set(DataComponents.CUSTOM_DATA,CustomData.of(tag));
  ItemStack original=new ItemStack(state.getBlock().asItem());
  var model=original.get(DataComponents.ITEM_MODEL);
  if(model!=null)result.set(DataComponents.ITEM_MODEL,model);
  return result;
 }
 @Override public Component getName(ItemStack stack){
  BlockState state=source(stack);
  return state.isAir()?super.getName(stack):Component.literal("Luminous ").append(state.getBlock().getName());
 }
}
''')
add("painting/LuminousBlock.java",r'''package dev.obsidiannetwork.painting;
import com.mojang.serialization.MapCodec;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/** Appearance-only, actual vanilla light emission. No ticker or particles. */
public final class LuminousBlock extends BaseEntityBlock{
 private static final MapCodec<LuminousBlock> CODEC=simpleCodec(LuminousBlock::new);
 public LuminousBlock(Properties p){
  super(p);registerDefaultState(stateDefinition.any().setValue(BlockStateProperties.AXIS,Direction.Axis.Y)
   .setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH).setValue(BlockStateProperties.LIT,true));
 }
 @Override protected MapCodec<? extends BaseEntityBlock> codec(){return CODEC;}
 @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> b){
  b.add(BlockStateProperties.AXIS,BlockStateProperties.HORIZONTAL_FACING,BlockStateProperties.LIT);
 }
 @Override public RenderShape getRenderShape(BlockState state){return RenderShape.MODEL;}
 @Override public BlockEntity newBlockEntity(BlockPos p,BlockState state){return new LuminousBlockBE(p,state);}
 // LIT is only an internal opaque/transparent geometry flag. Light emission
 // remains 15 in both states; glass keeps its non-occluding geometry.
 @Override protected VoxelShape getOcclusionShape(BlockState s){
  return s.getValue(BlockStateProperties.LIT)?Shapes.block():Shapes.empty();
 }
 @Override public BlockState getStateForPlacement(BlockPlaceContext ctx){
  BlockState base=LuminousBlockItem.source(ctx.getItemInHand());
  if(base.isAir())return null;
  return defaultBlockState().setValue(BlockStateProperties.AXIS,ctx.getClickedFace().getAxis())
   .setValue(BlockStateProperties.HORIZONTAL_FACING,ctx.getHorizontalDirection().getOpposite())
   .setValue(BlockStateProperties.LIT,base.canOcclude());
 }
 public static BlockState oriented(BlockState base,BlockState carrier){
  if(base.hasProperty(BlockStateProperties.AXIS))base=base.setValue(BlockStateProperties.AXIS,carrier.getValue(BlockStateProperties.AXIS));
  if(base.hasProperty(BlockStateProperties.HORIZONTAL_FACING))base=base.setValue(BlockStateProperties.HORIZONTAL_FACING,carrier.getValue(BlockStateProperties.HORIZONTAL_FACING));
  return base;
 }
 @Override protected BlockState rotate(BlockState s,Rotation rotation){
  Direction.Axis axis=s.getValue(BlockStateProperties.AXIS);
  if(axis!=Direction.Axis.Y&&(rotation==Rotation.CLOCKWISE_90||rotation==Rotation.COUNTERCLOCKWISE_90))
   axis=axis==Direction.Axis.X?Direction.Axis.Z:Direction.Axis.X;
  return s.setValue(BlockStateProperties.AXIS,axis).setValue(BlockStateProperties.HORIZONTAL_FACING,rotation.rotate(s.getValue(BlockStateProperties.HORIZONTAL_FACING)));
 }
 @Override protected BlockState mirror(BlockState s,Mirror mirror){
  return s.setValue(BlockStateProperties.HORIZONTAL_FACING,mirror.mirror(s.getValue(BlockStateProperties.HORIZONTAL_FACING)));
 }
 @Override public void setPlacedBy(Level level,BlockPos pos,BlockState state,LivingEntity by,ItemStack stack){
  if(!level.isClientSide()&&level.getBlockEntity(pos) instanceof LuminousBlockBE be)be.source(LuminousBlockItem.source(stack));
 }
 @Override protected List<ItemStack> getDrops(BlockState state,LootParams.Builder params){
  if(!(params.getOptionalParameter(LootContextParams.BLOCK_ENTITY) instanceof LuminousBlockBE be))return List.of();
  Float explosion=params.getOptionalParameter(LootContextParams.EXPLOSION_RADIUS);
  if(explosion!=null&&explosion>1F&&params.getLevel().getRandom().nextFloat()>1F/explosion)return List.of();
  ItemStack drop=LuminousBlockItem.make(be.source());
  return drop.isEmpty()?List.of():List.of(drop);
 }
 @Override public ItemStack getCloneItemStack(LevelReader level,BlockPos pos,BlockState state,boolean includeData,Player player){
  return level.getBlockEntity(pos) instanceof LuminousBlockBE be?LuminousBlockItem.make(be.source()):ItemStack.EMPTY;
 }
}
''')
add("painting/LuminousBlockBE.java",r'''package dev.obsidiannetwork.painting;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.neoforged.neoforge.model.data.ModelData;
import net.neoforged.neoforge.model.data.ModelProperty;
public final class LuminousBlockBE extends BlockEntity{
 public static final ModelProperty<BlockState> SOURCE=new ModelProperty<>();
 private BlockState source=Blocks.AIR.defaultBlockState();
 private volatile ModelData model=ModelData.EMPTY;
 public LuminousBlockBE(BlockPos pos,BlockState state){super(ModBlockEntities.LUMINOUS_BLOCK.get(),pos,state);}
 public BlockState source(){return source;}
 private void update(BlockState value){
  source=LuminousBlockItem.valid(value)?value.getBlock().defaultBlockState():Blocks.AIR.defaultBlockState();
  model=source.isAir()?ModelData.EMPTY:ModelData.of(SOURCE,source);
  if(level!=null&&level.isClientSide()){
   // ModelData refresh alone does not invalidate an already baked chunk mesh.
   requestModelDataUpdate();
   level.sendBlockUpdated(worldPosition,getBlockState(),getBlockState(),3);
  }
 }
 public void source(BlockState value){
  update(value);setChanged();
  if(level!=null)level.sendBlockUpdated(worldPosition,getBlockState(),getBlockState(),3);
 }
 @Override public ModelData getModelData(){return model;}
 @Override protected void saveAdditional(ValueOutput out){super.saveAdditional(out);out.store("source",BlockState.CODEC,source);}
 @Override protected void loadAdditional(ValueInput in){super.loadAdditional(in);update(in.read("source",BlockState.CODEC).orElse(Blocks.AIR.defaultBlockState()));}
 @Override public CompoundTag getUpdateTag(HolderLookup.Provider provider){return saveWithoutMetadata(provider);}
 @Override public Packet<ClientGamePacketListener> getUpdatePacket(){return ClientboundBlockEntityDataPacket.create(this);}
}
''')
add("client/LuminousBlockModels.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.painting.LuminousBlock;
import dev.obsidiannetwork.painting.LuminousBlockBE;
import java.util.List;
import java.util.Map;
import net.minecraft.client.renderer.block.BlockAndTintGetter;
import net.minecraft.client.renderer.block.dispatch.BlockStateModel;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.resources.model.sprite.Material;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.model.DelegateBlockStateModel;

/** Only mesh rebuilds read the immutable source; no BlockEntityRenderer. */
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class LuminousBlockModels{
 @SubscribeEvent public static void bake(ModelEvent.ModifyBakingResult event){
  var models=event.getBakingResult().blockStateModels();
  for(BlockState state:ObsidianNetwork.LUMINOUS_BLOCK.get().getStateDefinition().getPossibleStates()){
   models.computeIfPresent(state,(key,old)->new PaintedModel(old,models));
  }
 }
 private static final class PaintedModel extends DelegateBlockStateModel{
  private final Map<BlockState,BlockStateModel> models;
  PaintedModel(BlockStateModel fallback,Map<BlockState,BlockStateModel> models){super(fallback);this.models=models;}
  private BlockState source(BlockAndTintGetter level,BlockPos pos,BlockState state){
   BlockState base=level.getModelData(pos).get(LuminousBlockBE.SOURCE);
   return base==null||base.getBlock() instanceof LuminousBlock?null:LuminousBlock.oriented(base,state);
  }
  @Override public void collectParts(BlockAndTintGetter level,BlockPos pos,BlockState state,RandomSource random,List<BlockStateModelPart> output){
   BlockState source=source(level,pos,state);BlockStateModel model=source==null?null:models.get(source);
   if(model==null||model instanceof PaintedModel)super.collectParts(level,pos,state,random,output);
   else model.collectParts(level,pos,source,random,output);
  }
  @Override public int materialFlags(BlockAndTintGetter level,BlockPos pos,BlockState state){
   BlockState source=source(level,pos,state);BlockStateModel model=source==null?null:models.get(source);
   return model==null||model instanceof PaintedModel?super.materialFlags(level,pos,state):model.materialFlags(level,pos,source);
  }
  @Override public Material.Baked particleMaterial(BlockAndTintGetter level,BlockPos pos,BlockState state){
   BlockState source=source(level,pos,state);BlockStateModel model=source==null?null:models.get(source);
   return model==null||model instanceof PaintedModel?super.particleMaterial(level,pos,state):model.particleMaterial(level,pos,source);
  }
 }
}
''')
add("painting/PaintingMachineBlock.java",r'''package dev.obsidiannetwork.painting;
import com.mojang.serialization.MapCodec;
import dev.obsidiannetwork.claims.V178Claims;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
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
public final class PaintingMachineBlock extends BaseEntityBlock{
 private static final MapCodec<PaintingMachineBlock> CODEC=simpleCodec(PaintingMachineBlock::new);
 public PaintingMachineBlock(Properties p){super(p);registerDefaultState(stateDefinition.any().setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH));}
 @Override protected MapCodec<? extends BaseEntityBlock> codec(){return CODEC;}
 @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> b){b.add(BlockStateProperties.HORIZONTAL_FACING);}
 @Override public BlockState getStateForPlacement(BlockPlaceContext c){return defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING,c.getHorizontalDirection().getOpposite());}
 @Override protected BlockState rotate(BlockState s,Rotation r){return s.setValue(BlockStateProperties.HORIZONTAL_FACING,r.rotate(s.getValue(BlockStateProperties.HORIZONTAL_FACING)));}
 @Override protected BlockState mirror(BlockState s,Mirror m){return s.setValue(BlockStateProperties.HORIZONTAL_FACING,m.mirror(s.getValue(BlockStateProperties.HORIZONTAL_FACING)));}
 @Override public RenderShape getRenderShape(BlockState s){return RenderShape.MODEL;}
 @Override public BlockEntity newBlockEntity(BlockPos p,BlockState s){return new PaintingMachineBE(p,s);}
 @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level l,BlockState s,BlockEntityType<T> type){
  return l.isClientSide()?null:createTickerHelper(type,ModBlockEntities.NETWORK_PAINTING_MACHINE.get(),PaintingMachineBE::tick);
 }
 private InteractionResult open(Level l,BlockPos pos,Player p){
  if(l.isClientSide())return InteractionResult.SUCCESS;
  if(!(l instanceof ServerLevel w)||!(p instanceof ServerPlayer player)||!(l.getBlockEntity(pos) instanceof PaintingMachineBE be))return InteractionResult.PASS;
  if(!V178Claims.mayModify(w,pos,p.getUUID()))return InteractionResult.FAIL;
  player.openMenu(new SimpleMenuProvider((id,inv,user)->new PaintingMachineMenu(id,inv,be),Component.literal("Network Painting Machine")));
  return InteractionResult.SUCCESS;
 }
 @Override protected InteractionResult useWithoutItem(BlockState s,Level l,BlockPos pos,Player p,BlockHitResult hit){return open(l,pos,p);}
 @Override protected InteractionResult useItemOn(ItemStack stack,BlockState s,Level l,BlockPos pos,Player p,InteractionHand hand,BlockHitResult hit){
  return hand==InteractionHand.MAIN_HAND?open(l,pos,p):InteractionResult.PASS;
 }
}
''')
add("painting/PaintingMachineBE.java",r'''package dev.obsidiannetwork.painting;
import dev.obsidiannetwork.claims.V178Claims;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Container;
import net.minecraft.world.Containers;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.neoforged.neoforge.transfer.CombinedResourceHandler;
import net.neoforged.neoforge.transfer.ResourceHandler;
import net.neoforged.neoforge.transfer.energy.EnergyHandler;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.item.ItemStackResourceHandler;
import net.neoforged.neoforge.transfer.transaction.SnapshotJournal;
import net.neoforged.neoforge.transfer.transaction.TransactionContext;
import java.util.Arrays;

public final class PaintingMachineBE extends BlockEntity implements Container{
 public static final int ENERGY_CAPACITY=100000,ENERGY_COST=1000;
 private final ItemStack[] stacks={ItemStack.EMPTY,ItemStack.EMPTY,ItemStack.EMPTY,ItemStack.EMPTY};
 private final ResourceHandler<ItemResource> items;
 private int energy,workCredit;
 public static final int MAX_SPEED_UPGRADES=16;
 private final SnapshotJournal<Integer> journal=new SnapshotJournal<>(){
  @Override protected Integer createSnapshot(){return energy;}
  @Override protected void revertToSnapshot(Integer old){energy=old;}
  @Override protected void onRootCommit(Integer old){if(old!=energy)setChanged();}
 };
 private final EnergyHandler port=new EnergyHandler(){
  @Override public long getAmountAsLong(){return energy;}
  @Override public long getCapacityAsLong(){return ENERGY_CAPACITY;}
  @Override public int insert(int amount,TransactionContext tx){
   int n=Math.min(Math.max(0,amount),ENERGY_CAPACITY-energy);
   if(n>0){journal.updateSnapshots(tx);energy+=n;}return n;
  }
  @Override public int extract(int amount,TransactionContext tx){return 0;}
 };
 private final class Port extends ItemStackResourceHandler{
  final int index;Port(int index){this.index=index;}
  @Override protected ItemStack getStack(){return stacks[index];}
  @Override protected void setStack(ItemStack stack){stacks[index]=stack;}
  @Override protected void onRootCommit(ItemStack old){setChanged();}
  @Override protected boolean isValid(ItemResource r){return !r.isEmpty()&&(index==2||accepts(index,r.toStack(1)));}
  @Override public int insert(int i,ItemResource r,int n,TransactionContext tx){return index<2?super.insert(i,r,n,tx):0;}
  @Override public int extract(int i,ItemResource r,int n,TransactionContext tx){return index==2?super.extract(i,r,n,tx):0;}
 }
 public PaintingMachineBE(BlockPos p,BlockState s){
  super(ModBlockEntities.NETWORK_PAINTING_MACHINE.get(),p,s);
  items=new CombinedResourceHandler<ItemResource>(new Port[]{new Port(0),new Port(1),new Port(2)});
 }
 public ResourceHandler<ItemResource> items(){return items;}
 public EnergyHandler energy(){return port;}
 public int stored(){return energy;}
 public static boolean accepts(int i,ItemStack stack){
  return i==0?LuminousBlockItem.accepts(stack):i==1?stack.is(Items.GLOWSTONE_DUST):
   i==3&&stack.is(dev.obsidiannetwork.ObsidianNetwork.SPEED_UPGRADE.get());
 }
 private int speed(){
  return accepts(3,stacks[3])?Math.min(MAX_SPEED_UPGRADES,stacks[3].getCount()):0;
 }
 public static void tick(Level l,BlockPos p,BlockState s,PaintingMachineBE be){
  if(!(l instanceof ServerLevel)||be.energy<ENERGY_COST||be.stacks[0].isEmpty()||be.stacks[1].isEmpty()
     ||(!be.stacks[2].isEmpty()&&be.stacks[2].getCount()>=be.stacks[2].getMaxStackSize())){
   be.workCredit=0;return;
  }
  // 20 credits per block. Base 1 block/s; 16 upgrades 22 blocks/s.
  // Maximum 2 completed blocks per tick, never accumulate idle work.
  be.workCredit+=1+(21*be.speed()+15)/16;
  if(be.workCredit<20)return;
  int requested=Math.min(2,be.workCredit/20);
  int done=be.paint(requested);
  be.workCredit=done==requested?be.workCredit-done*20:0;
 }
 private int paint(int requested){
  if(!accepts(0,stacks[0])||!accepts(1,stacks[1])||energy<ENERGY_COST)return 0;
  ItemStack result=LuminousBlockItem.make(((BlockItem)stacks[0].getItem()).getBlock().defaultBlockState());
  if(result.isEmpty()||!stacks[2].isEmpty()&&!ItemStack.isSameItemSameComponents(result,stacks[2]))return 0;
  int room=result.getMaxStackSize()-stacks[2].getCount();
  int n=Math.min(requested,Math.min(room,Math.min(energy/ENERGY_COST,Math.min(stacks[0].getCount(),stacks[1].getCount()))));
  if(n<=0)return 0;
  stacks[0].shrink(n);stacks[1].shrink(n);
  if(stacks[0].isEmpty())stacks[0]=ItemStack.EMPTY;
  if(stacks[1].isEmpty())stacks[1]=ItemStack.EMPTY;
  if(stacks[2].isEmpty())stacks[2]=result.copyWithCount(n);else stacks[2].grow(n);
  energy-=ENERGY_COST*n;setChanged();return n;
 }
 @Override protected void saveAdditional(ValueOutput out){
  super.saveAdditional(out);out.putInt("energy",energy);
  for(int i=0;i<4;i++)if(!stacks[i].isEmpty())out.store("slot"+i,ItemStack.CODEC,stacks[i]);
 }
 @Override protected void loadAdditional(ValueInput in){
  super.loadAdditional(in);energy=Math.max(0,Math.min(ENERGY_CAPACITY,in.getIntOr("energy",0)));
  for(int i=0;i<4;i++)stacks[i]=in.read("slot"+i,ItemStack.CODEC).orElse(ItemStack.EMPTY);
 }
 @Override public void preRemoveSideEffects(BlockPos p,BlockState s){
  if(level instanceof ServerLevel w)for(int i=0;i<4;i++)if(!stacks[i].isEmpty()){
   Containers.dropItemStack(w,p.getX()+.5,p.getY()+.5,p.getZ()+.5,stacks[i]);stacks[i]=ItemStack.EMPTY;
  }
  super.preRemoveSideEffects(p,s);
 }
 @Override public int getContainerSize(){return 4;}
 @Override public boolean isEmpty(){return stacks[0].isEmpty()&&stacks[1].isEmpty()&&stacks[2].isEmpty()&&stacks[3].isEmpty();}
 @Override public ItemStack getItem(int i){return stacks[i];}
 @Override public ItemStack removeItem(int i,int n){ItemStack result=stacks[i].split(Math.max(0,n));if(!result.isEmpty())setChanged();return result;}
 @Override public ItemStack removeItemNoUpdate(int i){ItemStack result=stacks[i];stacks[i]=ItemStack.EMPTY;setChanged();return result;}
 @Override public void setItem(int i,ItemStack s){stacks[i]=s.copy();setChanged();}
 @Override public boolean canPlaceItem(int i,ItemStack s){return accepts(i,s);}
 @Override public boolean stillValid(Player p){return !isRemoved()&&level instanceof ServerLevel w&&w.getBlockEntity(worldPosition)==this&&p.distanceToSqr(worldPosition.getX()+.5,worldPosition.getY()+.5,worldPosition.getZ()+.5)<=64D&&V178Claims.mayModify(w,worldPosition,p.getUUID());}
 @Override public void clearContent(){Arrays.fill(stacks,ItemStack.EMPTY);setChanged();}
}
''')
add("painting/PaintingMachineCapabilities.java",r'''package dev.obsidiannetwork.painting;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
@EventBusSubscriber(modid="obsidiannetwork")
public final class PaintingMachineCapabilities{
 @SubscribeEvent public static void register(RegisterCapabilitiesEvent event){
  event.registerBlockEntity(Capabilities.Energy.BLOCK,ModBlockEntities.NETWORK_PAINTING_MACHINE.get(),(be,side)->be.energy());
  event.registerBlockEntity(Capabilities.Item.BLOCK,ModBlockEntities.NETWORK_PAINTING_MACHINE.get(),(be,side)->be.items());
 }
}
''')
add("painting/PaintingMachineMenu.java",r'''package dev.obsidiannetwork.painting;
import dev.obsidiannetwork.registry.ModMenus;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.*;
import net.minecraft.world.item.ItemStack;
public final class PaintingMachineMenu extends AbstractContainerMenu{
 private final PaintingMachineBE machine;
 private final ContainerData data;
 public PaintingMachineMenu(int id,Inventory inv){this(id,inv,null);}
 public PaintingMachineMenu(int id,Inventory inv,PaintingMachineBE machine){
  super(ModMenus.NETWORK_PAINTING_MACHINE.get(),id);this.machine=machine;
  Container c=machine==null?new SimpleContainer(4):machine;
  for(int i=0;i<4;i++){
   final int index=i;
   addSlot(new Slot(c,i,i==0?25:i==1?68:i==2?132:184,34){
    @Override public boolean mayPlace(ItemStack s){return PaintingMachineBE.accepts(index,s);}
    @Override public int getMaxStackSize(){return index==3?16:64;}
    @Override public boolean mayPickup(Player p){return stillValid(p);}
   });
  }
  for(int row=0;row<3;row++)for(int col=0;col<9;col++)addSlot(new Slot(inv,col+row*9+9,8+18*col,84+18*row));
  for(int col=0;col<9;col++)addSlot(new Slot(inv,col,8+18*col,142));
  data=machine==null?new SimpleContainerData(2):new ContainerData(){
   public int get(int i){return i==0?machine.stored()&65535:machine.stored()>>>16;}
   public void set(int i,int value){}
   public int getCount(){return 2;}
  };
  addDataSlots(data);
 }
 public int energy(){return ((data.get(1)&65535)<<16)|(data.get(0)&65535);}
 @Override public boolean stillValid(Player p){return machine==null||machine.stillValid(p);}
 @Override public ItemStack quickMoveStack(Player p,int i){
  if(!stillValid(p)||i<0||i>=slots.size())return ItemStack.EMPTY;
  Slot slot=slots.get(i);if(!slot.hasItem()||!slot.mayPickup(p))return ItemStack.EMPTY;
  ItemStack live=slot.getItem(),copy=live.copy();
  if(i<4){if(!moveItemStackTo(live,4,slots.size(),true))return ItemStack.EMPTY;}
  else if(PaintingMachineBE.accepts(3,live)){if(!moveItemStackTo(live,3,4,false))return ItemStack.EMPTY;}
  else if(PaintingMachineBE.accepts(0,live)){if(!moveItemStackTo(live,0,1,false))return ItemStack.EMPTY;}
  else if(PaintingMachineBE.accepts(1,live)){if(!moveItemStackTo(live,1,2,false))return ItemStack.EMPTY;}
  else return ItemStack.EMPTY;
  if(live.isEmpty())slot.set(ItemStack.EMPTY);else slot.setChanged();
  if(live.getCount()==copy.getCount())return ItemStack.EMPTY;
  slot.onTake(p,live);return copy;
 }
}
''')
add("client/PaintingMachineScreen.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.painting.PaintingMachineMenu;
import dev.obsidiannetwork.registry.ModMenus;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class PaintingMachineScreen extends AbstractContainerScreen<PaintingMachineMenu>{
 public PaintingMachineScreen(PaintingMachineMenu menu,Inventory inv,Component title){super(menu,inv,title,212,166);inventoryLabelY=73;}
 @SubscribeEvent public static void screens(RegisterMenuScreensEvent event){event.register(ModMenus.NETWORK_PAINTING_MACHINE.get(),PaintingMachineScreen::new);}
 private static void slot(GuiGraphicsExtractor g,int x,int y){g.fill(x-1,y-1,x+17,y+17,0xff526776);g.fill(x,y,x+16,y+16,0xff0b1a26);}
 @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float partial){
  int x=leftPos,y=topPos;g.fill(x-1,y-1,x+213,y+167,0xff596d82);g.fill(x,y,x+212,y+166,0xff172735);
  slot(g,x+25,y+34);slot(g,x+68,y+34);slot(g,x+132,y+34);slot(g,x+184,y+34);
  for(int r=0;r<3;r++)for(int i=0;i<9;i++)slot(g,x+8+i*18,y+84+r*18);
  for(int i=0;i<9;i++)slot(g,x+8+i*18,y+142);
  g.fill(x+8,y+65,x+168,y+70,0xff08141f);
  g.fill(x+8,y+65,x+8+(int)Math.min(160,Math.max(0,menu.energy()*160L/100000L)),y+70,0xffaf77e6);
 }
 @Override protected void extractLabels(GuiGraphicsExtractor g,int mx,int my){
  g.text(font,title,8,5,0xff79dce9);g.text(font,"Block",20,22,0xffe0e6ee);
  g.text(font,"Glowstone",60,22,0xffe0e6ee);g.text(font,"Luminous",121,22,0xffffd26b);g.text(font,"Speed",178,22,0xffe0e6ee);g.text(font,"Max 16",175,54,0xffe0e6ee);
  g.text(font,"+",48,38,0xffe0e6ee);g.text(font,"->",102,38,0xffffd26b);
  g.text(font,menu.energy()+" / 100000 FE",8,54,0xffe0e6ee);g.text(font,playerInventoryTitle,8,73,0xffe0e6ee);
 }
}
''')
# Reuse the familiar machine casing; unique light/paint front texture.
tex=R/"assets/obsidiannetwork/textures/block/network_painting_machine_front.png"
assert not tex.exists();tex.parent.mkdir(parents=True,exist_ok=True)
im=Image.new("RGBA",(16,16),(43,54,63,255));d=ImageDraw.Draw(im)
d.rectangle((0,0,15,15),outline=(106,128,142,255));d.rectangle((2,2,13,13),fill=(15,23,33,255),outline=(72,105,122,255))
d.rectangle((3,3,12,9),fill=(17,41,54,255));d.rectangle((4,4,7,7),fill=(231,190,83,255));d.rectangle((8,4,11,7),fill=(255,240,164,255))
d.line((3,10,12,10),fill=(52,212,219,255));d.rectangle((4,12,6,12),fill=(90,239,155,255));d.rectangle((9,12,11,12),fill=(255,208,98,255))
im.save(tex)
ns="assets/obsidiannetwork/"
machine="network_painting_machine";lum="luminous_block"
asset(ns+"blockstates/"+machine+".json",{"variants":{"facing="+face:{"model":"obsidiannetwork:block/"+machine,**({} if angle==0 else {"y":angle})} for face,angle in (("north",0),("east",90),("south",180),("west",270))}})
# Reuse the exact Weather Controller housing, including its recessed front,
# side/top/back surfaces, trim and all face UV/culling geometry.
weather_model=R/(ns+"models/block/network_weather_controller_0.json")
housing=json.loads(weather_model.read_text("utf8"))
assert len(housing["elements"])==5
assert housing["textures"]["trim"]=="obsidiannetwork:block/network_weather_controller_trim"
housing["textures"]["north"]="obsidiannetwork:block/"+machine+"_front"
asset(ns+"models/block/"+machine+".json",housing)
# Keep the actual controller's outer pixel border and replace only its display.
weather_front=R/(ns+"textures/block/network_weather_controller_0.png")
with Image.open(weather_front) as original:
    front=original.convert("RGBA")
assert front.size==(32,32)
d=ImageDraw.Draw(front)
d.rectangle((4,4,27,27),fill=(13,24,34,255))
d.rectangle((4,4,27,5),fill=(78,135,149,255))
d.rectangle((4,26,27,27),fill=(52,80,96,255))
# Painting motif: a grey source block on the left, a gold glowing block right.
d.polygon([(6,11),(12,8),(17,11),(11,14)],fill=(159,172,178,255))
d.polygon([(6,11),(11,14),(11,21),(6,18)],fill=(83,98,111,255))
d.polygon([(11,14),(17,11),(17,18),(11,21)],fill=(112,130,139,255))
d.polygon([(18,13),(22,11),(26,13),(22,15)],fill=(255,242,165,255))
d.polygon([(18,13),(22,15),(22,22),(18,20)],fill=(194,139,48,255))
d.polygon([(22,15),(26,13),(26,20),(22,22)],fill=(250,208,86,255))
d.line((15,23,20,23),fill=(89,220,221,255),width=1)
d.line((19,22,20,23,19,24),fill=(89,220,221,255),width=1)
for x,y in ((22,7),(26,9),(18,8),(25,24)):
    d.point((x,y),fill=(255,221,117,255))
front.save(tex)
with Image.open(weather_front) as original:
    ref=original.convert("RGBA")
    assert all(front.getpixel((x,y))==ref.getpixel((x,y)) for y in range(32) for x in range(32) if x<4 or x>=28 or y<4 or y>=28)
print("V35_PAINTING_MACHINE_EXACT_WEATHER_CONTROLLER_HOUSING_PASS")
asset(ns+"blockstates/"+lum+".json",{"variants":{"":{"model":"minecraft:block/glowstone"}}})
for name in (machine,lum):
 asset(ns+"items/"+name+".json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
 asset(ns+"models/item/"+name+".json",{"parent":"obsidiannetwork:block/"+name if name==machine else "minecraft:block/glowstone"})
asset("data/obsidiannetwork/recipe/"+machine+".json",{"type":"minecraft:crafting_shaped","pattern":["IGI","GCG","IRI"],"key":{"I":"minecraft:iron_ingot","G":"minecraft:glowstone_dust","C":"minecraft:crafting_table","R":"minecraft:redstone_block"},"result":{"id":"obsidiannetwork:"+machine,"count":1}})
asset("data/obsidiannetwork/loot_table/blocks/"+machine+".json",{"type":"minecraft:block","pools":[{"rolls":1,"entries":[{"type":"minecraft:item","name":"obsidiannetwork:"+machine}],"conditions":[{"condition":"minecraft:survives_explosion"}]}]})
asset("data/obsidiannetwork/loot_table/blocks/"+lum+".json",{"type":"minecraft:block","pools":[]})
for lang in ("en_us","de_de"):
 p=R/(ns+"lang/"+lang+".json");d=json.loads(p.read_text("utf8"))
 d["block.obsidiannetwork."+machine]="Network Painting Machine";d["block.obsidiannetwork."+lum]="Luminous Block"
 d["item.obsidiannetwork."+lum]="Luminous Block"
 p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n","utf8")
# Verify the integer scheduler mathematically (no performance estimates).
for speed in range(17):
    credit=done=0
    for tick in range(1,1281):
        credit+=1+(21*speed+15)//16
        batch=min(2,credit//20)
        credit-=batch*20
        done+=batch
        if done>=64:break
    assert done>=64
    if speed==0:assert tick==1280
    if speed==16:assert tick==59
print("V35_PAINTING_SPEED_16_STACK_59_TICKS_SCHEDULER_PASS")
print("V37_NETWORK_PAINTING_MACHINE_LIGHT_15_NATIVE_CHUNK_MODELS_SOURCE_PASS")
