#!/usr/bin/env python3
"""v21 Fill Card: use existing bounded mining, claims and transactional output."""
import os,json,re
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
# Earlier Fortune/Silk card overlay may already have opened the class.
p=J/"mining/V178MiningShapeCard.java";s=p.read_text("utf8")
s=s.replace("public final class V178MiningShapeCard","public class V178MiningShapeCard")
assert "public class V178MiningShapeCard" in s;p.write_text(s,"utf8")
p=J/"mining/V179FillCard.java"
p.write_text(r'''package dev.obsidiannetwork.mining;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.TooltipDisplay;
import dev.obsidiannetwork.item.NetworkBlueprintItem;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.player.Player;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.item.context.UseOnContext;
public final class V179FillCard extends V178MiningShapeCard {
 private static final String FILTER="xsxlabs_fill_material";
 public V179FillCard(Properties p){super(p);}
 public static Item material(ItemStack card){
  String id=NetworkBlueprintItem.read(card,FILTER);
  if(id.isBlank())return Items.DIRT; // existing cards remain compatible
  try{
   var item=BuiltInRegistries.ITEM.getOptional(Identifier.parse(id)).orElse(Items.AIR);
   return item instanceof BlockItem?item:Items.AIR;
  }catch(RuntimeException invalid){return Items.AIR;}
 }
 public static boolean validMaterial(ItemStack stack,Level world,net.minecraft.core.BlockPos pos){
  if(!(stack.getItem() instanceof BlockItem item))return false;
  BlockState state=item.getBlock().defaultBlockState();
  return !state.isAir()&&!state.hasBlockEntity()&&state.getFluidState().isEmpty()
      &&state.getDestroySpeed(world,pos)>=0
      &&state.isCollisionShapeFullBlock(world,pos)
      &&!(item.getBlock() instanceof net.minecraft.world.level.block.FallingBlock)
      &&V179FillCard.singleBlock(state);
 }
 private static boolean singleBlock(BlockState state){
  return !state.hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.DOUBLE_BLOCK_HALF)
      &&!state.hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.BED_PART);
 }
 static void setMaterial(ItemStack card,Item item){
  NetworkBlueprintItem.write(card,FILTER,BuiltInRegistries.ITEM.getKey(item).toString());
 }
 private InteractionResult openFilter(Level world,Player player,InteractionHand hand){
  if(player instanceof ServerPlayer server&&!server.isSpectator()){
   ItemStack card=server.getItemInHand(hand);
   if(card.getItem()!=this)return InteractionResult.FAIL;
   server.openMenu(new SimpleMenuProvider(
      (id,inventory,actor)->new V179FillFilterMenu(id,inventory,server,hand,card),
      Component.literal("Fill Card - Material Filter")));
  }
  return InteractionResult.SUCCESS;
 }
 @Override public InteractionResult use(Level world,Player player,InteractionHand hand){
  return player.isShiftKeyDown()?openFilter(world,player,hand):super.use(world,player,hand);
 }
 @Override public InteractionResult useOn(UseOnContext c){
  Player p=c.getPlayer();
  if(p!=null&&p.isShiftKeyDown())return openFilter(c.getLevel(),p,c.getHand());
  return super.useOn(c);
 }
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay d,Consumer<Component> text,TooltipFlag f){
  super.appendHoverText(s,c,d,text,f);
  Item selected=material(s);
  text.accept(Component.literal("Fill material: ").append(new ItemStack(selected).getHoverName()));
  text.accept(Component.literal("Fill selected blocks, fluids and air"));
  text.accept(Component.literal("Shift + Right Click to set material"));
  text.accept(Component.literal("Supply selected blocks in an adjacent inventory or via an Item Exporter"));
 }
}
''',"utf8")
# Native 9x1 menu: center slot is a server-authoritative ghost filter.
# No item ownership is transferred through the preview; clone, drag,
# shift-click and pickup-all cannot extract phantom stock.
(J/"mining/V179FillFilterMenu.java").write_text(r'''package dev.obsidiannetwork.mining;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.network.chat.Component;
public final class V179FillFilterMenu extends ChestMenu{
 private final SimpleContainer ghost;
 private final ServerPlayer owner;
 private final InteractionHand hand;
 private final ItemStack card;
 private static final int FILTER=4;
 public V179FillFilterMenu(int id,Inventory inv,ServerPlayer owner,InteractionHand hand,ItemStack card){
  this(id,inv,owner,hand,card,new SimpleContainer(9));
 }
 private V179FillFilterMenu(int id,Inventory inv,ServerPlayer owner,InteractionHand hand,ItemStack card,SimpleContainer ghost){
  super(MenuType.GENERIC_9x1,id,inv,ghost,1);
  this.ghost=ghost;this.owner=owner;this.hand=hand;this.card=card;
  refresh();
 }
 private void refresh(){
  ghost.setItem(FILTER,new ItemStack(V179FillCard.material(card)));
 }
 @Override public boolean stillValid(Player p){
  return p==owner&&p.isAlive()&&!p.isSpectator()&&p.getItemInHand(hand)==card
      &&!card.isEmpty()&&card.getItem() instanceof V179FillCard;
 }
 @Override public void clicked(int slot,int button,ContainerInput input,Player p){
  if(!stillValid(p)||input!=ContainerInput.PICKUP)return;
  if(slot==FILTER){
   ItemStack held=getCarried();
   if(held.isEmpty()){
    if(button!=1)return;
    V179FillCard.setMaterial(card,Items.DIRT);
   }else{
    if(!V179FillCard.validMaterial(held,owner.level(),owner.blockPosition())){
     owner.sendOverlayMessage(Component.literal("Choose a solid single block without stored data."));
     return;
    }
    V179FillCard.setMaterial(card,held.getItem());
   }
   owner.getInventory().setChanged();refresh();broadcastChanges();return;
  }
  if(slot>=0&&slot<9)return;
  // Do not move the very card being edited.
  if(slot>=9&&slot<slots.size()&&slots.get(slot).getItem()==card)return;
  super.clicked(slot,button,input,p);
 }
 @Override public ItemStack quickMoveStack(Player p,int slot){return ItemStack.EMPTY;}
}
''',"utf8")
def register(s):
 m=re.search(r'(?m)^[ \t]*public static final DeferredItem<[^\n;]+>\s+V178_SHAPE_CARD\s*=',s);assert m
 s=s[:m.start()]+'''   public static final DeferredItem<dev.obsidiannetwork.mining.V179FillCard> V179_FILL_CARD =
      ITEMS.registerItem("fill_card",dev.obsidiannetwork.mining.V179FillCard::new);
'''+s[m.start():]
 m=re.search(r'(?m)^([ \t]*)output\.accept\([^\n;]*V178_SHAPE_CARD\.get\(\)[^\n;]*\);',s);assert m
 return s[:m.end()]+"\n"+m.group(1)+"output.accept((ItemLike)V179_FILL_CARD.get());"+s[m.end():]
