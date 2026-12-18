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
 # Static native cuboids: no custom item renderer or animated texture.
 # Palette matches the real multitool's violet-black body and luminous edges.
 tex=A/"textures/item"
 dark="#14101e";body="#352d43";edge="#b12dff";bright="#e27aff"
 def tile(suffix,color,highlight):
  im=Image.new("RGBA",(16,16),color);d=ImageDraw.Draw(im)
  d.line((0,0,15,0),fill=highlight);d.line((0,0,0,15),fill=highlight)
  im.save(tex/(name+"_"+suffix+".png"))
 tile("body",dark,body);tile("edge",edge,bright)
 textures={"body":"obsidiannetwork:item/"+name+"_body","edge":"obsidiannetwork:item/"+name+"_edge","particle":"obsidiannetwork:item/"+name+"_body"}
 def cuboid(lo,hi,material,faces=None):
  return {"from":lo,"to":hi,"faces":{f:{"uv":[0,0,16,16],"texture":"#"+(faces or {}).get(f,material)} for f in ("north","south","east","west","up","down")}}
 if mode=="WAND":
  tile("metal","#5d586b","#a19aad");tile("grip","#201a2c","#483c56")
  tile("core","#7b1fd1","#f0b3ff")
  textures.update(metal="obsidiannetwork:item/"+name+"_metal",grip="obsidiannetwork:item/"+name+"_grip",core="obsidiannetwork:item/"+name+"_core")
  elements=[
   cuboid([6.8,0,6.8],[9.2,0.8,9.2],"metal"),cuboid([7,0.8,7],[9,8.5,9],"body"),
   cuboid([6.65,1.1,6.65],[9.35,1.7,9.35],"edge"),
   *[cuboid([6.8,y,6.8],[9.2,y+.42,9.2],"grip") for y in (2,3,4,5,6)],
   cuboid([6.5,7,6.5],[9.5,7.6,9.5],"metal"),cuboid([6.6,7.6,6.6],[9.4,8.3,9.4],"edge"),
   cuboid([6.2,8.3,6.2],[9.8,10,9.8],"body"),cuboid([6,10,6],[10,10.6,10],"metal"),
   cuboid([7,10.6,7],[9,14.8,9],"core"),cuboid([6.3,14.7,6.3],[9.7,15.2,9.7],"metal"),
   cuboid([7.3,15.2,7.3],[8.7,16,8.7],"edge"),
   cuboid([5.4,10.6,7],[6.3,13.7,9],"body"),cuboid([9.7,10.6,7],[10.6,13.7,9],"body"),
   cuboid([5.4,13.7,7],[7,14.3,9],"edge"),cuboid([9,13.7,7],[10.6,14.3,9],"edge"),
   cuboid([7,10.6,5.8],[9,13.9,6.5],"metal"),cuboid([7,10.6,9.5],[9,13.9,10.2],"metal"),
   cuboid([7.5,11,5.5],[8.5,13.3,5.8],"edge"),cuboid([7.5,11,10.2],[8.5,13.3,10.5],"edge")
  ]
  rotation=[20,20,-35]
 else:
  im=Image.new("RGBA",(16,16),dark);d=ImageDraw.Draw(im)
  d.rectangle((0,0,15,15),outline=body);d.rectangle((1,1,14,14),outline=edge)
  d.rectangle((2,2,13,12),fill="#161b30");d.line((3,3,12,3),fill="#523d75")
  if mode=="EXCHANGER":
   d.rectangle((3,5,6,8),fill="#e27aff");d.rectangle((9,8,12,11),fill="#6ee0d9")
   d.line((6,6,10,6),fill="#ffffff");d.polygon([(10,5),(12,6),(10,7)],fill="#ffffff")
   d.line((5,10,9,10),fill="#ffffff");d.polygon([(5,9),(3,10),(5,11)],fill="#ffffff")
  else:
   d.rectangle((3,4,10,9),outline="#e27aff");d.rectangle((5,6,12,11),outline="#7ee6ec")
   d.line((7,8,10,8),fill="#ffffff");d.line((8,7,8,10),fill="#ffffff")
  d.rectangle((6,13,9,13),fill=bright);im.save(tex/(name+"_front.png"))
  im=Image.new("RGBA",(16,16),dark);d=ImageDraw.Draw(im)
  d.rectangle((0,0,15,15),outline=body);d.rectangle((1,1,14,14),outline=edge)
  d.rectangle((3,3,6,6),fill=body,outline=bright);d.rectangle((5,5,6,6),fill="#131521")
  d.polygon([(8,6),(11,8),(8,10),(5,8)],fill=edge)
  im.save(tex/(name+"_back.png"))
  textures.update(front="obsidiannetwork:item/"+name+"_front",back="obsidiannetwork:item/"+name+"_back")
  elements=[cuboid([4,1,7],[12,15,9],"body",{"north":"back","south":"front"}),cuboid([4.2,1.2,6.8],[11.8,14.8,7],"edge",{"north":"back"}),cuboid([4.2,1.2,9],[11.8,14.8,9.2],"edge",{"south":"front"}),cuboid([12,9,7.3],[12.3,11,8.7],"edge")]
  rotation=[8,18,0]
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
   int mode=(mode(tool)+1)%3;write(tool,"mode",Integer.toString(mode));
   tell(p,"Building Wand: "+new String[]{"Surface","Row","Column"}[mode]);return InteractionResult.SUCCESS;
  }
  BlockState replacement=sample;
  if(kind==Kind.EXCHANGER){
   String target=read(tool,"replacement");
   if(target.isBlank()||target.length()>1024){tell(p,"Sneak-right-click to select the replacement block.");return InteractionResult.FAIL;}
   replacement=V177SchematicStore.toState(target);
   if(!V179BuilderJobs.supported(world,hit,replacement)){tell(p,"Selected replacement is unsupported.");return InteractionResult.FAIL;}
   if(replacement==sample){tell(p,"Target already matches the selected block.");return InteractionResult.FAIL;}
  }
  int mode=kind==Kind.WAND?mode(tool):0;
  var pending=new ArrayDeque<BlockPos>();var seen=new HashSet<BlockPos>();
  var changes=new ArrayList<V179BuilderJobs.Change>();
  pending.add(hit);seen.add(hit);
  while(!pending.isEmpty()&&changes.size()<FACE_LIMIT&&seen.size()<=FACE_LIMIT*6){
   BlockPos at=pending.removeFirst();
   if(!V179BuilderJobs.allowed(world,p,at)||world.getBlockState(at)!=sample)continue;
   BlockPos front=at.relative(face);
   if(kind==Kind.WAND&&(!world.hasChunkAt(front)||!world.isInWorldBounds(front)||!world.getBlockState(front).isAir()))continue;
   if(kind==Kind.EXCHANGER&&!at.equals(hit)&&(!world.hasChunkAt(front)||!world.isInWorldBounds(front)||!world.getBlockState(front).isAir()))continue;
   BlockPos dest=kind==Kind.WAND?front:at;
   if(!V179BuilderJobs.allowed(world,p,dest))continue;
   changes.add(new V179BuilderJobs.Change(dest,world.getBlockState(dest),replacement,face));
   for(Direction direction:DIRS){
    if(direction.getAxis()==face.getAxis())continue;
    Direction.Axis axis=face.getAxis()==Direction.Axis.Y?p.getDirection().getAxis():Direction.Axis.Y;
    if(mode==1&&direction.getAxis()==axis)continue;
    if(mode==2&&direction.getAxis()!=axis)continue;
    BlockPos next=at.relative(direction);
    if(seen.add(next))pending.addLast(next);
   }
  }
  return submit(p,world,tool,changes);
 }
 private static int mode(ItemStack tool){
  try{return Math.floorMod(Integer.parseInt(read(tool,"mode")),3);}catch(NumberFormatException ex){return 0;}
 }
 private InteractionResult copyPaste(ServerLevel world,ServerPlayer p,ItemStack tool,BlockPos hit,Direction face){
  if(p.isShiftKeyDown()){
   String dim=world.dimension().identifier().toString(),first=read(tool,"corner");
   if(!first.startsWith(dim+"|")){
    write(tool,"corner",dim+"|"+hit.getX()+","+hit.getY()+","+hit.getZ());
    tell(p,"Copy Paster: first corner selected. Sneak-right-click second corner.");return InteractionResult.SUCCESS;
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
    tell(p,"Copied "+sx+" x "+sy+" x "+sz+". Right-click to paste.");return InteractionResult.SUCCESS;
   }catch(RuntimeException ex){write(tool,"corner","");return InteractionResult.FAIL;}
  }
  String plan=read(tool,"plan");
  if(plan.isBlank()||plan.length()>32768){tell(p,"Sneak-right-click two corners to copy a structure.");return InteractionResult.FAIL;}
  try{
   String[] sections=plan.split("\\|",-1);
   if(sections.length!=3)return InteractionResult.FAIL;
   String[] dims=sections[0].split(",");
   if(dims.length!=3)return InteractionResult.FAIL;
   int sx=Integer.parseInt(dims[0]),sy=Integer.parseInt(dims[1]),sz=Integer.parseInt(dims[2]);
   if(sx<1||sy<1||sz<1||sx>COPY_LIMIT||sy>COPY_LIMIT||sz>COPY_LIMIT||(long)sx*sy*sz>COPY_LIMIT)return InteractionResult.FAIL;
   String[] keys=sections[1].split(";",-1),cells=sections[2].split(",",-1);
   if(keys.length>COPY_LIMIT||cells.length!=sx*sy*sz)return InteractionResult.FAIL;
   var states=new BlockState[keys.length];
   for(int k=0;k<keys.length;k++){
    if(keys[k].length()>1024)return InteractionResult.FAIL;
    states[k]=V177SchematicStore.toState(keys[k]);
   }
   BlockPos origin=hit.relative(face);
   var changes=new ArrayList<V179BuilderJobs.Change>();
   int i=0;
   for(int y=0;y<sy;y++)for(int z=0;z<sz;z++)for(int x=0;x<sx;x++){
    int index=Integer.parseInt(cells[i++]);
    if(index<0||index>=states.length)return InteractionResult.FAIL;
    BlockState state=states[index];
    if(state.isAir())continue;
    BlockPos at=origin.offset(x,y,z);
    if(!V179BuilderJobs.allowed(world,p,at)||!V179BuilderJobs.supported(world,at,state)||!world.getBlockState(at).isAir())continue;
    changes.add(new V179BuilderJobs.Change(at,world.getBlockState(at),state,face));
   }
   return submit(p,world,tool,changes);
  }catch(RuntimeException ex){return InteractionResult.FAIL;}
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
 private static final class Job {
  final ServerPlayer player;final ServerLevel world;final ItemStack tool;
  final List<Change> changes;int index,moved;String failure="";
  final Set<net.minecraft.world.item.Item> missing=new HashSet<>();
  final Map<ItemStack,V176BackpackBuilderSupply> supplies=new IdentityHashMap<>();
  Job(ServerPlayer p,ServerLevel w,ItemStack t,List<Change> c){player=p;world=w;tool=t.copy();changes=List.copyOf(c);}
 }
 public static boolean allowed(ServerLevel w,ServerPlayer p,BlockPos pos){
  return w.isInWorldBounds(pos)&&w.hasChunkAt(pos)&&w.getWorldBorder().isWithinBounds(pos)
      &&w.mayInteract(p,pos)&&V178Claims.mayModify(w,pos,p.getUUID());
 }
 // First-stage tools only touch ordinary full cubes and pillars; no containers,
 // machines, multi-blocks, liquids, special block entities, or unbreakable states.
 public static boolean supported(ServerLevel w,BlockPos pos,BlockState s){
  Block b=s.getBlock();
  if(s.isAir()||s.hasBlockEntity()||!s.getFluidState().isEmpty()||s.getDestroySpeed(w,pos)<0)return false;
  if(b.getClass()!=Block.class&&b.getClass()!=RotatedPillarBlock.class&&!Set.of("GlassBlock","TransparentBlock","StainedGlassBlock","TintedGlassBlock","GlazedTerracottaBlock","GrassBlock","SnowyDirtBlock").contains(b.getClass().getSimpleName()))return false;
  return b.asItem() instanceof BlockItem item&&item.getBlock()==b&&s.isCollisionShapeFullBlock(w,pos);
 }
 public static boolean enqueue(ServerPlayer p,ServerLevel w,ItemStack tool,List<Change> changes){
  if(changes.size()>512||JOBS.size()>=MAX_JOBS)return false;
  for(Job j:JOBS)if(j.player==p)return false;
  JOBS.addLast(new Job(p,w,tool,changes));return true;
 }
 @SubscribeEvent public static void stopped(ServerStoppedEvent e){JOBS.clear();}
 @SubscribeEvent public static void tick(ServerTickEvent.Post e){
  if(JOBS.isEmpty())return;
  int budget=PER_TICK;
  while(budget>0&&!JOBS.isEmpty()){
   Job j=JOBS.removeFirst();
   if(j.player.isRemoved()||j.player.level()!=j.world||!j.player.getAbilities().mayBuild)continue;
   if(!ItemStack.matches(j.player.getMainHandItem(),j.tool)){j.player.sendOverlayMessage(Component.literal("Building cancelled: held tool changed."));continue;}
   Change c=j.changes.get(j.index++);
   budget--;
   try{if(apply(j,c))j.moved++;}
   catch(RuntimeException ex){
    System.err.println("[xSxLabs] Building operation stopped: "+ex);
    j.player.sendOverlayMessage(Component.literal("Building operation stopped due to an error."));
    continue;
   }
   if(j.index<j.changes.size())JOBS.addLast(j);
   else j.player.sendOverlayMessage(Component.literal("Built "+j.moved+" / "+j.changes.size()+" blocks."+(j.moved<j.changes.size()&&!j.failure.isEmpty()?" "+j.failure:"")));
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
  if(!supported(w,pos,c.replacement())||!c.replacement().canSurvive(w,pos)){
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
  if(j.missing.contains(required))return false;
  try(var tx=Transaction.openRoot()){
   var material=reserve(j,new ItemStack(required),tx);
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
      !EventHooks.onBlockPlace(p,snapshots.getFirst(),c.face())&&w.getBlockState(pos)==c.replacement()&&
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
