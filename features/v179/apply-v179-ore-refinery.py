#!/usr/bin/env python3
"""1.7.9 Ore Refinery: 1 tagged raw metal -> 2 refined dust -> 2 ingots.

Additive, server-authoritative FE machine. Standard furnace recipes, including
namespace-independent output selection for common modded ingot tags. No ore
blocks, ingots, existing dust, alloys or recursive refining. No world scans.
"""
import json, os, random
from pathlib import Path
from PIL import Image, ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])

# Registry IDs must remain fixed across worlds; other mods' raw materials are
# accepted by common tags, not by a hard-coded namespace list.
METALS={
 "iron":("Iron","Eisen",(185,184,177)),
 "gold":("Gold","Gold",(235,184,43)),
 "copper":("Copper","Kupfer",(193,109,66)),
 "uranium":("Uranium","Uran",(105,196,63)),
 "osmium":("Osmium","Osmium",(126,166,218)),
 "tin":("Tin","Zinn",(183,200,218)),
 "lead":("Lead","Blei",(100,105,141)),
 "silver":("Silver","Silber",(203,220,227)),
 "nickel":("Nickel","Nickel",(188,174,100)),
 "aluminum":("Aluminum","Aluminium",(179,199,208)),
 "zinc":("Zinc","Zink",(137,185,161)),
 "platinum":("Platinum","Platin",(162,214,227)),
 "tungsten":("Tungsten","Wolfram",(100,109,130)),
 "iridium":("Iridium","Iridium",(182,201,230)),
 "cobalt":("Cobalt","Kobalt",(67,119,213)),
 "titanium":("Titanium","Titan",(161,166,185)),
 "chromium":("Chromium","Chrom",(198,193,204)),
 "magnesium":("Magnesium","Magnesium",(209,218,199)),
 "manganese":("Manganese","Mangan",(135,123,146)),
 "bismuth":("Bismuth","Bismut",(184,125,183)),
 "antimony":("Antimony","Antimon",(165,173,180)),
 "mercury":("Mercury","Quecksilber",(164,186,201)),
 "thorium":("Thorium","Thorium",(124,165,117)),
 "ardite":("Ardite","Ardit",(199,94,42)),
}
CORE={"iron":"minecraft:iron_ingot","gold":"minecraft:gold_ingot",
      "copper":"minecraft:copper_ingot","uranium":"obsidiannetwork:uranium_ingot"}

def patch(rel,anchor,replacement):
    p=J/rel;s=p.read_text("utf-8")
    assert s.count(anchor)==1,("V179_REFINERY_ANCHOR",rel,anchor,s.count(anchor))
    p.write_text(s.replace(anchor,replacement,1),"utf-8")
def java(rel,s):
    p=J/rel;p.parent.mkdir(parents=True,exist_ok=True)
    assert not p.exists(),p;p.write_text(s,"utf-8")
def asset(rel,s):
    p=R/rel;p.parent.mkdir(parents=True,exist_ok=True)
    assert not p.exists(),p
    p.write_text(json.dumps(s,ensure_ascii=False,indent=2)+"\n","utf-8")
def update_json(rel,fn):
    p=R/rel;d=json.loads(p.read_text("utf-8"));fn(d)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n","utf-8")
def dust(m):return "refined_"+m+"_dust"
def field(m):return "V179_DUST_"+m.upper()

anchor="   public static final DeferredBlock<dev.obsidiannetwork.power.V176PowerTerminalBlock> V176_POWER_TERMINAL ="
decl='''   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY =
     BLOCKS.registerBlock("ore_refinery",dev.obsidiannetwork.refinery.V179OreRefineryBlock::new,
       p -> p.mapColor(MapColor.METAL).strength(4.0F,12.0F).requiresCorrectToolForDrops());
   public static final DeferredItem<BlockItem> V179_ORE_REFINERY_ITEM =
     ITEMS.registerSimpleBlockItem("ore_refinery",V179_ORE_REFINERY);
'''
for m in METALS:
    decl+=f'''   public static final DeferredItem<net.minecraft.world.item.Item> {field(m)} =
     ITEMS.registerSimpleItem("{dust(m)}",props->props.stacksTo(64));
'''
patch("ObsidianNetwork.java",anchor,decl+anchor)
tab="            output.accept((ItemLike)V176_POWER_TERMINAL_ITEM.get());"
patch("ObsidianNetwork.java",tab,tab+"\n            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());"+
      "".join("\n            output.accept((ItemLike)"+field(m)+".get());" for m in METALS))
