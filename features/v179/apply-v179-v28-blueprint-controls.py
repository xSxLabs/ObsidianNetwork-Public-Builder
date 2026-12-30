#!/usr/bin/env python3
"""Separate live preview, hold and confirmed printer target; numpad controls."""
import os,json,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def once(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a))
 return s.replace(a,b,1)
p=J/"item/V28BlueprintPlacement.java";assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.item;
import net.minecraft.core.BlockPos;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.BlockHitResult;
public final class V28BlueprintPlacement{
 private V28BlueprintPlacement(){}
 public static final String HOLD="xsxlabs_preview_hold",OFFSET="xsxlabs_preview_offset",ANCHOR="xsxlabs_anchor";
 private static String read(ItemStack s,String key){return NetworkBlueprintItem.read(s,key);}
 private static void write(ItemStack s,String key,String value){NetworkBlueprintItem.write(s,key,value);}
 public static String encode(Level w,BlockPos p){return w.dimension().identifier()+"|"+p.getX()+"|"+p.getY()+"|"+p.getZ();}
 private static BlockPos parse(String value){
  String[] a=value.split("[|]",-1);
  if(a.length!=3)return null;
  try{return new BlockPos(Integer.parseInt(a[0]),Integer.parseInt(a[1]),Integer.parseInt(a[2]));}
  catch(NumberFormatException ex){return null;}
 }
 public static BlockPos held(Level w,ItemStack s){
  String prefix=w.dimension().identifier()+"|";
  String raw=read(s,HOLD);
  if(raw.isBlank())raw=read(s,ANCHOR);
  return raw.startsWith(prefix)?parse(raw.substring(prefix.length())):null;
 }
 public static BlockPos offset(ItemStack s){
  BlockPos p=parse(read(s,OFFSET));
  if(p==null||Math.abs((long)p.getX())>32768||Math.abs((long)p.getY())>32768||Math.abs((long)p.getZ())>32768)return BlockPos.ZERO;
  return p;
 }
 public static BlockPos aimed(Player p,HitResult hit){
  if(hit instanceof BlockHitResult b&&hit.getType()==HitResult.Type.BLOCK)return b.getBlockPos().relative(b.getDirection());
  return p.blockPosition().relative(p.getDirection(),3);
 }
 public static BlockPos origin(Player p,ItemStack s,HitResult hit){
  BlockPos fixed=held(p.level(),s);
  return fixed!=null?fixed:aimed(p,hit).offset(offset(s));
 }
 public static String previewAnchor(Player p,ItemStack s,HitResult hit){return encode(p.level(),origin(p,s,hit));}
 public static int rotation(ItemStack s){
  try{return Math.floorMod(Integer.parseInt(read(s,"xsxlabs_rotation")),8);}
  catch(NumberFormatException ex){return 0;}
 }
 public static boolean valid(Level w,ItemStack s,BlockPos p,int rot){
  String[] a=read(s,"xsxlabs_size").split(",");
  if(a.length!=3||rot<0||rot>7)return false;
  try{
   int sx=Integer.parseInt(a[0]),sy=Integer.parseInt(a[1]),sz=Integer.parseInt(a[2]);
   if(sx<1||sy<1||sz<1||sx>NetworkBlueprintItem.MAX_BLOCKS||sy>NetworkBlueprintItem.MAX_BLOCKS||sz>NetworkBlueprintItem.MAX_BLOCKS||(long)sx*sy>NetworkBlueprintItem.MAX_BLOCKS||(long)sx*sy*sz>NetworkBlueprintItem.MAX_BLOCKS)return false;
   int width=rot%2==0?sx:sz,depth=rot%2==0?sz:sx;
   return p.getY()>=w.getMinY()&&(long)p.getY()+sy<=w.getMaxY()
      &&p.getX()>=-29999970&&p.getZ()>=-29999970
      &&(long)p.getX()+width-1<=29999970&&(long)p.getZ()+depth-1<=29999970
      &&w.getWorldBorder().isWithinBounds(p)&&w.getWorldBorder().isWithinBounds(p.offset(width-1,sy-1,depth-1));
  }catch(NumberFormatException ex){return false;}
 }
 public static void release(ItemStack s){write(s,HOLD,"");write(s,OFFSET,"");write(s,ANCHOR,"");}
 public static void hold(Level w,ItemStack s,BlockPos p){write(s,HOLD,encode(w,p));write(s,OFFSET,"");write(s,ANCHOR,"");}
 public static void confirm(Level w,ItemStack s,BlockPos p){
  hold(w,s,p);write(s,ANCHOR,encode(w,p));
 }
 public static boolean action(Player p,ItemStack s,int command){
  Level w=p.level();
  BlockPos fixed=held(w,s);
  BlockPos base=origin(p,s,p.pick(6.0D,0.0F,false));
  int rot=rotation(s);
  if(command==8){
   if(fixed!=null){release(s);return true;}
   if(!valid(w,s,base,rot))return false;
   hold(w,s,base);return true;
  }
  if(command==6||command==7){
   int next=command==6?(rot&4)|((rot+1)&3):rot^4;
   if(!valid(w,s,base,next))return false;
   write(s,"xsxlabs_rotation",Integer.toString(next));
   // Rotation does not create a lock. A previously confirmed placement
   // must be reconfirmed after edits, but an explicit hold stays held.
   if(fixed!=null)hold(w,s,fixed);else write(s,ANCHOR,"");
   return true;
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
  if(fixed!=null)hold(w,s,dest);
  else{
   BlockPos off=offset(s).offset(delta);
   if(Math.abs((long)off.getX())>32768||Math.abs((long)off.getY())>32768||Math.abs((long)off.getZ())>32768)return false;
   write(s,OFFSET,off.getX()+"|"+off.getY()+"|"+off.getZ());write(s,ANCHOR,"");
  }
  return true;
 }
}
''',"utf8")
def packet(s):
 a=s.index(" private static void apply(ServerPlayer player,int command){")
 assert s.rstrip().endswith("}")
 return s[:a]+r''' private static void apply(ServerPlayer player,int command){
  if(command<0||command>8||player.isSpectator())return;
  ItemStack stack=player.getMainHandItem();
  if(!stack.is(ObsidianNetwork.NETWORK_BLUEPRINT.get()))return;
  if(NetworkBlueprintItem.read(stack,"xsxlabs_size").isBlank())return;
  if(!V28BlueprintPlacement.action(player,stack,command))return;
  player.getInventory().setChanged();
  if(command==8)player.sendOverlayMessage(Component.literal(
    V28BlueprintPlacement.held(player.level(),stack)==null?"Blueprint released":"Blueprint held - right-click to confirm"));
 }
}
'''
edit("item/BlueprintPlacementPayload.java",packet)
def item(s):
 s=once(s,'BlockPos at=ctx.getClickedPos().relative(ctx.getClickedFace());',
 '''BlockPos at=V28BlueprintPlacement.held(server,plan);
  if(at==null)at=ctx.getClickedPos().relative(ctx.getClickedFace()).offset(V28BlueprintPlacement.offset(plan));''')
 # Keep existing server-side footprint checks.
 s=once(s,'write(plan,"xsxlabs_anchor",server.dimension().identifier()+"|"+\n      at.getX()+"|"+at.getY()+"|"+at.getZ());',
 'V28BlueprintPlacement.confirm(server,plan,at);')
 # Legacy sneak rotation must not confirm a location, and never cycle mirror.
 s=once(s,'rotation=(rotation+1)%8;','rotation=(rotation&4)|((rotation+1)&3);')
 s=once(s,'write(plan,"xsxlabs_rotation",Integer.toString(rotation));',
 '''if(player instanceof net.minecraft.server.level.ServerPlayer sp){
    if(!V28BlueprintPlacement.action(sp,plan,6))return InteractionResult.FAIL;
   }else return InteractionResult.FAIL;''')
 return s
edit("item/NetworkBlueprintItem.java",item)
# Both preview paths resolve the same live/held origin.
for rel in ("client/V173WorldGhostRenderer.java","client/NetworkBlueprintPreviewClient.java"):
 def preview(s):
  return once(s,'NetworkBlueprintItem.read(held,"xsxlabs_anchor")',
    'dev.obsidiannetwork.item.V28BlueprintPlacement.previewAnchor(mc.player,held,mc.hitResult)')
 edit(rel,preview)
def keys(s):
 a=s.index(" private static final int[] KEY_CODES={")
 b=s.index(" @SubscribeEvent public static void register",a)
 s=s[:a]+r''' private static final int[] KEY_CODES={
  GLFW.GLFW_KEY_KP_4,GLFW.GLFW_KEY_KP_6,
  GLFW.GLFW_KEY_KP_8,GLFW.GLFW_KEY_KP_2,
  GLFW.GLFW_KEY_KP_9,GLFW.GLFW_KEY_KP_3,
  GLFW.GLFW_KEY_KP_7,GLFW.GLFW_KEY_KP_1,GLFW.GLFW_KEY_KP_5};
 private static final String[] LABELS={
  "x_minus","x_plus","z_minus","z_plus","y_plus","y_minus","rotate","mirror","hold_release"};
 private static final KeyMapping[] KEYS=new KeyMapping[KEY_CODES.length];
 static{
  for(int i=0;i<KEYS.length;i++)KEYS[i]=new KeyMapping(
   "key.obsidiannetwork.blueprint_"+LABELS[i],
   InputConstants.Type.KEYSYM,KEY_CODES[i],V178KeybindCategory.XSXLABS);
 }
 private static String key(int index){return KEYS[index].getTranslatedKeyMessage().getString();}
