#!/usr/bin/env python3
"""First native building tools: bounded, server-authoritative ordinary-block operations."""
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
# Reuse the exact block-state parser used by the existing schematic store.
edit("schematic/V177SchematicStore.java","private static BlockState toState(String raw)","public static BlockState toState(String raw)")
for name,label,mode,ingredient in (
 ("network_building_wand","Network Building Wand","WAND","minecraft:stick"),
 ("network_exchanger","Network Exchanger","EXCHANGER","minecraft:diamond"),
 ("network_copy_paster","Network Copy Paster","COPY_PASTER","minecraft:emerald"),
):
 field="V179_"+name.upper()
 anchor="   public static final DeferredItem<net.minecraft.world.item.Item> V179_BAKED_BREAD ="
 edit("ObsidianNetwork.java",anchor,f'''   public static final DeferredItem<dev.obsidiannetwork.building.V179BuildingTool> {field} =
     ITEMS.registerItem("{name}",p -> new dev.obsidiannetwork.building.V179BuildingTool(
       p.stacksTo(1),dev.obsidiannetwork.building.V179BuildingTool.Kind.{mode}));
'''+anchor)
 tab="            output.accept((ItemLike)V179_BAKED_BREAD.get());"
 edit("ObsidianNetwork.java",tab,tab+"\n            output.accept((ItemLike)"+field+".get());")
 put(D/"recipe"/(name+".json"),{"type":"minecraft:crafting_shaped","pattern":["IRI","DXD","IRI"],"key":{"I":"minecraft:iron_ingot","R":"minecraft:redstone","D":"minecraft:diamond","X":ingredient},"result":{"id":"obsidiannetwork:"+name,"count":1}})
 for loc in ("en_us","de_de"):
  p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork."+name]=label;put(p,v)
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
 # Static native geometry with bevel-style texture shading. No item renderer.
 tex=A/"textures/item"
 dark="#171322";body="#3a334a";edge="#8526d8";bright="#d99aff"
 def tile(suffix,color,highlight):
  im=Image.new("RGBA",(32,32),color);d=ImageDraw.Draw(im)
  d.line((0,0,31,0),fill=highlight);d.line((0,0,0,31),fill=highlight)
  d.line((31,0,31,31),fill=dark);d.line((0,31,31,31),fill=dark)
  d.line((2,2,29,2),fill=highlight)
  im.save(tex/(name+"_"+suffix+".png"))
 tile("body",dark,body);tile("edge",edge,bright);tile("metal","#525367","#9696ab")
 textures={k:"obsidiannetwork:item/"+name+"_"+k for k in ("body","edge","metal")}
 textures["particle"]=textures["body"]
 def cuboid(lo,hi,material,faces=None):
  return {"from":lo,"to":hi,"faces":{f:{"uv":[0,0,16,16],"texture":"#"+(faces or {}).get(f,material)} for f in ("north","south","east","west","up","down")}}
 if mode=="WAND":
  tile("grip","#292333","#55435f");tile("core","#7622b4","#f5b9ff")
  textures.update(grip="obsidiannetwork:item/"+name+"_grip",core="obsidiannetwork:item/"+name+"_core")
  # Slim 2.8-pixel maximum width, 16-pixel length, split metal rails.
  elements=[
   cuboid([7.2,0,7.2],[8.8,.65,8.8],"metal"),cuboid([7.35,.65,7.35],[8.65,8.2,8.65],"body"),
   cuboid([7.1,1,7.1],[8.9,1.5,8.9],"edge"),
   *[cuboid([7.15,y,7.15],[8.85,y+.31,8.85],"grip") for y in (2,3,4,5,6)],
   cuboid([6.95,7,6.95],[9.05,7.5,9.05],"metal"),cuboid([7,7.5,7],[9,8,9],"edge"),
   cuboid([6.85,8,7],[9.15,9.3,9],"body"),cuboid([6.6,9.3,6.9],[9.4,9.8,9.1],"metal"),
   cuboid([7.45,9.8,7.45],[8.55,14.7,8.55],"core"),
   cuboid([7.05,9.8,7.05],[7.4,13.9,8.95],"metal"),cuboid([8.6,9.8,7.05],[8.95,13.9,8.95],"metal"),
   cuboid([7.05,10.2,7],[7.4,13.7,7.05],"edge"),cuboid([8.6,10.2,8.95],[8.95,13.7,9],"edge"),
   cuboid([7.25,14,7.25],[8.75,14.5,8.75],"metal"),cuboid([7.55,14.5,7.55],[8.45,15.5,8.45],"core"),
   cuboid([7.75,15.5,7.75],[8.25,16,8.25],"edge")
  ]
  rotation=[10,15,-38]
 else:
  # 32px glass UI, brushed backplate, camera and power/status detailing.
  im=Image.new("RGBA",(32,32),dark);d=ImageDraw.Draw(im)
  d.rectangle((0,0,31,31),outline="#767389")
  d.rectangle((1,1,30,30),outline="#39324c")
  d.rectangle((2,2,29,29),fill="#080e1c",outline="#111827")
  for y in range(3,29):
   d.line((3,y,28,y),fill=(11+y//7,17+y//4,30+y//3))
  d.rounded_rectangle((11,2,20,4),radius=1,fill="#090b12")
  d.point((17,3),fill="#6c8cae")
  d.line((5,6,12,6),fill="#a47cde");d.line((24,6,27,6),fill="#7be5d4")
  d.rounded_rectangle((4,8,27,23),radius=2,fill="#171e33",outline="#3a4660")
  if mode=="EXCHANGER":
   d.polygon([(7,12),(11,10),(15,12),(11,14)],fill="#e7b9ff")
   d.polygon([(7,12),(11,14),(11,18),(7,16)],fill="#8c42cb")
   d.polygon([(11,14),(15,12),(15,16),(11,18)],fill="#b66ce9")
   d.polygon([(18,16),(22,14),(26,16),(22,18)],fill="#93f0e3")
   d.polygon([(18,16),(22,18),(22,22),(18,20)],fill="#298f8b")
   d.polygon([(22,18),(26,16),(26,20),(22,22)],fill="#5ac5c4")
   d.line((15,11,22,11),fill="#ede6ff",width=1);d.polygon([(22,9),(25,11),(22,13)],fill="#ede6ff")
   d.line((16,21,9,21),fill="#ede6ff",width=1);d.polygon([(9,19),(6,21),(9,23)],fill="#ede6ff")
  else:
   d.rectangle((7,10,19,18),outline="#bf89f3",width=2)
   d.rectangle((12,14,25,22),fill="#15303b",outline="#81dedf",width=2)
   d.line((16,18,21,18),fill="#e6fffa",width=1);d.line((18,16,18,20),fill="#e6fffa",width=1)
  for x in (8,13,18,23):d.rectangle((x,25,x+1,26),fill="#5e6282")
  d.rounded_rectangle((11,28,20,29),radius=1,fill="#9b80c4")
  im.save(tex/(name+"_front.png"))
  im=Image.new("RGBA",(32,32),dark);d=ImageDraw.Draw(im)
  for y in range(32):d.line((0,y,31,y),fill=(29+y//4,27+y//5,41+y//3))
  d.rectangle((0,0,31,31),outline="#777386")
  d.rectangle((1,1,30,30),outline="#30293f")
  d.rounded_rectangle((3,3,13,10),radius=2,fill="#111421",outline="#747184")
  for x in (6,10):
   d.ellipse((x-2,5,x+1,8),fill="#0b1120",outline="#8782a5");d.point((x-1,6),fill="#79a6b9")
  d.polygon([(16,12),(22,16),(16,20),(10,16)],outline="#b16de9",width=2)
  d.line((16,14,16,18),fill="#d5abff")
  for y in (24,26):d.line((8,y,23,y),fill="#545269")
  im.save(tex/(name+"_back.png"))
  textures.update(front="obsidiannetwork:item/"+name+"_front",back="obsidiannetwork:item/"+name+"_back")
  elements=[cuboid([4.4,1,7.4],[11.6,15,8.6],"metal",{"north":"back","south":"front"}),
   cuboid([4.6,1.2,7.25],[11.4,14.8,7.4],"body",{"north":"back"}),
   cuboid([4.6,1.2,8.6],[11.4,14.8,8.75],"body",{"south":"front"}),
   cuboid([11.6,10,7.65],[11.78,11.9,8.35],"edge"),
   cuboid([4.22,9.1,7.65],[4.4,11.2,8.35],"metal"),
   cuboid([4.9,10.9,7.05],[7.35,14,7.25],"body",{"north":"back"})]
  rotation=[6,18,0]
 put(A/"models/item"/(name+".json"),{"textures":textures,"elements":elements,"gui_light":"front","display":{
  "gui":{"rotation":rotation,"scale":[1.1,1.1,1.1]},
  "firstperson_righthand":{"rotation":[0,-25,0],"translation":[1,3,0],"scale":[1,1,1]},
  "firstperson_lefthand":{"rotation":[0,25,0],"translation":[1,3,0],"scale":[1,1,1]},
  "thirdperson_righthand":{"rotation":[0,-90,15],"translation":[0,3,1],"scale":[0.8,0.8,0.8]},
  "thirdperson_lefthand":{"rotation":[0,90,-15],"translation":[0,3,1],"scale":[0.8,0.8,0.8]},
  "ground":{"scale":[0.6,0.6,0.6]},"fixed":{"scale":[1,1,1]}}})
add("building/V179BuildingTool.java",r'''package dev.obsidiannetwork.building;
import dev.obsidiannetwork.claims.V178Claims;
import dev.obsidiannetwork.item.NetworkBlueprintItem;
import dev.obsidiannetwork.schematic.V177SchematicStore;
import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.level.Level;
import net.minecraft.world.entity.player.Player;
import java.util.function.Predicate;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.block.state.BlockState;

/** Actual actions are processed by the bounded server queue, never from rendering. */
public final class V179BuildingTool extends Item {
 public enum Kind { WAND, EXCHANGER, COPY_PASTER }
 private static final int FACE_LIMIT=64,COPY_LIMIT=512;
 private static final Direction[] DIRS=Direction.values();
 private final Kind kind;
 public V179BuildingTool(Properties p,Kind kind){super(p);this.kind=kind;}
 private static String read(ItemStack s,String key){return NetworkBlueprintItem.read(s,"xsx_builder_"+key);}
 private static void write(ItemStack s,String key,String val){NetworkBlueprintItem.write(s,"xsx_builder_"+key,val);}
 private static void tell(ServerPlayer p,String text){p.sendOverlayMessage(Component.literal(text));}
 @Override public InteractionResult useOn(UseOnContext c){
  if(!(c.getLevel() instanceof ServerLevel world))return InteractionResult.SUCCESS;
  if(!(c.getPlayer() instanceof ServerPlayer p)||c.getHand()!=InteractionHand.MAIN_HAND)return InteractionResult.PASS;
  if(!p.getAbilities().mayBuild||!V179BuilderJobs.allowed(world,p,c.getClickedPos()))return InteractionResult.FAIL;
  ItemStack tool=c.getItemInHand();
  BlockPos hit=c.getClickedPos();Direction face=c.getClickedFace();
  if(kind==Kind.COPY_PASTER)return copyPaste(world,p,tool,hit,face);
  BlockState sample=world.getBlockState(hit);
  if(!V179BuilderJobs.supported(world,hit,sample)){tell(p,"Unsupported block: use ordinary full blocks.");return InteractionResult.FAIL;}
  if(kind==Kind.EXCHANGER&&p.isShiftKeyDown()){
   write(tool,"replacement",V177SchematicStore.serialize(sample));
   tell(p,"Replacement: "+sample.getBlock().getName().getString());return InteractionResult.SUCCESS;
  }
  if(kind==Kind.WAND&&p.isShiftKeyDown()){
   int mode=(mode(tool)+1)%4;write(tool,"mode",Integer.toString(mode));
   tell(p,"Building Wand: "+new String[]{"Surface","Row","Column","Single"}[mode]);return InteractionResult.SUCCESS;
  }
  BlockState replacement=sample;
  if(kind==Kind.EXCHANGER){
   String target=read(tool,"replacement");
   if(target.isBlank()||target.length()>1024){tell(p,"Sneak-right-click to select the replacement block.");return InteractionResult.FAIL;}
   replacement=V177SchematicStore.toState(target);
   if(!V179BuilderJobs.supported(world,hit,replacement)){tell(p,"Selected replacement is unsupported.");return InteractionResult.FAIL;}
   if(replacement==sample){tell(p,"Target already matches the selected block.");return InteractionResult.FAIL;}
  }
  return submit(p,world,tool,facePlan(world,p,tool,hit,face,sample,replacement,pos->V179BuilderJobs.allowed(world,p,pos)));
 }
 private List<V179BuilderJobs.Change> facePlan(Level world,Player p,ItemStack tool,BlockPos hit,Direction face,BlockState sample,BlockState replacement,Predicate<BlockPos> allowed){
  int mode=mode(tool),limit=limit(tool);
  var pending=new ArrayDeque<BlockPos>();var seen=new HashSet<BlockPos>();
  var changes=new ArrayList<V179BuilderJobs.Change>();
  pending.add(hit);seen.add(hit);
  while(!pending.isEmpty()&&changes.size()<limit&&seen.size()<=FACE_LIMIT*6){
   BlockPos at=pending.removeFirst();
   if(!allowed.test(at)||world.getBlockState(at)!=sample)continue;
   BlockPos front=at.relative(face);
   if(kind==Kind.WAND&&(!world.hasChunkAt(front)||!world.isInWorldBounds(front)||!world.getBlockState(front).isAir()))continue;
   if(kind==Kind.EXCHANGER&&!at.equals(hit)&&(!world.hasChunkAt(front)||!world.isInWorldBounds(front)||!world.getBlockState(front).isAir()))continue;
   BlockPos dest=kind==Kind.WAND?front:at;
   if(!allowed.test(dest))continue;
   changes.add(new V179BuilderJobs.Change(dest,world.getBlockState(dest),replacement,face));
   if(mode==3)break;
   for(Direction direction:DIRS){
    if(direction.getAxis()==face.getAxis())continue;
    Direction.Axis axis=face.getAxis()==Direction.Axis.Y?p.getDirection().getAxis():Direction.Axis.Y;
    if(mode==1&&direction.getAxis()==axis)continue;
    if(mode==2&&direction.getAxis()!=axis)continue;
    BlockPos next=at.relative(direction);
    if(seen.add(next))pending.addLast(next);
   }
  }
  return changes;
 }
 public Kind kind(){return kind;}
 private static int setting(ItemStack tool,String key,int fallback,int max){
  try{return Math.clamp(Integer.parseInt(read(tool,key)),0,max);}catch(NumberFormatException ex){return fallback;}
 }
 private static int mode(ItemStack tool){return setting(tool,"mode",0,3);}
 private static int limit(ItemStack tool){return Math.max(1,setting(tool,"limit",FACE_LIMIT,FACE_LIMIT));}
 private static int copyMode(ItemStack tool){return setting(tool,"copy_mode",1,1);}
 private static int rotation(ItemStack tool){return setting(tool,"rotation",0,3);}
 private static int mirror(ItemStack tool){return setting(tool,"mirror",0,1);}
 private static int offset(ItemStack tool){return setting(tool,"y_offset",8,16)-8;}
 public int menuValue(ItemStack tool,int slot){
  return switch(slot){case 0->kind.ordinal();case 1->mode(tool);case 2->limit(tool);case 3->copyMode(tool);case 4->rotation(tool);case 5->mirror(tool);case 6->offset(tool)+8;case 7->read(tool,"plan").isBlank()?0:1;case 8->setting(tool,"preview",1,1);default->0;};
 }
 public boolean configure(ItemStack tool,int action){
  if(action==21){write(tool,"preview",Integer.toString(1-setting(tool,"preview",1,1)));return true;}
  if(kind==Kind.COPY_PASTER){
   if(action==0||action==1)write(tool,"copy_mode",Integer.toString(action));
   else if(action==2)write(tool,"rotation",Integer.toString((rotation(tool)+1)%4));
   else if(action==3)write(tool,"mirror",Integer.toString(1-mirror(tool)));
   else if(action==4)write(tool,"y_offset",Integer.toString(Math.min(16,offset(tool)+9)));
   else if(action==5)write(tool,"y_offset",Integer.toString(Math.max(0,offset(tool)+7)));
   else if(action==6){write(tool,"corner","");write(tool,"plan","");}
   else return false;
  }else{
   if(action>=0&&action<=3)write(tool,"mode",Integer.toString(action));
   else if(action>=10&&action<=14)write(tool,"limit",Integer.toString(new int[]{1,8,16,32,64}[action-10]));
   else return false;
  }
  return true;
 }
 private InteractionResult copyPaste(ServerLevel world,ServerPlayer p,ItemStack tool,BlockPos hit,Direction face){
  if(p.isShiftKeyDown()||copyMode(tool)==0){
   String dim=world.dimension().identifier().toString(),first=read(tool,"corner");
   if(!first.startsWith(dim+"|")){
    write(tool,"corner",dim+"|"+hit.getX()+","+hit.getY()+","+hit.getZ());
    tell(p,"Copy Paster: first corner selected. Select second corner in Copy mode.");return InteractionResult.SUCCESS;
   }
   try{
    String[] xyz=first.substring(dim.length()+1).split(",");
    if(xyz.length!=3)throw new IllegalArgumentException();
    BlockPos a=new BlockPos(Integer.parseInt(xyz[0]),Integer.parseInt(xyz[1]),Integer.parseInt(xyz[2]));
    long sx=Math.abs((long)a.getX()-hit.getX())+1,sy=Math.abs((long)a.getY()-hit.getY())+1,sz=Math.abs((long)a.getZ()-hit.getZ())+1;
    if(sx>COPY_LIMIT||sy>COPY_LIMIT||sz>COPY_LIMIT||sx*sy*sz>COPY_LIMIT){
     tell(p,"Selection exceeds "+COPY_LIMIT+" blocks.");write(tool,"corner","");return InteractionResult.FAIL;
    }
    BlockPos origin=new BlockPos(Math.min(a.getX(),hit.getX()),Math.min(a.getY(),hit.getY()),Math.min(a.getZ(),hit.getZ()));
    var palette=new LinkedHashMap<String,Integer>();var data=new StringJoiner(",");
    for(int y=0;y<sy;y++)for(int z=0;z<sz;z++)for(int x=0;x<sx;x++){
     BlockPos at=origin.offset(x,y,z);
     if(!V179BuilderJobs.allowed(world,p,at)){tell(p,"Selection crosses a protected or unloaded area.");return InteractionResult.FAIL;}
     BlockState state=world.getBlockState(at);
     if(!state.isAir()&&!V179BuilderJobs.supported(world,at,state)){tell(p,"Selection contains unsupported blocks.");return InteractionResult.FAIL;}
     String key=state.isAir()?"minecraft:air":V177SchematicStore.serialize(state);
     data.add(Integer.toString(palette.computeIfAbsent(key,k->palette.size())));
    }
    String plan=sx+","+sy+","+sz+"|"+String.join(";",palette.keySet())+"|"+data;
    if(plan.length()>32768){tell(p,"Selection data too large.");return InteractionResult.FAIL;}
    write(tool,"plan",plan);write(tool,"corner","");
    tell(p,"Copied "+sx+" x "+sy+" x "+sz+". Choose Paste in the tool menu.");return InteractionResult.SUCCESS;
   }catch(RuntimeException ex){write(tool,"corner","");return InteractionResult.FAIL;}
  }
  String plan=read(tool,"plan");
  if(plan.isBlank()||plan.length()>32768){tell(p,"Sneak-right-click two corners to copy a structure.");return InteractionResult.FAIL;}
  return submit(p,world,tool,pastePlan(world,tool,hit,face,pos->V179BuilderJobs.allowed(world,p,pos)));
 }
 private List<V179BuilderJobs.Change> pastePlan(Level world,ItemStack tool,BlockPos hit,Direction face,Predicate<BlockPos> allowed){
  String plan=read(tool,"plan");
  if(plan.isBlank()||plan.length()>32768)return List.of();
  try{
   String[] sections=plan.split("\\|",-1);
   if(sections.length!=3)return List.of();
   String[] dims=sections[0].split(",");
   if(dims.length!=3)return List.of();
   int sx=Integer.parseInt(dims[0]),sy=Integer.parseInt(dims[1]),sz=Integer.parseInt(dims[2]);
   if(sx<1||sy<1||sz<1||sx>COPY_LIMIT||sy>COPY_LIMIT||sz>COPY_LIMIT||(long)sx*sy*sz>COPY_LIMIT)return List.of();
   String[] keys=sections[1].split(";",-1),cells=sections[2].split(",",-1);
   if(keys.length>COPY_LIMIT||cells.length!=sx*sy*sz)return List.of();
   var states=new BlockState[keys.length];
   for(int k=0;k<keys.length;k++){
    if(keys[k].length()>1024)return List.of();
    states[k]=V177SchematicStore.toState(keys[k]);
   }
   BlockPos origin=hit.relative(face).offset(0,offset(tool),0);
   int turn=rotation(tool);boolean mirrored=mirror(tool)==1;
   var changes=new ArrayList<V179BuilderJobs.Change>();
   int i=0;
   for(int y=0;y<sy;y++)for(int z=0;z<sz;z++)for(int x=0;x<sx;x++){
    int index=Integer.parseInt(cells[i++]);
    if(index<0||index>=states.length)return List.of();
    BlockState state=states[index];
    if(state.isAir())continue;
    int mx=mirrored?sx-1-x:x;
    int px=switch(turn){case 1->sz-1-z;case 2->sx-1-mx;case 3->z;default->mx;};
    int pz=switch(turn){case 1->mx;case 2->sz-1-z;case 3->sx-1-mx;default->z;};
    if(mirrored)state=state.mirror(net.minecraft.world.level.block.Mirror.FRONT_BACK);
    state=state.rotate(switch(turn){case 1->net.minecraft.world.level.block.Rotation.CLOCKWISE_90;case 2->net.minecraft.world.level.block.Rotation.CLOCKWISE_180;case 3->net.minecraft.world.level.block.Rotation.COUNTERCLOCKWISE_90;default->net.minecraft.world.level.block.Rotation.NONE;});
    BlockPos at=origin.offset(px,y,pz);
    if(!allowed.test(at)||!V179BuilderJobs.supported(world,at,state)||!world.getBlockState(at).isAir())continue;
    changes.add(new V179BuilderJobs.Change(at,world.getBlockState(at),state,face));
   }
   return changes;
  }catch(RuntimeException ex){return List.of();}
 }
 /** Client-only callers use local geometry; server always rechecks claims and stock. */
 public List<V179BuilderJobs.Change> preview(Level world,Player p,ItemStack tool,BlockPos hit,Direction face){
  if(setting(tool,"preview",1,1)==0||p.isShiftKeyDown())return List.of();
  Predicate<BlockPos> loaded=pos->world.isInWorldBounds(pos)&&world.hasChunkAt(pos)&&world.getWorldBorder().isWithinBounds(pos);
  if(!loaded.test(hit))return List.of();
  if(kind==Kind.COPY_PASTER){
   if(copyMode(tool)!=1)return List.of();
   return pastePlan(world,tool,hit,face,loaded);
  }
  BlockState sample=world.getBlockState(hit);
  if(!V179BuilderJobs.supported(world,hit,sample))return List.of();
  BlockState replacement=sample;
  if(kind==Kind.EXCHANGER){
   String target=read(tool,"replacement");
   if(target.isBlank()||target.length()>1024)return List.of();
   replacement=V177SchematicStore.toState(target);
   if(replacement==sample||!V179BuilderJobs.supported(world,hit,replacement))return List.of();
  }
  return facePlan(world,p,tool,hit,face,sample,replacement,loaded);
 }
 private static InteractionResult submit(ServerPlayer p,ServerLevel w,ItemStack tool,List<V179BuilderJobs.Change> changes){
  if(changes.isEmpty()){tell(p,"No eligible blocks.");return InteractionResult.FAIL;}
  if(!V179BuilderJobs.enqueue(p,w,tool,changes)){tell(p,"A building operation is already running.");return InteractionResult.FAIL;}
  tell(p,"Queued "+changes.size()+" blocks.");return InteractionResult.SUCCESS;
 }
}
''')
add("building/V179BuilderJobs.java",r'''package dev.obsidiannetwork.building;
import dev.obsidiannetwork.backpack.NetworkBackpackItem;
import dev.obsidiannetwork.backpack.V176BackpackBuilderSupply;
import dev.obsidiannetwork.backpack.V176BackpackEquipped;
import dev.obsidiannetwork.backpack.V176BackpackCells;
import dev.obsidiannetwork.platform.MinecraftItemStackCodec;
import dev.obsidiannetwork.claims.V178Claims;
import java.util.*;
import java.util.function.BooleanSupplier;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.common.CommonHooks;
import net.neoforged.neoforge.common.util.BlockSnapshot;
import net.neoforged.neoforge.event.EventHooks;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.transfer.access.ItemAccess;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.transaction.Transaction;

/** Fixed global budget; no scanning when idle. Snapshot/event and material conservation gates. */
@EventBusSubscriber(modid="obsidiannetwork")
public final class V179BuilderJobs {
 private static final int PER_TICK=16,MAX_JOBS=32;
 public record Change(BlockPos pos,BlockState old,BlockState replacement,Direction face){}
 private static final ArrayDeque<Job> JOBS=new ArrayDeque<>();
 private record HistoryKey(UUID player,V179BuildingTool.Kind kind){}
 private record History(ServerLevel world,boolean creative,List<Change> changes){}
 private static final LinkedHashMap<HistoryKey,ArrayDeque<History>> HISTORY=new LinkedHashMap<>();
 private static final int MAX_HISTORY_KEYS=64,MAX_HISTORY_PER_TOOL=5;
 private static final class Job {
  final ServerPlayer player;final ServerLevel world;final ItemStack tool;
  final List<Change> changes;final boolean undo,creative;final HistoryKey key;final List<Change> done=new ArrayList<>();int index,moved;String failure="";
  final Set<net.minecraft.world.item.Item> missing=new HashSet<>();
  final Map<ItemStack,V176BackpackBuilderSupply> supplies=new IdentityHashMap<>();
  Job(ServerPlayer p,ServerLevel w,ItemStack t,List<Change> c,boolean u){player=p;world=w;tool=t.copy();changes=List.copyOf(c);undo=u;creative=p.isCreative();key=new HistoryKey(p.getUUID(),((V179BuildingTool)t.getItem()).kind());}
 }
 public static boolean allowed(ServerLevel w,ServerPlayer p,BlockPos pos){
  return w.isInWorldBounds(pos)&&w.hasChunkAt(pos)&&w.getWorldBorder().isWithinBounds(pos)
      &&w.mayInteract(p,pos)&&V178Claims.mayModify(w,pos,p.getUUID());
 }
 // First-stage tools only touch ordinary full cubes and pillars; no containers,
 // machines, multi-blocks, liquids, special block entities, or unbreakable states.
 public static boolean supported(net.minecraft.world.level.Level w,BlockPos pos,BlockState s){
  Block b=s.getBlock();
  if(s.isAir()||s.hasBlockEntity()||!s.getFluidState().isEmpty()||s.getDestroySpeed(w,pos)<0)return false;
  if(b.getClass()!=Block.class&&b.getClass()!=RotatedPillarBlock.class&&!Set.of("GlassBlock","TransparentBlock","StainedGlassBlock","TintedGlassBlock","GlazedTerracottaBlock","GrassBlock","SnowyDirtBlock").contains(b.getClass().getSimpleName()))return false;
  return b.asItem() instanceof BlockItem item&&item.getBlock()==b&&s.isCollisionShapeFullBlock(w,pos);
 }
 public static boolean enqueue(ServerPlayer p,ServerLevel w,ItemStack tool,List<Change> changes){
  if(changes.size()>512||JOBS.size()>=MAX_JOBS)return false;
  for(Job j:JOBS)if(j.player==p)return false;
  if(!(tool.getItem() instanceof V179BuildingTool)||changes.isEmpty())return false;
  JOBS.addLast(new Job(p,w,tool,changes,false));return true;
 }
 public static boolean undo(ServerPlayer p,ItemStack tool){
  if(!(p.level() instanceof ServerLevel w)||!(tool.getItem() instanceof V179BuildingTool t)||p.isSpectator()||!p.getAbilities().mayBuild)return false;
  if(JOBS.size()>=MAX_JOBS)return false;
  for(Job job:JOBS)if(job.player==p){p.sendOverlayMessage(Component.literal("Wait until the current operation finishes."));return false;}
  HistoryKey key=new HistoryKey(p.getUUID(),t.kind());
  var stack=HISTORY.get(key);
  if(stack==null||stack.isEmpty()){p.sendOverlayMessage(Component.literal("Nothing to undo."));return false;}
  History h=stack.peekLast();
  if(h.world()!=w||h.creative()!=p.isCreative()){p.sendOverlayMessage(Component.literal("Undo requires the original dimension and game mode."));return false;}
  var reverse=new ArrayList<Change>();
  for(int i=h.changes().size()-1;i>=0;i--){
   Change c=h.changes().get(i);reverse.add(new Change(c.pos(),c.replacement(),c.old(),c.face()));
  }
  stack.removeLast();if(stack.isEmpty())HISTORY.remove(key);
  JOBS.addLast(new Job(p,w,tool,reverse,true));return true;
 }
 private static void finish(Job j){
  if(!j.undo&&!j.done.isEmpty()){
   var stack=HISTORY.remove(j.key);if(stack==null)stack=new ArrayDeque<>();
   stack.addLast(new History(j.world,j.creative,List.copyOf(j.done)));
   while(stack.size()>MAX_HISTORY_PER_TOOL)stack.removeFirst();
   HISTORY.put(j.key,stack);
   while(HISTORY.size()>MAX_HISTORY_KEYS)HISTORY.remove(HISTORY.keySet().iterator().next());
  }
  if(j.undo&&j.moved<j.changes.size()&&!j.player.isRemoved())
   j.player.sendOverlayMessage(Component.literal("Undo: "+j.moved+" / "+j.changes.size()+". Changed, protected or unavailable blocks skipped."));
 }
 @SubscribeEvent public static void stopped(ServerStoppedEvent e){JOBS.clear();HISTORY.clear();}
 @SubscribeEvent public static void tick(ServerTickEvent.Post e){
  if(JOBS.isEmpty())return;
  int budget=PER_TICK;
  while(budget>0&&!JOBS.isEmpty()){
   Job j=JOBS.removeFirst();
   if(j.player.isRemoved()||j.player.level()!=j.world||!j.player.getAbilities().mayBuild||j.player.isCreative()!=j.creative){finish(j);continue;}
   if(!ItemStack.matches(j.player.getMainHandItem(),j.tool)){j.player.sendOverlayMessage(Component.literal("Building cancelled: held tool changed."));finish(j);continue;}
   Change c=j.changes.get(j.index++);
   budget--;
   try{if(apply(j,c)){j.moved++;j.done.add(c);}}
   catch(RuntimeException ex){
    System.err.println("[xSxLabs] Building operation stopped: "+ex);
    j.player.sendOverlayMessage(Component.literal("Building operation stopped due to an error."));
    finish(j);continue;
   }
   if(j.index<j.changes.size())JOBS.addLast(j);
   else {finish(j);if(!j.undo||j.moved==j.changes.size())j.player.sendOverlayMessage(Component.literal((j.undo?"Undone ":"Built ")+j.moved+" / "+j.changes.size()+" blocks."+(j.moved<j.changes.size()&&!j.failure.isEmpty()?" "+j.failure:"")));}
  }
 }
 private static BooleanSupplier reserve(Job j,ItemStack wanted,Transaction tx){
  ServerPlayer p=j.player;
  if(p.isCreative())return ()->true;
  var inv=p.getInventory();
  for(int i=0;i<inv.getContainerSize();i++){
   final int slot=i;ItemStack s=inv.getItem(slot);
   if(!s.isEmpty()&&ItemStack.isSameItemSameComponents(s,wanted))
    return ()->{if(inv.getItem(slot)!=s||s.isEmpty()||!ItemStack.isSameItemSameComponents(s,wanted))return false;s.shrink(1);inv.setChanged();return true;};
  }
  // Worn chest or Curios back location: stage exact extraction on a copy,
  // then commit the real slot with the existing compare-and-swap helper.
  var worn=V176BackpackEquipped.worn(p);
  if(worn!=null){
   ItemStack original=worn.stack().copy();
   var descriptor=new MinecraftItemStackCodec(j.world.registryAccess()).describe(wanted);
   if(V176BackpackCells.count(original,descriptor.key())>0){
    ItemStack updated=original.copy();
    if(V176BackpackCells.extract(j.world,updated,descriptor,1).accepted()==1)
     return ()->{
      var live=V176BackpackEquipped.worn(p);
      if(live==null||live.where()!=worn.where()||live.index()!=worn.index()||!ItemStack.matches(live.stack(),original))return false;
      try{live.persist(p,updated);return true;}catch(RuntimeException ex){return false;}
     };
   }
  }
  // Offhand (not all versions expose it in inventory indexing).
  ItemStack off=p.getOffhandItem();
  if(off.getItem() instanceof NetworkBackpackItem){
   ItemStack original=off.copy(),updated=off.copy();
   var descriptor=new MinecraftItemStackCodec(j.world.registryAccess()).describe(wanted);
   if(V176BackpackCells.count(original,descriptor.key())>0&&V176BackpackCells.extract(j.world,updated,descriptor,1).accepted()==1)
    return ()->{if(!ItemStack.matches(p.getOffhandItem(),original))return false;p.setItemInHand(net.minecraft.world.InteractionHand.OFF_HAND,updated);return true;};
  }
  // Use the existing exact native Cell transaction, not a copied virtual count.
  ItemResource resource=ItemResource.of(wanted);
  for(int i=0;i<inv.getContainerSize();i++){
   final int slot=i;ItemStack bag=inv.getItem(slot);
   if(!(bag.getItem() instanceof NetworkBackpackItem))continue;
   var access=j.supplies.computeIfAbsent(bag,s->new V176BackpackBuilderSupply(ItemAccess.forStack(s)));
   int size=access.size();
   for(int k=0;k<size;k++){
    if(!resource.equals(access.getResource(k)))continue;
    ItemStack before=bag.copy();
    if(access.extract(k,resource,1,tx)==1)
     return ()->inv.getItem(slot)==bag&&ItemStack.matches(bag,before);
    return null; // abort the root rather than reuse a rejected transaction
   }
  }
  return null;
 }
 private static void restore(ServerLevel w,List<BlockSnapshot> snapshots){
  boolean previous=w.restoringBlockSnapshots;
  w.restoringBlockSnapshots=true;
  try{for(int i=snapshots.size()-1;i>=0;i--)snapshots.get(i).restore(3);}
  finally{w.restoringBlockSnapshots=previous;}
 }
 private static boolean apply(Job j,Change c){
  ServerLevel w=j.world;ServerPlayer p=j.player;BlockPos pos=c.pos();
  if(!allowed(w,p,pos)||w.getBlockState(pos)!=c.old()||c.old()==c.replacement()){
   j.failure="Target changed or protected.";return false;}
  boolean exchange=!c.old().isAir();
  boolean removing=c.replacement().isAir();
  if(removing&&(!j.undo||!exchange))return false;
  if(!removing&&(!supported(w,pos,c.replacement())||!c.replacement().canSurvive(w,pos))){
   j.failure="Unsupported replacement.";return false;}
  // Exchange substitutes an existing full cube with another full cube. Do not
  // run empty-space placement collision checks against the occupied old block.
  if(!exchange&&!w.isUnobstructed(c.replacement(),pos,CollisionContext.empty())){
   j.failure="Placement obstructed.";return false;}
  if(exchange&&(!supported(w,pos,c.old())||CommonHooks.fireBlockBreak(w,p.gameMode(),p,pos,c.old()).isCanceled())){
   j.failure="Block break denied.";return false;}
  if(w.captureBlockSnapshots||!w.capturedBlockSnapshots.isEmpty()){
   j.failure="World edit busy.";return false;}
  var required=c.replacement().getBlock().asItem();
  if(!removing&&j.missing.contains(required))return false;
  try(var tx=Transaction.openRoot()){
   BooleanSupplier material=removing?()->true:reserve(j,new ItemStack(required),tx);
   if(material==null){j.missing.add(required);j.failure="Missing replacement materials.";return false;}
   boolean placed;
   w.captureBlockSnapshots=true;
   try{placed=w.setBlock(pos,c.replacement(),3);}
   catch(RuntimeException ex){
    w.captureBlockSnapshots=false;
    var failed=List.copyOf(w.capturedBlockSnapshots);w.capturedBlockSnapshots.clear();
    restore(w,failed);throw ex;
   }
   finally{w.captureBlockSnapshots=false;}
   List<BlockSnapshot> snapshots=List.copyOf(w.capturedBlockSnapshots);w.capturedBlockSnapshots.clear();
   boolean accepted;
   try{accepted=placed&&snapshots.size()==1&&w.getBlockState(pos)==c.replacement()&&
      (removing||!EventHooks.onBlockPlace(p,snapshots.getFirst(),c.face()))&&w.getBlockState(pos)==c.replacement()&&
      material.getAsBoolean();}
   catch(RuntimeException ex){restore(w,snapshots);throw ex;}
   if(!accepted){restore(w,snapshots);j.failure="Block placement rejected.";return false;}
   tx.commit();p.getInventory().setChanged();
   // The exchange conserves one ordinary block item; no XP or special NBT.
   if(exchange&&!p.isCreative())p.getInventory().placeItemBackInInventory(new ItemStack(c.old().getBlock().asItem()));
   w.markAndNotifyBlock(pos,w.getChunkAt(pos),c.old(),c.replacement(),3,512);
   return true;
  }
 }
}
''')
print("V179_NATIVE_BUILDING_TOOLS_BOUNDED_SERVER_AND_STATIC_MODELS_PASS")

# Dedicated native tool menu, opened via a separate configurable key.
import re
p=J/"registry/ModMenus.java";src=p.read_text("utf8")
anchor=re.search(r"(?m)^\s*public static final (?:net\.neoforged\.neoforge\.registries\.)?DeferredHolder<",src)
assert anchor,"V179_BUILD_TOOL_MENU_ANCHOR"
src=src[:anchor.start()]+'''
   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.inventory.MenuType<?>,net.minecraft.world.inventory.MenuType<dev.obsidiannetwork.building.V179BuildingMenu>> V179_BUILD_TOOL =
    TYPES.register("building_tool",()->new net.minecraft.world.inventory.MenuType<>(
     dev.obsidiannetwork.building.V179BuildingMenu::new,net.minecraft.world.flag.FeatureFlags.DEFAULT_FLAGS));
'''+src[anchor.start():];p.write_text(src,"utf8")
add("building/V179BuildingMenu.java",r'''package dev.obsidiannetwork.building;
import dev.obsidiannetwork.registry.ModMenus;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.inventory.*;
import net.minecraft.world.item.ItemStack;
public final class V179BuildingMenu extends AbstractContainerMenu {
 private final ItemStack held;private final V179BuildingTool tool;private final ContainerData data;
 public V179BuildingMenu(int id,Inventory inv){this(id,inv,ItemStack.EMPTY,null);}
 public V179BuildingMenu(int id,Inventory inv,ItemStack stack,V179BuildingTool t){
  super(ModMenus.V179_BUILD_TOOL.get(),id);held=stack;tool=t;
  data=t==null?new SimpleContainerData(9):new ContainerData(){
   public int get(int i){return t.menuValue(held,i);}
   public void set(int i,int v){}
   public int getCount(){return 9;}
  };addDataSlots(data);
 }
 public int value(int i){return data.get(i);}
 @Override public boolean stillValid(Player p){return tool==null||(!p.isSpectator()&&p.getAbilities().mayBuild&&p.getMainHandItem()==held);}
 @Override public boolean clickMenuButton(Player p,int id){
  if(tool==null||!stillValid(p))return false;
  if(id==20)return p instanceof net.minecraft.server.level.ServerPlayer sp&&V179BuilderJobs.undo(sp,held);
  if(!tool.configure(held,id))return false;
  p.getInventory().setChanged();broadcastChanges();return true;
 }
 @Override public ItemStack quickMoveStack(Player p,int i){return ItemStack.EMPTY;}
}
''')
add("building/V179OpenBuildingMenu.java",r'''package dev.obsidiannetwork.building;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.item.ItemStack;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
public record V179OpenBuildingMenu(int action) implements CustomPacketPayload{
 public static final Type<V179OpenBuildingMenu> TYPE=new Type<>(Identifier.fromNamespaceAndPath("obsidiannetwork","open_building_menu"));
 public static final StreamCodec<RegistryFriendlyByteBuf,V179OpenBuildingMenu> CODEC=StreamCodec.of((buf,p)->buf.writeVarInt(p.action()),buf->new V179OpenBuildingMenu(buf.readVarInt()));
 @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 @EventBusSubscriber(modid="obsidiannetwork")
 public static final class Handler{
  @SubscribeEvent public static void register(RegisterPayloadHandlersEvent e){
   e.registrar("1").playToServer(TYPE,CODEC,(payload,context)->{
    if(payload.action()!=0||!(context.player() instanceof ServerPlayer p)||p.isSpectator()||!p.getAbilities().mayBuild)return;
    ItemStack held=p.getMainHandItem();
    if(!(held.getItem() instanceof V179BuildingTool t))return;
    if(p.containerMenu instanceof V179BuildingMenu)return;
    p.openMenu(new SimpleMenuProvider((id,inv,user)->new V179BuildingMenu(id,inv,held,t),held.getHoverName()));
   });
  }
 }
}
''')
add("client/V179BuildingToolKeys.java",r'''package dev.obsidiannetwork.client;
import com.mojang.blaze3d.platform.InputConstants;
import dev.obsidiannetwork.building.V179BuildingTool;
import dev.obsidiannetwork.building.V179OpenBuildingMenu;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import org.lwjgl.glfw.GLFW;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V179BuildingToolKeys{
 private static final KeyMapping MENU=new KeyMapping("key.obsidiannetwork.building_tool_menu",InputConstants.Type.KEYSYM,GLFW.GLFW_KEY_H,V178KeybindCategory.XSXLABS);
 @SubscribeEvent public static void register(RegisterKeyMappingsEvent e){e.register(MENU);}
 @SubscribeEvent public static void tick(ClientTickEvent.Post e){
  Minecraft mc=Minecraft.getInstance();
  boolean clicked=false;while(MENU.consumeClick())clicked=true;
  if(clicked&&mc.player!=null&&mc.screen==null&&mc.player.getMainHandItem().getItem() instanceof V179BuildingTool)
   ClientPacketDistributor.sendToServer(new V179OpenBuildingMenu(0));
 }
}
''')
add("client/V179BuildingToolScreen.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.building.V179BuildingMenu;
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
public final class V179BuildingToolScreen extends AbstractContainerScreen<V179BuildingMenu>{
 private final Button[] modes=new Button[4],limits=new Button[5],copy=new Button[7];private Button preview,undo;
 public V179BuildingToolScreen(V179BuildingMenu m,Inventory i,Component t){super(m,i,t,254,238);}
 @SubscribeEvent public static void screens(RegisterMenuScreensEvent e){e.register(ModMenus.V179_BUILD_TOOL.get(),V179BuildingToolScreen::new);}
 private Button button(String text,int id,int x,int y,int w,int h){return addRenderableWidget(Button.builder(Component.literal(text),b->{if(minecraft!=null&&minecraft.gameMode!=null)minecraft.gameMode.handleInventoryButtonClick(menu.containerId,id);}).bounds(leftPos+x,topPos+y,w,h).build());}
 @Override protected void init(){
  super.init();
  modes[0]=button("Surface",0,87,31,80,20);modes[1]=button("Row",1,172,65,72,20);
  modes[2]=button("Column",2,87,99,80,20);modes[3]=button("Single",3,10,65,72,20);
  int[] counts={1,8,16,32,64};
  for(int i=0;i<5;i++)limits[i]=button(""+counts[i],10+i,10+i*47,145,44,20);
  copy[0]=button("Copy",0,10,31,114,20);copy[1]=button("Paste",1,130,31,114,20);
  copy[2]=button("Rotate",2,10,63,114,20);copy[3]=button("Mirror",3,130,63,114,20);
  copy[4]=button("Y +",4,130,95,114,20);copy[5]=button("Y -",5,10,95,114,20);
  copy[6]=button("Clear selection",6,10,145,234,20);
  preview=button("Preview: On",21,10,207,114,20);undo=button("Undo",20,130,207,114,20);refresh();
 }
 private void refresh(){
  boolean isCopy=menu.value(0)==2;
  preview.setMessage(Component.literal(menu.value(8)==1?"Preview: On":"Preview: Off"));
  String[] names={"Surface","Row","Column","Single"};
  for(int i=0;i<4;i++){modes[i].visible=!isCopy;modes[i].active=i!=menu.value(1);modes[i].setMessage(Component.literal((i==menu.value(1)?"> ":"")+names[i]));}
  int[] counts={1,8,16,32,64};
  for(int i=0;i<5;i++){limits[i].visible=!isCopy;limits[i].active=counts[i]!=menu.value(2);}
  for(Button b:copy)b.visible=isCopy;
  copy[0].active=menu.value(3)!=0;copy[1].active=menu.value(3)!=1;
  copy[2].setMessage(Component.literal("Rotate: "+menu.value(4)*90+"°"));copy[3].setMessage(Component.literal(menu.value(5)==1?"Mirror: On":"Mirror: Off"));
 }
 @Override protected void containerTick(){super.containerTick();refresh();}
 @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float delta){
  int x=leftPos,y=topPos;g.fill(x-1,y-1,x+255,y+239,0xff8870ac);g.fill(x,y,x+254,y+238,0xff15232f);
  g.fill(x+6,y+24,x+248,y+124,0xff0a1523);g.fill(x+6,y+129,x+248,y+173,0xff101c2c);
  if(menu.value(0)!=2){g.fill(x+90,y+53,x+164,y+97,0xff423052);g.fill(x+94,y+57,x+160,y+93,0xff1e233b);}
 }
 @Override protected void extractLabels(GuiGraphicsExtractor g,int mx,int my){
  g.text(font,title,8,7,0xffd8baff);
  if(menu.value(0)==2){
   g.text(font,"Copy / Paste options",10,20,0xff9bdce7);
   g.text(font,"Vertical offset: "+(menu.value(6)-8),10,120,0xffc3d4e4);
   g.text(font,menu.value(7)==1?"Structure stored":"No structure stored",10,134,0xff9bdce7);
   g.text(font,"Copy: select two corners",10,179,0xffc3d4e4);
   g.text(font,"Paste: right-click target",10,191,0xffc3d4e4);
  }else{
   g.text(font,"Mode",114,69,0xffd7b3ff);g.text(font,"Max blocks: "+menu.value(2),10,132,0xffc3d4e4);
   g.text(font,menu.value(0)==1?"Sneak-right-click to select block":"Right-click to extend; sneak to cycle",10,179,0xffc3d4e4);
   g.text(font,"Right-click to apply",10,191,0xff9bdce7);
  }
 }
}
''')
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["key.obsidiannetwork.building_tool_menu"]="Building Tool Menu";put(p,v)
print("V179_BUILD_TOOL_HOTKEY_NATIVE_MENU_MODES_TRANSFORMS_PASS")

# Native client preview uses the exact shared position planner, no server polling.
add("client/V179BuildingPreviewClient.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.building.V179BuildingTool;
import dev.obsidiannetwork.building.V179BuilderJobs;
import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderGuiEvent;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V179BuildingPreviewClient {
 private static final DustParticleOptions MARKER=new DustParticleOptions(0xb479ff,0.65F);
 private static List<V179BuilderJobs.Change> preview=List.of();
 private static ClientLevel world;private static ItemStack tool=ItemStack.EMPTY;private static BlockPos hit;private static Direction face,look;private static long last=-1;
 private static void clear(){preview=List.of();world=null;tool=ItemStack.EMPTY;hit=null;face=null;look=null;last=-1;}
 @SubscribeEvent public static void tick(ClientTickEvent.Post event){
  Minecraft mc=Minecraft.getInstance();
  if(mc.level==null||mc.player==null||mc.screen!=null||mc.player.isSpectator()||mc.player.isShiftKeyDown()||
     !(mc.player.getMainHandItem().getItem() instanceof V179BuildingTool item)||
     !(mc.hitResult instanceof BlockHitResult target)||target.getType()!=HitResult.Type.BLOCK){clear();return;}
  long now=mc.level.getGameTime();ItemStack held=mc.player.getMainHandItem();
  boolean changed=world!=mc.level||!target.getBlockPos().equals(hit)||face!=target.getDirection()||look!=mc.player.getDirection()||!ItemStack.matches(held,tool);
  if(!changed&&now-last<5)return;
  world=mc.level;tool=held.copy();hit=target.getBlockPos();face=target.getDirection();look=mc.player.getDirection();last=now;
  try{preview=item.preview(world,mc.player,held,hit,face);}catch(RuntimeException invalid){preview=List.of();}
  // Show a violet marker at each intended block, with bounded particles per
  // client tick. Large copies cycle through all positions, not world scans.
  int count=preview.size(),cap=Math.min(64,count);
  int start=count==0?0:(int)Math.floorMod((now/5)*64L,count);
  for(int i=0;i<cap;i++){
   BlockPos p=preview.get((start+i)%count).pos();
   world.addParticle(MARKER,p.getX()+0.5,p.getY()+1.03,p.getZ()+0.5,0,0,0);
  }
 }
 @SubscribeEvent public static void hud(RenderGuiEvent.Post e){
  Minecraft mc=Minecraft.getInstance();
  if(preview.isEmpty()||mc.screen!=null||mc.player==null)return;
  var g=e.getGuiGraphics();
  String label="Preview: "+preview.size()+" blocks";
  int x=(mc.getWindow().getGuiScaledWidth()-mc.font.width(label))/2,y=mc.getWindow().getGuiScaledHeight()/2+20;
  g.text(mc.font,label,x,y,0xffd7a9ff);
 }
}
''')
print("V179_UNDO_WORN_BACKPACK_SHARED_PREVIEW_PASS")