anchor="   // V174_REACTOR_CONTROLLER_BE: only the controller owns runtime fuel/FE."
patch("registry/ModBlockEntities.java",anchor,'''   public static final DeferredHolder<BlockEntityType<?>,BlockEntityType<dev.obsidiannetwork.refinery.V179OreRefineryBE>> V179_ORE_REFINERY =
     TYPES.register("ore_refinery",()->new BlockEntityType(
       dev.obsidiannetwork.refinery.V179OreRefineryBE::new,
       new Block[]{(Block)ObsidianNetwork.V179_ORE_REFINERY.get()}));
'''+anchor)

# Material definitions use per-material tags, which datapacks can extend
# without replacing the machine or its recipes.
entries=",\n   ".join('new Material("'+m+'",ObsidianNetwork.'+field(m)+'::get)' for m in METALS)
java("refinery/V179RefineryMaterials.java",r'''package dev.obsidiannetwork.refinery;
import dev.obsidiannetwork.ObsidianNetwork;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import java.util.List;
import java.util.function.Supplier;

/** One authoritative mapping. No scanning the full item registry per tick. */
public final class V179RefineryMaterials {
 private V179RefineryMaterials(){}
 private static TagKey<Item> tag(String id){return TagKey.create(Registries.ITEM,Identifier.parse(id));}
 private static final TagKey<Item> INGOTS=tag("c:ingots"),DUSTS=tag("c:dusts");
 public record Material(String name,Supplier<Item> dust,TagKey<Item> raw,TagKey<Item> ingots){
  Material(String name,Supplier<Item> dust){
   this(name,dust,tag("obsidiannetwork:refinery/raw/"+name),tag("obsidiannetwork:refinery/ingots/"+name));
  }
  public boolean acceptsResult(ItemStack result){
   return !result.isEmpty()&&result.getCount()==1&&(
    result.is(ingots)||(name.equals("iron")&&result.is(Items.IRON_INGOT))||
    (name.equals("gold")&&result.is(Items.GOLD_INGOT))||
    (name.equals("copper")&&result.is(Items.COPPER_INGOT))||
    (name.equals("uranium")&&result.is(ObsidianNetwork.URANIUM_INGOT.get())));
  }
 }
 public static final List<Material> MATERIALS=List.of(
   '''+entries+r''');
 public static Material raw(ItemStack stack){
  if(stack.isEmpty()||stack.is(INGOTS)||stack.is(DUSTS)||
     stack.is(Items.IRON_INGOT)||stack.is(Items.GOLD_INGOT)||stack.is(Items.COPPER_INGOT)
     ||stack.is(ObsidianNetwork.URANIUM_INGOT.get()))return null;
  Material match=null;
  for(Material m:MATERIALS){
   if(stack.is(m.dust().get())||stack.is(m.ingots()))return null;
   if(stack.is(m.raw())){
    if(match!=null)return null; // ambiguous tag classification must not duplicate
    match=m;
   }
  }
  return match;
 }
 public static boolean speed(ItemStack stack){return stack.is(ObsidianNetwork.SPEED_UPGRADE.get());}
 public static boolean dust(ItemStack stack){
  if(stack.isEmpty())return false;
  for(Material m:MATERIALS)if(stack.is(m.dust().get()))return true;
  return false;
 }
}
''')