edit("ObsidianNetwork.java",register)
# Fill mode uses the same inventory transaction as the existing loot buffer.
# On failure nothing is consumed and cursor doesn't advance. Existing dirt is
# a net-zero exchange; air in fill mode is a paid placement. Never mine or place outside claims.
def builder(s):
 anchor="private static void mineTick(Level level,BlockPos at,BlockState state,V178MiningBuilderBE machine){"
 s=once(s,anchor,r'''
 private long xsxDirtRetry;
 private ItemStack xsxCachedFillCard;
 private ItemResource xsxCachedFillResource;
 private net.minecraft.world.item.Item xsxCachedFillItem=Items.DIRT;
 private boolean xsxFill(){return card.getItem() instanceof V179FillCard;}
 private void xsxRefreshFillMaterial(){
  if(xsxCachedFillCard==card)return;
  xsxCachedFillCard=card;
  xsxCachedFillItem=V179FillCard.material(card);
  xsxCachedFillResource=xsxCachedFillItem==Items.AIR?null:ItemResource.of(new ItemStack(xsxCachedFillItem));
 }
 private ItemResource xsxFillResource(){xsxRefreshFillMaterial();return xsxCachedFillResource;}
 private BlockState xsxFillBlock(){
  xsxRefreshFillMaterial();
  return xsxCachedFillItem instanceof net.minecraft.world.item.BlockItem block
      ?block.getBlock().defaultBlockState():net.minecraft.world.level.block.Blocks.AIR.defaultBlockState();
 }
 private boolean xsxReserveDirt(ServerLevel w,Transaction tx,BlockPos target){
  if(!xsxFill())return true;
  if(w.getGameTime()<xsxDirtRetry)return false;
  var dirt=xsxFillResource();
  BlockState fill=xsxFillBlock();
  if(dirt==null||fill.isAir()||!V179FillCard.validMaterial(new ItemStack(xsxCachedFillItem),w,target)
       ||!fill.canSurvive(w,target)){
   xsxDirtRetry=w.getGameTime()+20L;return false;
  }
  if(output.extract(dirt,1,tx)==1)return true;
  for(Direction side:SIDES){
   BlockPos near=worldPosition.relative(side);
   if(near.equals(target)||!w.hasChunkAt(near)||!V178Claims.mayModify(w,near,owner))continue;
   var src=w.getCapability(Capabilities.Item.BLOCK,near,side.getOpposite());
   if(src==null||src==output)continue;
   if(src.extract(dirt,1,tx)==1)return true;
  }
  xsxDirtRetry=w.getGameTime()+20L;return false;
 }
 '''+anchor)
 # Existing output is drained only on a bounded cadence. While filling, keep
 # the selected material in the buffer as supply; do not export and re-import.
 # This also permits feeding an ordinary adjacent inventory by an exporter.
 s=once(s,"if(what.isEmpty())continue;","if(what.isEmpty()||(xsxFill()&&what.equals(xsxFillResource())))continue;")
 # Air remains free to skip with ordinary cards. Fill Card uses the same
 # bounded, paid, claim-checked no-loot branch for both air and liquids.
 s=once(s,"if(current.isAir()||","if((current.isAir()&&!machine.xsxFill())||")
 s=once(s,"if(current.getBlock() instanceof net.minecraft.world.level.block.LiquidBlock){",
 "if((machine.xsxFill()&&current.isAir())||current.getBlock() instanceof net.minecraft.world.level.block.LiquidBlock){")
 # Air/liquid branch has no drops but uses the same transactional debit.
 s=once(s,"if(!world.setBlock(target,net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(),3))return;",
 r'''try(Transaction fillTx=Transaction.openRoot()){
       if(!machine.xsxReserveDirt(world,fillTx,target))return;
       if(!world.setBlock(target,(machine.xsxFill()?machine.xsxFillBlock():net.minecraft.world.level.block.Blocks.AIR.defaultBlockState()),3))return;
       fillTx.commit();
      }''')
 s=once(s,"// Supply the real tile to loot tables (important for shulker item contents).",
 r'''// Already matching material is a net-zero operation; advance.
    if(machine.xsxFill()&&current.is(machine.xsxFillBlock().getBlock())){
     ++machine.cursor;continue;
    }
    // Supply the real tile to loot tables (important for shulker item contents).''')
 s=once(s,"boolean fits=true;\n     for(ItemStack drop:drops)if(!machine.b1861Store(drop,tx))","boolean fits=machine.xsxReserveDirt(world,tx,target);\n     if(!fits)return;\n     for(ItemStack drop:drops)if(!machine.b1861Store(drop,tx))")
 s=once(s,"if(!world.destroyBlock(target,false)){","if(!(machine.xsxFill()?world.setBlock(target,machine.xsxFillBlock(),3):world.destroyBlock(target,false))){")
 # Clear retry on card replacement and show shortage without polling inventories.
 s=once(s,"card=incoming.copyWithCount(1);","xsxDirtRetry=0L;xsxCachedFillCard=null;card=incoming.copyWithCount(1);")
 m=re.search(r'(public String workState\(ServerLevel world\)\s*\{)',s)
 if m:s=s[:m.end()]+'\n  if(xsxFill()&&world.getGameTime()<xsxDirtRetry)return "WAITING FOR FILL MATERIAL";'+s[m.end():]
 return s
edit("mining/V178MiningBuilderBE.java",builder)
im=Image.open(A/"textures/item/mining_shape_card.png").convert("RGBA");w,h=im.size
d=ImageDraw.Draw(im);d.rectangle((w//4,h//3,w*3//4,h*2//3),fill="#795334",outline="#c4a36c")
d.rectangle((w//4,h//3,w*3//4,h//3+max(1,h//10)),fill="#5d9d43")
im.save(A/"textures/item/fill_card.png")
put(A/"models/item/fill_card.json",{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/fill_card"}})
put(A/"items/fill_card.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/fill_card"}})
put(D/"recipe/fill_card.json",{"type":"minecraft:crafting_shapeless","ingredients":["obsidiannetwork:mining_shape_card","minecraft:dirt","minecraft:piston"],"result":{"id":"obsidiannetwork:fill_card","count":1}})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork.fill_card"]="Fill Card";put(p,v)
print("V179_V21_FILL_CARD_TRANSACTIONAL_DIRT_SOURCE_PASS")
