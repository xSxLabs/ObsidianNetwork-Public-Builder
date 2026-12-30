#!/usr/bin/env python3
"""Flight Module visuals: model-space four-nozzle exhaust and flight pose.
Keep all original armor assets, physics, energy use and normal sprint controls."""
import os,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
def once(s,a,b):
 assert s.count(a)==1,(a[:160],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def add(rel,s):
 p=J/rel;assert not p.exists();p.write_text(s,"utf8")
def flight(s):
 s=once(s," private static Supplier<AttachmentType<Integer>> MODE;",
 " private static Supplier<AttachmentType<Integer>> MODE,VISUAL;")
 s=once(s,'  MODE=types.register("repulsor_flight",()->AttachmentType.builder(()->0).sync(ByteBufCodecs.VAR_INT).build());',
 '''  MODE=types.register("repulsor_flight",()->AttachmentType.builder(()->0).sync(ByteBufCodecs.VAR_INT).build());
  VISUAL=types.register("repulsor_visual",()->AttachmentType.builder(()->0).sync(ByteBufCodecs.VAR_INT).build());''')
 s=once(s," public static boolean cruising(Player p)",r''' // 0 idle, 1 hover, 2 cruise, 3 boost. Only transitions synchronize.
 public static int visual(Player p){return p!=null&&p.hasData(VISUAL)?p.getData(VISUAL):0;}
 @SubscribeEvent public static void visualTick(PlayerTickEvent.Post event){
  if(!(event.getEntity() instanceof ServerPlayer p))return;
  int next=0;
  if((p.getAbilities().flying||cruising(p))&&p.isAlive()&&!p.onGround()&&!p.isPassenger()&&!V179NanotechSettings.transitioning(p)&&equipped(p)){
   if(cruising(p)&&p.isFallFlying()){
    long fe=EnergyTool.energy(p.getItemBySlot(EquipmentSlot.CHEST));
    if(fe>=NetworkElytraItem.flightCost(p.getItemBySlot(EquipmentSlot.CHEST))/5L)
     next=p.isShiftKeyDown()&&fe>=NetworkElytraItem.boostCost(p.getItemBySlot(EquipmentSlot.CHEST))/5L?3:2;
   }else if(p.getAbilities().flying)next=1;
  }
  if(visual(p)!=next)p.setData(VISUAL,next);
 }
 public static boolean cruising(Player p)''')
 return s
edit("powerarmor/V27RepulsorFlight.java",flight)
# Dedicated rebindable key, shared category. No interception of vanilla sprint.
p=J/"client/V27RepulsorClient.java"
p.write_text(r'''package dev.obsidiannetwork.client;
import com.mojang.blaze3d.platform.InputConstants;
import dev.obsidiannetwork.powerarmor.V27RepulsorFlight;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import org.lwjgl.glfw.GLFW;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V27RepulsorClient {
 private static final KeyMapping CRUISE=new KeyMapping(
   "key.obsidiannetwork.repulsor_cruise",InputConstants.Type.KEYSYM,
   GLFW.GLFW_KEY_LEFT_ALT,V178KeybindCategory.XSXLABS);
 @SubscribeEvent public static void register(RegisterKeyMappingsEvent e){e.register(CRUISE);}
 @SubscribeEvent public static void tick(ClientTickEvent.Post event){
  var mc=Minecraft.getInstance();
  boolean pressed=false;
  while(CRUISE.consumeClick())pressed=true;
  if(!pressed||mc.screen!=null||mc.player==null||mc.player.connection==null)return;
  var p=mc.player;
  if(V27RepulsorFlight.cruising(p)||(p.getAbilities().flying&&!p.onGround()&&V27RepulsorFlight.equipped(p)))
   p.connection.sendCommand("powerarmor repulsor");
 }
}
''',"utf8")
add("client/V28RepulsorLayer.java",r'''package dev.obsidiannetwork.client;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.obsidiannetwork.powerarmor.V27RepulsorFlight;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.*;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Player;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
public final class V28RepulsorLayer extends RenderLayer<AvatarRenderState,PlayerModel>{
 private static final Identifier TEXTURE=Identifier.fromNamespaceAndPath("obsidiannetwork","textures/entity/repulsor_exhaust.png");
 // Three tapered stepped sections, bright inner core and a collar. All four
 // exhausts reuse the same immutable baked geometry, scaled by current thrust.
 private static final ModelPart FLAME=bake();
 private static ModelPart bake(){
  MeshDefinition mesh=new MeshDefinition();
  mesh.getRoot().addOrReplaceChild("jet",CubeListBuilder.create()
    .texOffs(0,0).addBox(-1.65F,-.5F,-1.65F,3.3F,1.1F,3.3F)
    .texOffs(16,0).addBox(-1.2F,.6F,-1.2F,2.4F,2.5F,2.4F)
    .texOffs(32,0).addBox(-.85F,3.1F,-.85F,1.7F,4F,1.7F)
    .texOffs(48,0).addBox(-.42F,7.1F,-.42F,.84F,4F,.84F),
    PartPose.offset(0F,0F,0F));
  return LayerDefinition.create(mesh,64,64).bakeRoot().getChild("jet");
 }
 public V28RepulsorLayer(RenderLayerParent<AvatarRenderState,PlayerModel> parent){super(parent);}
 @Override public void submit(PoseStack pose,SubmitNodeCollector nodes,int light,AvatarRenderState state,float yaw,float pitch){
  var mc=Minecraft.getInstance();
  if(mc.level==null||mc.player==null||state.isSpectator)return;
  if(!(mc.level.getEntity(state.id) instanceof Player p)||p.isInvisible()||p.distanceToSqr(mc.player)>64D*64D)return;
  int mode=V27RepulsorFlight.visual(p);
  if(mode==0||!V176CreativeFlightParticles.enabled())return;
  float speed=(float)Math.min(1.0,p.getDeltaMovement().length()/.9D);
  float flicker=1F+.09F*(float)Math.sin(state.ageInTicks*(mode==3?1.9F:1.2F));
  float length=(mode==3?2.0F:mode==2?1.2F:.68F+.35F*speed)*flicker;
  float width=mode==3?1.13F:mode==2?.93F:.78F;
  var model=getParentModel();
  nozzle(pose,nodes,model.rightArm,-.5F,10.7F,0F,length*.78F,width*.8F);
  nozzle(pose,nodes,model.leftArm,.5F,10.7F,0F,length*.78F,width*.8F);
  nozzle(pose,nodes,model.rightLeg,0F,12.65F,0F,length,width);
  nozzle(pose,nodes,model.leftLeg,0F,12.65F,0F,length,width);
 }
 private static void nozzle(PoseStack pose,SubmitNodeCollector nodes,ModelPart joint,float x,float y,float z,float length,float width){
  pose.pushPose();
  try{
   joint.translateAndRotate(pose);
   pose.translate(x/16F,y/16F,z/16F);
   pose.scale(width,length,width);
   nodes.submitModelPart(FLAME,pose,RenderTypes.entitySolid(TEXTURE),0xF000F0,OverlayTexture.NO_OVERLAY,
     null,false,false,0xFFFFFFFF,null,0);
  }finally{pose.popPose();}
 }
 @EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
 public static final class Register{
  @SubscribeEvent public static void layers(EntityRenderersEvent.AddLayers event){
   for(var skin:event.getSkins()){
    var renderer=event.getPlayerRenderer(skin);
    if(renderer!=null)renderer.addLayer(new V28RepulsorLayer(renderer));
   }
  }
 }
}
''')
add("client/V28RepulsorPose.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.powerarmor.V27RepulsorFlight;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.world.entity.player.Player;
public final class V28RepulsorPose{
 private V28RepulsorPose(){}
 public static void apply(HumanoidModel<?> model,HumanoidRenderState state){
  if(!(state instanceof AvatarRenderState avatar)||V176AttackPoseContext.aim(state))return;
  var mc=Minecraft.getInstance();
  if(mc.level==null||!(mc.level.getEntity(avatar.id) instanceof Player p))return;
  int mode=V27RepulsorFlight.visual(p);
  if(mode==0)return;
  float cruise=mode>=2?avatar.fallFlyingScale():0F;
  float speed=(float)Math.min(1D,p.getDeltaMovement().length()/.9D);
  float wave=.035F*(float)Math.sin(avatar.ageInTicks*.22F);
  float arms=.18F+.22F*speed;
  float angle=(mode==3?.08F:.24F)*cruise;
  var movement=p.getDeltaMovement();
  var look=p.getLookAngle();
  double horizontal=Math.hypot(look.x,look.z);
  float forward=horizontal<1.0e-4?0F:(float)Math.clamp((movement.x*look.x+movement.z*look.z)/horizontal,-1D,1D);
  float lateral=horizontal<1.0e-4?0F:(float)Math.clamp((-movement.x*look.z+movement.z*look.x)/horizontal,-1D,1D);
  // Hover palms angled outward, cruise arms streamlined along the suit.
  model.rightArm.xRot=angle+.38F*forward*(1F-cruise)+wave;
  model.leftArm.xRot=angle+.38F*forward*(1F-cruise)-wave;
  model.rightArm.zRot=arms*(1F-cruise)+.12F*cruise+.18F*lateral*(1F-cruise);
  model.leftArm.zRot=-arms*(1F-cruise)-.12F*cruise+.18F*lateral*(1F-cruise);
  model.rightArm.yRot=.10F*(1F-cruise);
  model.leftArm.yRot=-model.rightArm.yRot;
  model.rightLeg.xRot=.10F*(1F-cruise)+wave;
  model.leftLeg.xRot=.10F*(1F-cruise)-wave;
  model.rightLeg.zRot=.075F*(1F-cruise);
  model.leftLeg.zRot=-model.rightLeg.zRot;
 }
}
''')
add("mixin/V28RepulsorPoseMixin.java",r'''package dev.obsidiannetwork.mixin;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(HumanoidModel.class)
public abstract class V28RepulsorPoseMixin{
 @Inject(method="setupAnim(Lnet/minecraft/client/renderer/entity/state/HumanoidRenderState;)V",at=@At("TAIL"))
 private void xsxlabs$repulsorPose(HumanoidRenderState state,CallbackInfo ci){
  dev.obsidiannetwork.client.V28RepulsorPose.apply((HumanoidModel<?>)(Object)this,state);
 }
}
''')
p=R/"obsidiannetwork.mixins.json";data=json.loads(p.read_text("utf8"))
assert "V28RepulsorPoseMixin" not in data["client"]
data["client"].append("V28RepulsorPoseMixin");p.write_text(json.dumps(data,indent=2)+"\n","utf8")
# Retain old standalone Elytra particles; limit Flight Module's supplemental
# trails and keep its existing visual toggle consistent in cruise and hover.
def trails(s):
 a="   if(creativeArmor && !V176CreativeFlightParticles.enabled())continue;"
 s=once(s,a,'''   int repulsorMode=dev.obsidiannetwork.powerarmor.V27RepulsorFlight.visual(p);
   if((creativeArmor||repulsorMode>0) && !V176CreativeFlightParticles.enabled())continue;
   if(repulsorMode>0&&p.tickCount%3!=0)continue;''')
 return once(s,"   int count=boost?3:1;","   int count=repulsorMode>0?1:(boost?3:1);")
edit("client/PowerArmorBuild98Client.java",trails)
# UV regions match the baked sections. Opaque, unlit blue-white flame and
# orange-gold nozzle core; no shader-specific emissive pack needed.
im=Image.new("RGBA",(64,64),(0,0,0,0));d=ImageDraw.Draw(im)
for x,col in [(0,"#FFE7A3"),(16,"#F5FCFF"),(32,"#67D8FF"),(48,"#237DFF")]:
 d.rectangle((x,0,x+15,20),fill=col)
 if x==0:d.rectangle((x+2,2,x+12,3),fill="#FFFFFF")
 elif x==32:d.rectangle((x+2,1,x+5,9),fill="#B6F3FF")
p=R/"assets/obsidiannetwork/textures/entity/repulsor_exhaust.png";assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True);im.save(p)
for loc in ("en_us","de_de"):
 p=R/"assets/obsidiannetwork/lang"/(loc+".json");v=json.loads(p.read_text("utf8"))
 v["key.obsidiannetwork.repulsor_cruise"]="Repulsor Flight: Toggle Cruise Mode"
 p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
print("V179_V28_REPULSOR_JOINT_MOUNTED_EXHAUST_ANIMATED_POSE_REBINDABLE_LEFT_ALT_SOURCE_PASS")
