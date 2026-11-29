#!/usr/bin/env python3
import os,json,re,copy
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def edit(f,a,b):
 p=J/f;s=p.read_text();assert s.count(a)==1,(f,a,s.count(a));p.write_text(s.replace(a,b,1))
def put(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+"\n")
def read(p):return json.loads(p.read_text())
def java(f,s):p=J/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
for name,cls in (("electric_furnace","V179OreRefineryBlock"),("lava_generator","V179LavaGeneratorBlock")):
 field="V179_"+name.upper()
 anchor="   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY ="
 edit("ObsidianNetwork.java",anchor,f'''   public static final DeferredBlock<dev.obsidiannetwork.refinery.{cls}> {field} =
     BLOCKS.registerBlock("{name}",dev.obsidiannetwork.refinery.{cls}::new,
       p -> p.mapColor(MapColor.METAL).strength(4.0F,12.0F).requiresCorrectToolForDrops());
   public static final DeferredItem<BlockItem> {field}_ITEM =
     ITEMS.registerSimpleBlockItem("{name}",{field});
'''+anchor)
 edit("ObsidianNetwork.java","            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());","            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());\n            output.accept((ItemLike)"+field+"_ITEM.get());")
edit("registry/ModBlockEntities.java","new Block[]{(Block)ObsidianNetwork.V179_ORE_REFINERY.get()}));","new Block[]{(Block)ObsidianNetwork.V179_ORE_REFINERY.get(),(Block)ObsidianNetwork.V179_ELECTRIC_FURNACE.get()}));")
anchor="   // V174_REACTOR_CONTROLLER_BE: only the controller owns runtime fuel/FE."
edit("registry/ModBlockEntities.java",anchor,'''   public static final DeferredHolder<BlockEntityType<?>,BlockEntityType<dev.obsidiannetwork.refinery.V179LavaGeneratorBE>> V179_LAVA_GENERATOR =
     TYPES.register("lava_generator",()->new BlockEntityType(
       dev.obsidiannetwork.refinery.V179LavaGeneratorBE::new,
       new Block[]{(Block)ObsidianNetwork.V179_LAVA_GENERATOR.get()}));
'''+anchor)
block="refinery/V179OreRefineryBlock.java"
edit(block,"import net.minecraft.core.BlockPos;","""import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.EnumProperty;""")
edit(block,"public V179OreRefineryBlock(Properties p){super(p);}","""public static final EnumProperty<Direction> FACING=BlockStateProperties.HORIZONTAL_FACING;
 public V179OreRefineryBlock(Properties p){super(p);registerDefaultState(stateDefinition.any().setValue(FACING,Direction.NORTH));}
 @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> b){b.add(FACING);}
 @Override public BlockState getStateForPlacement(BlockPlaceContext c){return defaultBlockState().setValue(FACING,c.getHorizontalDirection().getOpposite());}
 @Override protected BlockState rotate(BlockState s,Rotation r){return s.setValue(FACING,r.rotate(s.getValue(FACING)));}
 @Override protected BlockState mirror(BlockState s,Mirror m){return rotate(s,m.getRotation(s.getValue(FACING)));}""")
