#!/usr/bin/env python3
"""Dedicated XP-only physical Drive cells; no second storage index or idle tick."""
import os,re,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
XP="dev.obsidiannetwork.experience.ExperienceCellItem"
def add(rel,s):
 p=J/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),rel;p.write_text(s,"utf8")
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");out=fn(s);assert out!=s,rel;p.write_text(out,"utf8")
def one(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a));return s.replace(a,b,1)
def inject(s,pattern,body):
 s,n=re.subn(pattern,lambda m:m.group(0)+body,s,count=1);assert n==1,pattern;return s
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def read(p):return json.loads(p.read_text("utf8"))
# Final hardness override after the historical Mining Builder overlays/tests.
# Preserve blast resistance, inventory removal hooks and all existing loot.
def fast_builder(s):
 pattern=r'(BLOCKS\.registerBlock\("mining_builder",[^;]*?\.strength\()4\.0F(,12\.0F\))'
 out,n=re.subn(pattern,r'\g<1>0.1F\2',s,count=1)
 assert n==1,("MINING_BUILDER_HARDNESS_ANCHOR",n)
 return out
edit("ObsidianNetwork.java",fast_builder)
# Mining Builder already has a self-drop table; verify that rather than
# replacing any machine-content or inventory drop behavior.
loot=read(D/"loot_table/blocks/mining_builder.json")
assert any(e.get("name")=="obsidiannetwork:mining_builder" for p in loot["pools"] for e in p["entries"])
# Add separate item/block/menu IDs. All saved XP is on the actual cell stack,
# never in a terminal BE, item storage index, cache or global saved-data file.
edit("ObsidianNetwork.java",lambda s:one(s,
"   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY =",
'''   public static final DeferredBlock<dev.obsidiannetwork.experience.ExperienceTerminalBlock> V179_EXPERIENCE_TERMINAL =
     BLOCKS.registerBlock("experience_terminal",dev.obsidiannetwork.experience.ExperienceTerminalBlock::new,
       p->p.mapColor(MapColor.METAL).strength(0.1F,12.0F).noOcclusion());
   public static final DeferredItem<BlockItem> V179_EXPERIENCE_TERMINAL_ITEM =
     ITEMS.registerSimpleBlockItem("experience_terminal",V179_EXPERIENCE_TERMINAL);
   public static final DeferredItem<dev.obsidiannetwork.experience.ExperienceCellItem> V179_EXPERIENCE_CELL =
     ITEMS.registerItem("experience_cell",p->new dev.obsidiannetwork.experience.ExperienceCellItem(p.stacksTo(1)));
   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY ='''))
edit("ObsidianNetwork.java",lambda s:one(s,"            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());",
"""            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());
            output.accept((ItemLike)V179_EXPERIENCE_TERMINAL_ITEM.get());
            output.accept((ItemLike)V179_EXPERIENCE_CELL.get());"""))
