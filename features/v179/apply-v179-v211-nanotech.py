#!/usr/bin/env python3
"""v21.1 experimental Nanotech visuals, personal synced settings and Arc Reactor.
Classic clips, equipment transactions, recall ownership and tier textures stay unchanged.
"""
import os,re,json,hashlib,copy,math
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def add(rel,s):
 p=J/rel;assert not p.exists(),rel
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
# Synced player attachment: bit 0 animation preference, bit 1 reactor installed
# (earned automatically once a chestplate has been worn). Classic is default.
add("powerarmor/V179NanotechSettings.java",r'''package dev.obsidiannetwork.powerarmor;
import com.mojang.serialization.Codec;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import net.neoforged.neoforge.event.entity.living.LivingEquipmentChangeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import java.util.function.Supplier;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V179NanotechSettings {
 private static final DeferredRegister<AttachmentType<?>> TYPES=DeferredRegister.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES,"obsidiannetwork");
 private static final Supplier<AttachmentType<Integer>> STATE=TYPES.register("nanotech_settings",()->AttachmentType.builder(()->0)
   .serialize(Codec.INT.fieldOf("flags")).copyOnDeath().sync(ByteBufCodecs.VAR_INT).build());
 private V179NanotechSettings(){}
 public static void register(IEventBus bus){TYPES.register(bus);}
 private static int flags(Player p){return p.hasData(STATE)?p.getData(STATE):0;}
 public static boolean nanotech(Player p){return (flags(p)&1)!=0;}
 public static boolean reactor(Player p){return (flags(p)&2)!=0||PowerArmorRuntime.tier(p.getItemBySlot(EquipmentSlot.CHEST),1)>0;}
 public static void markReactor(ServerPlayer p){int old=flags(p);if((old&2)==0)p.setData(STATE,old|2);}
 public static int select(ServerPlayer p,boolean nano){
  int old=flags(p),next=(old&2)|(nano?1:0);
  if(old!=next)p.setData(STATE,next);
  p.sendOverlayMessage(Component.literal("Armor Animation: "+(nano?"Nanotech":"Classic")));
  return 1;
 }
 private static void check(ServerPlayer p){if(PowerArmorRuntime.tier(p.getItemBySlot(EquipmentSlot.CHEST),1)>0)markReactor(p);}
 @SubscribeEvent public static void equipment(LivingEquipmentChangeEvent e){
  if(e.getEntity() instanceof ServerPlayer p&&e.getSlot()==EquipmentSlot.CHEST&&e.getFrom().getItem()!=e.getTo().getItem())check(p);
 }
 @SubscribeEvent public static void login(PlayerEvent.PlayerLoggedInEvent e){if(e.getEntity() instanceof ServerPlayer p)check(p);}
}
''')
def main(s):
 m=re.search(r'BLOCKS\.register\((\w+)\);',s);assert m
 s=s[:m.end()]+"\n      dev.obsidiannetwork.powerarmor.V179NanotechSettings.register("+m.group(1)+");"+s[m.end():]
 m=re.search(r'(?m)^[ \t]*public static final DeferredItem<[^\n;]+>\s+ENCHANTING_CELL\s*=',s);assert m
 return s[:m.start()]+'''   // Render-only item model: no recipe or creative-tab entry.
   public static final DeferredItem<net.minecraft.world.item.Item> V179_ARC_REACTOR_VISUAL =
      ITEMS.registerItem("arc_reactor_visual",p->new net.minecraft.world.item.Item(p.stacksTo(1)));
'''+s[m.start():]
edit("ObsidianNetwork.java",main)
edit("powerarmor/PowerArmorCommands.java",lambda s:once(s,'e.getDispatcher().register(Commands.literal("powerarmor")','''e.getDispatcher().register(Commands.literal("powerarmor")
    .then(Commands.literal("animation")
      .then(Commands.literal("classic").executes(c->V179NanotechSettings.select(c.getSource().getPlayerOrException(),false)))
      .then(Commands.literal("nanotech").executes(c->V179NanotechSettings.select(c.getSource().getPlayerOrException(),true))))'''))