edit(block,'Component.translatable("block.obsidiannetwork.ore_refinery")','Component.translatable(be.isFurnace()?"block.obsidiannetwork.electric_furnace":"block.obsidiannetwork.ore_refinery")')
be="refinery/V179OreRefineryBE.java";p=J/be;s=p.read_text()
s=s.replace("import java.util.Arrays;","import java.util.Arrays;\nimport dev.obsidiannetwork.ObsidianNetwork;\nimport net.minecraft.world.item.Items;")
a=s.index(" private int energy,progress,redstone,active=-1;");b=s.index(" private final SnapshotJournal<Integer>",a)
s=s[:a]+''' private int energy,redstone,inputMask,cursor;
 private final boolean furnace;
 private final int[] progress=new int[9];
 private final ItemStack[] recipeInput=new ItemStack[9],result=new ItemStack[9];
 private final long[] nextProbe=new long[9];
 private final boolean[] outputBlocked=new boolean[9];
 public boolean isFurnace(){return furnace;}
 public static boolean refineryInput(ItemStack s){return s.is(Items.COBBLESTONE)||s.is(Items.GRAVEL)||V179RefineryMaterials.raw(s)!=null;}
 public static ItemStack refineryResult(ServerLevel w,ItemStack s){
  if(s.is(Items.COBBLESTONE))return new ItemStack(Items.GRAVEL);
  if(s.is(Items.GRAVEL))return new ItemStack(Items.SAND);
  var m=V179RefineryMaterials.raw(s);
  return m!=null&&hasSmeltingResult(w,m)?new ItemStack(m.dust().get(),2):ItemStack.EMPTY;
 }
 public static ItemStack furnaceResult(ServerLevel w,ItemStack s){
  if(s.isEmpty())return ItemStack.EMPTY;
  var input=new SingleRecipeInput(s);
  return w.getServer().getRecipeManager().getRecipeFor(RecipeType.SMELTING,input,w)
    .map(r->r.value().assemble(input)).orElse(ItemStack.EMPTY);
 }
 public boolean acceptsInput(ItemStack s){
  return !s.isEmpty()&&(furnace?level instanceof ServerLevel w&&!furnaceResult(w,s).isEmpty():refineryInput(s));
 }
 private ItemStack resolve(ServerLevel w,ItemStack s){return furnace?furnaceResult(w,s):refineryResult(w,s);}
 private void resetLane(int i){progress[i]=0;recipeInput[i]=ItemStack.EMPTY;result[i]=ItemStack.EMPTY;nextProbe[i]=0;outputBlocked[i]=false;}
 private void inventoryChanged(int i){
  if(i<9){
   if(stacks[i].isEmpty()){inputMask&=~(1<<i);resetLane(i);}
   else{inputMask|=1<<i;if(!ItemStack.isSameItemSameComponents(stacks[i],recipeInput[i]))resetLane(i);}
  }else if(i<18)outputBlocked[i-9]=false;
 }
 private void rebuildInventoryHints(){inputMask=0;for(int i=0;i<9;i++){inventoryChanged(i);outputBlocked[i]=false;}}
 private boolean hasOutputRoom(int i,ItemStack out){
  ItemStack old=stacks[i+9];
  return old.isEmpty()?out.getCount()<=out.getMaxStackSize():
   ItemStack.isSameItemSameComponents(old,out)&&old.getCount()+out.getCount()<=old.getMaxStackSize();
 }
''' +s[b:]
s=s.replace("return !r.isEmpty()&&(index<9?V179RefineryMaterials.raw(r.toStack(1))!=null:\n      V179RefineryMaterials.dust(r.toStack(1)));","return !r.isEmpty()&&(index<9?acceptsInput(r.toStack(1)):true);")
assert "index<9?acceptsInput" in s
s=s.replace("stacks[index]=stack;inventoryChanged(index);setChanged();","stacks[index]=stack;")
s=s.replace("Arrays.fill(stacks,ItemStack.EMPTY);\n  for(int i=0;i<18","furnace=state.is(ObsidianNetwork.V179_ELECTRIC_FURNACE.get());\n  Arrays.fill(stacks,ItemStack.EMPTY);Arrays.fill(recipeInput,ItemStack.EMPTY);Arrays.fill(result,ItemStack.EMPTY);\n  for(int i=0;i<18")
s=s.replace("public int progressTicks(){return progress;}","public int progressTicks(){int max=0;for(int n:progress)max=Math.max(max,Math.min(BASE_TICKS,n));return max;}\n public int progressTicks(int i){return Math.min(BASE_TICKS,progress[i]);}")
s=s.replace('return "Ore Refinery | "+energy','return (furnace?"Electric Furnace":"Ore Refinery")+" | "+energy').replace('progress+"/"+BASE_TICKS','progressTicks()+"/"+BASE_TICKS')
a=s.index(" private void reset(){");b=s.index(" @Override public void preRemoveSideEffects",a)
s=s[:a]+''' public static int speedWork(int upgrades){return 1+33*Math.max(0,Math.min(16,upgrades))/16;}
 public static int cycleCost(int upgrades){return ENERGY_COST+250*Math.max(0,Math.min(16,upgrades));}
 public static void tick(Level level,BlockPos p,BlockState state,V179OreRefineryBE be){
  if(!(level instanceof ServerLevel world)||be.inputMask==0)return;
  int upgrades=be.speed(),cost=cycleCost(upgrades),work=speedWork(upgrades);
  if(be.energy<cost||!be.enabled(world,p))return;
  long now=world.getGameTime();boolean changed=false;
  int start=be.cursor;be.cursor=(start+1)%9;
  for(int j=0;j<9;j++){
   int i=(start+j)%9;
   if((be.inputMask&(1<<i))==0||be.energy<cost)continue;
   ItemStack input=be.stacks[i];
   if(!ItemStack.isSameItemSameComponents(input,be.recipeInput[i]))be.resetLane(i);
   if(now>=be.nextProbe[i]){
    ItemStack resolved=be.resolve(world,input);
    if(!ItemStack.matches(resolved,be.result[i])&&!be.result[i].isEmpty())be.progress[i]=0;
    be.recipeInput[i]=input.copyWithCount(1);be.result[i]=resolved;be.nextProbe[i]=now+80;
    be.outputBlocked[i]=false;
   }
   ItemStack out=be.result[i];if(out.isEmpty()||be.outputBlocked[i])continue;
   if(be.progress[i]<BASE_TICKS){be.progress[i]+=work;changed=true;}
   if(be.progress[i]<BASE_TICKS)continue;
   if(!be.hasOutputRoom(i,out)){be.progress[i]=BASE_TICKS;be.outputBlocked[i]=true;continue;}
   ItemStack fresh=be.resolve(world,input);
   if(!ItemStack.matches(out,fresh)){be.result[i]=fresh;be.progress[i]=0;changed=true;continue;}
   int carry=be.progress[i]-BASE_TICKS;
   ItemResource raw=ItemResource.of(input),product=ItemResource.of(out);
   try(Transaction tx=Transaction.openRoot()){
    if(be.ports[i+9].produce(product,out.getCount(),tx)!=out.getCount())continue;
    if(be.ports[i].consume(raw,tx)!=1)continue;
    be.energyJournal.updateSnapshots(tx);be.energy-=cost;tx.commit();
   }
   if(!be.stacks[i].isEmpty())be.progress[i]=carry;
   changed=true;
  }
  if(changed)be.setChanged();
 }
 @Override protected void saveAdditional(ValueOutput out){
  super.saveAdditional(out);out.putInt("refineryEnergy",energy);out.putInt("refineryRedstone",redstone);
  for(int i=0;i<9;i++)out.putInt("laneProgress"+i,Math.min(BASE_TICKS,progress[i]));
  for(int i=0;i<27;i++)if(!stacks[i].isEmpty())out.store("refinerySlot"+i,ItemStack.CODEC,stacks[i]);
 }
 @Override protected void loadAdditional(ValueInput in){
  super.loadAdditional(in);
  energy=Math.max(0,Math.min(ENERGY_CAPACITY,in.getIntOr("refineryEnergy",0)));
  redstone=Math.max(0,Math.min(2,in.getIntOr("refineryRedstone",0)));
  for(int i=0;i<27;i++)stacks[i]=in.read("refinerySlot"+i,ItemStack.CODEC).orElse(ItemStack.EMPTY);
  rebuildInventoryHints();int legacy=in.getIntOr("refineryActive",-1);
  for(int i=0;i<9;i++)if(!stacks[i].isEmpty()){
   recipeInput[i]=stacks[i].copyWithCount(1);
   progress[i]=Math.max(0,Math.min(BASE_TICKS,in.getIntOr("laneProgress"+i,i==legacy?in.getIntOr("refineryProgress",0):0)));
  }
 }
''' +s[b:]
s=s.replace("return V179RefineryMaterials.raw(stack)!=null;","return acceptsInput(stack);").replace("rebuildInventoryHints();reset();setChanged();","rebuildInventoryHints();setChanged();")
p.write_text(s)
# Same menu ID, server validates actual furnace recipe; client accepts tentative input.
m="refinery/V179OreRefineryMenu.java"
edit(m,"new SimpleContainerData(4)","new SimpleContainerData(13)")
edit(m,"case 2->be.progressTicks();case 3->be.redstoneMode();default->0;","case 2->be.progressTicks();case 3->be.redstoneMode();default->i>=4&&i<13?be.progressTicks(i-4):0;")
edit(m,"public int getCount(){return 4;}","public int getCount(){return 13;}")
edit(m,"public int progress(){return synced.get(2);}","public int progress(){return synced.get(2);}\n public int progress(int lane){return synced.get(4+lane);}")
edit(m,"index<9?V179RefineryMaterials.raw(stack)!=null","index<9?(machine==null||machine.acceptsInput(stack))")
edit(m,"else if(V179RefineryMaterials.raw(live)!=null)","else if(machine==null||machine.acceptsInput(live))")
edit("client/V179OreRefineryScreen.java","g.fill(x+8,y+47,x+170,y+52,0xff08141f);\n  g.fill(x+8,y+47,x+8+Math.max(0,Math.min(162,menu.progress()*162/80)),y+52,0xff65d9ea);","for(int i=0;i<9;i++){int sx=x+8+i*18;g.fill(sx,y+47,sx+16,y+52,0xff08141f);g.fill(sx,y+47,sx+Math.max(0,Math.min(16,menu.progress(i)*16/80)),y+52,0xff65d9ea);}")
# Existing endpoint and template safety retained; new refining recipes and electric furnace use exact outputs.
p=J/"platform/MinecraftAutocraftingService.java";s=p.read_text()
a=s.index("      // Refined dust is a dedicated output identity.");b=s.index("      if (t.kind() == AutocraftTemplate.Kind.SMELTING",a)
s=s[:a]+'''      if(t.kind()==AutocraftTemplate.Kind.SMELTING&&t.inputs().size()==1&&t.inputs().getFirst().count()==1){
         try{
            var codec=new MinecraftItemStackCodec(level.registryAccess());
            ItemStack raw=codec.recreate(t.inputs().getFirst().descriptor(),1);
            ItemStack wanted=codec.recreate(t.output(),1);
            var refined=dev.obsidiannetwork.refinery.V179OreRefineryBE.refineryResult(level,raw);
            var smelted=dev.obsidiannetwork.refinery.V179OreRefineryBE.furnaceResult(level,raw);
            boolean refining=ItemStack.isSameItemSameComponents(wanted,refined)&&refined.getCount()==t.outputCount();
            boolean smelting=ItemStack.isSameItemSameComponents(wanted,smelted)&&smelted.getCount()==t.outputCount();
            if(refining||smelting)for(BlockPos p:WorldTopologyBridge.externalCandidates(level,this.runtime)){
              if(level.hasChunkAt(p)&&!this.endpointBusy(p)&&level.getBlockEntity(p) instanceof dev.obsidiannetwork.refinery.V179OreRefineryBE machine
                &&(machine.isFurnace()?smelting:refining)&&this.inputHandler(level,p,t)!=null)return p;
            }
            if(refining&&!smelting)return null;
         }catch(RuntimeException invalid){return null;}
      }
'''+s[b:];p.write_text(s)
p=J/"menu/TemplateCreatorMenu.java";s=p.read_text()
a=s.index("            var material=dev.obsidiannetwork.refinery.V179RefineryMaterials.raw(raw);");b=s.index("         }",a)
s=s[:a]+'''            if(!(this.player.level() instanceof ServerLevel server))return null;
            ItemStack dust=dev.obsidiannetwork.refinery.V179OreRefineryBE.refineryResult(server,raw);
            if(dust.isEmpty())return null;
            ItemStack sample=this.backing.getItem(10);
            if(!sample.isEmpty()&&(!ItemStack.isSameItemSameComponents(sample,dust)||sample.getCount()!=dust.getCount()))return null;
            return new AutocraftTemplate(AutocraftTemplate.Kind.SMELTING,
              java.util.List.of(new AutocraftTemplate.Ingredient(codec.describe(raw),1)),codec.describe(dust),dust.getCount());
'''+s[b:]
s=s.replace("if(single&&material!=null&&dev.obsidiannetwork.refinery.V179OreRefineryBE.hasSmeltingResult(refineryLevel,material))\n                  out=new ItemStack(material.dust().get(),2);","if(single)out=dev.obsidiannetwork.refinery.V179OreRefineryBE.refineryResult(refineryLevel,raw);")
p.write_text(s)
p=J/"compat/jei/V179RefineryJeiPlugin.java";s=p.read_text().replace("  r.addRecipes(TYPE,rows);","  rows.add(new Row(List.of(new ItemStack(net.minecraft.world.item.Items.COBBLESTONE)),new ItemStack(net.minecraft.world.item.Items.GRAVEL)));\n  rows.add(new Row(List.of(new ItemStack(net.minecraft.world.item.Items.GRAVEL)),new ItemStack(net.minecraft.world.item.Items.SAND)));\n  r.addRecipes(TYPE,rows);").replace("r.addCraftingStation(TYPE,ObsidianNetwork.V179_ORE_REFINERY.get());","r.addCraftingStation(TYPE,ObsidianNetwork.V179_ORE_REFINERY.get());\n  r.addCraftingStation(mezz.jei.api.constants.RecipeTypes.SMELTING,ObsidianNetwork.V179_ELECTRIC_FURNACE.get());");p.write_text(s)
# Lava generator uses a fixed 50 mB transactional input-only tank and a bounded FE buffer.
java("refinery/V179LavaGeneratorBE.java",r'''package dev.obsidiannetwork.refinery;
import dev.obsidiannetwork.registry.ModBlockEntities;
import net.minecraft.core.*;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.*;
import net.minecraft.world.level.material.Fluids;
import net.neoforged.neoforge.transfer.ResourceHandler;
import net.neoforged.neoforge.transfer.fluid.FluidResource;
import net.neoforged.neoforge.transfer.energy.EnergyHandler;
import net.neoforged.neoforge.transfer.transaction.*;
import net.neoforged.neoforge.capabilities.Capabilities;
public final class V179LavaGeneratorBE extends BlockEntity{
 public static final int CAPACITY=50, RATE=1000, FE_CAPACITY=50000;
 private int lava,fe,cursor,spent;private long lastTick=Long.MIN_VALUE;
 private static final Direction[] SIDES=Direction.values();
 public V179LavaGeneratorBE(BlockPos p,BlockState s){super(ModBlockEntities.V179_LAVA_GENERATOR.get(),p,s);}
 private final SnapshotJournal<Integer> tankJournal=new SnapshotJournal<>(){
  @Override protected Integer createSnapshot(){return lava;}
  @Override protected void revertToSnapshot(Integer v){lava=v;}
  @Override protected void onRootCommit(Integer v){if(v!=lava)setChanged();}
 };
 private final SnapshotJournal<int[]> energyJournal=new SnapshotJournal<>(){
  @Override protected int[] createSnapshot(){return new int[]{fe,spent};}
  @Override protected void revertToSnapshot(int[] v){fe=v[0];spent=v[1];}
  @Override protected void onRootCommit(int[] v){if(v[0]!=fe)setChanged();}
 };
 private final ResourceHandler<FluidResource> tank=new ResourceHandler<>(){
  private FluidResource fuel(){return FluidResource.of(Fluids.LAVA);}
  @Override public int size(){return 1;}
  @Override public FluidResource getResource(int i){java.util.Objects.checkIndex(i,1);return lava==0?FluidResource.EMPTY:fuel();}
  @Override public long getAmountAsLong(int i){java.util.Objects.checkIndex(i,1);return lava;}
  @Override public boolean isValid(int i,FluidResource r){java.util.Objects.checkIndex(i,1);return fuel().equals(r);}
  @Override public long getCapacityAsLong(int i,FluidResource r){return r.isEmpty()||isValid(i,r)?CAPACITY:0;}
  @Override public int insert(int i,FluidResource r,int n,TransactionContext tx){
   if(n<=0||!isValid(i,r))return 0;int accepted=Math.min(n,CAPACITY-lava);
   if(accepted>0){tankJournal.updateSnapshots(tx);lava+=accepted;}return accepted;
  }
  @Override public int extract(int i,FluidResource r,int n,TransactionContext tx){return 0;}
 };
 private void refreshBudget(){if(level!=null&&lastTick!=level.getGameTime()){lastTick=level.getGameTime();spent=0;}}
 private final EnergyHandler power=new EnergyHandler(){
  @Override public long getAmountAsLong(){return fe;}
  @Override public long getCapacityAsLong(){return FE_CAPACITY;}
  @Override public int insert(int n,TransactionContext tx){return 0;}
  @Override public int extract(int n,TransactionContext tx){
   refreshBudget();int accepted=Math.max(0,Math.min(n,Math.min(fe,RATE-spent)));
   if(accepted>0){energyJournal.updateSnapshots(tx);fe-=accepted;spent+=accepted;}return accepted;
  }
 };
 public ResourceHandler<FluidResource> tank(){return tank;}
 public EnergyHandler power(){return power;}
 public String status(){return "Lava Generator | "+lava+"/50 mB | "+fe+"/50000 FE | 1000 FE/t";}
 public static void tick(Level level,BlockPos p,BlockState s,V179LavaGeneratorBE be){
  if(!(level instanceof ServerLevel w))return;
  be.refreshBudget();
  if(be.lava>0&&be.fe<=FE_CAPACITY-RATE){be.lava--;be.fe+=RATE;be.setChanged();}
  if(be.fe==0||be.spent>=RATE)return;
  int start=be.cursor;be.cursor=(start+1)%6;
  for(int i=0;i<6&&be.spent<RATE&&be.fe>0;i++){
   Direction d=SIDES[(start+i)%6];BlockPos n=p.relative(d);
   if(!w.hasChunkAt(n))continue;var sink=w.getCapability(Capabilities.Energy.BLOCK,n,d.getOpposite());
   if(sink==null||sink==be.power)continue;
   try(Transaction tx=Transaction.openRoot()){
    int amount=sink.insert(Math.min(be.fe,RATE-be.spent),tx);
    if(amount>0&&be.power.extract(amount,tx)==amount)tx.commit();
   }
  }
 }
 @Override protected void saveAdditional(ValueOutput out){super.saveAdditional(out);out.putInt("lavaMb",lava);out.putInt("storedFe",fe);}
 @Override protected void loadAdditional(ValueInput in){super.loadAdditional(in);lava=Math.max(0,Math.min(CAPACITY,in.getIntOr("lavaMb",0)));fe=Math.max(0,Math.min(FE_CAPACITY,in.getIntOr("storedFe",0)));}
}
''')
p=J/block;s=p.read_text()
# copy facing and access control, but independent block entity and status overlay
s=s.replace("V179OreRefineryBlock","V179LavaGeneratorBlock").replace("V179OreRefineryBE","V179LavaGeneratorBE").replace("V179_ORE_REFINERY","V179_LAVA_GENERATOR")
a=s.index("  if(p.isShiftKeyDown())");b=s.index("  return InteractionResult.SUCCESS;",a)
s=s[:a]+'  sp.sendOverlayMessage(Component.literal(be.status()));\n'+s[b:];java("refinery/V179LavaGeneratorBlock.java",s)
edit("refinery/V179OreRefineryCapabilities.java","  e.registerBlockEntity(Capabilities.Energy.BLOCK,ModBlockEntities.V179_ORE_REFINERY.get(),(be,side)->be.energy());","  e.registerBlockEntity(Capabilities.Energy.BLOCK,ModBlockEntities.V179_LAVA_GENERATOR.get(),(be,side)->be.power());\n  e.registerBlockEntity(Capabilities.Fluid.BLOCK,ModBlockEntities.V179_LAVA_GENERATOR.get(),(be,side)->be.tank());\n  e.registerBlockEntity(Capabilities.Energy.BLOCK,ModBlockEntities.V179_ORE_REFINERY.get(),(be,side)->be.energy());")
# All new machine fronts share the existing housing. No dust or world glass change.
for name in ("ore_refinery","electric_furnace","lava_generator"):
 put(A/"blockstates"/(name+".json"),{"variants":{"facing="+d:dict({"model":"obsidiannetwork:block/"+name},**({"y":y} if y else {})) for d,y in (("north",0),("east",90),("south",180),("west",270))}})
 if name=="ore_refinery":continue
 model=read(A/"models/block/ore_refinery.json")
 model["textures"]["front"]="obsidiannetwork:block/"+name+"_front"
 put(A/"models/block"/(name+".json"),model)
 im=Image.open(A/"textures/block/ore_refinery_front.png").convert("RGBA");d=ImageDraw.Draw(im)
 d.rectangle((6,6,25,25),fill=(20,21,30),outline=(99,100,115))
 d.rectangle((8,8,23,21),fill=(91,32,18),outline=(195,109,42))
 for y in range(10,21):
  for x in range(9,23):
   v=(x*13+y*17)%5
   d.point((x,y),fill=((235,82+v*28,15+v*14) if name=="lava_generator" or y>14 else (95+v*25,39+v*12,19)))
 d.rectangle((8,23,23,24),fill=(242,160,49))
 im.save(A/"textures/block"/(name+"_front.png"))
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:block/"+name}})
 put(D/"loot_table/blocks"/(name+".json"),{"type":"minecraft:block","pools":[{"rolls":1,"entries":[{"type":"minecraft:item","name":"obsidiannetwork:"+name}]}]})
 put(D/"recipe"/(name+".json"),{"type":"minecraft:crafting_shaped","pattern":["IRI","CFC","IRI"],"key":{"I":"minecraft:iron_block","R":"minecraft:redstone_block","C":"minecraft:copper_block","F":"minecraft:furnace" if name=="electric_furnace" else "minecraft:lava_bucket"},"result":{"id":"obsidiannetwork:"+name,"count":1}})
