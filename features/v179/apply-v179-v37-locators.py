#!/usr/bin/env python3
"""Dedicated searchable biome and structure locator devices, 5s client marker."""
import os,json,copy
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork";R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def put(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def java(p,s):p=J/p;assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf8")
def edit(p,a,b):
 p=J/p;s=p.read_text("utf8");assert s.count(a)==1,(p,a,s.count(a));p.write_text(s.replace(a,b,1),"utf8")
for kind,ingredient,col in [("biome","minecraft:compass","#55df9d"),("structure","minecraft:ender_eye","#cba5ff")]:
 ident="network_"+kind+"_scanner";field="V37_"+kind.upper()+"_SCANNER"
 anchor="   public static final DeferredItem<net.minecraft.world.item.Item> V179_BAKED_BREAD ="
 edit("ObsidianNetwork.java",anchor,f'''   public static final DeferredItem<dev.obsidiannetwork.building.V37LocatorItem> {field} =
     ITEMS.registerItem("{ident}",p->new dev.obsidiannetwork.building.V37LocatorItem(p.stacksTo(1),{str(kind=="structure").lower()}));
'''+anchor)
 tab="            output.accept((ItemLike)V179_BAKED_BREAD.get());"
 edit("ObsidianNetwork.java",tab,tab+"\n            output.accept((ItemLike)"+field+".get());")
 put(D/"recipe"/(ident+".json"),{"type":"minecraft:crafting_shaped","pattern":["IRI","DXD","IGI"],"key":{"I":"minecraft:iron_ingot","R":"minecraft:redstone","D":"minecraft:diamond","X":ingredient,"G":"minecraft:glass_pane"},"result":{"id":"obsidiannetwork:"+ident,"count":1}})
 for loc in ("en_us","de_de"):
  p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork."+ident]="Network "+kind.title()+" Scanner";put(p,v)
 # Reuse copy-paster's real native 3D smartphone chassis, replacing its display.
 model=json.loads((A/"models/item/network_copy_paster.json").read_text("utf8"))
 im=Image.new("RGBA",(32,32),"#171322");dr=ImageDraw.Draw(im)
 dr.rectangle((0,0,31,31),outline="#767389");dr.rectangle((2,2,29,29),fill="#091828")
 dr.rounded_rectangle((4,6,27,25),radius=2,fill="#102c3d",outline=col)
 for radius in (4,8):
  dr.ellipse((16-radius,15-radius,16+radius,15+radius),outline=col)
 dr.line((16,15,23,9),fill="#e9f8ff",width=1);dr.rectangle((21,8,23,10),fill=col)
 dr.line((11,28,20,28),fill="#9b80c4")
 tex=A/"textures/item"/(ident+"_front.png");tex.parent.mkdir(parents=True,exist_ok=True);im.save(tex)
 model["textures"]["front"]="obsidiannetwork:item/"+ident+"_front"
 put(A/"models/item"/(ident+".json"),model);put(A/"items"/(ident+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+ident}})