# Server-selected per-visual flag is captured at action start; mode changes
# cannot splice a different animation into an in-progress classic sequence.
def visual(s):
 s=once(s," private final AnimatableInstanceCache geoCache=GeckoLibUtil.createInstanceCache(this);",''' private static final EntityDataAccessor<Boolean> XSX_NANOTECH=
      SynchedEntityData.defineId(PowerArmorVisualEntity.class,EntityDataSerializers.BOOLEAN);
 private final AnimatableInstanceCache geoCache=GeckoLibUtil.createInstanceCache(this);''')
 s=once(s,"  builder.define(V175_PHASE,0);","  builder.define(V175_PHASE,0);\n  builder.define(XSX_NANOTECH,false);")
 s=once(s," public void beginPhase(int next){",''' public void xsxNanotech(boolean enabled){entityData.set(XSX_NANOTECH,enabled);}
 public boolean xsxNanotech(){return entityData.get(XSX_NANOTECH);}
 public void beginPhase(int next){''')
 # Original controller branches stay identical for false.
 m=re.search(r'(?m)^(\s*)int p=entityData\.get\(V175_PHASE\);',s);assert m
 s=s[:m.end()]+'''
   if(xsxNanotech()){
    String nano=switch(p){
     case 4,9 -> "animation.power_armor.nanotech_deploy";
     case 7 -> "animation.power_armor.nanotech_retract";
     case 6 -> "animation.power_armor.nanotech_park";
     default -> null;
    };
    if(nano!=null)return state.setAndContinue(RawAnimation.begin().thenPlay(nano));
   }'''+s[m.end():]
 return s
edit("powerarmor/PowerArmorVisualEntity.java",visual)
def exitseq(s):
 s=once(s,"  visual.beginPhase(7);","  visual.xsxNanotech(V179NanotechSettings.nanotech(p));\n  V179NanotechSettings.markReactor(p);\n  if(visual.xsxNanotech()){\n   visual.setPos(p.getX(),p.getY(),p.getZ());\n   visual.setYRot(p.getYRot());visual.setYBodyRot(p.getYRot());visual.setYHeadRot(p.getYRot());\n  }\n  visual.beginPhase(7);")
 # Keep skin visible for nano, classic retains old invisibility/restoration.
 s=once(s,"  p.setInvisible(true); // invisible ONLY until hatch has fully opened","  if(!visual.xsxNanotech())p.setInvisible(true); // classic only")
 return s
edit("powerarmor/PowerArmorExitSequence650.java",exitseq)
# Same entry transaction and timer. Only the visual is body-centered and
# animation selection changes. No real item ever placed on a visual.
def world(s):
 s=once(s,"  if(entering&&PowerArmorEntrySequence655.committing(player)){","  if(entering&&PowerArmorEntrySequence655.committing(player)){\n   visual.xsxNanotech(V179NanotechSettings.nanotech(player));\n   V179NanotechSettings.markReactor(player);\n   if(visual.xsxNanotech()){\n    visual.setPos(player.getX(),player.getY(),player.getZ());\n    visual.setYRot(player.getYRot());visual.setYBodyRot(player.getYRot());visual.setYHeadRot(player.getYRot());\n   }")
 s=once(s,"  if(!entering&&PowerArmorExitSequence650.committing(player))\n   visual.beginPhase(6);","  if(!entering&&PowerArmorExitSequence650.committing(player)){\n   visual.xsxNanotech(V179NanotechSettings.nanotech(player));\n   visual.beginPhase(6);\n  }")
 return s
edit("powerarmor/PowerArmorSuitWorld.java",world)
edit("powerarmor/PowerArmorEntrySequence655.java",lambda s:once(s,"  p.setInvisible(true);","  if(!V179NanotechSettings.nanotech(p))p.setInvisible(true);"))
# Recall still flies, brakes and transfers exactly as before; only docking
# chooses the materializing body clip. The flag travels with the entity.
edit("powerarmor/PowerArmorRecall.java",lambda s:once(s,"   visual.beginPhase(2);","   visual.xsxNanotech(V179NanotechSettings.nanotech(player));\n   visual.beginPhase(2);"))
# Reuse existing owner-specific visual lookup; do not add a second world scan.
# The synchronized phase, not a local preference, chooses whether to hide
# classic avatar or only the worn armor during a nano shell transition.
def render(s):
 s=once(s,"     hide=!p.level().getEntitiesOfClass(PowerArmorVisualEntity.class,\n         p.getBoundingBox().inflate(1.6D),\n         v->v.isExitOpening659(p.getUUID()) || v.isClosingFor659(p.getUUID())).isEmpty();",'''     var visuals=p.level().getEntitiesOfClass(PowerArmorVisualEntity.class,
         p.getBoundingBox().inflate(1.6D),
         v->v.isExitOpening659(p.getUUID()) || v.isClosingFor659(p.getUUID()));
     for(var visual:visuals){
      if(!visual.xsxNanotech()){hide=true;break;}
      // Keep the actual skin and body pose; GeckoLib owns only the armor shell.
      state.headEquipment=net.minecraft.world.item.ItemStack.EMPTY;
      state.chestEquipment=net.minecraft.world.item.ItemStack.EMPTY;
      state.legsEquipment=net.minecraft.world.item.ItemStack.EMPTY;
      state.feetEquipment=net.minecraft.world.item.ItemStack.EMPTY;
     }''')
 return s