edit("registry/ModMenus.java",lambda s:re.sub(r"(?m)^(\s*public static final (?:net\.neoforged\.neoforge\.registries\.)?DeferredHolder<)",lambda m:'''
   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.inventory.MenuType<?>,net.minecraft.world.inventory.MenuType<dev.obsidiannetwork.experience.ExperienceTerminalMenu>> V179_EXPERIENCE_TERMINAL =
    TYPES.register("experience_terminal",()->new net.minecraft.world.inventory.MenuType<>(
     dev.obsidiannetwork.experience.ExperienceTerminalMenu::new,net.minecraft.world.flag.FeatureFlags.DEFAULT_FLAGS));
'''+m.group(1),s,count=1))
# Experience item is not a StorageCellItem or EquipmentCellItem subclass.
# Broaden only actual Drive acceptance checks, not storage serializers.
def drive(s):
 # isValid bypasses item-cell payload parsing, but still validates the XP range.
 pat=r"public boolean isValid\s*\(\s*int\s+(\w+)\s*,\s*ItemResource\s+(\w+)\s*\)\s*\{"
 m=re.search(pat,s);assert m,pat
 resource=m.group(2)
 s=s[:m.end()]+f"\n         if (!{resource}.isEmpty() && {resource}.toStack().getItem() instanceof {XP}) return {XP}.valid({resource}.toStack());"+s[m.end():]
 pat=r"public boolean insertCellAt\s*\(\s*int\s+(\w+)\s*,\s*ItemStack\s+(\w+)\s*\)\s*\{"
 m=re.search(pat,s);assert m,pat
 slot,stack=m.groups()
 s=s[:m.end()]+f'''
      if ({stack}.getItem() instanceof {XP}) {{
         if ({slot}<0||{slot}>=StorageDriveRuntime.SLOTS||!{XP}.valid({stack})||!this.cellInventory.getResource({slot}).isEmpty()) return false;
         try (var tx=net.neoforged.neoforge.transfer.transaction.Transaction.openRoot()) {{
            if (this.cellInventory.insert({slot},net.neoforged.neoforge.transfer.item.ItemResource.of({stack}.copyWithCount(1)),1,tx)!=1) return false;
            tx.commit();
         }}
         this.setChanged();
         return ItemStack.matches({stack},this.cellStack({slot}));
      }}
'''+s[m.end():]
 m=re.search(r"public boolean insertCell\s*\(\s*ItemStack\s+(\w+)\s*\)\s*\{",s);assert m
 st=m.group(1)
 s=s[:m.end()]+f"\n      if ({st}.getItem() instanceof {XP}) {{ for(int i=0;i<StorageDriveRuntime.SLOTS;i++) if(insertCellAt(i,{st})) return true; return false; }}"+s[m.end():]
 # Read/materialize is allowed to update a serialized cell payload, never
 # discard a physical stack just because its runtime store is absent.
 # Remove the old destructive assignment for ALL item types (not XP only).
 # Admission remains restricted by native isValid, insertCellAt and GUI slots.
 m=re.search(r"private void materializeSlot\s*\(\s*int\s+(\w+)\s*\)\s*\{",s);assert m
 slot=m.group(1)
 depth=1;end=m.end()
 while depth:
  assert end<len(s),"unclosed materializeSlot"
  if s[end]=="{":depth+=1
  elif s[end]=="}":depth-=1
  end+=1
 body=s[m.end():end-1]
 erase=r"this\.stacks\.set\(\s*"+re.escape(slot)+r"\s*,\s*(?:net\.minecraft\.world\.item\.)?ItemStack\.EMPTY\s*\)\s*;"
 body,n=re.subn(erase,"// No runtime store: retain the physical item. V179_DRIVE_READ_NEVER_ERASES",body)
 assert n==1,("legacy destructive materialization assignment",n)
 assert "ItemStack.EMPTY" not in body, "materialization must not clear physical slots"
 s=s[:m.end()]+body+s[end-1:]
 # Existing runtime rebuild ignores all non-item and non-equipment cell stacks.
 # Slot reconciliation of a new XP stack must leave the item runtime empty.
 m=re.search(r"private void reconcileRuntimeSlot\s*\(\s*int\s+(\w+)\s*\)\s*\{",s);assert m
 slot=m.group(1)
 s=s[:m.end()]+f'''
      if (this.cellInventory.copyToList().get({slot}).getItem() instanceof {XP}
          &&this.drive.cell({slot})==null&&this.equipmentCells[{slot}]==null) return;
'''+s[m.end():]
 # Native mutation callback invalidates every open Drive GUI snapshot, including
 # the case of a player retrieving a cell in the same tick as an XP transfer.
 s=inject(s,r"protected void onContentsChanged\s*\(\s*int\s+\w+\s*,\s*ItemStack\s+\w+\s*\)\s*\{","\n         xsxExperienceRevision++;")
 # Read lightweight inventory shells; no materialization of unrelated cells.
 m=re.search(r"public int occupiedSlots\s*\(\s*\)\s*\{",s);assert m
 s=s[:m.start()]+'''
   private long xsxExperienceRevision;
   public long xsxExperienceRevision(){return xsxExperienceRevision;}
   public java.util.List<ItemStack> xsxExperienceShells() {
      return this.cellInventory.copyToList();
   }
'''+s[m.start():]
 return s
edit("blockentity/StorageDriveBlockEntity.java",drive)
def menu(s):
 # The regular slot, client slot and shift-click paths must all accept XP.
 pattern=r"(\b\w+\.getItem\(\)\s+instanceof\s+(?:dev\.obsidiannetwork\.item\.)?StorageCellItem\s*\|\|\s*(\w+)\.getItem\(\)\s+instanceof\s+(?:dev\.obsidiannetwork\.item\.)?EquipmentCellItem)"
 s,n=re.subn(pattern,lambda m:m.group(1)+" || "+m.group(2)+".getItem() instanceof "+XP,s)
 assert n>=2,("drive slot checks",n)
 pattern=r"(!\(\s*(\w+)\.getItem\(\)\s+instanceof\s+(?:dev\.obsidiannetwork\.item\.)?StorageCellItem\s*\)\s*&&\s*!\(\s*\2\.getItem\(\)\s+instanceof\s+(?:dev\.obsidiannetwork\.item\.)?EquipmentCellItem\s*\))"
 s,n=re.subn(pattern,lambda m:m.group(1)+" && !("+m.group(2)+".getItem() instanceof "+XP+")",s)
 assert n>=1,("drive shift check",n)
 # Use the native insertion result before consuming the source on XP shift
 # clicks. Never rely on the legacy void Container.setItem for that transfer.
 m=re.search(r"public ItemStack quickMoveStack\s*\(\s*Player\s+(\w+)\s*,\s*int\s+(\w+)\s*\)\s*\{",s);assert m
 player,index=m.groups()
 s=s[:m.end()]+f'''
      if ({player} instanceof net.minecraft.server.level.ServerPlayer sp&&{index}>=CELL_SLOTS&&{index}<this.slots.size()) {{
         var source=this.slots.get({index});
         ItemStack offered=source.getItem();
         if (offered.getItem() instanceof {XP}) {{
            if (!{XP}.valid(offered)||!stillValid(sp)||
                !(sp.level().getBlockEntity(this.pos) instanceof StorageDriveBlockEntity live)||
                !dev.obsidiannetwork.claims.V178Claims.mayModify((net.minecraft.server.level.ServerLevel)sp.level(),this.pos,sp.getUUID())) return ItemStack.EMPTY;
            ItemStack exact=offered.copy();
            if (!live.insertCell(exact)) return ItemStack.EMPTY;
            source.set(ItemStack.EMPTY);
            source.setChanged();
            this.broadcastChanges();
            return exact;
         }}
      }}
'''+s[m.end():]
 # For a normal cursor insertion, commit only when the native slot accepts
 # the exact cell. Ordinary item-cell behavior is left unchanged.
 m=re.search(r"public ItemStack quickMoveStack\s*\(",s);assert m
 # Insert before the method's @Override, if present.
 start=s.rfind("@Override",0,m.start())
 if start<0 or s[start+9:m.start()].strip():start=m.start()
 s=s[:start]+f'''@Override public void clicked(int slotId,int button,net.minecraft.world.inventory.ContainerInput type,Player player) {{
      if (player instanceof net.minecraft.server.level.ServerPlayer sp&&slotId>=0&&slotId<CELL_SLOTS
          &&type==net.minecraft.world.inventory.ContainerInput.PICKUP
          &&this.getCarried().getItem() instanceof {XP}) {{
         ItemStack offered=this.getCarried();
         if ((button==0||button==1)&&{XP}.valid(offered)&&stillValid(sp)
             &&sp.level().getBlockEntity(this.pos) instanceof StorageDriveBlockEntity live
             &&dev.obsidiannetwork.claims.V178Claims.mayModify((net.minecraft.server.level.ServerLevel)sp.level(),this.pos,sp.getUUID())
             &&live.insertCellAt(slotId,offered.copy())) this.setCarried(ItemStack.EMPTY);
         this.broadcastChanges();
         return;
      }}
      super.clicked(slotId,button,type,player);
   }}

   '''+s[start:]
 s=one(s,"private long cachedTick = Long.MIN_VALUE;","private long cachedTick = Long.MIN_VALUE;\n      private long xsxSeenExperienceRevision=Long.MIN_VALUE;")
 s=one(s,"if (cachedTick != tick) {","if (cachedTick != tick || xsxSeenExperienceRevision != this.be.xsxExperienceRevision()) {\n            xsxSeenExperienceRevision=this.be.xsxExperienceRevision();")
 return s