# Decode a result tag into a normal vanilla cooking recipe. NeoForge's
# tag-empty condition skips recipes for absent metals before decoding.
# The returned recipe uses vanilla serializer/display/type and therefore
# normal furnace, recipe book, JEI smelting and autosmelter semantics.
java("refinery/V179TagSmelting.java",r'''package dev.obsidiannetwork.refinery;
import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemStackTemplate;
import net.minecraft.world.item.crafting.*;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.registries.RegisterEvent;
import net.neoforged.neoforge.common.conditions.ConditionalOps;
import net.neoforged.neoforge.common.conditions.ICondition;
import net.minecraft.tags.TagKey;
import java.util.Comparator;
import java.util.Optional;

@EventBusSubscriber(modid="obsidiannetwork")
public final class V179TagSmelting {
 private V179TagSmelting(){}
 private record Spec(Ingredient ingredient,String resultTag,int time,ICondition.IContext context){}
 private static final MapCodec<Spec> SPEC=RecordCodecBuilder.mapCodec(i->i.group(
   Ingredient.CODEC.fieldOf("ingredient").forGetter(Spec::ingredient),
   Codec.STRING.fieldOf("result_tag").forGetter(Spec::resultTag),
   Codec.intRange(1,72000).optionalFieldOf("cookingtime",200).forGetter(Spec::time),
   ConditionalOps.retrieveContext().forGetter(Spec::context)
 ).apply(i,Spec::new));
 private static Optional<Holder<Item>> resolve(Spec s){
  boolean tagged=s.resultTag().startsWith("#");
  Identifier id=Identifier.tryParse(tagged?s.resultTag().substring(1):s.resultTag());
  if(id==null)return Optional.empty();
  if(!tagged)return BuiltInRegistries.ITEM.get(id).map(h->(Holder<Item>)h);
  // During recipe decoding the registry's live tags are still UNBOUND.
  // The conditional context contains the new reload's resolved pending holders.
  return s.context().getTag(TagKey.create(Registries.ITEM,id)).stream()
     .min(Comparator.comparing(h->BuiltInRegistries.ITEM.getKey(h.value()).toString()));
 }
 private static final MapCodec<SmeltingRecipe> CODEC=SPEC.flatXmap(
   s->resolve(s).<DataResult<SmeltingRecipe>>map(h->DataResult.success(
     new SmeltingRecipe(new Recipe.CommonInfo(true),
       new AbstractCookingRecipe.CookingBookInfo(CookingBookCategory.MISC,"refined_ore"),
       s.ingredient(),new ItemStackTemplate(h),0.7F,s.time())))
     .orElseGet(()->DataResult.error(()->"Ore Refinery ingot result tag is empty")),
   r->DataResult.success(new Spec(r.input(),BuiltInRegistries.ITEM.getKey(
     r.assemble(new SingleRecipeInput(ItemStack.EMPTY)).getItem()).toString(),
     r.cookingTime(),ICondition.IContext.EMPTY)));
 @SubscribeEvent public static void register(RegisterEvent event){
  event.register(Registries.RECIPE_SERIALIZER,Identifier.parse("obsidiannetwork:tag_smelting"),
    ()->new RecipeSerializer<SmeltingRecipe>(CODEC,SmeltingRecipe.STREAM_CODEC));
 }
}
''')