tag=R/"data/minecraft/tags/block/mineable/pickaxe.json";data=read(tag);data["values"]+=["obsidiannetwork:electric_furnace","obsidiannetwork:lava_generator"];put(tag,data)
for name,model in {"solid_fuel_generator":"solid_fuel_generator","storage_drive":"storage_drive_0","network_controller":"network_controller","crafting_terminal":"crafting_terminal","autocrafter":"autocrafter","template_creator":"template_creator","template_manager":"template_manager"}.items():
 assert (A/"models/block"/(model+".json")).exists(),model
 put(A/"models/item"/(name+".json"),{"parent":"obsidiannetwork:block/"+model})
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
for name in ("powerbank_glass","reactor_glass"):
 model=read(A/"models/block"/(name+".json"))
 for k,v in model["textures"].items():
  src=v["sprite"] if isinstance(v,dict) else v
  if not src.startswith("obsidiannetwork:"):continue
  original=A/"textures"/(src.split(":")[1]+".png")
  im=Image.open(original).convert("RGBA")
  im.putdata([(max(30,int(r*.7)),max(95,int(g*.8)),max(185,b),max(110,a)) for r,g,b,a in im.getdata()])
  dest="item/"+name+"_"+k;im.save(A/"textures"/(dest+".png"))
  model["textures"][k]={"sprite":"obsidiannetwork:"+dest,"force_translucent":True} if isinstance(v,dict) else "obsidiannetwork:"+dest
 put(A/"models/item"/(name+".json"),model);put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