edit("menu/DriveMenu.java",menu)
# Direct hand insertion uses the normal Drive GUI fallback for a new cell;
# avoid the legacy creative direct-insert behavior that duplicates filled cells.
# Existing Cell Terminal's buffer is not needed for XP and is unchanged.
# Extend visual cable recognition wherever the existing Cell Terminal is
# explicitly accepted (without changing its own registration/logic).
for p in J.rglob("*.java"):
 if not any(k in p.name.lower() for k in ("cable","bundle","topology","connection")):continue
 s=p.read_text("utf8")
 pattern=r"(\b[\w.]+\.is\((?:dev\.obsidiannetwork\.)?ObsidianNetwork\.V176_CELL_TERMINAL\.get\(\)\))"
 s2=re.sub(pattern,lambda m:"("+m.group(0)+" || "+m.group(0).replace("V176_CELL_TERMINAL","V179_EXPERIENCE_TERMINAL")+")",s)
 pattern=r"(\b[\w.]+\s*==\s*(?:dev\.obsidiannetwork\.)?ObsidianNetwork\.V176_CELL_TERMINAL\.get\(\))"
 s2=re.sub(pattern,lambda m:"("+m.group(0)+" || "+m.group(0).replace("V176_CELL_TERMINAL","V179_EXPERIENCE_TERMINAL")+")",s2)
 if s2!=s:p.write_text(s2,"utf8")
