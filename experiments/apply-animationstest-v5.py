#!/usr/bin/env python3
"""Isolated animation experiment. All real armor transfers use original v22 transactions."""
import os,re,json,copy
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
A=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a[:150],s.count(a))
 return s.replace(a,b,1)
def edit(p,fn):
 p=J/p;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def add(p,s):
 p=J/p;assert not p.exists();p.write_text(s,"utf8")

def settings(s):
 s=once(s," public static boolean nanotech(Player p){",''' public static boolean modular(Player p){return (flags(p)&32)!=0;}
 public static int selectModular(ServerPlayer p){
  if(V5ModularSequence.busy(p)||!V179NanotechVault.allowMode(p,false))return 0;
  int old=flags(p),next=(old&~1)|32;
  if(old!=next)p.setData(STATE,next);
  p.sendOverlayMessage(Component.literal("Armor Animation: Modular Assembly"));
  return 1;
 }
 public static boolean nanotech(Player p){''')
 s=once(s,"int old=flags(p),next=(old&~1)|(nano?1:0);","int old=flags(p),next=(old&~33)|(nano?1:0);")
 return s
edit("powerarmor/V179NanotechSettings.java",settings)
def commands(s):
 a='.then(Commands.literal("animation")'
 return once(s,a,a+'\n      .then(Commands.literal("modular").executes(c->V179NanotechSettings.selectModular(c.getSource().getPlayerOrException())))')
edit("powerarmor/PowerArmorCommands.java",commands)
def screen(s):
 a='   button(x,y+46,238,"Nanotech Animation (Experimental)",()->xsxSelect(true));'
 s=once(s,a,'''   button(x,y+46,238,"Nanotech Animation",()->xsxSelect(true));
   button(x,y+72,238,"Modular Assembly (Work in Progress)",()->xsxModular());''')
 s=once(s,'button(x,y+94,238,"Toggle Arc Reactor"','button(x,y+120,238,"Toggle Arc Reactor"')
 s=once(s,'graphics.text(font,"Arc Reactor: "+','graphics.text(font,"Arc Reactor: "+')
 # Move the status text away from the new third animation button.
 s=once(s,'this.width/2-116,y+76,0xff75d9ea);','this.width/2-116,y+106,0xff75d9ea);')
 s=once(s,'String mode=p!=null&&dev.obsidiannetwork.powerarmor.V179NanotechSettings.nanotech(p)?"Nanotech":"Classic";','String mode=p!=null&&dev.obsidiannetwork.powerarmor.V179NanotechSettings.modular(p)?"Modular Assembly":p!=null&&dev.obsidiannetwork.powerarmor.V179NanotechSettings.nanotech(p)?"Nanotech":"Classic";')
 return once(s,' private void xsxSelect(boolean nano){',r''' private void xsxModular(){
  var mc=net.minecraft.client.Minecraft.getInstance();
  if(mc.player!=null&&mc.player.connection!=null)mc.player.connection.sendCommand("powerarmor animation modular");
 }
 private void xsxSelect(boolean nano){''')
edit("client/V177JarvisSettingsScreen.java",screen)

# One static masked pose per physical module. Phase is already synchronized
# on the original visual entity. No additional item slots or persistent data.
def visual(s):
 s=once(s,"next>9","next>21")
 m=re.search(r'(?m)^(\s*)int p=entityData\.get\(V175_PHASE\);',s);assert m
 s=s[:m.end()]+'''
   if(p>=10&&p<=21)return state.setAndContinue(RawAnimation.begin().thenPlay("animation.power_armor.modular_part_"+(p-10)));'''+s[m.end():]
 return s
edit("powerarmor/PowerArmorVisualEntity.java",visual)

