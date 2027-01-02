#!/usr/bin/env python3
"""Independent 16-program crafting machine and read-only network stock display."""
import os,json,re,copy
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def edit(rel,old,new):
 p=J/rel;s=p.read_text("utf8");assert s.count(old)==1,(rel,old,s.count(old));p.write_text(s.replace(old,new,1),"utf8")
def add(rel,s):
 p=J/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),rel;p.write_text(s,"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
def read(p):return json.loads(p.read_text("utf8"))
for name,cls in (("standalone_autocrafter","StandaloneCrafter"),("storage_monitor","StorageMonitor")):
 field="V179_"+name.upper()
 anchor="   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY ="
 edit("ObsidianNetwork.java",anchor,f'''   public static final DeferredBlock<dev.obsidiannetwork.standalone.{cls}Block> {field} =
     BLOCKS.registerBlock("{name}",dev.obsidiannetwork.standalone.{cls}Block::new,
       p -> p.mapColor(MapColor.METAL).strength(4.0F,12.0F).requiresCorrectToolForDrops());
   public static final DeferredItem<BlockItem> {field}_ITEM =
     ITEMS.registerSimpleBlockItem("{name}",{field});
'''+anchor)
 tab="            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());"
 edit("ObsidianNetwork.java",tab,tab+"\n            output.accept((ItemLike)"+field+"_ITEM.get());")
 anchor="   // V174_REACTOR_CONTROLLER_BE: only the controller owns runtime fuel/FE."
 edit("registry/ModBlockEntities.java",anchor,f'''   public static final DeferredHolder<BlockEntityType<?>,BlockEntityType<dev.obsidiannetwork.standalone.{cls}BE>> {field} =
     TYPES.register("{name}",()->new BlockEntityType(
       dev.obsidiannetwork.standalone.{cls}BE::new,new Block[]{{(Block)ObsidianNetwork.{field}.get()}}));
'''+anchor)
 # Both use the established horizontal machine block, stripped of furnace-only state.
 s=(J/"refinery/V179OreRefineryBlock.java").read_text("utf8")
 s=s.replace("package dev.obsidiannetwork.refinery;","package dev.obsidiannetwork.standalone;").replace("V179OreRefineryBlock",cls+"Block").replace("V179OreRefineryBE",cls+"BE").replace("ModBlockEntities.V179_ORE_REFINERY","ModBlockEntities."+field)
 s=s.replace(".setValue(BlockStateProperties.LIT,false)","").replace("b.add(FACING,BlockStateProperties.LIT)","b.add(FACING)")
 start=s.index("  if(p.isShiftKeyDown())");end=s.index("  return InteractionResult.SUCCESS;",start)
 action='''  sp.openMenu(new SimpleMenuProvider((id,inv,user)->new StandaloneCrafterMenu(id,inv,be),Component.literal("Standalone Autocrafter")));
''' if name=="standalone_autocrafter" else '''  if(p.isShiftKeyDown()&&p.getMainHandItem().isEmpty())be.program(ItemStack.EMPTY);
  else if(!p.getMainHandItem().isEmpty())be.program(p.getMainHandItem());
  else sp.sendOverlayMessage(Component.literal(be.status()));
'''
 s=s[:start]+action+s[end:];add("standalone/"+cls+"Block.java",s)
 # Static opaque 32px texture and matching directional block/item models.
 model=read(A/"models/block/ore_refinery.json")
 model["textures"]["front"]="obsidiannetwork:block/"+name+"_front"
 model["textures"]["top"]="obsidiannetwork:block/"+name+"_top"
 put(A/"models/block"/(name+".json"),model)
 variants={"facing="+f:dict({"model":"obsidiannetwork:block/"+name},**({"y":y} if y else {})) for f,y in (("north",0),("east",90),("south",180),("west",270))}
 put(A/"blockstates"/(name+".json"),{"variants":variants})
 item=read(A/"models/item/ore_refinery.json");item["parent"]="obsidiannetwork:block/"+name
 put(A/"models/item"/(name+".json"),item);put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
 for face in ("front","top"):
  im=Image.open(A/"textures/block"/("ore_refinery_"+face+".png")).convert("RGBA");d=ImageDraw.Draw(im)
  d.rectangle((5,5,26,26),fill=(12,24,36),outline=(113,140,159))
  d.rectangle((7,7,24,24),outline=(45,94,112))
  if name=="standalone_autocrafter" and face=="top":
   for yy in range(3):
    for xx in range(3):
     x=8+xx*6;y=8+yy*6;d.rectangle((x,y,x+4,y+4),fill=(31,80,104),outline=(105,220,232));d.point((x+1,y+1),fill=(192,251,255))
  elif name=="standalone_autocrafter":
   for yy in range(3):
    for xx in range(3):
     x=9+xx*4;y=9+yy*4;d.rectangle((x,y,x+2,y+2),fill=(121,225,239))
   d.line((9,23,22,23),fill=(105,220,232),width=2);d.rectangle((21,9,23,14),fill=(171,116,230))
  else:
   d.rectangle((8,8,23,23),fill=(7,15,24),outline=(92,201,217))
   if face=="top":d.line((10,16,21,16),fill=(95,201,217),width=2);d.line((16,10,16,21),fill=(95,201,217),width=2)
  im.save(A/"textures/block"/(name+"_"+face+".png"))
 put(D/"loot_table/blocks"/(name+".json"),{"type":"minecraft:block","pools":[{"rolls":1,"entries":[{"type":"minecraft:item","name":"obsidiannetwork:"+name}]}]})
 put(D/"recipe"/(name+".json"),{"type":"minecraft:crafting_shaped","pattern":["IRI","CXC","IRI"],"key":{"I":"minecraft:iron_block","R":"minecraft:redstone_block","C":"minecraft:copper_block","X":"minecraft:crafting_table" if name=="standalone_autocrafter" else "minecraft:glass"},"result":{"id":"obsidiannetwork:"+name,"count":1}})
 tag=R/"data/minecraft/tags/block/mineable/pickaxe.json";v=read(tag);v["values"].append("obsidiannetwork:"+name);put(tag,v)
 for loc in ("en_us","de_de"):
  p=A/"lang"/(loc+".json");v=read(p);v["block.obsidiannetwork."+name]="Standalone Autocrafter" if name=="standalone_autocrafter" else "Storage Monitor";put(p,v)
p=J/"registry/ModMenus.java";s=p.read_text("utf8");anchor=re.search(r"(?m)^\s*public static final (?:net\.neoforged\.neoforge\.registries\.)?DeferredHolder<",s);assert anchor
s=s[:anchor.start()]+'''
   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.inventory.MenuType<?>,net.minecraft.world.inventory.MenuType<dev.obsidiannetwork.standalone.StandaloneCrafterMenu>> V179_STANDALONE_AUTOCRAFTER =
    TYPES.register("standalone_autocrafter",()->new net.minecraft.world.inventory.MenuType<>(
     dev.obsidiannetwork.standalone.StandaloneCrafterMenu::new,net.minecraft.world.flag.FeatureFlags.DEFAULT_FLAGS));
'''+s[anchor.start():];p.write_text(s,"utf8")
add("standalone/StandaloneCrafterBE.java",r'''package dev.obsidiannetwork.standalone;
import dev.obsidiannetwork.claims.V178Claims;
import dev.obsidiannetwork.registry.ModBlockEntities;
import dev.obsidiannetwork.refinery.V179RefineryMaterials;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Container;
import net.minecraft.world.Containers;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.*;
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
import net.neoforged.neoforge.transfer.transaction.*;
import java.util.*;

public final class StandaloneCrafterBE extends BlockEntity implements Container {
 public static final int INPUT=18,OUTPUT=9,SPEED=27,SIZE=28,CAPACITY=500000;
 private final ItemStack[] stacks=new ItemStack[SIZE],locks=new ItemStack[INPUT];
 private final ItemStack[][] programs=new ItemStack[16][9];
 private final boolean[] enabled=new boolean[16],locked=new boolean[INPUT];
 private final int[] modes=new int[16];
 private int energy,redstone,cursor,revision;
 private long nextWork;
 private final ResourceHandler<ItemResource> items;
 private final SnapshotJournal<Integer> feJournal=new SnapshotJournal<>(){
  protected Integer createSnapshot(){return energy;}
  protected void revertToSnapshot(Integer old){energy=old;}
  protected void onRootCommit(Integer old){if(old!=energy){if(old<200&&energy>=200)nextWork=0;setChanged();}}
 };
 private final EnergyHandler energyPort=new EnergyHandler(){
  public long getAmountAsLong(){return energy;}
  public long getCapacityAsLong(){return CAPACITY;}
  public int insert(int n,TransactionContext tx){int a=Math.max(0,Math.min(n,CAPACITY-energy));if(a>0){feJournal.updateSnapshots(tx);energy+=a;}return a;}
  public int extract(int n,TransactionContext tx){return 0;}
 };
 private final class Port extends ItemStackResourceHandler{
  final int i;Port(int i){this.i=i;}
  protected ItemStack getStack(){return stacks[i];}
  protected void setStack(ItemStack s){stacks[i]=s;}
  protected void onRootCommit(ItemStack old){changed();}
  protected boolean isValid(ItemResource r){return !r.isEmpty()&&(i>=INPUT||canPlaceItem(i,r.toStack(1)));}
  public int insert(int slot,ItemResource r,int n,TransactionContext tx){return i<INPUT?super.insert(slot,r,n,tx):0;}
  public int extract(int slot,ItemResource r,int n,TransactionContext tx){return i>=INPUT?super.extract(slot,r,n,tx):0;}
 }
 public StandaloneCrafterBE(BlockPos p,BlockState s){
  super(ModBlockEntities.V179_STANDALONE_AUTOCRAFTER.get(),p,s);
  Arrays.fill(stacks,ItemStack.EMPTY);Arrays.fill(locks,ItemStack.EMPTY);
  for(ItemStack[] row:programs)Arrays.fill(row,ItemStack.EMPTY);
  Port[] ports=new Port[SPEED];for(int i=0;i<SPEED;i++)ports[i]=new Port(i);
  items=new CombinedResourceHandler<ItemResource>(ports);
 }
 public ResourceHandler<ItemResource> items(){return items;}
 public EnergyHandler energy(){return energyPort;}
 public int energyStored(){return energy;}
 public int redstone(){return redstone;}
 public int revision(){return revision;}
 public int mode(int r){return modes[r];}
 public boolean enabled(int r){return enabled[r];}
 public boolean locked(int i){return locked[i];}
 public ItemStack ghost(int r,int i){return programs[r][i];}
 private void changed(){nextWork=0;setChanged();}
 private void configChanged(){revision++;changed();}
 public void program(int r,int i,ItemStack s){programs[r][i]=s.isEmpty()?ItemStack.EMPTY:s.copyWithCount(1);configChanged();}
 public void toggle(int r){enabled[r]=!enabled[r];configChanged();}
 public void cycleMode(int r){modes[r]=(modes[r]+1)%3;configChanged();}
 public void cycleRedstone(){redstone=(redstone+1)%3;configChanged();}
 public void toggleLock(int i){locked[i]=!locked[i];locks[i]=locked[i]&&!stacks[i].isEmpty()?stacks[i].copyWithCount(1):ItemStack.EMPTY;configChanged();}
 private boolean allowed(int i,ItemStack s){return !locked[i]||(!locks[i].isEmpty()&&ItemStack.isSameItemSameComponents(locks[i],s));}
 public ItemStack preview(ServerLevel w,int r){
  var in=CraftingInput.of(3,3,Arrays.asList(programs[r]));
  if(in.isEmpty())return ItemStack.EMPTY;
  return w.getServer().getRecipeManager().getRecipeFor(RecipeType.CRAFTING,in,w).map(h->h.value().assemble(in)).orElse(ItemStack.EMPTY);
 }
 private boolean insertCopy(ItemStack[] plan,ItemStack source,int from,int to){
  if(source.isEmpty())return true;
  int remaining=source.getCount();
  for(int pass=0;pass<2;pass++)for(int i=from;i<to&&remaining>0;i++){
   if(i<INPUT&&!allowed(i,source))continue;
   ItemStack old=plan[i];
   if(pass==0&&(old.isEmpty()||!ItemStack.isSameItemSameComponents(old,source)))continue;
   if(pass==1&&!old.isEmpty())continue;
   int n=Math.min(remaining,source.getMaxStackSize()-(old.isEmpty()?0:old.getCount()));
   if(n>0){plan[i]=source.copyWithCount((old.isEmpty()?0:old.getCount())+n);remaining-=n;}
  }
  return remaining==0;
 }
 private boolean craft(ServerLevel w,int r,int cost){
  if(!enabled[r])return false;
  boolean programmed=false;for(ItemStack wanted:programs[r])if(!wanted.isEmpty()){programmed=true;break;}
  if(!programmed)return false;
  // Copy-on-plan: no world inventory or energy is modified on failed input/output/remainder checks.
  ItemStack[] plan=new ItemStack[SIZE];for(int i=0;i<SIZE;i++)plan[i]=stacks[i].copy();
  List<ItemStack> grid=new ArrayList<>(9);
  for(ItemStack wanted:programs[r]){
   if(wanted.isEmpty()){grid.add(ItemStack.EMPTY);continue;}
   int found=-1;
   for(int i=0;i<INPUT;i++)if(!plan[i].isEmpty()&&ItemStack.isSameItemSameComponents(plan[i],wanted)){found=i;break;}
   if(found<0)return false;
   grid.add(plan[found].copyWithCount(1));plan[found].shrink(1);
   if(plan[found].isEmpty())plan[found]=ItemStack.EMPTY;
  }
  var in=CraftingInput.of(3,3,grid);if(in.isEmpty())return false;
  var holder=w.getServer().getRecipeManager().getRecipeFor(RecipeType.CRAFTING,in,w);
  if(holder.isEmpty())return false;
  var recipe=holder.get().value();ItemStack result=recipe.assemble(in);
  if(result.isEmpty())return false;
  // Remainders are returned once; if any cannot fit, roll back the entire plan.
  for(ItemStack rest:recipe.getRemainingItems(in))if(!insertCopy(plan,rest,0,INPUT))return false;
  // External = output; Internal = input; Both = internal then external, all-or-nothing.
  if(modes[r]==0){if(!insertCopy(plan,result,INPUT,SPEED))return false;}
  else if(modes[r]==1){if(!insertCopy(plan,result,0,INPUT))return false;}
  else {ItemStack[] trial=plan.clone();if(insertCopy(trial,result,0,INPUT))plan=trial;else if(!insertCopy(plan,result,INPUT,SPEED))return false;}
  System.arraycopy(plan,0,stacks,0,SIZE);energy-=cost;setChanged();return true;
 }
 public static void tick(Level l,BlockPos p,BlockState state,StandaloneCrafterBE be){
  if(!(l instanceof ServerLevel w)||w.getGameTime()<be.nextWork)return;
  int speed=V179RefineryMaterials.speed(be.stacks[SPEED])?Math.min(16,be.stacks[SPEED].getCount()):0;
  int cost=200+25*speed;
  if(be.energy<cost||be.redstone!=0&&w.hasNeighborSignal(p)!=(be.redstone==1)){be.nextWork=w.getGameTime()+10;return;}
  boolean any=false;for(int i=0;i<INPUT;i++)if(!be.stacks[i].isEmpty()){any=true;break;}
  if(!any){be.nextWork=w.getGameTime()+20;return;}
  // One craft per scheduling step; round-robin fairness, idle backoff.
  for(int j=0;j<16;j++){int r=(be.cursor+j)%16;if(be.craft(w,r,cost)){be.cursor=(r+1)%16;be.nextWork=w.getGameTime()+Math.max(1,20/(1+speed));return;}}
  be.nextWork=w.getGameTime()+20;
 }
 @Override protected void saveAdditional(ValueOutput out){
  super.saveAdditional(out);out.putInt("energy",energy);out.putInt("redstone",redstone);
  for(int i=0;i<SIZE;i++)if(!stacks[i].isEmpty())out.store("slot"+i,ItemStack.CODEC,stacks[i]);
  for(int i=0;i<INPUT;i++){out.putBoolean("lock"+i,locked[i]);if(!locks[i].isEmpty())out.store("lockItem"+i,ItemStack.CODEC,locks[i]);}
  for(int r=0;r<16;r++){out.putBoolean("enabled"+r,enabled[r]);out.putInt("mode"+r,modes[r]);for(int i=0;i<9;i++)if(!programs[r][i].isEmpty())out.store("recipe"+r+"_"+i,ItemStack.CODEC,programs[r][i]);}
 }
 @Override protected void loadAdditional(ValueInput in){
  super.loadAdditional(in);energy=Math.max(0,Math.min(CAPACITY,in.getIntOr("energy",0)));redstone=Math.max(0,Math.min(2,in.getIntOr("redstone",0)));
  for(int i=0;i<SIZE;i++)stacks[i]=in.read("slot"+i,ItemStack.CODEC).orElse(ItemStack.EMPTY);
  for(int i=0;i<INPUT;i++){locked[i]=in.getBooleanOr("lock"+i,false);locks[i]=in.read("lockItem"+i,ItemStack.CODEC).orElse(ItemStack.EMPTY);}
  for(int r=0;r<16;r++){enabled[r]=in.getBooleanOr("enabled"+r,false);modes[r]=Math.max(0,Math.min(2,in.getIntOr("mode"+r,0)));for(int i=0;i<9;i++)programs[r][i]=in.read("recipe"+r+"_"+i,ItemStack.CODEC).orElse(ItemStack.EMPTY);}
  revision++;nextWork=0;
 }
 @Override public void preRemoveSideEffects(BlockPos p,BlockState s){
  if(level instanceof ServerLevel w)for(int i=0;i<SIZE;i++)if(!stacks[i].isEmpty()){Containers.dropItemStack(w,p.getX()+.5,p.getY()+.5,p.getZ()+.5,stacks[i]);stacks[i]=ItemStack.EMPTY;}
  super.preRemoveSideEffects(p,s);
 }
 public int getContainerSize(){return SIZE;}
 public boolean isEmpty(){for(ItemStack s:stacks)if(!s.isEmpty())return false;return true;}
 public ItemStack getItem(int i){return stacks[i];}
 public ItemStack removeItem(int i,int n){if(n<=0)return ItemStack.EMPTY;ItemStack result=stacks[i].split(n);if(!result.isEmpty())changed();return result;}
 public ItemStack removeItemNoUpdate(int i){ItemStack s=stacks[i];stacks[i]=ItemStack.EMPTY;changed();return s;}
 public void setItem(int i,ItemStack s){stacks[i]=s.copy();changed();}
 public boolean canPlaceItem(int i,ItemStack s){return i<INPUT?allowed(i,s):i==SPEED&&V179RefineryMaterials.speed(s);}
 public boolean stillValid(Player p){return !isRemoved()&&level instanceof ServerLevel w&&w.getBlockEntity(worldPosition)==this&&p.distanceToSqr(worldPosition.getX()+.5,worldPosition.getY()+.5,worldPosition.getZ()+.5)<=64&&V178Claims.mayModify(w,worldPosition,p.getUUID());}
 public void clearContent(){Arrays.fill(stacks,ItemStack.EMPTY);changed();}
 public void inventoryChanged(){changed();}
}
''')
add("standalone/StandaloneCrafterMenu.java",r'''package dev.obsidiannetwork.standalone;
import dev.obsidiannetwork.registry.ModMenus;
import dev.obsidiannetwork.refinery.V179RefineryMaterials;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.inventory.*;
import net.minecraft.world.item.ItemStack;
public final class StandaloneCrafterMenu extends AbstractContainerMenu {
 private final StandaloneCrafterBE be;
 private final SimpleContainer ghost=new SimpleContainer(10);
 private final ContainerData data;
 private int selected=0,lastRevision=-1,lastSelected=-1;
 public StandaloneCrafterMenu(int id,Inventory inv){this(id,inv,null);}
 public StandaloneCrafterMenu(int id,Inventory inv,StandaloneCrafterBE machine){
  super(ModMenus.V179_STANDALONE_AUTOCRAFTER.get(),id);be=machine;
  Container c=be==null?new SimpleContainer(28):be;
  data=be==null?new SimpleContainerData(9):new ContainerData(){
   public int get(int i){return switch(i){case 0->selected;case 1->be.enabled(selected)?1:0;case 2->be.mode(selected);case 3->be.redstone();case 4->be.energyStored()&65535;case 5->be.energyStored()>>>16;case 6->{int mask=0;for(int j=0;j<16;j++)if(be.locked(j))mask|=1<<j;yield mask;}case 7->(be.locked(16)?1:0)|(be.locked(17)?2:0);case 8->{int mask=0;for(int j=0;j<16;j++)if(be.enabled(j))mask|=1<<j;yield mask;}default->0;};}
   public void set(int i,int v){}public int getCount(){return 9;}
  };
  for(int i=0;i<28;i++){final int k=i;int x=i==27?222:8+(i%9)*18;int y=i==27?109:i<18?99+(i/9)*30:159;
   addSlot(new Slot(c,i,x,y){
    public boolean mayPlace(ItemStack s){return k<18?(be==null||be.canPlaceItem(k,s)):k==27&&V179RefineryMaterials.speed(s);}
    public int getMaxStackSize(){return 64;}
    public int getMaxStackSize(ItemStack stack){return Math.min(64,stack.getMaxStackSize());}
    public void setChanged(){super.setChanged();if(be!=null)be.inventoryChanged();}
   });
  }
  for(int i=0;i<10;i++)addSlot(new Slot(ghost,i,i==9?118:8+(i%3)*18,i==9?57:39+(i/3)*18){public boolean mayPlace(ItemStack s){return false;}public boolean mayPickup(Player p){return false;}});
  for(int r=0;r<3;r++)for(int col=0;col<9;col++)addSlot(new Slot(inv,col+r*9+9,8+col*18,190+r*18));
  for(int col=0;col<9;col++)addSlot(new Slot(inv,col,8+col*18,248));
  addDataSlots(data);
 }
 public int value(int i){return data.get(i);}
 private void refresh(){
  if(be==null||lastRevision==be.revision()&&lastSelected==selected)return;
  lastRevision=be.revision();lastSelected=selected;
  for(int i=0;i<9;i++)ghost.setItem(i,be.ghost(selected,i).copy());
  if(be.getLevel() instanceof ServerLevel w)ghost.setItem(9,be.preview(w,selected));
 }
 @Override public void broadcastChanges(){refresh();super.broadcastChanges();}
 @Override public boolean stillValid(Player p){return be==null||be.stillValid(p);}
 @Override public boolean clickMenuButton(Player p,int id){
  if(be==null||!stillValid(p))return false;
  if(id>=0&&id<16)selected=id;
  else if(id==16)be.toggle(selected);
  else if(id==17)be.cycleMode(selected);
  else if(id==18)be.cycleRedstone();
  else if(id>=32&&id<50)be.toggleLock(id-32);
  else if(id==50){for(int i=0;i<9;i++)be.program(selected,i,ItemStack.EMPTY);}
  else return false;
  refresh();broadcastChanges();return true;
 }
 @Override public void clicked(int i,int button,ContainerInput action,Player p){
  if(i>=28&&i<38){
   if(be!=null&&stillValid(p)&&i<37&&action==ContainerInput.PICKUP){be.program(selected,i-28,button==1?ItemStack.EMPTY:getCarried());refresh();broadcastChanges();}
   return;
  }
  if(stillValid(p))super.clicked(i,button,action,p);
 }
 @Override public boolean canDragTo(Slot s){return s.container!=ghost&&super.canDragTo(s);}
 @Override public boolean canTakeItemForPickAll(ItemStack s,Slot slot){return slot.container!=ghost&&super.canTakeItemForPickAll(s,slot);}
 @Override public ItemStack quickMoveStack(Player p,int i){
  if(!stillValid(p)||i<0||i>=slots.size()||i>=28&&i<38)return ItemStack.EMPTY;
  Slot s=slots.get(i);if(!s.hasItem()||!s.mayPickup(p))return ItemStack.EMPTY;
  ItemStack live=s.getItem(),old=live.copy();
  if(i<28){if(!moveItemStackTo(live,38,slots.size(),true))return ItemStack.EMPTY;}
  else if(V179RefineryMaterials.speed(live)){if(!moveItemStackTo(live,27,28,false))return ItemStack.EMPTY;}
  else if(!moveItemStackTo(live,0,18,false))return ItemStack.EMPTY;
  if(live.isEmpty())s.set(ItemStack.EMPTY);else s.setChanged();
  if(old.getCount()==live.getCount())return ItemStack.EMPTY;
  s.onTake(p,live);if(be!=null)be.inventoryChanged();return old;
 }
}
''')
add("client/StandaloneCrafterScreen.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.standalone.StandaloneCrafterMenu;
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
public final class StandaloneCrafterScreen extends AbstractContainerScreen<StandaloneCrafterMenu>{
 private final Button[] recipe=new Button[16],lock=new Button[18];
 private Button active,mode,redstone;
 public StandaloneCrafterScreen(StandaloneCrafterMenu m,Inventory i,Component t){super(m,i,t,248,270);inventoryLabelY=179;}
 @SubscribeEvent public static void screens(RegisterMenuScreensEvent e){e.register(ModMenus.V179_STANDALONE_AUTOCRAFTER.get(),StandaloneCrafterScreen::new);}
 private Button button(String text,int id,int x,int y,int w,int h){return addRenderableWidget(Button.builder(Component.literal(text),b->{if(minecraft!=null&&minecraft.gameMode!=null)minecraft.gameMode.handleInventoryButtonClick(menu.containerId,id);}).bounds(leftPos+x,topPos+y,w,h).build());}
 @Override protected void init(){
  super.init();
  for(int i=0;i<16;i++)recipe[i]=button(""+(i+1),i,8+i%8*29,17+i/8*11,27,11);
  active=button("Off",16,145,40,97,15);mode=button("External",17,145,56,97,15);redstone=button("Ignore",18,145,72,97,15);button("Clear",50,72,76,64,14);
  for(int i=0;i<18;i++)lock[i]=button("-",32+i,8+i%9*18,116+i/9*30,16,11);
 }
 @Override protected void containerTick(){
  super.containerTick();
  for(int i=0;i<16;i++){String label=(menu.value(8)&(1<<i))!=0?"+":"";recipe[i].setMessage(Component.literal(label+(i+1)+(menu.value(0)==i?"*":"")));}
  for(int i=0;i<18;i++)lock[i].setMessage(Component.literal((menu.value(i<16?6:7)&(1<<(i%16)))!=0?"L":"-"));
  active.setMessage(Component.literal(menu.value(1)==1?"Enabled":"Disabled"));
  mode.setMessage(Component.literal(switch(menu.value(2)){case 1->"Internal";case 2->"Both";default->"External";}));
  redstone.setMessage(Component.literal(switch(menu.value(3)){case 1->"Redstone High";case 2->"Redstone Low";default->"Redstone Ignore";}));
 }
 private static void slot(GuiGraphicsExtractor g,int x,int y){g.fill(x-1,y-1,x+17,y+17,0xff526776);g.fill(x,y,x+16,y+16,0xff0b1a26);}
 @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float delta){
  int x=leftPos,y=topPos;g.fill(x-1,y-1,x+249,y+271,0xff596d82);g.fill(x,y,x+248,y+270,0xff172735);
  for(int i=0;i<28;i++)slot(g,x+(i==27?222:8+i%9*18),y+(i==27?109:i<18?99+i/9*30:159));
  for(int i=0;i<10;i++)slot(g,x+(i==9?118:8+i%3*18),y+(i==9?57:39+i/3*18));
  for(int i=0;i<36;i++)slot(g,x+8+i%9*18,y+(i<27?190+i/9*18:248));
  int e=(menu.value(4)&65535)|((menu.value(5)&65535)<<16);g.fill(x+180,y+140,x+242,y+145,0xff08141f);g.fill(x+180,y+140,x+180+(int)(62L*e/500000),y+145,0xffaf77e6);
 }
 @Override protected void extractLabels(GuiGraphicsExtractor g,int mx,int my){
  g.text(font,title,8,5,0xff79dce9);g.text(font,"->",91,58,0xff79dce9);g.text(font,"Input / locks",8,90,0xffe0e6ee);g.text(font,"Speed",207,99,0xffe0e6ee);g.text(font,"Output",8,150,0xffe0e6ee);g.text(font,"FE",180,130,0xffe0e6ee);g.text(font,playerInventoryTitle,8,179,0xffe0e6ee);
 }
}
''')
add("standalone/StorageMonitorBE.java",r'''package dev.obsidiannetwork.standalone;
import dev.obsidiannetwork.registry.ModBlockEntities;
import dev.obsidiannetwork.core.NetworkRuntime;
import dev.obsidiannetwork.core.ItemKey;
import dev.obsidiannetwork.network.NetworkSignalRelayBridge;
import dev.obsidiannetwork.network.WorldTopologyBridge;
import dev.obsidiannetwork.platform.MinecraftItemStackCodec;
import net.minecraft.core.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.*;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.*;
public final class StorageMonitorBE extends BlockEntity{
 private ItemStack sample=ItemStack.EMPTY;private ItemKey key;private long amount;private boolean online;private long next;
 public StorageMonitorBE(BlockPos p,BlockState s){super(ModBlockEntities.V179_STORAGE_MONITOR.get(),p,s);}
 public ItemStack sample(){return sample;}
 public long amount(){return amount;}
 public boolean online(){return online;}
 public String status(){return sample.isEmpty()?"Hold an item and right-click to configure":sample.getHoverName().getString()+": "+(online?Long.toString(amount):"Offline");}
 public void program(ItemStack s){sample=s.isEmpty()?ItemStack.EMPTY:s.copyWithCount(1);key=null;next=0;amount=0;online=false;setChanged();if(level instanceof ServerLevel w)w.sendBlockUpdated(worldPosition,getBlockState(),getBlockState(),3);}
 public static void tick(Level l,BlockPos p,BlockState state,StorageMonitorBE be){
  if(!(l instanceof ServerLevel w)||be.sample.isEmpty()||w.getGameTime()<be.next)return;
  be.next=w.getGameTime()+20;
  NetworkRuntime chosen=null;boolean conflict=false;
  for(Direction d:Direction.values()){
   BlockPos n=p.relative(d);if(!w.hasChunkAt(n)||!NetworkSignalRelayBridge.networkWire(w,n))continue;
   var runtime=WorldTopologyBridge.runtimeForAccessory(w,n);
   if(runtime==null||!runtime.powered())continue;
   if(chosen!=null&&chosen!=runtime){conflict=true;break;}chosen=runtime;
  }
  long count=0;boolean active=chosen!=null&&!conflict;
  if(active)try{
   if(be.key==null)be.key=new MinecraftItemStackCodec(w.registryAccess()).describe(be.sample).key();
   count=Math.max(0L,chosen.storage().index().amount(be.key));
  }catch(RuntimeException invalid){active=false;}
  if(count!=be.amount||active!=be.online){be.amount=count;be.online=active;w.sendBlockUpdated(p,state,state,3);}
 }
 @Override protected void saveAdditional(ValueOutput out){super.saveAdditional(out);if(!sample.isEmpty())out.store("sample",ItemStack.CODEC,sample);out.putLong("amount",amount);out.putBoolean("online",online);}
 @Override protected void loadAdditional(ValueInput in){super.loadAdditional(in);sample=in.read("sample",ItemStack.CODEC).orElse(ItemStack.EMPTY);amount=Math.max(0L,in.getLongOr("amount",0));online=in.getBooleanOr("online",false);key=null;next=0;}
 @Override public CompoundTag getUpdateTag(HolderLookup.Provider lookup){return saveWithoutMetadata(lookup);}
 @Override public Packet<ClientGamePacketListener> getUpdatePacket(){return ClientboundBlockEntityDataPacket.create(this);}
}
''')
add("client/StorageMonitorRenderer.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.standalone.StorageMonitorBE;
import dev.obsidiannetwork.standalone.StorageMonitorBlock;
import dev.obsidiannetwork.registry.ModBlockEntities;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.blockentity.*;
import net.minecraft.client.renderer.blockentity.state.BlockEntityRenderState;
import net.minecraft.client.renderer.feature.ModelFeatureRenderer;
import net.minecraft.client.renderer.item.*;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class StorageMonitorRenderer implements BlockEntityRenderer<StorageMonitorBE,StorageMonitorRenderer.State>{
 public static final class State extends BlockEntityRenderState{
  final ItemStackRenderState item=new ItemStackRenderState();Direction facing=Direction.NORTH;FormattedCharSequence text=FormattedCharSequence.EMPTY;int width;boolean configured;
 }
 private final ItemModelResolver resolver;
 public StorageMonitorRenderer(BlockEntityRendererProvider.Context c){resolver=c.itemModelResolver();}
 @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers e){e.registerBlockEntityRenderer(ModBlockEntities.V179_STORAGE_MONITOR.get(),StorageMonitorRenderer::new);}
 public State createRenderState(){return new State();}
 public void extractRenderState(StorageMonitorBE be,State s,float partial,Vec3 camera,ModelFeatureRenderer.CrumblingOverlay overlay){
  BlockEntityRenderer.super.extractRenderState(be,s,partial,camera,overlay);
  s.facing=be.getBlockState().getValue(StorageMonitorBlock.FACING);s.configured=!be.sample().isEmpty();
  resolver.updateForTopItem(s.item,be.sample(),ItemDisplayContext.FIXED,be.getLevel(),null,0);
  String text=!s.configured?"SET ITEM":!be.online()?"OFFLINE":Long.toString(be.amount());
  s.text=Component.literal(text).getVisualOrderText();s.width=Minecraft.getInstance().font.width(s.text);
 }
 public void submit(State s,PoseStack pose,SubmitNodeCollector nodes,CameraRenderState camera){
  pose.pushPose();pose.translate(.5,.5,.5);
  float rot=switch(s.facing){case NORTH->180;case EAST->90;case WEST->-90;default->0;};
  pose.mulPose(Axis.YP.rotationDegrees(rot));pose.translate(0,0,.501);
  if(s.configured){pose.pushPose();pose.translate(0,.10,.015);pose.scale(.32f,.32f,.32f);s.item.submit(pose,nodes,15728880,OverlayTexture.NO_OVERLAY,0);pose.popPose();}
  pose.translate(0,-.20,.016);float scale=Math.min(.012f,.72f/Math.max(1,s.width));pose.scale(scale,-scale,scale);
  nodes.submitText(pose,-s.width/2f,0,s.text,false,Font.DisplayMode.NORMAL,15728880,0xffc4f7ff,0,0);pose.popPose();
 }
}
''')
# Native cable capabilities, independent of the network crafter.
edit("refinery/V179OreRefineryCapabilities.java","  e.registerBlockEntity(Capabilities.Energy.BLOCK,ModBlockEntities.V179_ORE_REFINERY.get(),(be,side)->be.energy());",
'''  e.registerBlockEntity(Capabilities.Energy.BLOCK,ModBlockEntities.V179_STANDALONE_AUTOCRAFTER.get(),(be,side)->be.energy());
  e.registerBlockEntity(Capabilities.Item.BLOCK,ModBlockEntities.V179_STANDALONE_AUTOCRAFTER.get(),(be,side)->be.items());
  e.registerBlockEntity(Capabilities.Energy.BLOCK,ModBlockEntities.V179_ORE_REFINERY.get(),(be,side)->be.energy());''')
