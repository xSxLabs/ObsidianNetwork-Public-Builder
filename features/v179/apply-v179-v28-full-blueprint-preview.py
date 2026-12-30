#!/usr/bin/env python3
"""V28 lossless Blueprint previews: section-streamed blockstates and exact geometry."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a))
 return s.replace(a,b,1)
p=J/"schematic/V27SchematicPreview.java"
assert p.exists()
p.write_text(r'''package dev.obsidiannetwork.schematic;
import dev.obsidiannetwork.item.NetworkBlueprintItem;
import dev.obsidiannetwork.ObsidianNetwork;
import java.lang.ref.WeakReference;
import java.util.*;
import java.util.concurrent.*;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

/** Full immutable plan, transferred in bounded 16^3 sections, never in item NBT.
 * Server and client caches are separate, including in an integrated server.
 * Every non-air cell is transferred, including enclosed cells and panes.
 */
@EventBusSubscriber(modid="obsidiannetwork")
public final class V27SchematicPreview {
 public static final String KEY="xsxlabs_schem_preview_v27";
 private static final String ID="xsxlabs_schem_id";
 private static final int GLOBAL_SECTIONS_PER_TICK=8,PLAYER_SECTIONS_PER_TICK=2;
 private static final int MAX_PENDING=4;
 private static final Map<ServerPlayer,Transfer> TRANSFERS=new WeakHashMap<>();
 private static final ExecutorService WORKER=Executors.newSingleThreadExecutor(r->{
  Thread t=new Thread(r,"xsxlabs-full-blueprint-preview");t.setDaemon(true);return t;
 });
 private static int pending,remaining;
 private static ClientCache client;
 private V27SchematicPreview(){}

 private static boolean dimensions(int x,int y,int z){
  return x>0&&y>0&&z>0&&(long)x*y<=V177SchematicStore.MAX
      &&(long)x*y*z<=V177SchematicStore.MAX;
 }
 public static int sectionCount(int x,int y,int z){
  return ((x+15)/16)*((y+15)/16)*((z+15)/16);
 }
 public record Section(int x,int y,int z,int width,int height,int depth,int[] cells){
  public static Section create(int sx,int sy,int sz,int index,int[] cells){
   int nx=(sx+15)/16,nz=(sz+15)/16;
   int x=(index%nx)*16,z=((index/nx)%nz)*16,y=(index/(nx*nz))*16;
   return new Section(x,y,z,Math.min(16,sx-x),Math.min(16,sy-y),Math.min(16,sz-z),cells);
  }
  public int size(){return width*height*depth;}
  public int absolute(int cell,int sx,int sz){
   return ((y+cell/(width*depth))*sz+z+(cell/width)%depth)*sx+x+cell%width;
  }
 }
 public record Page(String id,int sx,int sy,int sz,int index,int[] cells) implements CustomPacketPayload{
  public static final Type<Page> TYPE=new Type<>(Identifier.fromNamespaceAndPath("obsidiannetwork","blueprint_full_section_v28"));
  public static final StreamCodec<RegistryFriendlyByteBuf,Page> CODEC=StreamCodec.of(
   (buf,p)->{
    buf.writeUtf(p.id(),64);buf.writeVarInt(p.sx());buf.writeVarInt(p.sy());buf.writeVarInt(p.sz());
    buf.writeVarInt(p.index());buf.writeVarInt(p.cells().length);
    for(int code:p.cells())buf.writeVarInt(code);
   },buf->{
    String id=buf.readUtf(64);int sx=buf.readVarInt(),sy=buf.readVarInt(),sz=buf.readVarInt();
    int index=buf.readVarInt(),length=buf.readVarInt();
    if(!dimensions(sx,sy,sz)||index<0||index>=sectionCount(sx,sy,sz)||length<0||length>4096)
     throw new IllegalArgumentException("Invalid Blueprint section");
    int expected=Section.create(sx,sy,sz,index,null).size();
    if(length!=0&&length!=expected)throw new IllegalArgumentException("Invalid Blueprint section length");
    int[] cells=new int[length];
    for(int i=0;i<length;i++){
     cells[i]=buf.readVarInt();
     if(cells[i]<0)throw new IllegalArgumentException("Invalid Blueprint blockstate");
    }
    return new Page(id,sx,sy,sz,index,cells);
   });
  @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 }
 @SubscribeEvent public static void register(RegisterPayloadHandlersEvent event){
  event.registrar("1").playToClient(Page.TYPE,Page.CODEC,(payload,context)->{
   receive(payload,context.player());
  });
 }

 private static final class Transfer{
  final String id;final Level level;
  V177SchematicStore.Plan plan;int next;boolean loading;long retryAt;
  Transfer(String id,Level level){this.id=id;this.level=level;}
 }
 @SubscribeEvent public static void serverTick(ServerTickEvent.Pre event){
  remaining=GLOBAL_SECTIONS_PER_TICK;
 }
 @SubscribeEvent public static void stopped(ServerStoppedEvent event){TRANSFERS.clear();}
 @SubscribeEvent public static void tick(PlayerTickEvent.Post event){
  if(!(event.getEntity() instanceof ServerPlayer player))return;
  var held=player.getMainHandItem();
  String id=held.is(ObsidianNetwork.NETWORK_BLUEPRINT.get())?
    NetworkBlueprintItem.read(held,ID):"";
  if(id.isBlank()||player.isSpectator()){TRANSFERS.remove(player);return;}
  Transfer transfer=TRANSFERS.get(player);
  if(transfer==null||!id.equals(transfer.id)||transfer.level!=player.level()){
   transfer=new Transfer(id,player.level());TRANSFERS.put(player,transfer);
   // Old sampled cards are migrated automatically; do not sync large stale NBT.
   if(!NetworkBlueprintItem.read(held,KEY).isBlank()){
    NetworkBlueprintItem.write(held,KEY,"");player.getInventory().setChanged();
   }
  }
  final Transfer t=transfer;
  if(t.plan==null){
   long now=player.level().getGameTime();
   if(t.loading||pending>=MAX_PENDING||now<t.retryAt)return;
   t.loading=true;pending++;
   var server=player.level().getServer();
   CompletableFuture.supplyAsync(()->V177SchematicStore.lookup(id),WORKER)
    .whenComplete((plan,error)->server.execute(()->{
     pending=Math.max(0,pending-1);
     if(TRANSFERS.get(player)!=t||player.isRemoved())return;
     t.loading=false;
     if(error!=null||plan==null){t.retryAt=player.level().getGameTime()+100;return;}
     t.plan=plan;
    }));
   return;
  }
  var plan=t.plan;
  int sx=plan.width(),sy=plan.height(),sz=plan.length();
  if(!dimensions(sx,sy,sz))return;
  int count=sectionCount(sx,sy,sz);
  for(int sent=0;sent<PLAYER_SECTIONS_PER_TICK&&remaining>0&&t.next<count;sent++){
   int index=t.next++;
   Section shape=Section.create(sx,sy,sz,index,null);
   int[] cells=new int[shape.size()];
   boolean any=false;
   for(int i=0;i<cells.length;i++){
    BlockState state=plan.state(shape.absolute(i,sx,sz));
    if(!state.isAir()){cells[i]=Block.getId(state)+1;any=true;}
   }
   // Empty pages still convey progress; no artificial block-count cutoff.
   PacketDistributor.sendToPlayer(player,new Page(id,sx,sy,sz,index,any?cells:new int[0]));
   remaining--;
  }
 }

 /** Only one active external plan on the client; rotation/hold do not invalidate it. */
 private static final class ClientCache{
  final WeakReference<Level> level;final String id;final Preview preview;
  ClientCache(Level level,String id,Preview preview){
   this.level=new WeakReference<>(level);this.id=id;this.preview=preview;
  }
 }
 public static final class Preview{
  public final int sx,sy,sz;
  private final Map<Integer,Section> sections=new LinkedHashMap<>();
  private final Map<Integer,BlockState[]> rotated=new HashMap<>();
  private Preview(int x,int y,int z){sx=x;sy=y;sz=z;}
  public Collection<Section> sections(){return sections.values();}
  public BlockState state(int code,int rot){
   BlockState[] variants=rotated.computeIfAbsent(code,k->new BlockState[8]);
   if(variants[rot]==null){
    BlockState state=Block.stateById(code-1);
    if(rot>=4)state=state.mirror(Mirror.FRONT_BACK);
    for(int turn=0;turn<rot%4;turn++)state=state.rotate(Rotation.CLOCKWISE_90);
    variants[rot]=state;
   }
   return variants[rot];
  }
 }
 private static void receive(Page p,Player player){
  if(player==null||player instanceof ServerPlayer)return;
  if(client==null||client.level.get()!=player.level()||!client.id.equals(p.id())
     ||p.index()==0||client.preview.sx!=p.sx()||client.preview.sy!=p.sy()||client.preview.sz!=p.sz()){
   client=new ClientCache(player.level(),p.id(),new Preview(p.sx(),p.sy(),p.sz()));
  }
  if(p.cells().length>0)client.preview.sections.put(p.index(),
     Section.create(p.sx(),p.sy(),p.sz(),p.index(),p.cells()));
 }
 public static Preview cached(Level level,String id,int sx,int sy,int sz){
  if(client==null||client.level.get()!=level||!client.id.equals(id))return null;
  Preview p=client.preview;
  return p.sx==sx&&p.sy==sy&&p.sz==sz?p:null;
 }
 public static void clearClient(){client=null;}

 /** Old inline Blueprints have no external file. Decode their exact states once. */
 public static Preview inline(List<String> ids,String[] states,int sx,int sy,int sz){
  if(!dimensions(sx,sy,sz))return null;
  Preview p=new Preview(sx,sy,sz);
  Map<String,Integer> palette=new HashMap<>();
  int count=sectionCount(sx,sy,sz);
  for(int section=0;section<count;section++){
   Section shape=Section.create(sx,sy,sz,section,null);
   int[] cells=new int[shape.size()];boolean any=false;
   for(int i=0;i<cells.length;i++){
    int n=shape.absolute(i,sx,sz);
    if(n>=ids.size())continue;
    String id=ids.get(n);
    if(id.equals("minecraft:air")||id.equals("minecraft:cave_air")||id.equals("minecraft:void_air"))continue;
    String props=n<states.length?states[n]:"";
    String key=props.isBlank()?id:id+"["+props.replace('&',',')+"]";
    int code=palette.computeIfAbsent(key,k->{
     BlockState state=V177SchematicStore.toState(k);
     return state.isAir()?0:Block.getId(state)+1;
    });
    if(code!=0){cells[i]=code;any=true;}
   }
   if(any)p.sections.put(section,new Section(shape.x(),shape.y(),shape.z(),
     shape.width(),shape.height(),shape.depth(),cells));
  }
  return p;
 }
 public static int localX(int dx,int dz,int sx,int sz,int rot){
  int px=rot>=4?sx-1-dx:dx;
  return switch(rot%4){case 1->sz-1-dz;case 2->sx-1-px;case 3->dz;default->px;};
 }
 public static int localZ(int dx,int dz,int sx,int sz,int rot){
  int px=rot>=4?sx-1-dx:dx;
  return switch(rot%4){case 1->px;case 2->sz-1-dz;case 3->sx-1-px;default->dz;};
 }
}
''',"utf8")

p=J/"client/V173WorldGhostRenderer.java"
s=p.read_text("utf8")
# Retire the entire sampled cache and loop. Other hologram/map/gadget paths remain untouched.
a=s.index(" // B392 persistent surface cache, invalidated by card+components.")
# The v27 gadget helper sits between the cache fields and blueprint().
# Preserve its complete method (Copy Paster and Exchanger share it).
b=s.index(" private static void xsxCopyPasterGhost(",a)
assert b<s.index(" private static void blueprint(",a)
s=s[:a]+r''' // V28: exact preview cache, independent of position and rotation.
 private static net.minecraft.world.item.ItemStack v28Source=net.minecraft.world.item.ItemStack.EMPTY;
 private static String v28InlineBlocks="",v28InlineStates="",v28InlineSize="";
 private static dev.obsidiannetwork.schematic.V27SchematicPreview.Preview v28Inline;
'''+s[b:]
a=s.index("  // B392_BLUEPRINT_CACHE:")
b=s.index("  // Cyan corner/edge markers",a)
s=s[:a]+r'''  var previewId=NetworkBlueprintItem.read(held,"xsxlabs_schem_id");
  dev.obsidiannetwork.schematic.V27SchematicPreview.Preview preview;
  if(!previewId.isBlank()){
   preview=dev.obsidiannetwork.schematic.V27SchematicPreview.cached(mc.level,previewId,sx,sy,sz);
  }else{
   if(v28Inline==null||!net.minecraft.world.item.ItemStack.isSameItemSameComponents(v28Source,held)){
    v28Source=held.copy();
    String raw=NetworkBlueprintItem.read(held,"xsxlabs_blocks");
    String props=NetworkBlueprintItem.read(held,"xsxlabs_states");
    String size=NetworkBlueprintItem.read(held,"xsxlabs_size");
    if(v28Inline==null||!raw.equals(v28InlineBlocks)||!props.equals(v28InlineStates)||!size.equals(v28InlineSize)){
     v28InlineBlocks=raw;v28InlineStates=props;v28InlineSize=size;
     v28Inline=dev.obsidiannetwork.schematic.V27SchematicPreview.inline(
       NetworkBlueprintItem.blocks(held),props.split(";",-1),sx,sy,sz);
    }
   }
   preview=v28Inline;
  }
'''+s[b:]
a=s.index("  int shown=0;",s.index("  // Cyan corner/edge markers",a))
b=s.index(" private static boolean ghostAir(",a)
s=s[:a]+r'''  if(preview==null)return; // waiting for first complete section from the server
  // V28_FULL_BLUEPRINT: no sampling, stride, buried-block filter or per-frame block cap.
  // Only unloaded world chunks or invalid world coordinates are skipped.
  BlockPos.MutableBlockPos at=new BlockPos.MutableBlockPos();
  for(var section:preview.sections()){
   int dx0=section.x(),dz0=section.z(),dx1=dx0+section.width()-1,dz1=dz0+section.depth()-1;
   int ax=x+dev.obsidiannetwork.schematic.V27SchematicPreview.localX(dx0,dz0,sx,sz,rot);
   int az=z+dev.obsidiannetwork.schematic.V27SchematicPreview.localZ(dx0,dz0,sx,sz,rot);
   int bx=x+dev.obsidiannetwork.schematic.V27SchematicPreview.localX(dx1,dz1,sx,sz,rot);
   int bz=z+dev.obsidiannetwork.schematic.V27SchematicPreview.localZ(dx1,dz1,sx,sz,rot);
   int minX=Math.min(ax,bx),maxX=Math.max(ax,bx),minZ=Math.min(az,bz),maxZ=Math.max(az,bz);
   int minY=y+section.y(),maxY=minY+section.height()-1;
   if(maxY<mc.level.getMinY()||minY>=mc.level.getMaxY())continue;
   // A transformed 16x16 footprint intersects at most four world chunks.
   boolean c00=mc.level.hasChunkAt(at.set(minX,minY,minZ));
   boolean c10=mc.level.hasChunkAt(at.set(maxX,minY,minZ));
   boolean c01=mc.level.hasChunkAt(at.set(minX,minY,maxZ));
   boolean c11=mc.level.hasChunkAt(at.set(maxX,minY,maxZ));
   if(!c00&&!c10&&!c01&&!c11)continue;
   boolean allLoaded=c00&&c10&&c01&&c11;
   int[] cells=section.cells();
   int sw=section.width(),sd=section.depth();
   for(int i=0;i<cells.length;i++){
    int code=cells[i];if(code==0)continue;
    int dx=dx0+i%sw,dz=dz0+(i/sw)%sd,dy=section.y()+i/(sw*sd);
    int wx=x+dev.obsidiannetwork.schematic.V27SchematicPreview.localX(dx,dz,sx,sz,rot);
    int wz=z+dev.obsidiannetwork.schematic.V27SchematicPreview.localZ(dx,dz,sx,sz,rot);
    at.set(wx,y+dy,wz);
    if(at.getY()<mc.level.getMinY()||at.getY()>=mc.level.getMaxY()||
       (!allLoaded&&!mc.level.hasChunkAt(at))||!mc.level.getWorldBorder().isWithinBounds(at))continue;
    BlockState state=preview.state(code,rot);
    if(state.isAir())continue;
    // Keep the obstruction cue from the existing printer preview.
    if(!mc.level.getBlockState(at).isAir())state=Blocks.RED_STAINED_GLASS.defaultBlockState();
    draw(mc,ev,cam,state,at.getX(),at.getY(),at.getZ(),1D);
   }
  }
 }
'''+s[b:]
# The former helper methods are no longer used by the Blueprint; leave them
# intact for compatibility with any other generated renderer code.
assert "V28_FULL_BLUEPRINT" in s and "private static void networkProjection(" in s
assert "xsxV27Preview" not in s and "MAX_GHOST_BLOCKS" not in s
assert s.count("private static void xsxCopyPasterGhost(")==1
assert s.count("xsxCopyPasterGhost(mc,ev,camera);")==1
p.write_text(s,"utf8")

# Remove the redundant randomized/rotating material particles. Only the
# persistent real 3-D renderer now owns the preview, even on dedicated servers.
p=J/"client/NetworkBlueprintPreviewClient.java"
s=p.read_text("utf8")
a=s.index(" @SubscribeEvent public static void tick(ClientTickEvent.Post event){")
s=s[:a]+r''' @SubscribeEvent public static void tick(ClientTickEvent.Post event){
  var mc=Minecraft.getInstance();
  if(mc.level==null||mc.player==null)
   dev.obsidiannetwork.schematic.V27SchematicPreview.clearClient();
 }
}
'''
p.write_text(s,"utf8")
print("V179_V28_BLUEPRINT_ALL_NON_AIR_SECTION_STREAM_NO_SAMPLING_SOURCE_PASS")