java("building/V37LocatorItem.java",r'''package dev.obsidiannetwork.building;
import dev.obsidiannetwork.item.NetworkBlueprintItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
public final class V37LocatorItem extends Item{
 public final boolean structure;
 public V37LocatorItem(Properties p,boolean structure){super(p);this.structure=structure;}
 public String selected(ItemStack s){String id=NetworkBlueprintItem.read(s,"xsx_locator_target");return id.isEmpty()?(structure?"minecraft:village_plains":"minecraft:plains"):id;}
 @Override public InteractionResult use(Level level,Player p,InteractionHand hand){
  if(hand!=InteractionHand.MAIN_HAND)return InteractionResult.PASS;
  if(level.isClientSide()){
   if(p.isShiftKeyDown())dev.obsidiannetwork.client.V37LocatorClient.open(this,p.getMainHandItem());
   return InteractionResult.SUCCESS;
  }
  if(!p.isShiftKeyDown()&&p instanceof net.minecraft.server.level.ServerPlayer sp) V37LocatorNet.scan(sp,selected(p.getMainHandItem()));
  return InteractionResult.SUCCESS;
 }
}
''')
java("building/V37LocatorNet.java",r'''package dev.obsidiannetwork.building;
import dev.obsidiannetwork.item.NetworkBlueprintItem;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderSet;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.network.PacketDistributor;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V37LocatorNet{
 private static final java.util.WeakHashMap<ServerPlayer,Integer> cooldown=new java.util.WeakHashMap<>();
 private static final java.util.WeakHashMap<net.minecraft.server.MinecraftServer,Integer> global=new java.util.WeakHashMap<>();
 public record Request(String target) implements CustomPacketPayload{
  public static final Type<Request> TYPE=new Type<>(Identifier.parse("obsidiannetwork:v37_locator_request"));
  public static final StreamCodec<RegistryFriendlyByteBuf,Request> CODEC=StreamCodec.of((b,v)->b.writeUtf(v.target,128),b->new Request(b.readUtf(128)));
  @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 }
 public record Result(String target,String dimension,BlockPos pos) implements CustomPacketPayload{
  public static final Type<Result> TYPE=new Type<>(Identifier.parse("obsidiannetwork:v37_locator_result"));
  public static final StreamCodec<RegistryFriendlyByteBuf,Result> CODEC=StreamCodec.of((b,v)->{b.writeUtf(v.target,128);b.writeUtf(v.dimension,128);b.writeBlockPos(v.pos);},b->new Result(b.readUtf(128),b.readUtf(128),b.readBlockPos()));
  @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 }
 @SubscribeEvent public static void register(RegisterPayloadHandlersEvent e){
  var r=e.registrar("1");
  r.playToServer(Request.TYPE,Request.CODEC,(msg,c)->{if(c.player() instanceof ServerPlayer p)scan(p,msg.target());});
  r.playToClient(Result.TYPE,Result.CODEC,(msg,c)->dev.obsidiannetwork.client.V37LocatorClient.result(msg));
 }
 public static void scan(ServerPlayer p,String target){
  if(p.isSpectator()||!p.isAlive()||p.isRemoved()||!(p.getMainHandItem().getItem() instanceof V37LocatorItem item))return;
  if(target==null||target.length()>128)return;
  Identifier id;try{id=Identifier.parse(target);}catch(RuntimeException ex){return;}
  var w=p.level();var server=w.getServer();int now=server.getTickCount();
  Integer last=cooldown.get(p),busy=global.get(server);
  if(last!=null&&(long)now-last<200||busy!=null&&(long)now-busy<20){p.sendOverlayMessage(Component.literal("Scanner cooling down."));return;}
  cooldown.put(p,now);global.put(server,now);
  BlockPos found=null;
  try{
   if(item.structure){
    var key=ResourceKey.create(Registries.STRUCTURE,id);
    var h=w.registryAccess().lookupOrThrow(Registries.STRUCTURE).get(key).orElse(null);
    if(h==null){p.sendOverlayMessage(Component.literal("Unknown structure: "+id));return;}
    NetworkBlueprintItem.write(p.getMainHandItem(),"xsx_locator_target",id.toString());
    var result=w.getChunkSource().getGenerator().findNearestMapStructure(w,HolderSet.direct(h),p.blockPosition(),8,false);
    if(result!=null)found=result.getFirst();
   }else{
    var key=ResourceKey.create(Registries.BIOME,id);
    if(w.registryAccess().lookupOrThrow(Registries.BIOME).get(key).isEmpty()){p.sendOverlayMessage(Component.literal("Unknown biome: "+id));return;}
    NetworkBlueprintItem.write(p.getMainHandItem(),"xsx_locator_target",id.toString());
    var result=w.findClosestBiome3d(h->h.is(key),p.blockPosition(),4096,64,64);
    if(result!=null)found=result.getFirst();
   }
  }catch(RuntimeException ex){p.sendOverlayMessage(Component.literal("Scanner search failed."));return;}
  if(found==null){p.sendOverlayMessage(Component.literal("No "+(item.structure?"structure":"biome")+" within scan range."));return;}
  PacketDistributor.sendToPlayer(p,new Result(id.toString(),w.dimension().identifier().toString(),found));
 }
}
''')
java("client/V37LocatorClient.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.building.V37LocatorItem;
import dev.obsidiannetwork.building.V37LocatorNet;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.core.registries.Registries;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RenderGuiEvent;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V37LocatorClient{
 private static V37LocatorNet.Result marker;private static long expires;
 public static void open(V37LocatorItem item,ItemStack stack){Minecraft.getInstance().setScreen(new Select(item,stack));}
 public static void result(V37LocatorNet.Result data){marker=data;expires=System.nanoTime()+5_000_000_000L;}
 @SubscribeEvent public static void render(RenderGuiEvent.Post e){
  if(marker==null)return;
  var mc=Minecraft.getInstance();
  if(mc.player==null||mc.level==null||System.nanoTime()>=expires||!marker.dimension().equals(mc.level.dimension().identifier().toString())){marker=null;return;}
  if(mc.screen!=null)return;
  var g=e.getGuiGraphics();int w=mc.getWindow().getGuiScaledWidth(),h=mc.getWindow().getGuiScaledHeight();
  Vec3 delta=Vec3.atCenterOf(marker.pos()).subtract(mc.player.getEyePosition());
  double yaw=Math.toRadians(mc.player.getYRot()),pitch=Math.toRadians(mc.player.getXRot());
  Vec3 forward=mc.player.getLookAngle().normalize(),right=new Vec3(-Math.cos(yaw),0,-Math.sin(yaw));
  Vec3 up=right.cross(forward).normalize();
  double depth=delta.dot(forward),horizontal=delta.dot(right),vertical=delta.dot(up);
  int x,y;
  if(depth>0.1){
   double scale=h*.65/Math.max(depth,.1);
   x=(int)Math.clamp(w*.5+horizontal*scale,18,w-18);y=(int)Math.clamp(h*.5-vertical*scale,22,h-34);
  }else{x=horizontal>=0?w-18:18;y=h/2;}
  int c=0xff70e7dc;
  g.fill(x-2,y-10,x+2,y-3,c);g.fill(x-2,y+4,x+2,y+11,c);g.fill(x-10,y-2,x-3,y+2,c);g.fill(x+4,y-2,x+11,y+2,c);g.fill(x-2,y-2,x+2,y+2,0xffffffff);
  String line=marker.target().replace("minecraft:","").replace('_',' ')+"  "+Math.round(Math.hypot(delta.x,delta.z))+" m";
  int tw=mc.font.width(line);int tx=Math.max(2,Math.min(w-tw-2,x-tw/2)),ty=y+13;
  g.fill(tx-2,ty-2,tx+tw+2,ty+10,0xc0142533);g.text(mc.font,line,tx,ty,c);
 }
 private static final class Select extends Screen{
  private final V37LocatorItem device;private final String initial;private EditBox field;
  Select(V37LocatorItem i,ItemStack stack){super(Component.literal(i.structure?"Structure Scanner":"Biome Scanner"));device=i;initial=i.selected(stack);}
  @Override protected void init(){
   int bw=Math.min(300,width-24),left=(width-bw)/2,y=height/2-40;
   field=new EditBox(font,left,y,bw,20,Component.literal("Registry ID"));field.setMaxLength(128);field.setValue(initial);addRenderableWidget(field);
   addRenderableWidget(Button.builder(Component.literal("Scan"),b->{
    String id=field.getValue().strip();if(!id.contains(":"))id="minecraft:"+id;
    ClientPacketDistributor.sendToServer(new V37LocatorNet.Request(id));onClose();
   }).bounds(left,y+26,bw,20).build());
   addRenderableWidget(Button.builder(Component.literal("Cancel"),b->onClose()).bounds(left,y+51,bw,20).build());
   setInitialFocus(field);
  }
  @Override public void extractBackground(GuiGraphicsExtractor g,int x,int y,float dt){
   super.extractBackground(g,x,y,dt);
   String t=device.structure?"STRUCTURE SCANNER":"BIOME SCANNER";
   g.text(font,t,(width-font.width(t))/2,height/2-66,0xffa6eaff);
   String hint=device.structure?"e.g. village_plains, ancient_city, obsidiannetwork:abandoned_reactor_facility":"e.g. cherry_grove, desert, mushroom_fields";
   g.text(font,hint,Math.max(2,(width-font.width(hint))/2),height/2+38,0xffd4dce8);
  }
  @Override public boolean isPauseScreen(){return false;}
 }
}
''')
print("V37_BIOME_STRUCTURE_SCANNER_5S_MARKER_SOURCE_PASS")
