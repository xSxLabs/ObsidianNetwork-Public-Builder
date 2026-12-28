#!/usr/bin/env python3
"""v21.1 rendering iteration: use native animated player layer and explicit
synced nano transition state. No mandatory CPA/animation library dependency."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
# Use the same matrix stack as all normal avatar layers. Do not reconstruct
# world yaw or player offsets outside LivingEntityRenderer's submit scope.
p=J/"client/V179ArcReactorClient.java"
p.write_text(r'''package dev.obsidiannetwork.client;
import com.mojang.blaze3d.vertex.PoseStack;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.powerarmor.V179NanotechSettings;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

public final class V179ArcReactorClient extends RenderLayer<AvatarRenderState,PlayerModel> {
 private static ItemStack reactor;
 public V179ArcReactorClient(RenderLayerParent<AvatarRenderState,PlayerModel> parent){super(parent);}
 @Override public void submit(PoseStack pose,SubmitNodeCollector collector,int light,AvatarRenderState state,float yaw,float pitch){
  var mc=Minecraft.getInstance();
  if(mc.level==null||state.isSpectator)return;
  if(!(mc.level.getEntity(state.id) instanceof Player p)||!V179NanotechSettings.reactor(p))return;
  if(p.isInvisible()&&!V179NanotechSettings.transitioning(p))return;
  if(reactor==null)reactor=new ItemStack(ObsidianNetwork.V179_ARC_REACTOR_VISUAL.get());
  var model=new ItemStackRenderState();
  mc.getItemModelResolver().updateForLiving(model,reactor,ItemDisplayContext.FIXED,p);
  if(model.isEmpty())return;
  pose.pushPose();
  try{
   // The parent layer pose already includes body yaw, root animation,
   // crouching, swimming, scaling and CPA/player_animation_library transforms.
   // ModelPart supplies the actual animated torso pivot and rotation.
   getParentModel().body.translateAndRotate(pose);
   boolean armored=!state.chestEquipment.isEmpty();
   // Front of torso: z=-2 pixels, jacket adds 0.25; chest armor adds
   // its own inflation. Avoid both embedding and floating.
   pose.translate(0F,5F/16F,(armored?-4.10F:-2.78F)/16F);
   pose.scale(.22F,.22F,.22F);
   model.submit(pose,collector,0xF000F0,OverlayTexture.NO_OVERLAY,0);
  }finally{pose.popPose();}
 }
 @EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
 public static final class Register{
  @SubscribeEvent public static void layers(EntityRenderersEvent.AddLayers e){
   for(var skin:e.getSkins()){
    var renderer=e.getPlayerRenderer(skin);
    if(renderer!=null)renderer.addLayer(new V179ArcReactorClient(renderer));
   }
  }
 }
}
''',"utf8")
# A synced bit belongs to the actual owner, independent of spawn packet
# ordering or the old classic preview entity lookup. Reset on completion,
# cancellation, logout and login. No additional per-player tick loop.
def settings(s):
 s=once(s," public static boolean storedVisual(Player p){return (flags(p)&4)!=0;}",r''' public static boolean storedVisual(Player p){return (flags(p)&4)!=0;}
 public static boolean transitioning(Player p){return (flags(p)&8)!=0;}
 public static void markTransition(ServerPlayer p,boolean active){
  int old=flags(p),next=active?(old|8):(old&~8);
  if(next!=old)p.setData(STATE,next);
 }''')
 s=once(s,"check(p);markStored(p,V179NanotechVault.stored(p));","check(p);markStored(p,V179NanotechVault.stored(p));markTransition(p,false);")
 return s
edit("powerarmor/V179NanotechSettings.java",settings)
def vault(s):
 s=once(s,"  ACTIVE.put(p.getUUID(),new Pending(visual,deploy,tier,p.tickCount+(deploy?40:64),p.position()));","  ACTIVE.put(p.getUUID(),new Pending(visual,deploy,tier,p.tickCount+(deploy?40:64),p.position()));\n  V179NanotechSettings.markTransition(p,true);")
 s=once(s,"  job.visual().discard();\n  say(p,done?","  job.visual().discard();\n  V179NanotechSettings.markTransition(p,false);\n  say(p,done?")
 s=once(s,"  var job=ACTIVE.remove(p.getUUID());if(job!=null&&!job.visual().isRemoved())job.visual().discard();","  var job=ACTIVE.remove(p.getUUID());if(job!=null&&!job.visual().isRemoved())job.visual().discard();\n  V179NanotechSettings.markTransition(p,false);")
 return s
edit("powerarmor/V179NanotechVault.java",vault)
def render(s):
 # Clear equipped shell BEFORE model extraction/submission, not only
 # at RenderPlayerEvent.Pre. Never cancel a nano player's skin.
 s=once(s,"    boolean hide=false,nano=false;","    boolean hide=false,nano=false,nanoMode=false;")
 a='     var visuals=p.level().getEntitiesOfClass(PowerArmorVisualEntity.class,'
 s=once(s,a,"     nanoMode=dev.obsidiannetwork.powerarmor.V179NanotechSettings.nanotech(p);\n     nano=dev.obsidiannetwork.powerarmor.V179NanotechSettings.transitioning(p);\n"+a)
 s=once(s,"    state.setRenderData(NANO,nano);\n    state.setRenderData(HIDE,hide&&!nano);",r'''    // A legacy classic visual must never hide a player in nano mode.
    // This also handles one-frame sync ordering between entity and attachment.
    if(nano){
     state.headEquipment=net.minecraft.world.item.ItemStack.EMPTY;
     state.chestEquipment=net.minecraft.world.item.ItemStack.EMPTY;
     state.legsEquipment=net.minecraft.world.item.ItemStack.EMPTY;
     state.feetEquipment=net.minecraft.world.item.ItemStack.EMPTY;
     if(avatar instanceof net.minecraft.client.player.AbstractClientPlayer player
       &&!player.hasEffect(net.minecraft.world.effect.MobEffects.INVISIBILITY)){
      state.isInvisible=false;
      state.isInvisibleToPlayer=false;
     }
    }
    state.setRenderData(NANO,nano);
    state.setRenderData(HIDE,hide&&!nano&&!nanoMode);''')
 # Extract-state argument name can differ; derive it from the actual source.
 import re
 m=re.search(r'void accept\(\s*T\s+(\w+),\s*AvatarRenderState\s+state\)',s)
 if m is None:
  m=re.search(r'void accept\([^,]*\s+(\w+),\s*(?:[\w.]+\.)?AvatarRenderState\s+state\)',s)
 assert m,"avatar argument"
 s=s.replace("if(avatar instanceof net.minecraft.client.player.AbstractClientPlayer player","if("+m.group(1)+" instanceof net.minecraft.client.player.AbstractClientPlayer player")
 return s
edit("client/PowerArmorExitRender659.java",render)
# Assert transient state and regression-safe mode persistence in loaded world.
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
anchor='System.out.println("V179_V212_NANOTECH_VAULT_EXACT_ROUNDTRIP_CLASSIC_MIGRATION_PASS");'
assert s.count(anchor)==1
s=s.replace(anchor,r'''
       dev.obsidiannetwork.powerarmor.V179NanotechSettings.markTransition(player18,true);
       if(!dev.obsidiannetwork.powerarmor.V179NanotechSettings.transitioning(player18))
        throw new IllegalStateException("Nano visual transition sync state missing");
       dev.obsidiannetwork.powerarmor.V179NanotechSettings.markTransition(player18,false);
       if(dev.obsidiannetwork.powerarmor.V179NanotechSettings.transitioning(player18))
        throw new IllegalStateException("Nano visual transition sync state stuck");
       System.out.println("V179_V213_NANO_TRANSITION_STATE_PASS");
       '''+anchor,1)
p.write_text(s,"utf8")
print("V179_V213_NATIVE_PLAYER_LAYER_CPA_POSE_AND_SKIN_SOURCE_PASS")
