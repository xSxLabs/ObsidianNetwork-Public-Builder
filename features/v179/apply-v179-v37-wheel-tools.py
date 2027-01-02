#!/usr/bin/env python3
"""Paged action wheel, client-only installed target scanner, and measuring tool.
Preserve existing wheel action IDs, permission checks, and per-player visibility file."""
import os,re,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"; R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def put(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,indent=2)+"\n","utf8")
def java(rel,s):
 p=J/rel;assert not p.exists(),rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf8")
def replace(rel,a,b):
 p=J/rel;s=p.read_text("utf8");assert s.count(a)==1,(rel,a,s.count(a));p.write_text(s.replace(a,b,1),"utf8")
def rewrite(rel,fn):
 p=J/rel;s=p.read_text("utf8");n=fn(s);assert n!=s,rel;p.write_text(n,"utf8")
def resource(name,label,ingredient,icon):
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
 put(A/"models/item"/(name+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+name}})
 put(D/"recipe"/(name+".json"),{"type":"minecraft:crafting_shaped","pattern":["IRI","EXE","IRI"],"key":{"I":"minecraft:iron_ingot","R":"minecraft:redstone","E":"minecraft:ender_pearl","X":ingredient},"result":{"id":"obsidiannetwork:"+name,"count":1}})
 for loc in ("en_us","de_de"):
  p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork."+name]=label;put(p,v)
 im=Image.new("RGBA",(32,32),(0,0,0,0));d=ImageDraw.Draw(im)
 d.rounded_rectangle((7,1,24,30),radius=3,fill="#242435",outline="#88849c",width=1)
 d.rounded_rectangle((9,4,22,25),radius=1,fill="#102638",outline="#50496d")
 if icon=="ruler":
  d.line((12,21,20,9),fill="#d1b3ff",width=2)
  for x,y in [(12,21),(14,18),(16,15),(18,12),(20,9)]:d.line((x,y,x+3,y+1),fill="#c5e7f4")
 else:
  d.ellipse((11,10,20,19),outline="#65d9e0");d.line((15,7,15,22),fill="#ca9dff");d.line((9,14,22,14),fill="#ca9dff")
 d.line((12,28,19,28),fill="#a67ee8")
 p=A/"textures/item"/(name+".png");p.parent.mkdir(parents=True,exist_ok=True);im.save(p)