java("refinery/V179OreRefineryBlock.java",r'''package dev.obsidiannetwork.refinery;
import com.mojang.serialization.MapCodec;
import dev.obsidiannetwork.claims.V178Claims;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;

public final class V179OreRefineryBlock extends BaseEntityBlock {
 private static final MapCodec<V179OreRefineryBlock> CODEC=simpleCodec(V179OreRefineryBlock::new);
 public V179OreRefineryBlock(Properties p){super(p);}
 @Override protected MapCodec<? extends BaseEntityBlock> codec(){return CODEC;}
 @Override public RenderShape getRenderShape(BlockState s){return RenderShape.MODEL;}
 @Override public BlockEntity newBlockEntity(BlockPos p,BlockState s){return new V179OreRefineryBE(p,s);}
 @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(
  Level l,BlockState s,BlockEntityType<T> type){
  return l.isClientSide()?null:createTickerHelper(type,ModBlockEntities.V179_ORE_REFINERY.get(),V179OreRefineryBE::tick);
 }
 private InteractionResult open(Level l,BlockPos pos,Player p){
  if(l.isClientSide())return InteractionResult.SUCCESS;
  if(!(l instanceof ServerLevel w)||!(p instanceof ServerPlayer sp)||
     !(l.getBlockEntity(pos) instanceof V179OreRefineryBE be))return InteractionResult.PASS;
  if(!V178Claims.mayModify(w,pos,sp.getUUID()))return InteractionResult.FAIL;
  if(p.isShiftKeyDown()){
   be.cycleRedstone();sp.sendOverlayMessage(Component.literal(be.status()));
  }else sp.openMenu(new SimpleMenuProvider((id,inv,user)->new V179OreRefineryMenu(id,inv,be),
     Component.translatable("block.obsidiannetwork.ore_refinery")));
  return InteractionResult.SUCCESS;
 }
 @Override protected InteractionResult useWithoutItem(BlockState s,Level l,BlockPos pos,Player p,BlockHitResult hit){
  return open(l,pos,p);
 }
 @Override protected InteractionResult useItemOn(ItemStack stack,BlockState s,Level l,BlockPos pos,Player p,
     net.minecraft.world.InteractionHand hand,BlockHitResult hit){
  return hand==net.minecraft.world.InteractionHand.MAIN_HAND?open(l,pos,p):InteractionResult.PASS;
 }
}
''')

java("refinery/V179OreRefineryMenu.java",r'''package dev.obsidiannetwork.refinery;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

/** Vanilla 9x3 protocol: input row, output row, speed slot. Preserve real slot IDs. */
public final class V179OreRefineryMenu extends ChestMenu {
 private final V179OreRefineryBE machine;
 public V179OreRefineryMenu(int id,Inventory inv,V179OreRefineryBE be){
  super(MenuType.GENERIC_9x3,id,inv,be,3);machine=be;
  for(int i=0;i<27;i++){
   final int index=i;
   Slot old=slots.get(i);
   Slot replacement=new Slot(be,i,old.x,old.y){
    @Override public boolean mayPlace(ItemStack stack){return be.canPlaceItem(index,stack);}
    @Override public boolean mayPickup(Player p){return index<=18&&be.stillValid(p);}
    @Override public int getMaxStackSize(){return index==18?16:64;}
   };
   replacement.index=i;
   slots.set(i,replacement);
  }
 }
 @Override public boolean stillValid(Player p){return machine.stillValid(p);}
}
''')

