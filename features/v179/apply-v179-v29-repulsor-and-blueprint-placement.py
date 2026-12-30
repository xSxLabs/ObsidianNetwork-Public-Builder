#!/usr/bin/env python3
"""Fixed-position schematic tool overlay and independent Repulsor effects."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a[:160],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def add(rel,src):
 p=J/rel;assert not p.exists(),rel;p.write_text(src,"utf8")

# The legacy emitter disables hover via a prior overlay. Repulsor must be
# handled before that gate, independent of the standalone Elytra module.
add("client/V29RepulsorEffects.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.powerarmor.V27RepulsorFlight;
import dev.obsidiannetwork.powerarmor.V179NanotechSettings;
import net.minecraft.client.Minecraft;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import java.util.WeakHashMap;

public final class V29RepulsorEffects{
 private V29RepulsorEffects(){}
 private static final DustParticleOptions BLUE=new DustParticleOptions(0x43CFFF,.85F);
 private static final DustParticleOptions CORE=new DustParticleOptions(0xDBF7FF,.65F);
 private record Sample(int tick,int mode,Vec3[] nozzles){}
 private static final WeakHashMap<Player,Sample> LAST=new WeakHashMap<>();
 public static int mode(Player p){
  if(p==null||!p.isAlive()||p.onGround()||p.isPassenger()||p.isSpectator()
      ||V179NanotechSettings.transitioning(p))return 0;
  int synced=V27RepulsorFlight.visual(p);
  if(p==Minecraft.getInstance().player){
   if(p.isFallFlying()&&(V27RepulsorFlight.cruising(p)||synced>=2))
    return p.isShiftKeyDown()?3:2;
   if(p.getAbilities().flying&&(synced==1||V27RepulsorFlight.equipped(p)))return 1;
   return 0;
  }
  return synced>=1&&synced<=3?synced:0;
 }
 public static void clear(Player p){LAST.remove(p);}
 public static void emit(Minecraft mc,Player p,int mode){
  if(!V176CreativeFlightParticles.enabled()||p.isInvisible()){
   clear(p);return;
  }
  if(mode!=3&&p.tickCount%2!=0)return;
  Vec3 look=p.getLookAngle().normalize();
  Vec3 right=new Vec3(-look.z,0,look.x);
  if(right.lengthSqr()<1.0e-5)right=new Vec3(1,0,0);
  right=right.normalize();
  Vec3 vel=p.getDeltaMovement();
  Vec3 exhaust=mode>=2?look.scale(-1):new Vec3(-vel.x*.65,-1,-vel.z*.65).normalize();
  Vec3 center=new Vec3(p.getX(),p.getY()+(mode>=2?.32:.9),p.getZ());
  Vec3[] nozzles=new Vec3[4];
  Sample previous=LAST.get(p);
  boolean continuous=previous!=null&&previous.mode()==mode&&p.tickCount-previous.tick()<=3;
  double thrust=mode==3?.62:mode==2?.36:.22;
  for(int limb=0;limb<4;limb++){
   boolean hand=limb<2;
   double side=(limb%2==0?-1:1)*(hand?.38:.14);
   Vec3 nozzle=mode>=2?center.add(right.scale(side)).add(look.scale(hand?-.30:-.82)):
      new Vec3(p.getX(),p.getY()+(hand?.86:.10),p.getZ()).add(right.scale(side));
   nozzle=nozzle.add(exhaust.scale(.20));
   nozzles[limb]=nozzle;
   mc.level.addParticle(ParticleTypes.END_ROD,nozzle.x,nozzle.y,nozzle.z,
       exhaust.x*thrust,exhaust.y*thrust,exhaust.z*thrust);
   mc.level.addParticle(CORE,nozzle.x,nozzle.y,nozzle.z,
       exhaust.x*thrust,exhaust.y*thrust,exhaust.z*thrust);
   // Bounded interpolation bridges fast flight without filling the particle
   // engine; never draw a line across a teleport or different flight mode.
   if(continuous){
    Vec3 from=previous.nozzles()[limb];
    double distance=from.distanceTo(nozzle);
    if(distance<12D){
     int steps=Math.max(1,Math.min(4,(int)Math.ceil(distance/.55)));
     for(int i=1;i<=steps;i++){
      Vec3 trail=from.lerp(nozzle,(double)i/steps).add(exhaust.scale(.18));
      mc.level.addParticle(BLUE,trail.x,trail.y,trail.z,exhaust.x*.10,exhaust.y*.10,exhaust.z*.10);
     }
    }
   }else mc.level.addParticle(BLUE,nozzle.x,nozzle.y,nozzle.z,exhaust.x*.14,exhaust.y*.14,exhaust.z*.14);
  }
  LAST.put(p,new Sample(p.tickCount,mode,nozzles));
 }
}
''')
def repulsor(s):
 a=s.index("jetThrusters(ClientTickEvent.Post event)")
 tail=s[a:]
 tail=once(tail,"   if(p.onGround())continue;",r'''   // V29_REPULSOR_BEFORE_LEGACY_ELYTRA_GATE
   int v29Mode=V29RepulsorEffects.mode(p);
   if(v29Mode>0){V29RepulsorEffects.emit(mc,p,v29Mode);continue;}
   V29RepulsorEffects.clear(p);
   // Apply the same opt-in to the remaining mod-generated flight trails.
   if(!V176CreativeFlightParticles.enabled())continue;
   if(p.onGround())continue;''')
 return s[:a]+tail
edit("client/PowerArmorBuild98Client.java",repulsor)
edit("client/V28RepulsorLayer.java",lambda s:once(once(s,
 "int mode=V27RepulsorFlight.visual(p);","int mode=V29RepulsorEffects.mode(p);"),
 "if(mode==0||!V176CreativeFlightParticles.enabled())return;","if(mode==0)return;"))
edit("client/V28RepulsorPose.java",lambda s:once(s,
 "int mode=V27RepulsorFlight.visual(p);","int mode=V29RepulsorEffects.mode(p);"))
# ALT is contextual: never toggle cruise while a Blueprint is in the hand.
edit("client/V27RepulsorClient.java",lambda s:once(s,"  var p=mc.player;",
 '''  var p=mc.player;
  if(p.getMainHandItem().is(dev.obsidiannetwork.ObsidianNetwork.NETWORK_BLUEPRINT.get()))return;'''))

# Extend the proven server-authoritative Blueprint transform. Anchored
# adjustments preserve the confirmed printer target; never re-aim on movement.
def placement(s):
 s=once(s,' private static String read(ItemStack s,String key)',r''' private static final String DIST="xsxlabs_preview_distance";
 public static int distance(ItemStack s){
  try{return Math.clamp(Integer.parseInt(read(s,DIST)),0,128);}
  catch(NumberFormatException ex){return 0;}
 }
 private static String read(ItemStack s,String key)''')
 s=once(s,' public static BlockPos origin(Player p,ItemStack s,HitResult hit){',r''' public static BlockPos deployTarget(Player p,ItemStack s,HitResult hit){
  int d=distance(s);
  if(d>0){
   var v=p.getEyePosition().add(p.getLookAngle().scale(d));
   return BlockPos.containing(v.x,v.y,v.z).offset(offset(s));
  }
  return aimed(p,hit).offset(offset(s));
 }
 public static BlockPos origin(Player p,ItemStack s,HitResult hit){''')
 s=once(s,'return fixed!=null?fixed:aimed(p,hit).offset(offset(s));',
             'return fixed!=null?fixed:deployTarget(p,s,hit);')
 s=once(s,'public static void release(ItemStack s){write(s,HOLD,"");write(s,OFFSET,"");write(s,ANCHOR,"");}',
             'public static void release(ItemStack s){write(s,HOLD,"");write(s,OFFSET,"");write(s,ANCHOR,"");write(s,DIST,"");}')
 s=once(s,'public static void hold(Level w,ItemStack s,BlockPos p){write(s,HOLD,encode(w,p));write(s,OFFSET,"");write(s,ANCHOR,"");}',
             'public static void hold(Level w,ItemStack s,BlockPos p){write(s,HOLD,encode(w,p));write(s,OFFSET,"");write(s,ANCHOR,"");write(s,DIST,"");}')
 a=s.index(" public static boolean action(Player p,ItemStack s,int command){")
 return s[:a]+r''' public static boolean setPosition(Player p,ItemStack s,BlockPos at,int rotation){
  if(!valid(p.level(),s,at,rotation))return false;
  write(s,"xsxlabs_rotation",Integer.toString(rotation));
  confirm(p.level(),s,at);return true;
 }
 private static void keep(Level w,ItemStack s,BlockPos at,boolean confirmed){
  if(confirmed)confirm(w,s,at);else hold(w,s,at);
 }
 // Both rotation directions preserve the same integer center reference.
 private static BlockPos rotationCenter(ItemStack s,BlockPos base,int old,int next){
  if((old&1)==(next&1))return base;
  String[] d=read(s,"xsxlabs_size").split(",");
  if(d.length!=3)return base;
  try{
   int x=Integer.parseInt(d[0]),z=Integer.parseInt(d[2]);
   int ox=(old&1)==0?x:z,oz=(old&1)==0?z:x;
   int nx=(next&1)==0?x:z,nz=(next&1)==0?z:x;
   return base.offset(ox/2-nx/2,0,oz/2-nz/2);
  }catch(NumberFormatException ex){return base;}
 }
 public static boolean action(Player p,ItemStack s,int command){
  Level w=p.level();
  BlockPos fixed=held(w,s);
  HitResult hit=p.pick(6.0D,0.0F,false);
  BlockPos base=fixed!=null?fixed:deployTarget(p,s,hit);
  int rot=rotation(s);
  boolean confirmed=fixed!=null&&encode(w,fixed).equals(read(s,ANCHOR));
  if(command==8){
   if(fixed!=null){release(s);return true;}
   if(!valid(w,s,base,rot))return false;
   hold(w,s,base);return true;
  }
  // Deploy at the cursor only on explicit request. Distance control is
  // likewise an explicit transition to cursor placement, not player motion.
  if(command==10)return setPosition(p,s,deployTarget(p,s,hit),rot);
  if(command==13)return setPosition(p,s,base,rot);
  if(command==11||command==12){
   int old=distance(s);
   int d=Math.clamp((old==0?6:old)+(command==11?1:-1),1,128);
   release(s);write(s,DIST,Integer.toString(d));return true;
  }
  if(command==6||command==7||command==9||command==14||command==15){
   int next=switch(command){
    case 6->(rot&4)|((rot+1)&3);
    case 9->(rot&4)|((rot+3)&3);
    case 14->((rot^4)&4)|((-rot)&3); // mirror along world X
    case 15->((rot^4)&4)|((2-rot)&3); // mirror along world Z
    default->rot^4;
   };
   BlockPos at=rotationCenter(s,base,rot,next);
   if(!valid(w,s,at,next))return false;
   write(s,"xsxlabs_rotation",Integer.toString(next));
   // A first adjustment freezes an undeployed preview, too.
   keep(w,s,at,confirmed);return true;
  }
  BlockPos delta=switch(command){
   case 0->new BlockPos(-1,0,0);case 1->new BlockPos(1,0,0);
   case 2->new BlockPos(0,0,-1);case 3->new BlockPos(0,0,1);
   case 4->new BlockPos(0,1,0);case 5->new BlockPos(0,-1,0);
   default->null;
  };
  if(delta==null)return false;
  BlockPos dest=base.offset(delta);
  if(!valid(w,s,dest,rot))return false;
  keep(w,s,dest,confirmed);return true;
 }
}
'''
edit("item/V28BlueprintPlacement.java",placement)
edit("item/BlueprintPlacementPayload.java",lambda s:once(s,
 "if(command<0||command>8||player.isSpectator())return;",
 "if(command<0||command>15||player.isSpectator())return;"))

# Direct coordinate editor is also server validated and does not place blocks.
add("item/V29BlueprintCoordinates.java",r'''package dev.obsidiannetwork.item;
import dev.obsidiannetwork.ObsidianNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.network.chat.Component;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
public record V29BlueprintCoordinates(int x,int y,int z,int rotation) implements CustomPacketPayload{
 public static final Type<V29BlueprintCoordinates> TYPE=new Type<>(Identifier.fromNamespaceAndPath("obsidiannetwork","blueprint_coordinates_v29"));
 public static final StreamCodec<RegistryFriendlyByteBuf,V29BlueprintCoordinates> CODEC=StreamCodec.of(
  (b,p)->{b.writeInt(p.x());b.writeInt(p.y());b.writeInt(p.z());b.writeVarInt(p.rotation());},
  b->new V29BlueprintCoordinates(b.readInt(),b.readInt(),b.readInt(),b.readVarInt()));
 @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 @EventBusSubscriber(modid="obsidiannetwork")
 public static final class Handler{
  @SubscribeEvent public static void register(RegisterPayloadHandlersEvent e){
   e.registrar("1").playToServer(TYPE,CODEC,(p,ctx)->{
    if(!(ctx.player() instanceof ServerPlayer player)||player.isSpectator())return;
    var stack=player.getMainHandItem();
    if(!stack.is(ObsidianNetwork.NETWORK_BLUEPRINT.get()))return;
    if(V28BlueprintPlacement.setPosition(player,stack,new BlockPos(p.x(),p.y(),p.z()),p.rotation())){
     player.getInventory().setChanged();
     player.sendOverlayMessage(Component.literal("Blueprint position set"));
    }else player.sendOverlayMessage(Component.literal("Blueprint is outside the world bounds"));
   });
  }
 }
}
''')
add("client/V29BlueprintCoordinateScreen.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.item.V29BlueprintCoordinates;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
public final class V29BlueprintCoordinateScreen extends Screen{
 private final BlockPos origin;
 private int rotation;
 private final EditBox[] fields=new EditBox[3];
 private String error="";
 public V29BlueprintCoordinateScreen(BlockPos origin,int rotation){
  super(Component.literal("Blueprint Coordinates"));this.origin=origin;this.rotation=rotation;
 }
 @Override protected void init(){
  int x=width/2-112,y=height/2-76;
  int[] values={origin.getX(),origin.getY(),origin.getZ()};
  for(int i=0;i<3;i++){
   fields[i]=new EditBox(font,x+27,y+26+i*23,183,18,Component.literal("XYZ".substring(i,i+1)));
   fields[i].setMaxLength(12);fields[i].setValue(Integer.toString(values[i]));
   addRenderableWidget(fields[i]);
  }
  addRenderableWidget(Button.builder(Component.literal("Rotation: "+((rotation&3)*90)+" deg"),b->{
   rotation=(rotation&4)|((rotation+1)&3);
   b.setMessage(Component.literal("Rotation: "+((rotation&3)*90)+" deg"));
  }).bounds(x+12,y+98,105,20).build());
  addRenderableWidget(Button.builder(Component.literal((rotation&4)==0?"Mirror: Off":"Mirror: On"),b->{
   rotation^=4;b.setMessage(Component.literal((rotation&4)==0?"Mirror: Off":"Mirror: On"));
  }).bounds(x+122,y+98,90,20).build());
  addRenderableWidget(Button.builder(Component.literal("Apply"),b->apply())
    .bounds(x+12,y+123,98,20).build());
  addRenderableWidget(Button.builder(Component.literal("Cancel"),b->onClose())
    .bounds(x+114,y+123,98,20).build());
 }
 private void apply(){
  try{
   int x=Integer.parseInt(fields[0].getValue().trim());
   int y=Integer.parseInt(fields[1].getValue().trim());
   int z=Integer.parseInt(fields[2].getValue().trim());
   ClientPacketDistributor.sendToServer(new V29BlueprintCoordinates(x,y,z,rotation));onClose();
  }catch(NumberFormatException ex){error="Enter valid integer coordinates";}
 }
 @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float dt){
  super.extractBackground(g,mx,my,dt);
  int x=width/2-112,y=height/2-76;
  V178UiTheme.panel(g,x,y,224,158);
  g.text(font,"BLUEPRINT / POSITION",x+12,y+9,0xff8deaff);
  for(int i=0;i<3;i++)g.text(font,"XYZ".substring(i,i+1),x+12,y+30+i*23,0xffe5f3f8);
  if(!error.isEmpty())g.text(font,error,x+12,y+146,0xffff7777);
 }
 @Override public boolean isPauseScreen(){return false;}
}
''')
# Use the existing Numpad handler as an alternative, but replace its old HUD.
def keys(s):
 a=s.index(" @SubscribeEvent public static void hud(RenderGuiEvent.Post e){")
 return s[:a]+r''' @SubscribeEvent public static void hud(RenderGuiEvent.Post e){
  V29BlueprintTools.hud(e);
 }
}
'''
edit("client/BlueprintPlacementKeys.java",keys)
add("client/V29BlueprintTools.java",r'''package dev.obsidiannetwork.client;
import com.mojang.blaze3d.platform.InputConstants;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.item.BlueprintPlacementPayload;
import dev.obsidiannetwork.item.NetworkBlueprintItem;
import dev.obsidiannetwork.item.V28BlueprintPlacement;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.InputEvent;
import net.neoforged.neoforge.client.event.RenderGuiEvent;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import org.lwjgl.glfw.GLFW;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V29BlueprintTools{
 private V29BlueprintTools(){}
 private static final String[] TOOLS={"Position","Move XZ","Move Y","Rotate","Mirror"};
 private static final String[] TIPS={"Right-click to deploy | Ctrl + Scroll: distance",
   "Aim at a side | Ctrl + Scroll: horizontal move",
   "Ctrl + Scroll: raise / lower",
   "Ctrl + Scroll: rotate 90 degrees",
   "Aim at a side | Ctrl + Scroll: mirror axis"};
 private static int selected;
 private static boolean active,wasFixed;
 private static ItemStack last=ItemStack.EMPTY;
 private static boolean ready(Minecraft mc){
  if(mc.player==null||mc.level==null||mc.screen!=null||
      !mc.player.getMainHandItem().is(ObsidianNetwork.NETWORK_BLUEPRINT.get())){
   if(mc.screen==null){active=false;last=ItemStack.EMPTY;}return false;
  }
  var stack=mc.player.getMainHandItem();
  if(NetworkBlueprintItem.read(stack,"xsxlabs_size").isBlank())return false;
  boolean fixed=V28BlueprintPlacement.held(mc.level,stack)!=null;
  if(!active||!NetworkBlueprintItem.read(stack,"xsxlabs_schem_id").equals(NetworkBlueprintItem.read(last,"xsxlabs_schem_id"))){
   selected=fixed?1:0;active=true;
  }else if(fixed&&!wasFixed&&selected==0)selected=1;
  last=stack;wasFixed=fixed;return true;
 }
 private static boolean down(Minecraft mc,int key){return InputConstants.isKeyDown(mc.getWindow(),key);}
 private static void send(int command){ClientPacketDistributor.sendToServer(new BlueprintPlacementPayload(command));}
 private static Direction face(Minecraft mc,ItemStack stack){
  BlockPos at=V28BlueprintPlacement.held(mc.level,stack);
  if(at==null)return mc.player.getDirection().getOpposite();
  String[] d=NetworkBlueprintItem.read(stack,"xsxlabs_size").split(",");
  if(d.length!=3)return mc.player.getDirection().getOpposite();
  try{
   int sx=Integer.parseInt(d[0]),sy=Integer.parseInt(d[1]),sz=Integer.parseInt(d[2]);
   int rot=V28BlueprintPlacement.rotation(stack);
   int w=(rot&1)==0?sx:sz,depth=(rot&1)==0?sz:sx;
   Vec3 eye=mc.player.getEyePosition(),ray=mc.player.getLookAngle();
   double[] lo={at.getX(),at.getY(),at.getZ()},hi={at.getX()+w,at.getY()+sy,at.getZ()+depth};
   double[] o={eye.x,eye.y,eye.z},v={ray.x,ray.y,ray.z};
   Direction[] neg={Direction.WEST,Direction.DOWN,Direction.NORTH};
   Direction[] pos={Direction.EAST,Direction.UP,Direction.SOUTH};
   double best=Double.POSITIVE_INFINITY;Direction hit=null;
   for(int a=0;a<3;a++){
    if(Math.abs(v[a])<1e-9)continue;
    for(int side=0;side<2;side++){
     double t=((side==0?lo[a]:hi[a])-o[a])/v[a];
     if(t<0||t>=best||t>256)continue;
     int b=(a+1)%3,c=(a+2)%3;
     double vb=o[b]+t*v[b],vc=o[c]+t*v[c];
     if(vb<lo[b]-1e-6||vb>hi[b]+1e-6||vc<lo[c]-1e-6||vc>hi[c]+1e-6)continue;
     best=t;hit=side==0?neg[a]:pos[a];
    }
   }
   if(hit!=null&&hit.getAxis()!=Direction.Axis.Y)return hit;
  }catch(NumberFormatException ignored){}
  return mc.player.getDirection().getOpposite();
 }
 @SubscribeEvent public static void scroll(InputEvent.MouseScrollingEvent e){
  var mc=Minecraft.getInstance();
  if(!ready(mc))return;
  boolean alt=down(mc,GLFW.GLFW_KEY_LEFT_ALT)||down(mc,GLFW.GLFW_KEY_RIGHT_ALT);
  boolean ctrl=down(mc,GLFW.GLFW_KEY_LEFT_CONTROL)||down(mc,GLFW.GLFW_KEY_RIGHT_CONTROL);
  if(!alt&&!ctrl)return; // ordinary scroll still changes the hotbar
  e.setCanceled(true);
  int wheel=e.getAccumulatedScrollY();
  if(wheel==0)return;
  int steps=Math.min(8,Math.abs(wheel)),sign=wheel>0?1:-1;
  if(alt){selected=Math.floorMod(selected+sign*steps,TOOLS.length);return;}
  var stack=mc.player.getMainHandItem();
  Direction side=face(mc,stack);
  for(int i=0;i<steps;i++){
   int command=switch(selected){
    case 0->sign>0?11:12;
    case 1->switch(sign>0?side:side.getOpposite()){
      case WEST->0;case EAST->1;case NORTH->2;case SOUTH->3;default->0;};
    case 2->sign>0?4:5;
    case 3->sign>0?6:9;
    case 4->side.getAxis()==Direction.Axis.X?14:15;
    default->-1;
   };
   if(command>=0)send(command);
   if(selected==4)break; // a physical scroll gesture toggles mirror once
  }
 }
 @SubscribeEvent public static void click(InputEvent.InteractionKeyMappingTriggered e){
  var mc=Minecraft.getInstance();
  if(!e.isUseItem()||!ready(mc))return;
  // Normal Printer interaction must remain intact.
  if(mc.hitResult instanceof BlockHitResult hit&&
      mc.level.getBlockState(hit.getBlockPos()).is(ObsidianNetwork.NETWORK_PRINTER.get()))return;
  e.setCanceled(true);e.setSwingHand(false);
  if(e.getHand()!=InteractionHand.MAIN_HAND)return;
  var stack=mc.player.getMainHandItem();
  if(mc.player.isShiftKeyDown()){
   mc.setScreen(new V29BlueprintCoordinateScreen(
       V28BlueprintPlacement.origin(mc.player,stack,mc.hitResult),V28BlueprintPlacement.rotation(stack)));
   return;
  }
  send(selected==0?10:13);
 }
 public static void hud(RenderGuiEvent.Post e){
  var mc=Minecraft.getInstance();
  if(!ready(mc)||mc.options.hideGui)return;
  var stack=mc.player.getMainHandItem();
  boolean fixed=V28BlueprintPlacement.held(mc.level,stack)!=null;
  boolean confirmed=fixed&&!NetworkBlueprintItem.read(stack,"xsxlabs_anchor").isBlank();
  var at=V28BlueprintPlacement.origin(mc.player,stack,mc.hitResult);
  var g=e.getGuiGraphics();
  int cx=mc.getWindow().getGuiScaledWidth()/2;
  int y=mc.getWindow().getGuiScaledHeight()-99;
  int step=54,x=cx-step*TOOLS.length/2;
  String status=(fixed?(confirmed?"DEPLOYED":"HELD"):"POSITIONING")+"  "+at.getX()+" / "+at.getY()+" / "+at.getZ();
  g.text(mc.font,status,cx-mc.font.width(status)/2,y-12,0xff8aeaff);
  for(int i=0;i<TOOLS.length;i++){
   int bx=x+i*step;
   g.fill(bx,y,bx+step-2,y+21,i==selected?0xff57cce9:0xc0345265);
   g.fill(bx+1,y+1,bx+step-3,y+20,i==selected?0xf0235266:0xee122733);
   g.text(mc.font,TOOLS[i],bx+(step-2-mc.font.width(TOOLS[i]))/2,y+7,i==selected?0xffffffff:0xffb8ced7);
  }
  String a=TIPS[selected],b="Alt + Scroll: Tool | Shift + Right-click: XYZ | Num 5: Hold / Release";
  g.text(mc.font,a,cx-mc.font.width(a)/2,y+25,0xffe0f5ff);
  g.text(mc.font,b,cx-mc.font.width(b)/2,y+36,0xffa6c5d5);
 }
}
''')
# Flight particles are opt-in on every client launch. Keep the independently
# rendered 3D repulsor exhaust and pose active regardless of this setting.
def flight_particle_default(s):
 s=once(s,"private static boolean enabled=true;","private static boolean enabled=false;")
 # Earlier localization patches may have translated these two labels.
 s,n=re.subn(r'enabled\s*\?\s*"[^"\n]*"\s*:\s*"[^"\n]*"',
             'enabled?"Flight Particles: ON":"Flight Particles: OFF"',s)
 assert n==1,("flight overlay labels",n)
 return s
edit("client/V176CreativeFlightParticles.java",flight_particle_default)
import json
for locale in ("en_us","de_de"):
 p=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork/lang"/(locale+".json")
 d=json.loads(p.read_text("utf8"))
 assert "key.obsidiannetwork.creative_flight_particles" in d
 d["key.obsidiannetwork.creative_flight_particles"]="Flight: Toggle Particles"
 p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n","utf8")
assert "private static boolean enabled=false;" in (J/"client/V176CreativeFlightParticles.java").read_text("utf8")
assert "if(mode==0)return;" in (J/"client/V28RepulsorLayer.java").read_text("utf8")
print("V31_FLIGHT_PARTICLES_OPT_IN_3D_REPULSOR_UNCHANGED_SOURCE_PASS")
print("V29_REPULSOR_EARLY_EFFECTS_AND_FIXED_BLUEPRINT_TOOLBAR_SOURCE_PASS")