edit("client/PowerArmorExitRender659.java",render)
# JARVIS settings: a separate tab, both choices explicit and synced on server.
def screen(s):
 # Preserve all five existing JARVIS categories including the v178 HUD.
 s=once(s,'''  button(x,y,46,"VOICE",()->{page=0;subpage=0;});
  button(x+48,y,46,"SCAN",()->{page=1;subpage=0;});
  button(x+96,y,46,"ALERTS",()->{page=2;subpage=0;});
  button(x+144,y,46,"MODS",()->{page=3;subpage=0;});
  button(x+192,y,46,"HUD",()->{page=4;subpage=0;});''','''  button(x,y,38,"VOICE",()->{page=0;subpage=0;});
  button(x+40,y,38,"SCAN",()->{page=1;subpage=0;});
  button(x+80,y,38,"ALERTS",()->{page=2;subpage=0;});
  button(x+120,y,38,"MODS",()->{page=3;subpage=0;});
  button(x+160,y,38,"HUD",()->{page=4;subpage=0;});
  button(x+200,y,38,"ARMOR",()->{page=5;subpage=0;});''')
 s=once(s,"  y+=27;\n  if(page==0&&subpage==0){",'''  y+=27;
  if(page==5){
   button(x,y+20,238,"Classic Animation",()->xsxSelect(false));
   button(x,y+46,238,"Nanotech Animation (Experimental)",()->xsxSelect(true));
   button(x,y+168,238,"DONE",()->this.onClose());
   return;
  }
  if(page==0&&subpage==0){''')
 s=once(s," @Override public void extractBackground(",''' private void xsxSelect(boolean nano){
  var mc=net.minecraft.client.Minecraft.getInstance();
  if(mc.player!=null&&mc.player.connection!=null)
   mc.player.connection.sendCommand("powerarmor animation "+(nano?"nanotech":"classic"));
 }
 @Override public void extractBackground(''')
 s=once(s,'      this.width/2-105,Math.max(10,this.height/2-148),0xff75d9ea);','''      this.width/2-105,Math.max(10,this.height/2-148),0xff75d9ea);
  if(page==5){
   var p=net.minecraft.client.Minecraft.getInstance().player;
   int y=Math.max(22,this.height/2-125)+27;
   String mode=p!=null&&dev.obsidiannetwork.powerarmor.V179NanotechSettings.nanotech(p)?"Nanotech":"Classic";
   graphics.text(font,"Armor Animation: "+mode,this.width/2-116,y+4,0xff75d9ea);
   graphics.text(font,"Arc Reactor: Always Visible",this.width/2-116,y+76,0xff75d9ea);
  }''')
 return s