add("experience/ExperienceMath.java",r'''package dev.obsidiannetwork.experience;
/** Vanilla cumulative XP, exact 64-bit arithmetic. No per-level iteration. */
public final class ExperienceMath {
 private ExperienceMath(){}
 public static final long CELL_CAPACITY=4_499_837_502_220L;
 public static final long MAX_PLAYER_XP=Integer.MAX_VALUE;
 public static long pointsAt(int level){
  long l=Math.max(0,level);
  if(l<=16)return l*l+6*l;
  if(l<=31)return (5*l*l-81*l+720)/2;
  return (9*l*l-325*l+4440)/2;
 }
 public static int levelAt(long xp){
  xp=Math.max(0,Math.min(CELL_CAPACITY,xp));
  int low=0,high=1_000_000;
  while(low<high){int mid=low+(high-low+1)/2;if(pointsAt(mid)<=xp)low=mid;else high=mid-1;}
  return low;
 }
 /** Pooled XP equivalent across all connected cells; levels are nonlinear. */
 public static int networkLevelAt(long xp){
  xp=Math.max(0,xp);
  int low=0,high=200_000_000;
  while(low<high){int mid=low+(high-low+1)/2;if(pointsAt(mid)<=xp)low=mid;else high=mid-1;}
  return low;
 }
 public static int next(int level){return (int)(pointsAt(level+1)-pointsAt(level));}
 public static long transfer(long requested,long available,long free){
  return Math.max(0,Math.min(requested,Math.min(available,free)));
 }
}
''')
add("experience/ExperienceCellItem.java",r'''package dev.obsidiannetwork.experience;
import java.util.function.Consumer;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.CustomData;
import net.minecraft.world.item.component.TooltipDisplay;
/** One physical XP-only cell. No ordinary item descriptors or stored stacks. */
public final class ExperienceCellItem extends Item {
 public static final long CAPACITY=ExperienceMath.CELL_CAPACITY;
 private static final String KEY="xsx_experience_points";
 public ExperienceCellItem(Properties p){super(p);}
 public static long points(ItemStack stack){
  CustomData d=stack.get(DataComponents.CUSTOM_DATA);
  return d==null?0:d.copyTag().getLongOr(KEY,0L);
 }
 public static boolean valid(ItemStack stack){
  if(!(stack.getItem() instanceof ExperienceCellItem)||stack.getCount()!=1)return false;
  long n=points(stack);return n>=0&&n<=CAPACITY;
 }
 public static ItemStack withPoints(ItemStack stack,long amount){
  if(!valid(stack)||amount<0||amount>CAPACITY)throw new IllegalArgumentException("Invalid Experience Cell");
  ItemStack copy=stack.copyWithCount(1);
  CustomData d=copy.get(DataComponents.CUSTOM_DATA);
  CompoundTag tag=d==null?new CompoundTag():d.copyTag();
  tag.putLong(KEY,amount);
  copy.set(DataComponents.CUSTOM_DATA,CustomData.of(tag));return copy;
 }
 @Override public void appendHoverText(ItemStack s,TooltipContext context,TooltipDisplay display,Consumer<Component> text,TooltipFlag flag){
  if(!valid(s)){text.accept(Component.literal("Invalid Experience Cell"));return;}
  long points=points(s);
  int levels=ExperienceMath.levelAt(points);
  text.accept(Component.literal("Stored: "+String.format(java.util.Locale.ROOT,"%,d",levels)+" levels"));
  text.accept(Component.literal("Exact XP: "+String.format(java.util.Locale.ROOT,"%,d",points)));
  text.accept(Component.literal("Capacity: 1,000,000 levels"));
  text.accept(Component.literal(String.format(java.util.Locale.ROOT,"Used: %.4f%%",100.0*points/CAPACITY)));
 }
}
''')
add("experience/ExperienceTerminalBlock.java",r'''package dev.obsidiannetwork.experience;
import com.mojang.serialization.MapCodec;
import dev.obsidiannetwork.claims.V178Claims;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.*;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.phys.BlockHitResult;
public final class ExperienceTerminalBlock extends Block {
 private static final MapCodec<ExperienceTerminalBlock> CODEC=simpleCodec(ExperienceTerminalBlock::new);
 public static final EnumProperty<Direction> FACING=BlockStateProperties.HORIZONTAL_FACING;
 public ExperienceTerminalBlock(Properties p){super(p);registerDefaultState(stateDefinition.any().setValue(FACING,Direction.NORTH));}
 @Override public MapCodec<ExperienceTerminalBlock> codec(){return CODEC;}
 @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> b){b.add(FACING);}
 @Override public BlockState getStateForPlacement(BlockPlaceContext c){return defaultBlockState().setValue(FACING,c.getHorizontalDirection().getOpposite());}
 @Override public BlockState rotate(BlockState s,Rotation r){return s.setValue(FACING,r.rotate(s.getValue(FACING)));}
 @Override public BlockState mirror(BlockState s,Mirror m){return s.rotate(m.getRotation(s.getValue(FACING)));}
 private InteractionResult open(Level l,BlockPos pos,Player p){
  if(l instanceof ServerLevel w&&p instanceof ServerPlayer sp&&!p.isSpectator()&&V178Claims.mayModify(w,pos,p.getUUID()))
   sp.openMenu(new SimpleMenuProvider((id,inv,user)->new ExperienceTerminalMenu(id,inv,w,pos),Component.literal("Network Experience Terminal")));
  return InteractionResult.SUCCESS;
 }
 @Override protected InteractionResult useWithoutItem(BlockState s,Level l,BlockPos pos,Player p,BlockHitResult hit){return open(l,pos,p);}
 @Override protected InteractionResult useItemOn(ItemStack stack,BlockState s,Level l,BlockPos pos,Player p,InteractionHand hand,BlockHitResult hit){return hand==InteractionHand.MAIN_HAND?open(l,pos,p):InteractionResult.PASS;}
}
''')
add("experience/ExperienceTerminalMenu.java",r'''package dev.obsidiannetwork.experience;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.blockentity.StorageDriveBlockEntity;
import dev.obsidiannetwork.claims.V178Claims;
import dev.obsidiannetwork.core.NetworkRuntime;
import dev.obsidiannetwork.network.WorldTopologyBridge;
import dev.obsidiannetwork.registry.ModMenus;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.inventory.*;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.transaction.Transaction;
/** Only open menus refresh; each button uses the live authoritative topology.
 *  Physical cell slot changes share one native root transaction. */
public final class ExperienceTerminalMenu extends AbstractContainerMenu {
 private final ServerLevel world;private final BlockPos pos;private final Player owner;
 private final ContainerData data=new SimpleContainerData(14);
 private long nextRefresh=Long.MIN_VALUE,lastAction=Long.MIN_VALUE;
 private record Cell(StorageDriveBlockEntity drive,int slot,ItemStack stack,long points){}
 private record View(boolean online,List<Cell> cells,long stored,long capacity){}
 public ExperienceTerminalMenu(int id,Inventory inv){this(id,inv,null,null);}
 public ExperienceTerminalMenu(int id,Inventory inv,ServerLevel w,BlockPos at){
  super(ModMenus.V179_EXPERIENCE_TERMINAL.get(),id);world=w;pos=at;owner=inv.player;addDataSlots(data);
  if(w!=null)refresh();
 }
 @Override public boolean stillValid(Player p){
  return world==null||p==owner&&p.level()==world&&!p.isSpectator()&&world.hasChunkAt(pos)
   &&world.getBlockState(pos).is(ObsidianNetwork.V179_EXPERIENCE_TERMINAL.get())
   &&p.distanceToSqr(pos.getX()+.5,pos.getY()+.5,pos.getZ()+.5)<=64
   &&V178Claims.mayModify(world,pos,p.getUUID());
 }
 private NetworkRuntime network(){
  if(world==null||!stillValid(owner))return null;
  var rt=WorldTopologyBridge.xsxCellTerminalNetwork(world,pos);
  return rt!=null&&rt.powered()?rt:null;
 }
 private View view(){
  NetworkRuntime rt=network();
  if(rt==null)return new View(false,List.of(),0,0);
  ArrayList<Cell> cells=new ArrayList<>();long stored=0,capacity=0;
  for(var drive:WorldTopologyBridge.xsxCellTerminalDrives(world,rt)){
   if(drive.isRemoved()||!V178Claims.mayModify(world,drive.getBlockPos(),owner.getUUID()))continue;
   var shells=drive.xsxExperienceShells();
   for(int slot=0;slot<shells.size();slot++){
    ItemStack s=shells.get(slot);
    if(!ExperienceCellItem.valid(s))continue;
    long amount=ExperienceCellItem.points(s);
    cells.add(new Cell(drive,slot,s,amount));stored+=amount;capacity+=ExperienceCellItem.CAPACITY;
   }
  }
  return new View(true,List.copyOf(cells),stored,capacity);
 }
 // Derive the player's real current XP from level/progress (totalExperience
 // alone is not reliable after vanilla enchanting). Respect the vanilla int cap.
 private static long playerPoints(Player p){
  int level=Math.max(0,p.experienceLevel);
  if(level>1_000_000)return ExperienceMath.CELL_CAPACITY;
  int needed=ExperienceMath.next(level);
  int partial=Math.clamp(Math.round(p.experienceProgress*needed),0,needed-1);
  return ExperienceMath.pointsAt(level)+partial;
 }
 private static void setPoints(ServerPlayer p,long points){
  int level=ExperienceMath.levelAt(points);
  int partial=(int)(points-ExperienceMath.pointsAt(level));
  p.setExperienceLevels(level);p.setExperiencePoints(partial);
  p.totalExperience=(int)Math.min(Integer.MAX_VALUE,points);
 }
 private void writeLong(int offset,long value){
  for(int i=0;i<4;i++)data.set(offset+i,(int)((value>>>(i*16))&65535));
 }
 public long readLong(int offset){
  long n=0;for(int i=0;i<4;i++)n|=((long)data.get(offset+i)&65535L)<<(i*16);return n;
 }
 public int value(int i){return data.get(i);}
 private void refresh(){
  View v=view();data.set(0,v.online()?1:0);data.set(1,Math.min(32767,owner.experienceLevel));
  writeLong(2,v.stored());writeLong(6,v.capacity());writeLong(10,playerPoints(owner));
  nextRefresh=world.getGameTime()+20;
 }
 @Override public void broadcastChanges(){
  if(world!=null&&world.getGameTime()>=nextRefresh)refresh();
  super.broadcastChanges();
 }
 @Override public boolean clickMenuButton(Player p,int id){
  if(!(p instanceof ServerPlayer sp)||world==null||!stillValid(p)||id<0||id>7)return false;
  long now=world.getGameTime();if(now==lastAction)return false;lastAction=now;
  View v=view();if(!v.online())return false;
  long player=playerPoints(p);
  // Avoid destructive conversion of players outside vanilla's representable
  // XP range (e.g. other mods granting huge levels).
  if(player>ExperienceMath.MAX_PLAYER_XP){sp.sendOverlayMessage(Component.literal("Player XP exceeds safe vanilla range."));return false;}
  boolean store=id<4;
  long requested=switch(id%4){case 0->1;case 1->10;case 2->100;default->Long.MAX_VALUE;};
  long amount=store?ExperienceMath.transfer(requested,player,v.capacity()-v.stored()):
    ExperienceMath.transfer(requested,v.stored(),ExperienceMath.MAX_PLAYER_XP-player);
  if(amount==0){refresh();super.broadcastChanges();return false;}
  // A player's representable XP fits in one cell; usually this touches only
  // one cell. The operation is all-or-nothing for the selected amount.
  long remaining=amount;
  try(var tx=Transaction.openRoot()){
   for(Cell c:v.cells()){
    if(remaining==0)break;
    long moved=Math.min(remaining,store?ExperienceCellItem.CAPACITY-c.points():c.points());
    if(moved<=0)continue;
    var drive=c.drive();var inv=drive.cellInventory();
    ItemStack actual=drive.cellStack(c.slot());
    if(!ItemStack.matches(actual,c.stack())||drive.isRemoved()||
       !V178Claims.mayModify(world,drive.getBlockPos(),p.getUUID()))return false;
    var old=ItemResource.of(actual);
    ItemStack updated=ExperienceCellItem.withPoints(actual,c.points()+(store?moved:-moved));
    if(inv.extract(c.slot(),old,1,tx)!=1||inv.insert(c.slot(),ItemResource.of(updated),1,tx)!=1)return false;
    remaining-=moved;
   }
   if(remaining!=0)return false;
   tx.commit();
  }
  setPoints(sp,store?player-amount:player+amount);
  refresh();super.broadcastChanges();return true;
 }
 @Override public ItemStack quickMoveStack(Player p,int index){return ItemStack.EMPTY;}
}
''')
add("client/ExperienceTerminalScreen.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.experience.ExperienceTerminalMenu;
import dev.obsidiannetwork.experience.ExperienceMath;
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
public final class ExperienceTerminalScreen extends AbstractContainerScreen<ExperienceTerminalMenu>{
 private final Button[] actions=new Button[8];
 private long lastStored=-1,lastCapacity=-1,lastPlayer=-1;
 private String storedLabel="Stored: 0 levels",capacityLabel="Capacity: 0 levels",playerLabel="Player: Level 0";
 public ExperienceTerminalScreen(ExperienceTerminalMenu m,Inventory i,Component t){super(m,i,t,256,174);}
 @SubscribeEvent public static void screens(RegisterMenuScreensEvent e){e.register(ModMenus.V179_EXPERIENCE_TERMINAL.get(),ExperienceTerminalScreen::new);}
 @Override protected void init(){
  super.init();String[] amounts={"1","10","100","All"};
  for(int i=0;i<8;i++){
   final int id=i;
   actions[i]=addRenderableWidget(Button.builder(Component.literal(amounts[i%4]),b->{if(minecraft!=null&&minecraft.gameMode!=null)minecraft.gameMode.handleInventoryButtonClick(menu.containerId,id);})
     .bounds(leftPos+10+i%4*59,topPos+(i<4?92:137),55,20).build());
  }
  refresh();
 }
 private void refresh(){
  long stored=menu.readLong(2),capacity=menu.readLong(6),player=menu.readLong(10);
  if(stored!=lastStored){lastStored=stored;storedLabel="Stored: "+fmt(ExperienceMath.networkLevelAt(stored))+" levels";}
  if(capacity!=lastCapacity){lastCapacity=capacity;capacityLabel="Capacity: "+fmt(ExperienceMath.networkLevelAt(capacity))+" levels";}
  if(player!=lastPlayer){lastPlayer=player;playerLabel="Player: Level "+fmt(ExperienceMath.networkLevelAt(player))+" ("+fmt(player)+" XP)";}
  for(int i=0;i<8;i++)actions[i].active=menu.value(0)==1&&(i<4?player>0&&stored<capacity:stored>0&&player<Integer.MAX_VALUE);
 }
 @Override protected void containerTick(){super.containerTick();refresh();}
 private static String fmt(long n){return String.format(java.util.Locale.ROOT,"%,d",n);}
 @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float delta){
  int x=leftPos,y=topPos;g.fill(x-1,y-1,x+257,y+175,0xff78629b);g.fill(x,y,x+256,y+174,0xff172735);
  g.fill(x+7,y+21,x+249,y+74,0xff0d1b28);g.fill(x+7,y+76,x+249,y+165,0xff101b28);
  long stored=menu.readLong(2),capacity=menu.readLong(6);
  g.fill(x+10,y+61,x+246,y+69,0xff243340);
  if(capacity>0)g.fill(x+10,y+61,x+10+(int)Math.min(236,236.0*stored/capacity),y+69,0xff75d94e);
 }
 @Override protected void extractLabels(GuiGraphicsExtractor g,int mx,int my){
  g.text(font,title,8,7,0xffd7b3ff);
  g.text(font,menu.value(0)==0?"Network offline":storedLabel,10,25,0xffa5ed85);
  g.text(font,capacityLabel,10,36,0xffc3d4e4);
  g.text(font,playerLabel,10,47,0xffc3d4e4);
  g.text(font,"Store Experience (XP)",10,80,0xffa5ed85);
  g.text(font,"Retrieve Experience (XP)",10,125,0xffa5ed85);
 }
}
''')
# Brand-matched assets: recolour storage-cell core, reuse terminal chassis.
im=Image.open(A/"textures/item/storage_cell_1m.png").convert("RGBA")
import colorsys
for y in range(im.height):
 for x in range(im.width):
  r,g,b,a=im.getpixel((x,y));h,s,v=colorsys.rgb_to_hsv(r/255,g/255,b/255)
  if a and s>.22 and v>.20:
   rr,gg,bb=colorsys.hsv_to_rgb(.29,min(1,s*.90+.12),v)
   im.putpixel((x,y),(round(rr*255),round(gg*255),round(bb*255),a))
# Existing 64px Cell design, with a compact 5x7 bitmap EXP label.
assert im.size==(64,64),im.size
glyphs={
 "E":("11111","10000","10000","11110","10000","10000","11111"),
 "X":("10001","10001","01010","00100","01010","10001","10001"),
 "P":("11110","10001","10001","11110","10000","10000","10000")}
d=ImageDraw.Draw(im)
for i,char in enumerate("EXP"):
 for y,row in enumerate(glyphs[char]):
  for x,bit in enumerate(row):
   if bit=="1":d.point((23+i*6+x,11+y),fill=(18,51,23,255))
im.save(A/"textures/item/experience_cell.png")
put(A/"models/item/experience_cell.json",{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/experience_cell"}})
put(A/"items/experience_cell.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/experience_cell"}})
model=read(A/"models/block/cell_terminal.json")
# Replace only the existing display texture, retain all baked chassis elements.
keys=[k for k,v in model["textures"].items() if "cell_terminal" in v]
assert keys,model["textures"]
source=A/"textures"/(model["textures"][keys[0]].split(":")[1]+".png")
im=Image.open(source).convert("RGBA");d=ImageDraw.Draw(im)
w,h=im.size
def xy(a,b,c,e):return (round(w*a/32),round(h*b/32),round(w*c/32),round(h*e/32))
d.rectangle(xy(6,6,25,25),fill="#10251c",outline="#567c4e")
# Pixel-art Bottle o' Enchanting: cork, glass neck, pale glass shoulders,
# luminous green/gold liquid and glint. The chassis and screen frame stay.
assert im.size==(32,32),im.size
d.rectangle((13,7,18,9),fill="#a87538",outline="#e4bf78")
d.rectangle((13,10,18,11),fill="#a8dcca")
d.polygon([(13,11),(18,11),(18,13),(22,16),(23,19),(21,23),(19,24),(12,24),(9,21),(9,17),(13,13)],fill="#38615a",outline="#b7ede6")
d.polygon([(11,17),(21,17),(22,19),(20,22),(18,23),(13,23),(11,21)],fill="#85c93c")
d.line((12,18,20,18),fill="#e0ee74",width=1)
d.point((13,15),fill="#ecfff0");d.line((11,17,11,20),fill="#dcfff3")
d.point((17,20),fill="#f2f7ad");d.point((19,21),fill="#cfed56")
d.point((21,12),fill="#b68deb");d.point((22,11),fill="#ddbbff")
im.save(A/"textures/block/experience_terminal_front.png")
for k in keys:model["textures"][k]="obsidiannetwork:block/experience_terminal_front"
put(A/"models/block/experience_terminal.json",model)
variants=read(A/"blockstates/cell_terminal.json")
for v in variants["variants"].values():
 assert isinstance(v,dict)
 v["model"]="obsidiannetwork:block/experience_terminal"
put(A/"blockstates/experience_terminal.json",variants)
# Reuse the existing Cell Terminal's display transforms. Direct block model
# lacked GUI orientation and presented the back of the terminal in inventory.
item_model=read(A/"models/item/cell_terminal.json")
item_model["parent"]="obsidiannetwork:block/experience_terminal"
put(A/"models/item/experience_terminal.json",item_model)
put(A/"items/experience_terminal.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/experience_terminal"}})
put(D/"loot_table/blocks/experience_terminal.json",{"type":"minecraft:block","pools":[{"rolls":1,"entries":[{"type":"minecraft:item","name":"obsidiannetwork:experience_terminal"}]}]})
put(D/"recipe/experience_cell.json",{"type":"minecraft:crafting_shaped","pattern":["EGE","RDR","EGE"],"key":{"E":"minecraft:emerald","G":"minecraft:glowstone_dust","R":"minecraft:redstone_block","D":"minecraft:diamond_block"},"result":{"id":"obsidiannetwork:experience_cell","count":1}})
put(D/"recipe/experience_terminal.json",{"type":"minecraft:crafting_shaped","pattern":["IRI","GEG","ICI"],"key":{"I":"minecraft:iron_ingot","R":"minecraft:redstone","G":"minecraft:glass_pane","E":"minecraft:emerald","C":"minecraft:comparator"},"result":{"id":"obsidiannetwork:experience_terminal","count":1}})
tag=R/"data/minecraft/tags/block/mineable/pickaxe.json";v=read(tag);v["values"].append("obsidiannetwork:experience_terminal");put(tag,v)
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=read(p)
 v["item.obsidiannetwork.experience_cell"]="Experience Cell"
 v["block.obsidiannetwork.experience_terminal"]="Network Experience Terminal";put(p,v)
assert "getTicker(" not in (J/"experience/ExperienceTerminalBlock.java").read_text()
# Execute pure Java math regression (no game boot, no mock XP state).
import tempfile,subprocess
with tempfile.TemporaryDirectory() as tmp:
 test=Path(tmp)/"ExperienceMathCheck.java"
 test.write_text(r'''import dev.obsidiannetwork.experience.ExperienceMath;
