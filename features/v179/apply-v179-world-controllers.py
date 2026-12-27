#!/usr/bin/env python3
"""Redstone pulse-only world controllers, no periodic ticker."""
import os,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def edit(rel,old,new):
 p=J/rel;s=p.read_text("utf8")
 assert s.count(old)==1,(rel,old,s.count(old))
 p.write_text(s.replace(old,new,1),"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
def add(rel,s):
 p=J/rel;p.parent.mkdir(parents=True,exist_ok=True)
 assert not p.exists(),rel
 p.write_text(s,"utf8")
for name,label,cls,commands,modes,ingredient in (
 ("network_weather_controller","Network Weather Controller","V179WeatherControllerBlock",["weather clear","weather rain","weather thunder"],["Clear","Rain","Thunder"],"minecraft:lightning_rod"),
 ("network_time_controller","Network Time Controller","V179TimeControllerBlock",["time set day","time set noon","time set night","time set midnight"],["Day","Noon","Night","Midnight"],"minecraft:clock"),
):
 field="V179_"+name.upper()
 anchor="   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY ="
 edit("ObsidianNetwork.java",anchor,f'''   public static final DeferredBlock<dev.obsidiannetwork.worldcontrol.{cls}> {field} =
     BLOCKS.registerBlock("{name}",dev.obsidiannetwork.worldcontrol.{cls}::new,
       p -> p.mapColor(MapColor.METAL).strength(4.0F,12.0F).requiresCorrectToolForDrops());
   public static final DeferredItem<BlockItem> {field}_ITEM =
     ITEMS.registerSimpleBlockItem("{name}",{field});
'''+anchor)
 tab="            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());"
 edit("ObsidianNetwork.java",tab,tab+"\n            output.accept((ItemLike)"+field+"_ITEM.get());")
 code=r'''package dev.obsidiannetwork.worldcontrol;
import com.mojang.serialization.MapCodec;
import dev.obsidiannetwork.claims.V178Claims;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.clock.ClockTimeMarkers;
import net.minecraft.world.clock.WorldClocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.redstone.Orientation;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.item.context.BlockPlaceContext;

/** Fixed survival-accessible world actions. No periodic ticker or command execution. */
public final class CLASS extends Block implements V179WorldControlMenu.Controller {
 private static final MapCodec<CLASS> CODEC=simpleCodec(CLASS::new);
 private static final String[] COMMANDS=COMMAND_ARRAY;
 public static final IntegerProperty MODE=IntegerProperty.create("mode",0,COMMANDS.length-1);
 public static final IntegerProperty REDSTONE=IntegerProperty.create("redstone",0,2);
 public static final BooleanProperty POWERED=BooleanProperty.create("powered");
 public CLASS(Properties props){super(props);registerDefaultState(stateDefinition.any().setValue(MODE,0).setValue(REDSTONE,0).setValue(POWERED,false).setValue(BlockStateProperties.HORIZONTAL_FACING,Direction.NORTH));}
 @Override public MapCodec<CLASS> codec(){return CODEC;}
 @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block,BlockState> builder){builder.add(MODE,REDSTONE,POWERED,BlockStateProperties.HORIZONTAL_FACING);}
 @Override public BlockState getStateForPlacement(BlockPlaceContext c){return defaultBlockState().setValue(BlockStateProperties.HORIZONTAL_FACING,c.getHorizontalDirection().getOpposite()).setValue(POWERED,c.getLevel().hasNeighborSignal(c.getClickedPos()));}
 @Override public boolean allowed(ServerLevel world,BlockPos pos,Player p){
  return p instanceof ServerPlayer sp&&!sp.isSpectator()&&sp.level()==world&&world.hasChunkAt(pos)&&world.getBlockState(pos).is(this)
   &&p.distanceToSqr(pos.getX()+0.5,pos.getY()+0.5,pos.getZ()+0.5)<=64
   &&V178Claims.mayModify(world,pos,sp.getUUID())&&world.mayInteract(sp,pos);
 }
 @Override public int value(ServerLevel world,BlockPos pos,int slot){
  if(!world.hasChunkAt(pos))return 0;
  BlockState state=world.getBlockState(pos);
  if(!state.is(this))return 0;
  return switch(slot){case 0->COMMANDS.length;case 1->state.getValue(MODE);case 2->state.getValue(REDSTONE)!=0?1:0;case 3->state.getValue(POWERED)?1:0;default->0;};
 }
 @Override public boolean action(ServerLevel world,BlockPos pos,Player p,int id){
  if(!allowed(world,pos,p))return false;
  BlockState state=world.getBlockState(pos);
  if(id<0||id>=COMMANDS.length)return false;
  // Authorized player selection configures fixed redstone actions. Sampling current
  // power prevents a GUI edit from itself firing a world-changing action.
  world.setBlock(pos,state.setValue(MODE,id).setValue(REDSTONE,1).setValue(POWERED,world.hasNeighborSignal(pos)),2);
  return true;
 }
 @Override protected void neighborChanged(BlockState state,Level level,BlockPos pos,Block neighbor,Orientation orientation,boolean moved){
  if(!(level instanceof ServerLevel world)||!world.getBlockState(pos).is(this))return;
  state=world.getBlockState(pos);
  boolean signal=world.hasNeighborSignal(pos);
  if(signal==state.getValue(POWERED))return;
  int redstone=state.getValue(REDSTONE),mode=state.getValue(MODE);
  world.setBlock(pos,state.setValue(POWERED,signal),2);
  // Only fixed native world actions are supported; no arbitrary command text.
  // Legacy armed Falling Edge configurations migrate to the same pulse rule.
  if(redstone!=0&&signal)
   applyWorldMode(world,mode);
 }
 private static void applyWorldMode(ServerLevel world,int mode){
  WORLD_ACTION
 }
 @Override protected InteractionResult useWithoutItem(BlockState state,Level level,BlockPos pos,Player player,BlockHitResult hit){
  if(level.isClientSide())return InteractionResult.SUCCESS;
  if(!(level instanceof ServerLevel world)||!(player instanceof ServerPlayer sp))return InteractionResult.PASS;
  if(!allowed(world,pos,sp)){
   sp.sendOverlayMessage(Component.literal("You cannot configure this controller here."));
   return InteractionResult.FAIL;
  }
  sp.openMenu(new SimpleMenuProvider((id,inv,p)->new V179WorldControlMenu(id,inv,world,pos,this),Component.translatable("block.obsidiannetwork.BLOCK_ID")));
  return InteractionResult.SUCCESS;
 }
 @Override protected InteractionResult useItemOn(net.minecraft.world.item.ItemStack stack,BlockState state,Level world,BlockPos pos,Player p,net.minecraft.world.InteractionHand hand,BlockHitResult hit){
  return hand==net.minecraft.world.InteractionHand.MAIN_HAND?useWithoutItem(state,world,pos,p,hit):InteractionResult.PASS;
 }
}
'''
 if name=="network_weather_controller":
  action=r'''switch(mode){
   case 0->world.getServer().setWeatherParameters(6000,0,false,false);
   case 1->world.getServer().setWeatherParameters(0,6000,true,false);
   case 2->world.getServer().setWeatherParameters(0,6000,true,true);
   default->{}
  }'''
 else:
  action=r'''var clock=world.registryAccess().lookupOrThrow(Registries.WORLD_CLOCK).getOrThrow(WorldClocks.OVERWORLD);
  switch(mode){
   case 0->world.getServer().clockManager().moveToTimeMarker(clock,ClockTimeMarkers.DAY);
   case 1->world.getServer().clockManager().moveToTimeMarker(clock,ClockTimeMarkers.NOON);
   case 2->world.getServer().clockManager().moveToTimeMarker(clock,ClockTimeMarkers.NIGHT);
   case 3->world.getServer().clockManager().moveToTimeMarker(clock,ClockTimeMarkers.MIDNIGHT);
   default->{}
  }'''
 code=code.replace("WORLD_ACTION",action)
 code=code.replace("CLASS",cls).replace("COMMAND_ARRAY","{"+",".join(json.dumps(x) for x in commands)+"}").replace("BLOCK_ID",name)
 add("worldcontrol/"+cls+".java",code)
 # Distinct industrial control terminals, static 32px face textures.
 accent="#63cce2" if name=="network_weather_controller" else "#b584ed"
 def casing():
  im=Image.new("RGBA",(32,32),"#222a36");d=ImageDraw.Draw(im)
  d.rectangle((0,0,31,31),outline="#121723")
  d.polygon([(1,1),(30,1),(27,4),(4,4),(4,27),(1,30)],fill="#738396")
  d.polygon([(30,1),(30,30),(1,30),(4,27),(27,27),(27,4)],fill="#394657")
  d.rectangle((5,5,26,26),fill="#283746",outline="#121e2a")
  for x,y in ((3,3),(28,3),(3,28),(28,28)):
   d.rectangle((x-1,y-1,x+1,y+1),fill="#1b2633")
   d.point((x,y),fill="#a7b7c4")
  return im,d
 im,d=casing()
 d.rectangle((6,7,25,24),fill="#101d2b",outline="#536d81")
 for yy in (8,12,16,20):
  d.polygon([(8,yy),(23,yy),(23,yy+2),(10,yy+2)],fill="#09121c")
  d.line((10,yy+2,23,yy+2),fill="#455b70")
 d.line((7,26,24,26),fill=accent)
 im.save(A/"textures/block"/(name+"_side.png"))
 im,d=casing();d.rectangle((7,7,24,24),fill="#172331",outline="#708398")
 d.rectangle((10,10,21,21),fill="#111927",outline="#5f708a",width=2)
 d.rectangle((12,12,19,19),fill="#0a111c",outline=accent)
 for x in (14,17):d.rectangle((x,14,x+1,17),fill="#8392a5")
 for y in (9,22):d.line((7,y,9,y),fill=accent);d.line((22,y,24,y),fill=accent)
 im.save(A/"textures/block"/(name+"_back.png"))
 im,d=casing()
 d.rectangle((7,7,24,24),fill="#192738",outline="#6c8196")
 d.polygon([(16,8),(23,12),(23,19),(16,23),(9,19),(9,12)],fill="#101b29",outline=accent)
 d.ellipse((12,12,20,20),outline="#4a647b",width=2)
 d.rectangle((15,15,17,17),fill=accent)
 im.save(A/"textures/block"/(name+"_top.png"))
 for index,mode in enumerate(modes):
  texture=name+"_"+str(index)
  im,d=casing()
  d.rectangle((5,5,26,25),fill="#101924",outline="#6d8098")
  d.line((6,6,25,6),fill=accent);d.line((6,24,25,24),fill="#384c61")
  d.rectangle((7,8,24,21),fill="#070f1d",outline="#354c63")
  # Glass gradient and faint technical grid, no animated texture.
  for yy in range(9,21):
   d.line((8,yy,23,yy),fill=(10+yy//4,20+yy//3,32+yy//2))
  for xx in (9,14,19,23):d.line((xx,9,xx,20),fill="#172c3b")
  d.line((8,14,23,14),fill="#172c3b")
  if name=="network_weather_controller":
   if index==0:
    d.ellipse((13,11,19,17),fill="#ffd36d")
    for x,y in ((16,9),(16,19),(11,14),(21,14),(12,10),(20,10),(12,18),(20,18)):d.point((x,y),fill="#ffeeb0")
   else:
    d.ellipse((10,12,16,16),fill="#a8c4d7");d.ellipse((14,10,21,16),fill="#c9dce6");d.rectangle((11,14,21,17),fill="#aec7d7")
    if index==1:
     for x in (12,16,20):d.line((x,18,x-1,20),fill="#71b9ff")
    else:d.polygon([(16,16),(20,16),(17,18),(19,18),(14,21),(15,19),(13,19)],fill="#ffdc6b")
  else:
   if index in (0,1):
    d.ellipse((11,10,19,18),fill="#e6b259",outline="#ffdc8d")
   else:
    d.ellipse((11,10,19,18),fill="#b9a6ed")
    d.ellipse((14,9,21,16),fill="#111e2e")
   d.line((9,19,22,19),fill="#60748c")
   d.rectangle((9,19,9+3*index,20),fill=accent)
  for x in (8,12,16):d.rectangle((x,23,x+1,23),fill=accent)
  d.rectangle((21,23,24,24),fill="#314b5e",outline="#81a4b6")
  d.rectangle((7,27,24,28),fill="#121a25")
  for x in range(9,24,3):d.point((x,27),fill="#5e7185")
  im.save(A/"textures/block"/(texture+".png"))
  put(A/"models/block"/(texture+".json"),{"parent":"minecraft:block/cube","textures":{"north":"obsidiannetwork:block/"+texture,"south":"obsidiannetwork:block/"+name+"_back","east":"obsidiannetwork:block/"+name+"_side","west":"obsidiannetwork:block/"+name+"_side","up":"obsidiannetwork:block/"+name+"_top","down":"obsidiannetwork:block/"+name+"_top","particle":"obsidiannetwork:block/"+name+"_side"}})
 put(A/"blockstates"/(name+".json"),{"variants":{"facing="+f+",mode="+str(i):dict({"model":"obsidiannetwork:block/"+name+"_"+str(i)},**({"y":y} if y else {})) for i in range(len(modes)) for f,y in (("north",0),("east",90),("south",180),("west",270))}})
 put(A/"models/item"/(name+".json"),{"parent":"obsidiannetwork:block/"+name+"_0"})
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
 put(D/"loot_table/blocks"/(name+".json"),{"type":"minecraft:block","pools":[{"rolls":1,"entries":[{"type":"minecraft:item","name":"obsidiannetwork:"+name}]}]})
 put(D/"recipe"/(name+".json"),{"type":"minecraft:crafting_shaped","pattern":["IRI","DXD","IRI"],"key":{"I":"minecraft:iron_block","R":"minecraft:redstone_block","D":"minecraft:diamond","X":ingredient},"result":{"id":"obsidiannetwork:"+name,"count":1}})
 tag=R/"data/minecraft/tags/block/mineable/pickaxe.json";v=json.loads(tag.read_text("utf8"));v["values"].append("obsidiannetwork:"+name);put(tag,v)
 for loc in ("en_us","de_de"):
  p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["block.obsidiannetwork."+name]=label;put(p,v)
print("V179_NO_TICK_WORLD_CONTROLLERS_PASS")

# Shared native GUI; vanilla menu protocol, no inventory or custom payload.
import re
p=J/"registry/ModMenus.java";source=p.read_text("utf8")
anchor=re.search(r"(?m)^\s*public static final (?:net\.neoforged\.neoforge\.registries\.)?DeferredHolder<",source)
assert anchor,"V179_WORLD_CONTROL_MENU_ANCHOR"
source=source[:anchor.start()]+'''
   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.inventory.MenuType<?>,net.minecraft.world.inventory.MenuType<dev.obsidiannetwork.worldcontrol.V179WorldControlMenu>> V179_WORLD_CONTROL =
    TYPES.register("world_control",()->new net.minecraft.world.inventory.MenuType<>(
     dev.obsidiannetwork.worldcontrol.V179WorldControlMenu::new,net.minecraft.world.flag.FeatureFlags.DEFAULT_FLAGS));
'''+source[anchor.start():];p.write_text(source,"utf8")
add("worldcontrol/V179WorldControlMenu.java",r'''package dev.obsidiannetwork.worldcontrol;
import dev.obsidiannetwork.registry.ModMenus;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.inventory.*;
import net.minecraft.world.item.ItemStack;
public final class V179WorldControlMenu extends AbstractContainerMenu {
 public interface Controller {
  boolean allowed(ServerLevel world,BlockPos pos,Player p);
  int value(ServerLevel world,BlockPos pos,int slot);
  boolean action(ServerLevel world,BlockPos pos,Player p,int id);
 }
 private final ServerLevel world;private final BlockPos pos;private final Controller controller;private final ContainerData data;
 public V179WorldControlMenu(int id,Inventory inv){this(id,inv,null,null,null);}
 public V179WorldControlMenu(int id,Inventory inv,ServerLevel w,BlockPos p,Controller c){
  super(ModMenus.V179_WORLD_CONTROL.get(),id);world=w;pos=p;controller=c;
  data=c==null?new SimpleContainerData(4):new ContainerData(){
   public int get(int i){return c.value(w,p,i);}
   public void set(int i,int v){}
   public int getCount(){return 4;}
  };addDataSlots(data);
 }
 public int value(int i){return data.get(i);}
 @Override public boolean stillValid(Player p){return controller==null||controller.allowed(world,pos,p);}
 @Override public boolean clickMenuButton(Player p,int id){
  if(controller==null||!stillValid(p)||!controller.action(world,pos,p,id))return false;
  broadcastChanges();return true;
 }
 @Override public ItemStack quickMoveStack(Player p,int i){return ItemStack.EMPTY;}
}
''')
add("client/V179WorldControlScreen.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.worldcontrol.V179WorldControlMenu;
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
public final class V179WorldControlScreen extends AbstractContainerScreen<V179WorldControlMenu>{
 private final Button[] modes=new Button[4];
 public V179WorldControlScreen(V179WorldControlMenu m,Inventory i,Component t){super(m,i,t,222,128);}
 @SubscribeEvent public static void screens(RegisterMenuScreensEvent e){e.register(ModMenus.V179_WORLD_CONTROL.get(),V179WorldControlScreen::new);}
 private Button button(String text,int id,int x,int y,int w,int h){return addRenderableWidget(Button.builder(Component.literal(text),b->{if(minecraft!=null&&minecraft.gameMode!=null)minecraft.gameMode.handleInventoryButtonClick(menu.containerId,id);}).bounds(leftPos+x,topPos+y,w,h).build());}
 @Override protected void init(){
  super.init();
  for(int i=0;i<4;i++)modes[i]=button("",i,10+i%2*102,32+i/2*23,98,20);
  refresh();
 }
 private void refresh(){
  int n=menu.value(0);String[] names=n==3?new String[]{"Clear","Rain","Thunder"}:new String[]{"Day","Noon","Night","Midnight"};
  for(int i=0;i<4;i++){modes[i].visible=i<n;modes[i].active=i<n&&(menu.value(2)==0||i!=menu.value(1));if(i<n)modes[i].setMessage(Component.literal((menu.value(2)!=0&&i==menu.value(1)?"> ":"")+names[i]));}
 }
 @Override protected void containerTick(){super.containerTick();refresh();}
 @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float delta){
  int x=leftPos,y=topPos;g.fill(x-1,y-1,x+223,y+129,0xff78629b);g.fill(x,y,x+222,y+128,0xff172735);
  g.fill(x+7,y+22,x+215,y+80,0xff0d1b28);g.fill(x+7,y+84,x+215,y+125,0xff101b28);
 }
 @Override protected void extractLabels(GuiGraphicsExtractor g,int mx,int my){
  g.text(font,title,8,7,0xffd7b3ff);g.text(font,"Select target",10,21,0xffc3d4e4);
  g.text(font,menu.value(2)==0?"Select target to enable":"Trigger: Redstone pulse",10,91,0xffc3d4e4);
  g.text(font,menu.value(3)==1?"Signal: High - waiting for reset":"Signal: Low - ready",10,109,menu.value(3)==1?0xffed847d:0xff9ba9b9);
 }
}
''')
print("V179_WORLD_CONTROL_GUI_REDSTONE_INDUSTRIAL_PASS")