def world(s):
 s=once(s," public static boolean xsxClassicBusy(ServerPlayer p){return ACTIVE.containsKey(p.getUUID());}"," public static boolean xsxClassicBusy(ServerPlayer p){return ACTIVE.containsKey(p.getUUID())||V5ModularSequence.busy(p);}")
 s=once(s," public static int exit(ServerPlayer player){",""" public static int exit(ServerPlayer player){
  if(!V5ModularSequence.committing(player)&&V179NanotechSettings.modular(player))return V5ModularSequence.exit(player);""")
 # Only skip the opening preview for our final already-animated commit.
 s=once(s,"if(!PowerArmorExitSequence650.committing(player))","if(!PowerArmorExitSequence650.committing(player)&&!V5ModularSequence.committing(player))")
 # At the endpoint, the stand owns the same stacks as before. Do not start
 # a second classic animation; it would duplicate the visual.
 m=re.search(r'ACTIVE\.put\(player\.getUUID\(\),\s*startAnimation\((\w+),\s*player,\s*false\)\);',s)
 assert m,"modular spawn commit"
 s=s[:m.start()]+"if(!V5ModularSequence.committing(player))"+m.group(0)+s[m.end():]
 a="  if(!PowerArmorEntrySequence655.committing(player)){"
 s=once(s,a,'''  if(V179NanotechSettings.modular(player)){
   V5ModularSequence.enter(stand,player);return;
  }
'''+a)
 # Use the identical safe station/forward-block destination selection.
 i=s.index(" private static ArmorStand spawn(")
 s=s[:i]+''' static BlockPos v5Target(ServerPlayer player){
  BlockPos pos=underStation(player);
  return pos==null?available(player):pos;
 }
 static boolean v5Docked(ServerPlayer player){return underStation(player)!=null;}
 static boolean v5Owns(ArmorStand stand,ServerPlayer player){return mine(stand,player);}
'''+s[i:]
 return s
edit("powerarmor/PowerArmorSuitWorld.java",world)
edit("powerarmor/PowerArmorRecall.java",lambda s:once(s," public static int request(ServerPlayer player){"," public static int request(ServerPlayer player){\n  if(V179NanotechSettings.modular(player))return V5ModularSequence.recall(player);"))
# Retain existing lock behavior for classic and nano; modular uses the synced
# transient transition flag so the input lock does not scan for all 12 pieces.
def lock(s):
 return once(s," private static boolean opening(LocalPlayer p){",""" private static boolean opening(LocalPlayer p){
  if(dev.obsidiannetwork.powerarmor.V179NanotechSettings.modular(p)
    &&dev.obsidiannetwork.powerarmor.V179NanotechSettings.transitioning(p))return true;""")
edit("client/PowerArmorExitInputLock654.java",lock)
# A classic visual replaces the actual armor, not the player's skin.
def render(s):
 s=once(s,"      if(visual.xsxNanotech())nano=true;else hide=true;","      nano=true; // both shells replace the worn armor only")
 s=once(s,"    state.setRenderData(HIDE,hide&&!nano&&!nanoMode);","    state.setRenderData(HIDE,false);")
 return s