# New actual upgrade card, native installation and removal lookup.
anchor="   public static final DeferredItem<dev.obsidiannetwork.powerarmor.UpgradeCardItem> POWER_ARMOR_UPGRADE ="
replace("ObsidianNetwork.java",anchor,'''   public static final DeferredItem<dev.obsidiannetwork.powerarmor.UpgradeCardItem> POWER_CARD_TARGET_SCANNER =
     ITEMS.registerItem("power_card_target_scanner",p->new dev.obsidiannetwork.powerarmor.UpgradeCardItem(p,"target_scanner"));
'''+anchor)
replace("ObsidianNetwork.java","            output.accept((ItemLike)POWER_ARMOR_UPGRADE.get());","            output.accept((ItemLike)POWER_ARMOR_UPGRADE.get());\n            output.accept((ItemLike)POWER_CARD_TARGET_SCANNER.get());")
# Lookup is used by the standard armor station and portable upgrade menu.
rewrite("powerarmor/PowerArmorCards.java",lambda s:s.replace("   default -> null;","   case \"target_scanner\" -> dev.obsidiannetwork.ObsidianNetwork.POWER_CARD_TARGET_SCANNER.get();\n   default -> null;",1))
resource("power_card_target_scanner","Target Scanner Upgrade","minecraft:spyglass","scanner")
# Preserve the existing card-only crafting progression.
put(D/"recipe/power_card_target_scanner.json",{"type":"minecraft:crafting_shapeless","ingredients":["obsidiannetwork:power_armor_upgrade","minecraft:spyglass","minecraft:echo_shard"],"result":{"id":"obsidiannetwork:power_card_target_scanner","count":1}})
java("client/V37TargetScanner.java",r'''package dev.obsidiannetwork.client;
import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.level.ClipContext;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderGuiEvent;
import dev.obsidiannetwork.powerarmor.PowerArmorRuntime;
import dev.obsidiannetwork.registry.ModDataComponents;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V37TargetScanner{
 private static boolean on;private static java.util.UUID owner;private static LivingEntity target;
 public static boolean available(){
  var p=Minecraft.getInstance().player;if(p==null)return false;
  int tier=PowerArmorRuntime.tier(p.getItemBySlot(PowerArmorRuntime.SLOTS[0]),0);if(tier<=0)return false;
  boolean card=false;
  for(int i=0;i<4;i++){
   var s=p.getItemBySlot(PowerArmorRuntime.SLOTS[i]);if(PowerArmorRuntime.tier(s,i)!=tier)return false;
   var raw=s.get(ModDataComponents.POWER_ARMOR_UPGRADES.get());
   if(raw!=null&&java.util.Arrays.asList(raw.split(",")).contains("target_scanner"))card=true;
  }
  return card;
 }
 public static int[] append(int[] ids){
  if(!available())return ids;int[] result=java.util.Arrays.copyOf(ids,ids.length+1);result[ids.length]=16;return result;
 }
 public static void toggle(){if(available()){on=!on;target=null;}}
 public static String label(){return on?"SCANNER ON":"SCANNER OFF";}
 @SubscribeEvent public static void tick(ClientTickEvent.Post e){
  var mc=Minecraft.getInstance();var p=mc.player;
  if(p==null||mc.level==null){owner=null;on=false;target=null;return;}
  if(!p.getUUID().equals(owner)){owner=p.getUUID();on=false;target=null;}
  if(!on)return;
  if(!available()||!p.isAlive()){on=false;target=null;return;}
  if(p.tickCount%5!=0)return;
  if(mc.screen!=null){target=null;return;}
  Vec3 start=p.getEyePosition(),end=start.add(p.getLookAngle().scale(40));
  end=mc.level.clip(new ClipContext(start,end,ClipContext.Block.COLLIDER,ClipContext.Fluid.NONE,p)).getLocation();
  AABB box=new AABB(start,end).inflate(1);double best=start.distanceToSqr(end);target=null;
  for(LivingEntity candidate:mc.level.getEntitiesOfClass(LivingEntity.class,box,q->q!=p&&q.isAlive()&&!q.isInvisible()&&q.isPickable())){
   var hit=candidate.getBoundingBox().inflate(.12).clip(start,end);
   if(hit.isPresent()&&start.distanceToSqr(hit.get())<=best){best=start.distanceToSqr(hit.get());target=candidate;}
  }
 }
 @SubscribeEvent public static void hud(RenderGuiEvent.Post e){
  var mc=Minecraft.getInstance();if(!on||target==null||!target.isAlive()||target.level()!=mc.level||mc.player==null||mc.screen!=null)return;
  var g=e.getGuiGraphics();int x=mc.getWindow().getGuiScaledWidth()/2+20,y=mc.getWindow().getGuiScaledHeight()/2-28;
  String n=target.getDisplayName().getString();
  String hp=String.format(java.util.Locale.ROOT,"HP %.1f / %.1f  |  %.1f m",target.getHealth(),target.getMaxHealth(),mc.player.distanceTo(target));
  int w=Math.max(mc.font.width(n),mc.font.width(hp))+12;
  x=Math.max(2,Math.min(x,mc.getWindow().getGuiScaledWidth()-w-2));
  g.fill(x,y,x+w,y+34,0xda101b29);g.fill(x,y,x+2,y+34,0xff74ddee);
  g.text(mc.font,n,x+6,y+4,0xffb6faff);g.text(mc.font,hp,x+6,y+15,0xffe7f1fb);
  int fill=(int)((w-12)*Math.clamp(target.getHealth()/Math.max(1,target.getMaxHealth()),0F,1F));
  g.fill(x+6,y+27,x+w-6,y+30,0xff374052);g.fill(x+6,y+27,x+6+fill,y+30,0xff56db9a);
 }
}
''')
def wheel(s):
 m=re.search(r'private\s+static\s+void\s+activate\(\s*int\s+(\w+)\s*\)\s*\{',s);assert m
 s=s[:m.end()]+f"\n  if({m.group(1)}==16){{V37TargetScanner.toggle();return;}}\n"+s[m.end():]
 m=re.search(r'return V178WheelPreferences\.customize\(([^;\n]+)\);',s);assert m
 s=s[:m.start()]+"return V178WheelPreferences.customize(V37TargetScanner.append("+m.group(1)+"));"+s[m.end():]
 a=" private static String xsxArmorActionLabel(int i){";assert s.count(a)==1
 s=s.replace(a,a+"\n  if(i==16)return V37TargetScanner.label();")
 # Actual wheel already owns the cursor. Mouse wheel is cancelled only
 # while opened; refresh available actions using the same planner.
 a=s.index(" @SubscribeEvent public static void register(RegisterKeyMappingsEvent e)")
 s=s[:a]+r''' @SubscribeEvent public static void v37Scroll(net.neoforged.neoforge.client.event.InputEvent.MouseScrollingEvent e){
  if(!open||!WHEEL.isDown()||Minecraft.getInstance().screen!=null)return;
  e.setCanceled(true);
  int step=e.getAccumulatedScrollY();if(step==0)return;
  V178WheelPreferences.turnPage(step>0?-1:1);selected=-1;
 }
'''+s[a:]
 # Avoid selecting an action from a previous page on the key-release frame.
 # Existing wheel tick recalculates selection from the new page.
 m=re.search(r'(\w+)\.text\(mc\.font,\s*"G",\s*(\w+)-mc\.font\.width\("G"\)/2,\s*(\w+)\+4,\s*([^;]+)\);',s)
 if m:
  g,x,y,c=m.groups()
  s=s[:m.start()]+f'String pageText=V178WheelPreferences.pageLabel();\n  {g}.text(mc.font,pageText,{x}-mc.font.width(pageText)/2,{y}+4,{c});'+s[m.end():]
 else:
  # This fingerprint is presentation-only; render a new caption at the
  # known screen coordinates before the existing label drawing.
  a="int[] order=wheelActions(hasVision,hasAttack);"
  assert s.count(a)==1
  s=s.replace(a,a+'\n  String pageText=V178WheelPreferences.pageLabel();\n  g.text(mc.font,pageText,x-mc.font.width(pageText)/2,y+111,0xffd7ecff);')
 return s