# Reactor fuel variants: same controller fuel/port contract and original single ID.
anchor="   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY ="
for kind,n in (("dual",2),("quad",4)):
 field="V179_"+kind.upper()+"_ROD";name=kind+"_uranium_rod"
 edit("ObsidianNetwork.java",anchor,f'''   public static final DeferredItem<net.minecraft.world.item.Item> {field} =
     ITEMS.registerSimpleItem("{name}",props->props.stacksTo(64));
'''+anchor)
 edit("ObsidianNetwork.java","            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());","            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());\n            output.accept((ItemLike)"+field+".get());")
 put(D/"recipe"/(name+".json"),{"type":"minecraft:crafting_shapeless","ingredients":["obsidiannetwork:uranium_rod"]*n,"result":{"id":"obsidiannetwork:"+name,"count":1}})
 source=Image.open(A/"textures/item/uranium_rod.png").convert("RGBA")
 im=Image.new("RGBA",(32,32));rod=source.crop(source.getbbox());rod.thumbnail((20,20),Image.Resampling.NEAREST)
 for x,y in ([(0,8),(9,0)] if n==2 else [(0,10),(5,6),(10,2),(14,0)]):
  im.alpha_composite(rod,(x,y))
 im.save(A/"textures/item"/(name+".png"))
 put(A/"models/item"/(name+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+name}})
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");d=read(p);d.update({"item.obsidiannetwork.uranium_rod":"Single Uranium Fuel Rod","item.obsidiannetwork.dual_uranium_rod":"Dual Uranium Fuel Rod","item.obsidiannetwork.quad_uranium_rod":"Quad Uranium Fuel Rod","block.obsidiannetwork.electric_furnace":"Electric Furnace","block.obsidiannetwork.lava_generator":"Lava Generator"});put(p,d)
p=J/"reactor/ReactorControllerBlockEntity.java";s=p.read_text()
s=s.replace("be.rod.is(ObsidianNetwork.URANIUM_ROD.get())","fuelMultiplier(be.rod)>0")
s=s.replace("s.is(ObsidianNetwork.URANIUM_ROD.get())","fuelMultiplier(s)>0")
needle="   be.rod.shrink(1);";assert needle in s
s=s.replace(needle,"   int multiplier=fuelMultiplier(be.rod);\n"+needle,1)
s,n=re.subn(r"be\.fuelTicks\s*=\s*([0-9_]+);",r"be.fuelTicks=\1*multiplier;",s,count=1);assert n==1
a=s.index(" public static void tick(")
s=s[:a]+''' public static int fuelMultiplier(ItemStack s){
  return s.is(ObsidianNetwork.URANIUM_ROD.get())?1:s.is(ObsidianNetwork.V179_DUAL_ROD.get())?2:s.is(ObsidianNetwork.V179_QUAD_ROD.get())?4:0;
 }
'''+s[a:];p.write_text(s)
p=J/"reactor/ReactorMenu.java";s=p.read_text();s=s.replace("s.is(ObsidianNetwork.URANIUM_ROD.get())","ReactorControllerBlockEntity.fuelMultiplier(s)>0");p.write_text(s)
print("V179_V2_PARALLEL_FURNACE_LAVA_RODS_ITEM_MODELS_APPLIED")