print("V179_STANDALONE_CRAFTER_STORAGE_MONITOR_SOURCE_PASS")

# V179 v6: original static food and machine art refresh. No runtime changes.
T=A/"textures/item"; B=A/"textures/block"
def replace_sprite(path, im, size, transparent):
 old=Image.open(path).convert("RGBA")
 assert im.size==old.size==size, path
 assert im.getchannel("A").getextrema()==((0,255) if transparent else (255,255)),path
 assert im.tobytes()!=old.tobytes(),path
 im.save(path)

# Use the exact granular silhouette and shading of the refined-dust family,
# with a warm ancient-debris palette instead of the iron palette.
ref=Image.open(T/"refined_iron_dust.png").convert("RGBA")
assert ref.size==(16,16)
values=[(r*299+g*587+b*114)//1000 for r,g,b,a in ref.getdata() if a]
low,high=min(values),max(values)
assert high>low
im=Image.new("RGBA",ref.size)
for y in range(16):
 for x in range(16):
  r,g,b,a=ref.getpixel((x,y))
  if a:
   v=((r*299+g*587+b*114)//1000-low)/(high-low)
   im.putpixel((x,y),(round(62+125*v),round(38+91*v),round(34+79*v),a))
assert im.getchannel("A").tobytes()==ref.getchannel("A").tobytes()
replace_sprite(T/"debris_dust.png",im,(16,16),True)

def food(name, outline, crust, top, highlight, detail):
 im=Image.new("RGBA",(16,16)); d=ImageDraw.Draw(im)
 for points,color in (outline,crust,top,highlight):
  d.polygon(points,fill=color)
 detail(d)
 replace_sprite(T/(name+".png"),im,(16,16),True)

# Rustic bread: rounded silhouette, toasted lower crust and three score cuts.
def bread_details(d):
 for x,y in ((5,7),(8,5),(11,3)):
  d.line([(x,y),(x+1,y+1),(x+1,y+2)],fill="#8c4922",width=1)
  d.line([(x+1,y),(x+2,y+1)],fill="#ffe0a0",width=1)
 for p,c in [((4,9),"#f8ca71"),((7,8),"#eeb55c"),((9,7),"#f6d184"),((11,6),"#cf8539"),((5,12),"#b1672e"),((3,11),"#da9248")]:d.point(p,fill=c)
food("baked_bread",
 ([(1,9),(3,6),(6,4),(10,1),(13,2),(15,5),(14,8),(11,11),(7,14),(3,14),(1,12)],"#542916"),
 ([(2,9),(4,6),(7,4),(10,2),(13,3),(14,5),(13,8),(10,11),(7,13),(3,13),(2,12)],"#a95a25"),
 ([(2,9),(4,6),(7,4),(10,2),(13,3),(13,6),(10,9),(6,11),(3,11)],"#d99040"),
 ([(3,8),(6,5),(10,3),(12,3),(12,5),(9,8),(5,10),(3,10)],"#f5bd69"),bread_details)

# Steak: an irregular thick cut with marbling, seared edge and grill marks.
def steak_details(d):
 for line in ([(5,5),(8,7),(9,8)],[(3,7),(6,9),(7,10)],[(8,3),(11,5),(12,6)]):
  d.line(line,fill="#73311f",width=1)
 for p,c in [((6,5),"#ed9a60"),((7,6),"#d67b48"),((9,4),"#f0aa73"),((10,8),"#e39a60"),((5,10),"#bd6137"),((11,7),"#f2b880")]:d.point(p,fill=c)
 d.line([(3,11),(5,12),(8,12),(11,10),(13,8)],fill="#e2a56c",width=1)
food("grilled_steak",
 ([(1,7),(3,4),(6,2),(11,1),(14,3),(15,6),(13,10),(10,13),(5,14),(2,13),(0,10)],"#452019"),
 ([(2,7),(4,4),(7,3),(11,2),(13,4),(14,6),(12,10),(9,12),(5,13),(2,12),(1,10)],"#92472c"),
 ([(2,7),(4,4),(7,3),(11,2),(13,4),(13,6),(11,9),(8,11),(4,11),(2,10)],"#bd693e"),
 ([(4,5),(7,4),(10,3),(12,4),(12,6),(9,9),(5,10),(3,8)],"#d88550"),steak_details)

# Potato: recognizable split baked potato with golden crumb and crisp skin.
def potato_details(d):
 d.line([(5,5),(6,6),(8,6),(9,8),(11,8)],fill="#995124",width=1)
 d.line([(6,5),(8,5),(10,7),(12,7)],fill="#ffe3a1",width=1)
 for p,c in [((4,7),"#ffe5a7"),((7,8),"#fbd384"),((10,5),"#f3c36b"),((3,10),"#c18035"),((11,10),"#9f5827"),((6,12),"#b86b2b"),((9,11),"#df963d")]:d.point(p,fill=c)
food("crispy_potato",
 ([(2,5),(5,2),(10,1),(13,3),(15,6),(14,10),(11,13),(7,15),(3,13),(1,10),(0,8)],"#60351e"),
 ([(2,6),(5,3),(10,2),(12,3),(14,6),(13,10),(10,12),(7,14),(3,12),(1,9)],"#b16b2c"),
 ([(3,6),(5,4),(10,3),(12,4),(13,6),(12,9),(10,11),(6,12),(3,10),(2,8)],"#e1a044"),
 ([(4,6),(6,4),(10,4),(12,6),(11,8),(8,10),(5,10),(3,8)],"#f7ca75"),potato_details)

# Monitor: one uninterrupted, dark glass surface inside the existing recessed
# machine casing. Keep center and bottom clear for the actual item/count renderer.
path=B/"storage_monitor_front.png"; im=Image.open(path).convert("RGBA");d=ImageDraw.Draw(im)
d.rectangle((4,4,27,27),fill="#111c2b")
d.rectangle((4,4,27,27),outline="#425c70")
d.rectangle((5,5,26,26),fill="#08121d")
for y in range(6,26):
 v=24-(y-6)//3
 d.line((6,y,25,y),fill=(8,v,29+(v-20)))
d.line((6,6,25,6),fill="#537e91")
d.line((6,7,11,7),fill="#233e50")
d.line((6,8,8,8),fill="#1d3244")
d.point((25,25),fill="#74d6e2")
replace_sprite(path,im,(32,32),False)

# Standalone crafting machine: machined worktop with nine distinct sockets;
# front carries an inset control interface and a recessed output bay.
path=B/"standalone_autocrafter_top.png";im=Image.open(path).convert("RGBA");d=ImageDraw.Draw(im)
d.rectangle((4,4,27,27),fill="#192332",outline="#7b6ca0")
d.rectangle((5,5,26,26),fill="#101b28",outline="#3d6176")
for yy in range(3):
 for xx in range(3):
  x=7+xx*6;y=7+yy*6
  d.rectangle((x,y,x+4,y+4),fill="#253e50",outline="#658caa")
  d.line((x+1,y+1,x+3,y+1),fill="#a1dfeb")
  d.line((x+1,y+3,x+3,y+3),fill="#142737")
  d.point((x+2,y+2),fill="#46657e")
d.line((7,25,23,25),fill="#59bed0")
replace_sprite(path,im,(32,32),False)

path=B/"standalone_autocrafter_front.png";im=Image.open(path).convert("RGBA");d=ImageDraw.Draw(im)
d.rectangle((4,4,27,27),fill="#182331",outline="#697b9b")
d.rectangle((5,5,26,18),fill="#0a1825",outline="#435f77")
for yy in range(3):
 for xx in range(3):
  x=7+xx*4;y=6+yy*4
  d.rectangle((x,y,x+2,y+2),fill="#35697e",outline="#83d0dd")
d.line((19,11,21,11),fill="#a5e5ec")
d.line((20,10,22,11,20,12),fill="#a5e5ec")
d.rectangle((23,9,25,13),fill="#7563a2",outline="#b8a2e1")
d.rectangle((6,20,25,25),fill="#111927",outline="#576c82")
d.line((8,21,23,21),fill="#6e8198")
d.line((8,24,23,24),fill="#243b50")
d.point((24,16),fill="#7ad8e2")
replace_sprite(path,im,(32,32),False)
print("V179_V6_STATIC_DUST_FOOD_MONITOR_CRAFTER_TEXTURES_PASS")