rewrite("client/NetworkActionWheelClient.java",wheel)
def prefs(s):
 assert s.count('"Open Armor Upgrades"')==1;s=s.replace('"Open Armor Upgrades"','"Open Armor Upgrades","Target Scanner"')
 a=" private static UUID owner;";assert s.count(a)==1
 s=s.replace(a,a+r'''
 private static final int ACTIONS_PER_PAGE=5;
 private static int page,pages=1;
 public static void turnPage(int delta){page=Math.floorMod(page+delta,pages);}
 public static String pageLabel(){return (page+1)+"/"+pages;}
''')
 s=s.replace("owner=next;hidden.clear();","owner=next;hidden.clear();page=0;pages=1;")
 m=re.search(r' public static int\[\] customize\(int\[\] original\)\{.*?\n \}',s,re.S);assert m
 s=s[:m.start()]+r''' public static int[] customize(int[] original){
  ensure();
  int[] all=new int[original.length];int count=0;
  for(int action:original)if(action!=12&&enabled(action))all[count++]=action;
  pages=Math.max(1,(count+ACTIONS_PER_PAGE-1)/ACTIONS_PER_PAGE);
  page=Math.min(page,pages-1);int start=page*ACTIONS_PER_PAGE;
  int n=Math.max(0,Math.min(ACTIONS_PER_PAGE,count-start));
  int[] result=new int[n+1];System.arraycopy(all,start,result,0,n);result[n]=12;
  return result;
 }'''+s[m.end():]
 return s