java("refinery/V179OreRefineryBE.java",r'''package dev.obsidiannetwork.refinery;
import dev.obsidiannetwork.claims.V178Claims;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Container;
import net.minecraft.world.Containers;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SingleRecipeInput;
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
import net.neoforged.neoforge.transfer.transaction.Transaction;
import net.neoforged.neoforge.transfer.transaction.TransactionContext;
import java.util.Arrays;

/** No cross-thread world access. One atomic 1 -> 2 transaction per completed cycle. */
public final class V179OreRefineryBE extends BlockEntity implements Container {
 public static final int ENERGY_COST=4000,ENERGY_CAPACITY=500_000,BASE_TICKS=80;
 private final ItemStack[] stacks=new ItemStack[27];
 private final PortSlot[] ports=new PortSlot[18];
 private final ResourceHandler<ItemResource> items;
 private int energy,progress,redstone,active=-1;
 private V179RefineryMaterials.Material activeMaterial;
 private final SnapshotJournal<Integer> energyJournal=new SnapshotJournal<>(){
  @Override protected Integer createSnapshot(){return energy;}
  @Override protected void revertToSnapshot(Integer old){energy=old;}
  @Override protected void onRootCommit(Integer old){if(old!=energy)setChanged();}
 };
 private final EnergyHandler energyPort=new EnergyHandler(){
  @Override public long getAmountAsLong(){return energy;}
  @Override public long getCapacityAsLong(){return ENERGY_CAPACITY;}
  @Override public int insert(int amount,TransactionContext tx){
   if(amount<=0)return 0;
   int n=Math.min(amount,ENERGY_CAPACITY-energy);
   if(n>0){energyJournal.updateSnapshots(tx);energy+=n;}return n;
  }
  @Override public int extract(int amount,TransactionContext tx){return 0;}
 };
 private final class PortSlot extends ItemStackResourceHandler{
  final int index;
  PortSlot(int index){this.index=index;}
  @Override protected ItemStack getStack(){return stacks[index];}
  @Override protected void setStack(ItemStack stack){stacks[index]=stack;setChanged();}
  @Override protected void onRootCommit(ItemStack old){setChanged();}
  @Override protected boolean isValid(ItemResource r){
   return !r.isEmpty()&&(index<9?V179RefineryMaterials.raw(r.toStack(1))!=null:
      V179RefineryMaterials.dust(r.toStack(1)));
  }
  @Override public int insert(int i,ItemResource r,int amount,TransactionContext tx){
   return index<9?super.insert(i,r,amount,tx):0; // external: input only
  }
  @Override public int extract(int i,ItemResource r,int amount,TransactionContext tx){
   return index>=9?super.extract(i,r,amount,tx):0; // external: output only
  }
  int consume(ItemResource r,TransactionContext tx){return super.extract(0,r,1,tx);}
  int produce(ItemResource r,int n,TransactionContext tx){return super.insert(0,r,n,tx);}
 }
 public V179OreRefineryBE(BlockPos pos,BlockState state){
  super(ModBlockEntities.V179_ORE_REFINERY.get(),pos,state);
  Arrays.fill(stacks,ItemStack.EMPTY);
  for(int i=0;i<18;i++)ports[i]=new PortSlot(i);
  items=new CombinedResourceHandler<ItemResource>(ports);
 }
 public EnergyHandler energy(){return energyPort;}
 public ResourceHandler<ItemResource> items(){return items;}
 private int speed(){return V179RefineryMaterials.speed(stacks[18])?Math.min(16,stacks[18].getCount()):0;}
 public void cycleRedstone(){redstone=(redstone+1)%3;setChanged();}
 public String status(){return "Ore Refinery | "+energy+"/"+ENERGY_CAPACITY+" FE | "+
  progress+"/"+BASE_TICKS+" | Speed "+speed()+"/16 | Redstone "+(redstone==0?"IGNORE":redstone==1?"HIGH":"LOW");}
 private boolean enabled(ServerLevel w,BlockPos p){
  return redstone==0||w.hasNeighborSignal(p)==(redstone==1);
 }
 private static boolean hasSmeltingResult(ServerLevel world,V179RefineryMaterials.Material m){
  SingleRecipeInput input=new SingleRecipeInput(new ItemStack(m.dust().get()));
  return world.getServer().getRecipeManager().getRecipeFor(RecipeType.SMELTING,input,world)
    .map(r->m.acceptsResult(r.value().assemble(input))).orElse(false);
 }
 private void reset(){if(active!=-1||progress!=0){active=-1;activeMaterial=null;progress=0;setChanged();}}
 public static void tick(Level level,BlockPos p,BlockState state,V179OreRefineryBE be){
  if(!(level instanceof ServerLevel world)||be.energy<ENERGY_COST||!be.enabled(world,p))return;
  if(be.active>=0&&(be.active>=9||be.activeMaterial==null||!be.stacks[be.active].is(be.activeMaterial.raw())))be.reset();
  if(be.active<0){
   // A bounded idle poll, not 24 material tag scans per empty slot every tick.
   if(world.getGameTime()%5L!=0L)return;
   for(int i=0;i<9;i++){
    if(be.stacks[i].isEmpty())continue;
    var m=V179RefineryMaterials.raw(be.stacks[i]);
    if(m!=null&&hasSmeltingResult(world,m)){
     be.active=i;be.activeMaterial=m;be.progress=0;break;
    }
   }
   if(be.active<0)return;
  }
  if(be.progress<BASE_TICKS){
   be.progress=Math.min(BASE_TICKS,be.progress+1+be.speed());be.setChanged();
   if(be.progress<BASE_TICKS)return;
  }
  // Retry a full output only every 5 ticks. Validate the result again after
  // datapack reload and before any mutation. Never create unusable dust.
  if(world.getGameTime()%5L!=0L)return;
  if(V179RefineryMaterials.raw(be.stacks[be.active])!=be.activeMaterial||!hasSmeltingResult(world,be.activeMaterial)){be.reset();return;}
  ItemResource raw=ItemResource.of(be.stacks[be.active]);
  ItemResource dust=ItemResource.of(new ItemStack(be.activeMaterial.dust().get()));
  try(Transaction tx=Transaction.openRoot()){
   int remaining=2;
   for(int i=9;i<18&&remaining>0;i++)remaining-=be.ports[i].produce(dust,remaining,tx);
   if(remaining!=0)return; // rollback partial output; no ore or FE consumed
   if(be.ports[be.active].consume(raw,tx)!=1)return;
   be.energyJournal.updateSnapshots(tx);be.energy-=ENERGY_COST;
   tx.commit();
  }
  be.reset();
 }
 @Override protected void saveAdditional(ValueOutput out){
  super.saveAdditional(out);out.putInt("refineryEnergy",energy);
  out.putInt("refineryRedstone",redstone);
  out.putInt("refineryProgress",progress);out.putInt("refineryActive",active);
  for(int i=0;i<27;i++)if(!stacks[i].isEmpty())out.store("refinerySlot"+i,ItemStack.CODEC,stacks[i]);
 }
 @Override protected void loadAdditional(ValueInput in){
  super.loadAdditional(in);
  energy=Math.max(0,Math.min(ENERGY_CAPACITY,in.getIntOr("refineryEnergy",0)));
  redstone=Math.max(0,Math.min(2,in.getIntOr("refineryRedstone",0)));
  for(int i=0;i<27;i++)stacks[i]=in.read("refinerySlot"+i,ItemStack.CODEC).orElse(ItemStack.EMPTY);
  active=in.getIntOr("refineryActive",-1);
  activeMaterial=active>=0&&active<9?V179RefineryMaterials.raw(stacks[active]):null;
  if(activeMaterial==null){active=-1;progress=0;}
  else progress=Math.max(0,Math.min(BASE_TICKS,in.getIntOr("refineryProgress",0)));
 }
 @Override public void preRemoveSideEffects(BlockPos p,BlockState state){
  if(level instanceof ServerLevel world)for(int i=0;i<27;i++)if(!stacks[i].isEmpty()){
   Containers.dropItemStack(world,p.getX()+.5,p.getY()+.5,p.getZ()+.5,stacks[i]);stacks[i]=ItemStack.EMPTY;
  }
  super.preRemoveSideEffects(p,state);
 }
 @Override public int getContainerSize(){return 27;}
 @Override public boolean isEmpty(){for(ItemStack s:stacks)if(!s.isEmpty())return false;return true;}
 @Override public ItemStack getItem(int i){return stacks[i];}
 @Override public ItemStack removeItem(int i,int n){
  if(n<=0)return ItemStack.EMPTY;ItemStack out=stacks[i].split(n);if(!out.isEmpty())setChanged();return out;
 }
 @Override public ItemStack removeItemNoUpdate(int i){ItemStack out=stacks[i];stacks[i]=ItemStack.EMPTY;setChanged();return out;}
 @Override public void setItem(int i,ItemStack stack){stacks[i]=stack.copy();setChanged();}
 @Override public boolean canPlaceItem(int i,ItemStack stack){
  if(i>=0&&i<9)return V179RefineryMaterials.raw(stack)!=null;
  return i==18&&V179RefineryMaterials.speed(stack);
 }
 @Override public boolean stillValid(Player p){
  return !isRemoved()&&level instanceof ServerLevel world&&world.getBlockEntity(worldPosition)==this
   &&p.distanceToSqr(worldPosition.getX()+.5,worldPosition.getY()+.5,worldPosition.getZ()+.5)<=64D
   &&V178Claims.mayModify(world,worldPosition,p.getUUID());
 }
 @Override public void clearContent(){Arrays.fill(stacks,ItemStack.EMPTY);reset();setChanged();}
}
''')