edit("client/V177JarvisSettingsScreen.java",screen)
# Small fullbright 3D chest model, attached to the real animated body pose.
# No particle/tick loop for standby; only one draw when visible.
add("client/V179ArcReactorClient.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.powerarmor.V179NanotechSettings;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RenderPlayerEvent;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V179ArcReactorClient {
 private V179ArcReactorClient(){}
 private static ItemStack reactor;
 @SubscribeEvent public static void draw(RenderPlayerEvent.Post<?> e){
  var mc=Minecraft.getInstance();
  if(mc.level==null||e.getRenderState().isSpectator)return;
  if(!(mc.level.getEntity(e.getRenderState().id) instanceof Player p)||p.isInvisible()||!V179NanotechSettings.reactor(p))return;
  if(reactor==null)reactor=new ItemStack(ObsidianNetwork.V179_ARC_REACTOR_VISUAL.get());
  var model=new ItemStackRenderState();
  mc.getItemModelResolver().updateForLiving(model,reactor,ItemDisplayContext.FIXED,p);
  if(model.isEmpty())return;
  var pose=e.getPoseStack();pose.pushPose();
  try{
   pose.translate(0F,1.5F,0F);pose.scale(-1F,-1F,1F);
   e.getRenderer().getModel().body.translateAndRotate(pose);
   // Standby fits directly against the skin. Lift forward above the worn
   // chest layer to prevent clipping into the original armor.
   boolean armored=!p.getItemBySlot(net.minecraft.world.entity.EquipmentSlot.CHEST).isEmpty();
   pose.translate(0F,5.0F/16F,(armored?-3.65F:-2.20F)/16F);
   pose.scale(.22F,.22F,.22F);
   model.submit(pose,e.getSubmitNodeCollector(),0xF000F0,OverlayTexture.NO_OVERLAY,0);
  }finally{pose.popPose();}
 }
}
''')
im=Image.new("RGBA",(32,32),(0,0,0,0));d=ImageDraw.Draw(im)
d.ellipse((1,1,30,30),fill="#192c39",outline="#748e9f",width=2)
d.ellipse((5,5,26,26),fill="#217da5",outline="#55dcff",width=2)
for i in range(12):
 a=math.tau*i/12;x=16+10*math.cos(a);y=16+10*math.sin(a)
 d.ellipse((x-1.2,y-1.2,x+1.2,y+1.2),fill="#d5fbff")
d.ellipse((10,10,21,21),fill="#e5fcff",outline="#a0ecff",width=2)
d.ellipse((13,13,18,18),fill="#ffffff")
im.save(A/"textures/item/arc_reactor_visual.png")
put(A/"models/item/arc_reactor_visual.json",{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/arc_reactor_visual"}})
put(A/"items/arc_reactor_visual.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/arc_reactor_visual"}})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork.arc_reactor_visual"]="Arc Reactor";put(p,v)
# Generate only ADDITIONAL animations. Preserve all 24 original tier models,
# PNGs and every existing animation dictionary exactly. Each independently
# articulated limb grows from a chest anchor, with forearms/boots/face last.
def ease(a,b,t):
 q=max(0.,min(1.,(t-a)/(b-a)));return q*q*(3-2*q)
def frame(v):return {"vector":[round(float(x),5) for x in v],"easing":"linear"}
for mk in range(1,25):
 stem=f"power_armor_visual_mk{mk}"
 mp=A/"geckolib/models/entity"/(stem+".geo.json")
 tp=A/"textures/entity"/(stem+".png")
 ap=A/"geckolib/animations/entity"/(stem+".animation.json")
 before=(sha(mp),sha(tp));doc=json.loads(ap.read_text("utf8"));original=copy.deepcopy(doc["animations"])
 bones=json.loads(mp.read_text("utf8"))["minecraft:geometry"][0]["bones"]
 byname={b["name"]:b for b in bones}
 assert "root" in byname and "reactor" in byname and "faceplate" in byname
 # Parent transforms must not be applied twice. For root-level body groups
 # scale around the original pivot while moving the group out from the arc.
 # Descendant bones inherit those transforms; delayed child scaling adds a
 # smooth distal wave, without modifying the source rig.
 anchor=(0.,20.,-3.5)
 def times(name):
  if name=="reactor":return (0.,.05)
  if "helmet" in name or "faceplate" in name or "visor" in name:return (.72,.98)
  if "boot" in name or "forearm" in name:return (.45,.83)
  if "leg" in name or "thigh" in name:return (.26,.70)
  if "arm" in name or "shoulder" in name:return (.14,.53)
  return (.01,.36)
 def clip(duration,reverse=False,park=False):
  out={}
  for name,b in byname.items():
   if name in ("root","reactor"):continue
   # Anchor all top-level branches; body-core meshes are progressively
   # assembled along the same source hierarchy as the classic clips.
   lo,hi=times(name);parent=b.get("parent","root")
   if parent!="root" and not any(x in name for x in ("forearm","boot","faceplate","helmet_left","helmet_right")):continue
   pivot=b.get("pivot",anchor);delta=[anchor[i]-pivot[i] for i in range(3)]
   scales={};positions={}
   for i in range(41):
    t=i/40;u=1-t if reverse else t
    if park:u=min(1.,t*2)
    f=ease(lo,hi,u)
    k=str(round(duration*t,4));scales[k]=frame([max(.001,f)]*3)
    if parent=="root":positions[k]=frame([x*(1-f) for x in delta])
   out[name]={"scale":scales}
   if positions:out[name]["position"]=positions
  # Original reactor bone remains full scale in every mode.
  return {"animation_length":duration,"loop":"hold_on_last_frame","bones":out}
 for name,c in (("nanotech_deploy",clip(2.0)),("nanotech_retract",clip(3.2,True)),("nanotech_park",clip(4.0,park=True))):
  assert "animation.power_armor."+name not in doc["animations"]
  doc["animations"]["animation.power_armor."+name]=c
 assert all(doc["animations"][k]==v for k,v in original.items())
 put(ap,doc)
 assert before==(sha(mp),sha(tp)),mk
print("V179_V211_NANOTECH_24_TIERS_CLASSIC_ASSETS_UNCHANGED_SYNCED_REACTOR_JARVIS_SOURCE_PASS")