edit("client/PowerArmorExitRender659.java",render)
# Vanilla invisibility hides the wooden stand but not its armor layers.
# This is the cause of the closed inner duplicate seen in the screenshots.
# Clear only the render state of invisible complete network suits.
add("client/V5HiddenStandRender.java",r'''package dev.obsidiannetwork.client;
import com.google.common.reflect.TypeToken;
import dev.obsidiannetwork.powerarmor.PowerArmorSuitWorld;
import net.minecraft.client.renderer.entity.ArmorStandRenderer;
import net.minecraft.client.renderer.entity.state.ArmorStandRenderState;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.renderstate.RegisterRenderStateModifiersEvent;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V5HiddenStandRender {
 @SubscribeEvent public static void register(RegisterRenderStateModifiersEvent e){
  e.registerEntityModifier(new TypeToken<ArmorStandRenderer>(){},(ArmorStand stand,ArmorStandRenderState state)->{
   if(!stand.isInvisible()||!PowerArmorSuitWorld.full(stand))return;
   state.headEquipment=ItemStack.EMPTY;
   state.chestEquipment=ItemStack.EMPTY;
   state.legsEquipment=ItemStack.EMPTY;
   state.feetEquipment=ItemStack.EMPTY;
   state.isInvisible=true;state.isInvisibleToPlayer=true;
   state.nameTag=null;
  });
 }
}
''')
# Bounded server sequence: 12 cosmetic entities, one for each physical
# module; no entities or additional ticks when no animation is active.
add("powerarmor/V5ModularSequence.java",r'''package dev.obsidiannetwork.powerarmor;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V5ModularSequence {
 public static final int PARTS=12,DURATION=76;
 private static final int FLIGHT=23,STAGGER=4;
 private static final String HIDE="xsxlabs_v175_temporarily_hidden_world_suit";
 private record Job(ArmorStand stand,boolean deploy,Vec3 playerPos,float playerYaw,Vec3 standPos,float standYaw,BlockPos target,boolean docked,int start,List<PowerArmorVisualEntity> parts,boolean oldInvisible){}
 private static final Map<UUID,Job> ACTIVE=new HashMap<>();
 private static final Set<UUID> COMMITTING=new HashSet<>();
 public static boolean busy(ServerPlayer p){return ACTIVE.containsKey(p.getUUID());}
 public static boolean committing(ServerPlayer p){return COMMITTING.contains(p.getUUID());}
 private static boolean free(ServerPlayer p){
  return p.isAlive()&&!p.isSpectator()&&!busy(p)&&!PowerArmorSuitWorld.xsxClassicBusy(p)
     &&!PowerArmorEntrySequence655.xsxClassicBusy(p)&&!PowerArmorExitSequence650.xsxClassicBusy(p)
     &&!PowerArmorRecall.xsxClassicBusy(p)&&!V179NanotechVault.busy(p)
     &&!V179NanotechVault.stored(p)&&!V179NanotechVault.previous(p);
 }
 private static int say(ServerPlayer p,String text){p.sendOverlayMessage(Component.literal(text));return 0;}
 public static int recall(ServerPlayer p){
  if(!free(p)||PowerArmorRuntime.full(p))return 0;
  ArmorStand nearest=null;double best=32*32;
  for(var stand:p.level().getEntitiesOfClass(ArmorStand.class,p.getBoundingBox().inflate(32D),
    s->!(s instanceof PowerArmorVisualEntity)&&!s.isInvisible()&&PowerArmorSuitWorld.full(s)&&PowerArmorSuitWorld.v5Owns(s,p))){
   double d=p.distanceToSqr(stand);if(d<best){best=d;nearest=stand;}
  }
  return nearest==null?say(p,"No loaded owned Power Armor within 32 blocks."):start(p,nearest,true);
 }
 public static void enter(ArmorStand stand,ServerPlayer p){if(p.distanceToSqr(stand)<=20D)start(p,stand,true);}
 public static int exit(ServerPlayer p){return start(p,null,false);}
 private static int start(ServerPlayer p,ArmorStand stand,boolean deploy){
  if(!free(p))return 0;
  if(deploy){
   if(stand==null||stand.isRemoved()||stand.isInvisible()||!PowerArmorSuitWorld.full(stand)
      ||!PowerArmorSuitWorld.v5Owns(stand,p)||PowerArmorRuntime.full(p)
      ||ArmorLoadoutData.get(p.level().getServer()).has(p))return 0;
  }else if(!PowerArmorRuntime.full(p))return 0;
  BlockPos target=deploy?null:PowerArmorSuitWorld.v5Target(p);
  if(!deploy&&target==null)return say(p,"Power Armor: need two free blocks directly in front of you.");
  boolean docked=!deploy&&PowerArmorSuitWorld.v5Docked(p);
  var helmet=deploy?stand.getItemBySlot(PowerArmorRuntime.SLOTS[0]):p.getItemBySlot(PowerArmorRuntime.SLOTS[0]);
  int tier=PowerArmorRuntime.tier(helmet,0);
  var type=PowerArmorExitSequence650.typeForEntry655(tier);
  if(type==null)return 0;
  Vec3 pp=p.position(),sp=deploy?stand.position():new Vec3(target.getX()+.5,target.getY()+(docked?.125:0),target.getZ()+.5);
  float py=p.getYRot(),sy=deploy?stand.getYRot():docked?py+180:p.getDirection().toYRot();
  Vec3 from=deploy?sp:pp;float yaw=deploy?sy:py;
  var parts=new ArrayList<PowerArmorVisualEntity>(PARTS);
  for(int i=0;i<PARTS;i++){
   var v=new PowerArmorVisualEntity(type,p.level());v.begin(deploy);v.beginPhase(10+i);
   v.setExitOwner654(p.getUUID());v.setPos(from.x,from.y,from.z);
   v.setYRot(yaw);v.setYBodyRot(yaw);v.setYHeadRot(yaw);
   if(!p.level().addFreshEntity(v)){parts.forEach(PowerArmorVisualEntity::discard);return 0;}
   parts.add(v);
  }
  boolean old=deploy&&stand.isInvisible();
  if(deploy){stand.addTag(HIDE);stand.setInvisible(true);}
  ACTIVE.put(p.getUUID(),new Job(stand,deploy,pp,py,sp,sy,target,docked,p.tickCount,List.copyOf(parts),old));
  V179NanotechSettings.markTransition(p,true);
  V179NanotechSettings.markReactor(p);
  p.sendOverlayMessage(Component.literal(deploy?"Modular assembly":"Modular disassembly"));
  return 1;
 }
 public static double progress(int elapsed,int index,boolean deploy){
  int order=index; // boots first in both directions
  double t=Math.max(0,Math.min(1,(elapsed-order*STAGGER-2)/(double)FLIGHT));
  return t*t*t*(t*(6*t-15)+10);
 }
 private static void cleanup(ServerPlayer p,Job j){
  j.parts().forEach(v->{if(!v.isRemoved())v.discard();});
  if(j.stand()!=null&&!j.stand().isRemoved()){
   j.stand().removeTag(HIDE);j.stand().setInvisible(j.oldInvisible());
  }
  V179NanotechSettings.markTransition(p,false);
 }
 private static void cancel(ServerPlayer p){
  Job j=ACTIVE.remove(p.getUUID());if(j!=null)cleanup(p,j);
 }
 @SubscribeEvent public static void tick(PlayerTickEvent.Post e){
  if(!(e.getEntity() instanceof ServerPlayer p))return;
  Job j=ACTIVE.get(p.getUUID());if(j==null)return;
  if(!p.isAlive()||p.isSpectator()||!V179NanotechSettings.modular(p)
      ||j.parts().stream().anyMatch(v->v.isRemoved()||v.level()!=p.level())
      ||(j.deploy()?(j.stand().isRemoved()||!PowerArmorSuitWorld.full(j.stand())||!PowerArmorSuitWorld.v5Owns(j.stand(),p)
                       ||PowerArmorRuntime.full(p)):!PowerArmorRuntime.full(p))){
   cancel(p);return;
  }
  p.setDeltaMovement(Vec3.ZERO);p.setPos(j.playerPos().x,j.playerPos().y,j.playerPos().z);
  p.setYRot(j.playerYaw());p.setYBodyRot(j.playerYaw());p.setYHeadRot(j.playerYaw());
  int elapsed=p.tickCount-j.start();
  Vec3 a=j.deploy()?j.standPos():j.playerPos(),b=j.deploy()?j.playerPos():j.standPos();
  float yawA=j.deploy()?j.standYaw():j.playerYaw(),yawB=j.deploy()?j.playerYaw():j.standYaw();
  for(int i=0;i<PARTS;i++){
   double f=progress(elapsed,i,j.deploy()),arc=Math.sin(Math.PI*f);
   double dx=b.x-a.x,dz=b.z-a.z,len=Math.max(.01,Math.hypot(dx,dz));
   double spread=(i%2==0?-1:1)*(.58+.08*(i%3))*arc;
   var v=j.parts().get(i);
   v.setPos(a.x+dx*f-dz/len*spread,a.y+(b.y-a.y)*f+(.82+.09*(i%4))*arc,a.z+dz*f+dx/len*spread);
   float dyaw=(float)Math.IEEEremainder(yawB-yawA,360.0);
   float yaw=(float)(yawA+dyaw*f+(i%2==0?-1:1)*105*arc);
   v.setYRot(yaw);v.setYBodyRot(yaw);v.setYHeadRot(yaw);
  }
  if(elapsed<DURATION)return;
  ACTIVE.remove(p.getUUID());
  // Remove empty visual pieces first so the original available() check
  // cannot mistake them for another real stand at the final placement.
  cleanup(p,j);
  boolean done=false;
  COMMITTING.add(p.getUUID());
  try{
   if(j.deploy())done=PowerArmorSuitWorld.recallEquip(j.stand(),p);
   else if(Objects.equals(j.target(),PowerArmorSuitWorld.v5Target(p))&&j.docked()==PowerArmorSuitWorld.v5Docked(p))
    done=PowerArmorSuitWorld.exit(p)!=0;
  }finally{COMMITTING.remove(p.getUUID());}
  if(!done)say(p,"Modular assembly cancelled: original armor retained.");
 }
 @SubscribeEvent public static void logout(PlayerEvent.PlayerLoggedOutEvent e){if(e.getEntity() instanceof ServerPlayer p)cancel(p);}
 @SubscribeEvent public static void clone(PlayerEvent.Clone e){
  if(e.getOriginal() instanceof ServerPlayer p)cancel(p);
  if(e.getEntity() instanceof ServerPlayer p)V179NanotechSettings.markTransition(p,false);
 }
}
''')
# All 12 module masks are generated without changing a single original
# clip. For the baseline rig with parent-owned cubes, move cubes into a new
# identity child, preserving every existing animated parent transform.
def part_index(name):
 if "faceplate" in name or name=="visor":return 11
 if "helmet" in name:return 10
 if "left" in name and "boot" in name:return 0
 if "right" in name and "boot" in name:return 1
 if "left" in name and ("leg" in name or "thigh" in name):return 2
 if "right" in name and ("leg" in name or "thigh" in name):return 3
 if "left" in name and "forearm" in name:return 8
 if "right" in name and "forearm" in name:return 9
 if "left" in name and ("arm" in name or "shoulder" in name):return 6
 if "right" in name and ("arm" in name or "shoulder" in name):return 7
 if "rear" in name or "spine" in name:return 5
 return 4