'''+s[b:]
 a=s.index("  var g=e.getGuiGraphics();")
 b=s.index("\n }",a)
 s=s[:a]+r'''  var g=e.getGuiGraphics();int y=mc.getWindow().getGuiScaledHeight()/2+26;
  var item=mc.player.getMainHandItem();
  boolean held=dev.obsidiannetwork.item.V28BlueprintPlacement.held(mc.level,item)!=null;
  boolean confirmed=!dev.obsidiannetwork.item.NetworkBlueprintItem.read(item,"xsxlabs_anchor").isBlank();
  String heading="BLUEPRINT PREVIEW | "+(held?(confirmed?"CONFIRMED":"HELD"):"FREE");
  String axes="X: "+key(0)+" / "+key(1)+"  Z: "+key(2)+" / "+key(3);
  String controls="Y: "+key(5)+" / "+key(4)+"  Rotate: "+key(6)+"  Mirror: "+key(7);
  String hold=key(8)+": "+(held?"Release":"Hold")+"  "+mc.options.keyUse.getTranslatedKeyMessage().getString()+": Confirm";
  int width=Math.max(Math.max(mc.font.width(heading),mc.font.width(axes)),Math.max(mc.font.width(controls),mc.font.width(hold)))+12;
  g.fill(5,y-4,5+width,y+47,0xAA061C2C);
  g.text(mc.font,heading,9,y,0xff58eaff);
  g.text(mc.font,axes,9,y+12,0xffe8f6f8);
  g.text(mc.font,controls,9,y+24,0xffe8f6f8);
  g.text(mc.font,hold,9,y+36,0xffe8f6f8);'''+s[b:]
 return s
edit("client/BlueprintPlacementKeys.java",keys)
for locale in ("en_us","de_de"):
 p=R/"assets/obsidiannetwork/lang"/(locale+".json");d=json.loads(p.read_text("utf8"))
 for slug,label in zip(("x_minus","x_plus","z_minus","z_plus","y_plus","y_minus","rotate","mirror","hold_release"),
   ("Move X -","Move X +","Move Z -","Move Z +","Move Y +","Move Y -","Rotate","Mirror","Hold / Release")):
  d["key.obsidiannetwork.blueprint_"+slug]="Blueprint: "+label
 p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n","utf8")
# A normal shapeless recipe returns a new, empty Quill; no component copying.
p=R/"data/obsidiannetwork/recipe/recycle_saved_blueprint.json";assert not p.exists()
p.write_text(json.dumps({"type":"minecraft:crafting_shapeless","ingredients":["obsidiannetwork:network_blueprint"],"result":{"id":"obsidiannetwork:network_schematic_quill","count":1}},indent=2)+"\n","utf8")
print("V179_V28_BLUEPRINT_NUMPAD_LIVE_HOLD_RELEASE_CONFIRM_RECYCLE_SOURCE_PASS")