public class ExperienceMathCheck {
 public static void main(String[] args){
  if(ExperienceMath.pointsAt(1_000_000)!=ExperienceMath.CELL_CAPACITY)throw new AssertionError("capacity");
  int[] levels={0,1,16,17,30,31,32,100,1000,21863,999999,1000000};
  for(int level:levels){
   long xp=ExperienceMath.pointsAt(level);
   if(ExperienceMath.levelAt(xp)!=level)throw new AssertionError("roundtrip "+level);
   if(level>0&&ExperienceMath.levelAt(xp-1)!=level-1)throw new AssertionError("boundary "+level);
  }
  long combined=2*ExperienceMath.CELL_CAPACITY;
  int pooled=ExperienceMath.networkLevelAt(combined);
  if(ExperienceMath.levelAt(899_995_174L)!=14160||
     ExperienceMath.networkLevelAt(ExperienceMath.CELL_CAPACITY)!=1_000_000||
     ExperienceMath.pointsAt(pooled)>combined||ExperienceMath.pointsAt(pooled+1)<=combined||
     ExperienceMath.networkLevelAt(32768L*ExperienceMath.CELL_CAPACITY)<=1_000_000)
   throw new AssertionError("level display conversion");
  if(ExperienceMath.pointsAt(30)!=1395||ExperienceMath.transfer(100,70,10)!=10
    ||ExperienceMath.transfer(Long.MAX_VALUE,100,0)!=0
    ||ExperienceMath.transfer(Long.MAX_VALUE,50,Long.MAX_VALUE)!=50)throw new AssertionError("transfer");
  System.out.println("EXPERIENCE_MATH_64BIT_CONSERVATION_PASS");
 }
}''',"utf8")
 subprocess.run(["javac","-d",tmp,str(J/"experience/ExperienceMath.java"),str(test)],check=True)
 subprocess.run(["java","-cp",tmp,"ExperienceMathCheck"],check=True)
# Exercise the actual 16-slot DriveMenu backing Container in the existing
# live, attached 50-drive GameTest. Restore the original Cell afterwards.
p=J/"build103/Build103GameTests.java";s=p.read_text("utf8")
anchor='System.out.println("DRIVE_GUI_LOWER_EIGHT_CELL_ROUNDTRIP_V1 PASS");'
s=one(s,anchor,r'''
                  {
                     var oldCell=backing.removeItemNoUpdate(15);
                     if(oldCell.isEmpty()||first.occupiedSlots()!=15)throw new IllegalStateException("XP fixture original cell missing");
                     var rejected=new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.DIAMOND);
                     var bad=net.neoforged.neoforge.transfer.item.ItemResource.of(rejected);
                     if(backing.canPlaceItem(15,rejected)||first.cellInventory().isValid(15,bad)||
                        first.insertCellAt(15,rejected)||first.insertCell(rejected))
                        throw new IllegalStateException("Drive accepted a non-cell item");
                     backing.setItem(15,rejected);
                     try(var tx=net.neoforged.neoforge.transfer.transaction.Transaction.openRoot()){
                        if(first.cellInventory().insert(15,bad,1,tx)!=0)
                           throw new IllegalStateException("Drive automation accepted a non-cell");
                        tx.commit();
                     }
                     if(!backing.getItem(15).isEmpty()||first.occupiedSlots()!=15||rejected.getCount()!=1)
                        throw new IllegalStateException("Non-cell rejection changed the physical inventory");
                     System.out.println("V179_DRIVE_ONLY_CELLS_ADMISSION_NO_READ_ERASURE_PASS");
                     var xpCell=dev.obsidiannetwork.experience.ExperienceCellItem.withPoints(
                         new net.minecraft.world.item.ItemStack(dev.obsidiannetwork.ObsidianNetwork.V179_EXPERIENCE_CELL.get()),1234567L);
                     backing.setItem(15,xpCell);
                     if(first.occupiedSlots()!=16||first.drive().cell(15)!=null||
                         !net.minecraft.world.item.ItemStack.matches(backing.getItem(15),xpCell))
                        throw new IllegalStateException("Experience Cell disappeared during actual Drive GUI insertion");
                     for(int i=0;i<32;i++){
                        if(!net.minecraft.world.item.ItemStack.matches(first.cellStack(15),xpCell)||
                           first.cellInventory().getAmountAsLong(15)!=1)
                           throw new IllegalStateException("Experience Cell materialization destroyed physical stack");
                     }
                     first.saveWithoutMetadata(level.registryAccess());
                     if(!net.minecraft.world.item.ItemStack.matches(backing.getItem(15),xpCell))
                        throw new IllegalStateException("Experience Cell lost during Drive serialization");
                     var updated=dev.obsidiannetwork.experience.ExperienceCellItem.withPoints(xpCell,1234667L);
                     try(var tx=net.neoforged.neoforge.transfer.transaction.Transaction.openRoot()){
                        var inv=first.cellInventory();
                        if(inv.extract(15,net.neoforged.neoforge.transfer.item.ItemResource.of(xpCell),1,tx)!=1||
                           inv.insert(15,net.neoforged.neoforge.transfer.item.ItemResource.of(updated),1,tx)!=1)
                           throw new IllegalStateException("Experience Cell native transfer rejected");
                        tx.commit();
                     }
                     if(!net.minecraft.world.item.ItemStack.matches(backing.getItem(15),updated))
                        throw new IllegalStateException("Experience Cell XP or same-tick GUI revision lost");
                     var extracted=backing.removeItemNoUpdate(15);
                     if(!net.minecraft.world.item.ItemStack.matches(extracted,updated)||!backing.getItem(15).isEmpty())
                        throw new IllegalStateException("Experience Cell removal lost or duplicated contents");
                     backing.setItem(15,extracted);
                     if(!net.minecraft.world.item.ItemStack.matches(first.ejectLastCell(),updated))
                        throw new IllegalStateException("Experience Cell direct ejection lost contents");
                     backing.setItem(15,oldCell);
                     if(first.occupiedSlots()!=16||!net.minecraft.world.item.ItemStack.matches(backing.getItem(15),oldCell))
                        throw new IllegalStateException("XP test did not restore original storage cell");
                     System.out.println("V179_EXPERIENCE_REAL_DRIVE_GUI_MATERIALIZE_SAVE_TRANSFER_EJECT_PASS");
                  }
                  '''+anchor)
p.write_text(s,"utf8")
print("V179_EXPERIENCE_CELL_PHYSICAL_DRIVE_XP_ONLY_NATIVE_TERMINAL_PASS")