java("refinery/V179OreRefineryCapabilities.java",r'''package dev.obsidiannetwork.refinery;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V179OreRefineryCapabilities {
 @SubscribeEvent public static void register(RegisterCapabilitiesEvent e){
  e.registerBlockEntity(Capabilities.Energy.BLOCK,ModBlockEntities.V179_ORE_REFINERY.get(),(be,side)->be.energy());
  e.registerBlockEntity(Capabilities.Item.BLOCK,ModBlockEntities.V179_ORE_REFINERY.get(),(be,side)->be.items());
 }
}
''')

# Assets, standard furnace integration and conditional tag-output recipes.
for m,(en,de,rgb) in METALS.items():
    ident="obsidiannetwork:"+dust(m)
    aliases=[{"id":"#c:raw_materials/"+m,"required":False}]
    if m in ("iron","gold","copper"):aliases.append("minecraft:raw_"+m)
    if m=="uranium":aliases.append("obsidiannetwork:raw_uranium")
    if m=="aluminum":aliases.append({"id":"#c:raw_materials/aluminium","required":False})
    if m=="tungsten":aliases.append({"id":"#c:raw_materials/wolfram","required":False})
    asset("data/obsidiannetwork/tags/item/refinery/raw/"+m+".json",{"replace":False,"values":aliases})
    ingot_aliases=[{"id":"#c:ingots/"+m,"required":False}]
    if m in CORE:ingot_aliases.append(CORE[m])
    if m=="aluminum":ingot_aliases.append({"id":"#c:ingots/aluminium","required":False})
    if m=="tungsten":ingot_aliases.append({"id":"#c:ingots/wolfram","required":False})
    asset("data/obsidiannetwork/tags/item/refinery/ingots/"+m+".json",{"replace":False,"values":ingot_aliases})
    asset("assets/obsidiannetwork/models/item/"+dust(m)+".json",
          {"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+dust(m)}})
    asset("assets/obsidiannetwork/items/"+dust(m)+".json",
          {"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+dust(m)}})
    recipe={"type":"minecraft:smelting","category":"misc","ingredient":ident,
            "result":CORE.get(m),"experience":0.7,"cookingtime":200}
    if m not in CORE:
        recipe={"type":"obsidiannetwork:tag_smelting","ingredient":ident,
                "result_tag":"#obsidiannetwork:refinery/ingots/"+m,"cookingtime":200,
                "neoforge:conditions":[{"type":"neoforge:not","value":{
                  "type":"neoforge:tag_empty","registry":"minecraft:item","tag":"obsidiannetwork:refinery/ingots/"+m}}]}
    asset("data/obsidiannetwork/recipe/refinery/"+dust(m)+"_smelting.json",recipe)
    if m in CORE:
        asset("data/obsidiannetwork/recipe/refinery/"+dust(m)+"_blasting.json",
              dict(recipe,type="minecraft:blasting",cookingtime=100))
    # Original 16x16 dust pile icon, deterministic and material-colored.
    img=Image.new("RGBA",(16,16));d=ImageDraw.Draw(img)
    def shade(v):return tuple(max(0,min(255,c+v)) for c in rgb)+(255,)
    d.polygon([(2,11),(3,8),(5,7),(6,5),(9,5),(11,8),(13,9),(14,12),(12,14),(3,14)],fill=shade(-48))
    d.polygon([(3,11),(5,8),(7,6),(9,6),(11,9),(13,11),(12,13),(4,13)],fill=shade(0))
    rng=random.Random(m)
    for x,y in [(5,10),(6,8),(7,7),(8,9),(9,7),(10,10),(11,11),(6,12),(8,12),(10,12),(4,11)]:
        d.point((x,y),fill=shade(rng.choice([-24,25,50])))
    path=R/"assets/obsidiannetwork/textures/item"/(dust(m)+".png");path.parent.mkdir(parents=True,exist_ok=True);img.save(path)
    for locale,label in (("en_us","Refined "+en+" Dust"),("de_de","Verfeinerter "+de+"staub")):
        update_json("assets/obsidiannetwork/lang/"+locale+".json",
                    lambda d,l=label,k="item.obsidiannetwork."+dust(m):d.update({k:l}))

# A low-cost baked cube with original dark purple casing and a visible grinding chamber.
textures=R/"assets/obsidiannetwork/textures/block";textures.mkdir(parents=True,exist_ok=True)
for face in ("side","top","front"):
    im=Image.new("RGBA",(32,32),(45,31,61,255));d=ImageDraw.Draw(im)
    d.rectangle((1,1,30,30),outline=(110,77,145,255),width=2)
    d.rectangle((4,4,27,27),fill=(32,27,46,255),outline=(66,52,85,255))
    for xy in ((2,2),(28,2),(2,28),(28,28)):d.rectangle((xy[0],xy[1],xy[0]+1,xy[1]+1),fill=(163,157,180,255))
    if face=="front":
        d.rectangle((6,6,25,21),fill=(13,26,39,255),outline=(99,167,197,255),width=1)
        for x in (10,20):
            d.ellipse((x-4,9,x+4,17),fill=(113,139,157,255),outline=(184,213,222,255))
            d.line((x-3,13,x+3,13),fill=(46,70,89,255),width=2)
        d.rectangle((7,24,24,26),fill=(20,47,59,255))
        d.rectangle((8,25,19,25),fill=(83,220,230,255))
    elif face=="top":
        for x in range(7,26,4):d.line((x,7,x,24),fill=(112,78,151,255),width=2)
    else:
        for y in (8,12,16,20):d.line((7,y,24,y),fill=(73,55,104,255),width=2)
    im.save(textures/("ore_refinery_"+face+".png"))
asset("assets/obsidiannetwork/blockstates/ore_refinery.json",
      {"variants":{"":{"model":"obsidiannetwork:block/ore_refinery"}}})
asset("assets/obsidiannetwork/models/block/ore_refinery.json",
      {"parent":"minecraft:block/cube","textures":{
       "particle":"obsidiannetwork:block/ore_refinery_side",
       "north":"obsidiannetwork:block/ore_refinery_front","south":"obsidiannetwork:block/ore_refinery_front",
       "east":"obsidiannetwork:block/ore_refinery_side","west":"obsidiannetwork:block/ore_refinery_side",
       "up":"obsidiannetwork:block/ore_refinery_top","down":"obsidiannetwork:block/ore_refinery_side"}})
asset("assets/obsidiannetwork/items/ore_refinery.json",
      {"model":{"type":"minecraft:model","model":"obsidiannetwork:block/ore_refinery"}})
asset("data/obsidiannetwork/loot_table/blocks/ore_refinery.json",
      {"type":"minecraft:block","pools":[{"rolls":1,"entries":[{"type":"minecraft:item","name":"obsidiannetwork:ore_refinery"}]}]})
asset("data/obsidiannetwork/recipe/ore_refinery.json",
      {"type":"minecraft:crafting_shaped","pattern":["IPI","RFR","ICI"],
       "key":{"I":"minecraft:iron_block","P":"minecraft:piston","R":"minecraft:redstone_block",
              "F":"minecraft:furnace","C":"minecraft:copper_block"},
       "result":{"id":"obsidiannetwork:ore_refinery","count":1}})
for locale,label in (("en_us","Ore Refinery"),("de_de","Erzraffinerie")):
    update_json("assets/obsidiannetwork/lang/"+locale+".json",
                lambda d,l=label:d.update({"block.obsidiannetwork.ore_refinery":l}))
update_json("data/minecraft/tags/block/mineable/pickaxe.json",
            lambda d:d["values"].append("obsidiannetwork:ore_refinery"))
print("V179_ORE_REFINERY_24_MATERIALS_1_TO_2_ATOMIC_FE_TAG_SMELTING_SOURCE_PASS")