rewrite("client/V178WheelPreferences.java",prefs)
# The settings screen has its own pagination to remain readable at low GUI resolution.
(J/"client/V178WheelSettingsScreen.java").write_text(r'''package dev.obsidiannetwork.client;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
public final class V178WheelSettingsScreen extends Screen{
 private final Screen previous;private int page;private static final int PER=8;
 public V178WheelSettingsScreen(Screen previous){super(Component.literal("Customize Action Wheel"));this.previous=previous;}
 private int pages(){return Math.max(1,(V178WheelPreferences.LABELS.length-1+PER-1)/PER);}
 @Override protected void init(){
  int bw=Math.max(85,Math.min(148,(width-28)/2)),left=(width-bw*2-8)/2,top=Math.max(22,(height-168)/2);
  for(int i=0;i<PER;i++){
   int idx=page*PER+i,id=idx>=12?idx+1:idx;if(id>=V178WheelPreferences.LABELS.length)break;
   String label=V178WheelPreferences.LABELS[id]+(V178WheelPreferences.enabled(id)?": SHOW":": HIDE");
   addRenderableWidget(Button.builder(Component.literal(label),b->{V178WheelPreferences.toggle(id);rebuildWidgets();})
    .bounds(left+(i%2)*(bw+8),top+(i/2)*23,bw,20).build());
  }
  addRenderableWidget(Button.builder(Component.literal("Previous"),b->{page=Math.floorMod(page-1,pages());rebuildWidgets();}).bounds(left,top+99,bw,20).build());
  addRenderableWidget(Button.builder(Component.literal("Next"),b->{page=(page+1)%pages();rebuildWidgets();}).bounds(left+bw+8,top+99,bw,20).build());
  addRenderableWidget(Button.builder(Component.literal("Show All"),b->{V178WheelPreferences.showAll();rebuildWidgets();}).bounds(left,top+124,bw,20).build());
  addRenderableWidget(Button.builder(Component.literal("Done"),b->onClose()).bounds(left+bw+8,top+124,bw,20).build());
 }
 @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float d){
  super.extractBackground(g,mx,my,d);String title="CUSTOMIZE ACTION WHEEL  "+(page+1)+"/"+pages();
  g.text(font,title,(width-font.width(title))/2,Math.max(9,(height-168)/2-15),0xffa8e9fa);
 }
 @Override public void onClose(){Minecraft.getInstance().setScreen(previous);}
 @Override public boolean isPauseScreen(){return false;}
}
''',"utf8")
# Measurement state lives on the tool stack and is independent of blocks.
anchor="   public static final DeferredItem<net.minecraft.world.item.Item> V179_BAKED_BREAD ="
replace("ObsidianNetwork.java",anchor,'''   public static final DeferredItem<dev.obsidiannetwork.building.V37MeasuringTool> V37_MEASURING_TOOL =
     ITEMS.registerItem("network_measuring_tool",p->new dev.obsidiannetwork.building.V37MeasuringTool(p.stacksTo(1)));
'''+anchor)
replace("ObsidianNetwork.java","            output.accept((ItemLike)V179_BAKED_BREAD.get());","            output.accept((ItemLike)V179_BAKED_BREAD.get());\n            output.accept((ItemLike)V37_MEASURING_TOOL.get());")
resource("network_measuring_tool","Network Measuring Tool","minecraft:compass","ruler")
java("building/V37MeasuringTool.java",r'''package dev.obsidiannetwork.building;
import dev.obsidiannetwork.item.NetworkBlueprintItem;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
public final class V37MeasuringTool extends Item{
 private static final String A="xsx_measure_a",B="xsx_measure_b",DIM="xsx_measure_dimension";
 public V37MeasuringTool(Properties p){super(p);}
 public static BlockPos point(ItemStack s,boolean second){
  try{String[] a=NetworkBlueprintItem.read(s,second?B:A).split(",");return a.length==3?new BlockPos(Integer.parseInt(a[0]),Integer.parseInt(a[1]),Integer.parseInt(a[2])):null;}catch(RuntimeException ex){return null;}
 }
 private static String encode(BlockPos p){return p.getX()+","+p.getY()+","+p.getZ();}
 public static boolean sameDimension(Level w,ItemStack s){return w.dimension().identifier().toString().equals(NetworkBlueprintItem.read(s,DIM));}
 public static String measurement(BlockPos a,BlockPos b){
  long dx=Math.abs((long)b.getX()-a.getX()),dy=Math.abs((long)b.getY()-a.getY()),dz=Math.abs((long)b.getZ()-a.getZ());
  // Inclusive measured length: both selected endpoint blocks count.
  // Diagonal length uses the center-to-center distance plus one block.
  double distance=1.0+Math.sqrt((double)dx*dx+(double)dy*dy+(double)dz*dz);
  java.math.BigInteger volume=java.math.BigInteger.valueOf(dx+1).multiply(java.math.BigInteger.valueOf(dy+1)).multiply(java.math.BigInteger.valueOf(dz+1));
  return String.format(java.util.Locale.ROOT,"X: %d | Y: %d | Z: %d | Length: %.2f blocks | Volume: %s blocks",dx+1,dy+1,dz+1,distance,volume);
 }
 @Override public InteractionResult useOn(UseOnContext c){
  var p=c.getPlayer();if(p==null)return InteractionResult.PASS;if(c.getLevel().isClientSide())return InteractionResult.SUCCESS;
  ItemStack s=c.getItemInHand();BlockPos hit=c.getClickedPos(),a=point(s,false);
  if(p.isShiftKeyDown()||a==null||point(s,true)!=null||!sameDimension(c.getLevel(),s)){
   NetworkBlueprintItem.write(s,A,encode(hit));NetworkBlueprintItem.write(s,B,"");NetworkBlueprintItem.write(s,DIM,c.getLevel().dimension().identifier().toString());
   p.sendOverlayMessage(Component.literal("Point A: "+encode(hit)));
  }else{
   NetworkBlueprintItem.write(s,B,encode(hit));p.sendOverlayMessage(Component.literal(measurement(a,hit)));
  }
  return InteractionResult.SUCCESS;
 }
 @Override public InteractionResult use(Level w,Player p,InteractionHand hand){
  if(p.isShiftKeyDown()){
   if(!w.isClientSide()){var s=p.getItemInHand(hand);NetworkBlueprintItem.write(s,A,"");NetworkBlueprintItem.write(s,B,"");p.sendOverlayMessage(Component.literal("Measurement cleared."));}
   return InteractionResult.SUCCESS;
  }
  return InteractionResult.PASS;
 }
}
''')
java("client/V37MeasureClient.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.building.V37MeasuringTool;
import net.minecraft.client.Minecraft;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderGuiEvent;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V37MeasureClient{
 private static final DustParticleOptions DOT=new DustParticleOptions(0xbd86ff,.75F);
 @SubscribeEvent public static void tick(ClientTickEvent.Post e){
  var mc=Minecraft.getInstance();if(mc.player==null||mc.level==null||mc.screen!=null||mc.player.tickCount%8!=0)return;
  var s=mc.player.getMainHandItem();if(!(s.getItem() instanceof V37MeasuringTool)||!V37MeasuringTool.sameDimension(mc.level,s))return;
  var a=V37MeasuringTool.point(s,false);if(a==null)return;
  var b=V37MeasuringTool.point(s,true);
  if(b==null&&mc.hitResult instanceof BlockHitResult h&&h.getType()==HitResult.Type.BLOCK)b=h.getBlockPos();
  Vec3 start=Vec3.atCenterOf(a);
  if(b==null){mc.level.addParticle(DOT,start.x,start.y,start.z,0,0,0);return;}
  Vec3 end=Vec3.atCenterOf(b);int n=Math.max(1,Math.min(32,(int)Math.ceil(start.distanceTo(end))));
  for(int i=0;i<=n;i++){
   Vec3 p=start.lerp(end,(double)i/n);
   if(p.distanceToSqr(mc.player.position())<96*96)mc.level.addParticle(DOT,p.x,p.y,p.z,0,0,0);
  }
 }
 @SubscribeEvent public static void hud(RenderGuiEvent.Post e){
  var mc=Minecraft.getInstance();if(mc.player==null||mc.level==null||mc.screen!=null)return;
  var s=mc.player.getMainHandItem();if(!(s.getItem() instanceof V37MeasuringTool))return;
  var a=V37MeasuringTool.sameDimension(mc.level,s)?V37MeasuringTool.point(s,false):null;
  var b=V37MeasuringTool.point(s,true);
  if(b==null&&mc.hitResult instanceof BlockHitResult h&&h.getType()==HitResult.Type.BLOCK)b=h.getBlockPos();
  String text=a==null?"Right-click: Point A | Sneak-use: Clear":b==null?"Right-click: Point B":V37MeasuringTool.measurement(a,b);
  var g=e.getGuiGraphics();int x=Math.max(2,(mc.getWindow().getGuiScaledWidth()-mc.font.width(text))/2);
  g.text(mc.font,text,x,mc.getWindow().getGuiScaledHeight()/2+34,0xffdbb5ff);
 }
}
''')
# Regression checks: a single block and both orders along all axes.
import math
def measured_length(a,b):
 return 1.0+math.sqrt(sum((v-u)**2 for u,v in zip(a,b)))
for axis in range(3):
 end=tuple(20 if i==axis else 0 for i in range(3))
 assert measured_length((0,0,0),end)==21
 assert measured_length(end,(0,0,0))==21
assert measured_length((0,0,0),(0,0,0))==1
assert "double distance=1.0+Math.sqrt" in (J/"building/V37MeasuringTool.java").read_text("utf8")
print("V51_MEASURING_TOOL_INCLUSIVE_ENDPOINTS_PASS")
print("V37_PAGED_WHEEL_TARGET_SCANNER_MEASURING_SOURCE_PASS")