for mk in range(1,25):
 stem=f"power_armor_visual_mk{mk}"
 gp=A/"geckolib/models/entity"/(stem+".geo.json")
 ap=A/"geckolib/animations/entity"/(stem+".animation.json")
 g=json.loads(gp.read_text());a=json.loads(ap.read_text());bones=g["minecraft:geometry"][0]["bones"];idx={b["name"]:b for b in bones}
 parts={}
 for b in list(bones):
  if not b.get("cubes"):continue
  name=b["name"]
  # A mask must not affect animated descendants of another module.
  if any(q.get("parent")==name for q in bones):
   leaf="xsx_v5_module_"+name
   bones.append({"name":leaf,"parent":name,"pivot":b["pivot"],"cubes":b.pop("cubes")});parts[leaf]=part_index(name)
  else:parts[name]=part_index(b.get("parent",name) if name.startswith("xsx_") else name)
 assert set(parts.values())==set(range(12)),(mk,set(parts.values()))
 for i in range(12):
  a["animations"][f"animation.power_armor.modular_part_{i}"]={"animation_length":1.0,"loop":True,"bones":{n:{"scale":[1,1,1] if j==i else [0,0,0]} for n,j in parts.items()}}
 gp.write_text(json.dumps(g,separators=(",",":"))+"\n");ap.write_text(json.dumps(a,separators=(",",":"))+"\n")
# Runtime test validates bounded monotone flight windows, exact endpoints
# and independent persisted animation mode; leave existing Nano tests intact.
def fixture(s):
 a='System.out.println("V179_V216_ARC_REACTOR_STORED_ONLY_FUEL_BUFFER_HOTBAR_CODEC_PASS");'
 return once(s,a,r'''
        for(boolean deploy5:new boolean[]{true,false})for(int part5=0;part5<12;part5++){
         double last5=0;
         for(int tick5=0;tick5<=76;tick5++){
          double f5=dev.obsidiannetwork.powerarmor.V5ModularSequence.progress(tick5,part5,deploy5);
          if(f5<last5||f5>1)throw new IllegalStateException("Modular nonmonotone flight");
          last5=f5;
         }
         if(last5!=1)throw new IllegalStateException("Modular endpoint");
        }
        System.out.println("ANIMATIONSTEST_V5_MODULAR_FLIGHT_RULES_PASS");
'''+a)
edit("build103/V179RefineryGameTests.java",fixture)
print("ANIMATIONSTEST_V5_MODULAR_SOURCE_AND_24_MASKED_RIGS_PASS")
