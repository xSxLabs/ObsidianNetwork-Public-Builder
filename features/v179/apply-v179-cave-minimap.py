#!/usr/bin/env python3
"""Client-only altitude-sliced minimap for the Nether and optional other caves.
Preserve surface archive, claim tint, GPU raster and loaded-only policy.
"""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/client"
def once(p,old,new):
    s=p.read_text("utf8")
    assert s.count(old)==1,("CAVE_SOURCE_DRIFT",p.name,old,s.count(old))
    p.write_text(s.replace(old,new,1),"utf8")

# Persist the three-state mode in the existing client options, default AUTO.
claims=J/"V178ClaimsClient.java"
once(claims,'"minimap","terrain","claims",','"minimap","terrain","cave_mode","cave_auto","claims",')
s=claims.read_text("utf8")
m=re.search(r'OPTIONS\.put\(key,(!key\.equals\("coords"\)[^;]+)\);',s)
assert m, "CAVE_DEFAULT_OPTION_DRIFT"
s=s[:m.start(1)]+'!key.equals("cave_mode")&&'+s[m.start(1):]
claims.write_text(s,"utf8")
once(claims,"public static boolean option(String key){",
'''// Cave mode uses two persisted bits, written together in one atomic save.
  public static int caveMode(){
   loadOptions();
   if(OPTIONS.getOrDefault("cave_auto",true))return 2;
   return OPTIONS.getOrDefault("cave_mode",false)?1:0;
  }
  public static String caveModeLabel(){
   return switch(caveMode()){case 0->"OFF";case 1->"ON";default->"AUTO";};
  }
  public static void cycleCaveMode(){
   int next=(caveMode()+1)%3;
   OPTIONS.put("cave_auto",next==2);
   OPTIONS.put("cave_mode",next==1);
   saveOptions();
  }
  public static boolean option(String key){''')
once(claims,'"Karte lädt..."','"Loading map..."')
settings=J/"V178MapSettingsScreen.java"
once(settings,'{"minimap","terrain","player"},','{"minimap","terrain","player","cave_mode"},')
once(settings,'{"Show Minimap","Terrain","Player Marker"},','{"Show Minimap","Terrain","Player Marker","Cave Mode"},')
once(settings,"private void optionButton(int x,int y,int w,String key,String title){",
'''private void optionButton(int x,int y,int w,String key,String title){
  if("cave_mode".equals(key)){
   button(x,y,w,title+": "+V178ClaimsClient.caveModeLabel(),V178ClaimsClient::cycleCaveMode);
   return;
  }''')

r=J/"V178MiniRaster.java"
once(r,"private static boolean valid;","private static boolean valid;\n private static boolean v179Cave;")
once(r,"int requested=V178MiniPreferences.requestedCropPixels(),crop=requested,rev=V178TerrainMap.terrainRevision();",
'''boolean cave=V179CaveMap.active(world);
  if(cave!=v179Cave){valid=false;v179Cave=cave;}
  if(cave&&V179CaveMap.tick(world))valid=false;
  int requested=V178MiniPreferences.requestedCropPixels(),crop=requested,
      rev=cave?V179CaveMap.revision():V178TerrainMap.terrainRevision();''')
once(r,"available[zz*chunksX+xx]=V178TerrainMap.pixels(world,firstCX+xx,firstCZ+zz);",
'''available[zz*chunksX+xx]=cave?V179CaveMap.pixels(firstCX+xx,firstCZ+zz):
      V178TerrainMap.pixels(world,firstCX+xx,firstCZ+zz);''')
# V9: cave sampling must never drive zoom. Surface completeness policy remains
# unchanged; only unsampled cave columns use the neutral unknown color.
once(r,"crop=v22SafeCrop(x,z,requested,baseX,baseZ,baseStride,available);",
     "crop=cave?requested:v22SafeCrop(x,z,requested,baseX,baseZ,baseStride,available);")
once(r,"int color=tile[pixelRow+B1799_COLUMN_PIXEL[px]];",
     "int color=(cave&&(tile==null||tile.length!=256))?UNKNOWN:tile[pixelRow+B1799_COLUMN_PIXEL[px]];")
once(r,"return hasCompleteTerrain()?Math.min(requested,lastCrop):requested;",
     "return v179Cave?requested:(hasCompleteTerrain()?Math.min(requested,lastCrop):requested);")
# Keep surface-world identity initialization/flush on normal terrain ticks.
# When only HUD is open, cave mode replaces surface sampling rather than adding
# another sampler. Full-screen world/mining maps retain their surface behavior.
terrain=J/"V178TerrainMap.java"
once(terrain,"ensureWorld(world);",
'''ensureWorld(world);
   if(Minecraft.getInstance().screen==null&&V179CaveMap.active(world)
      &&V178ClaimsClient.option("minimap")&&V178ClaimsClient.option("terrain")){
    V178MiniRaster.tick(world);V178MapInfo.tick(world);return;
   }''')

p=J/"V179CaveMap.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.client;
import java.lang.ref.WeakReference;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.block.state.BlockState;

/** A local horizontal slice, not a surface heightmap or a server scan.
 * Each sample reads only loaded chunks at the player's altitude.
 * Cache and partially sampled tiles belong to one client world and Y slice.
 */
public final class V179CaveMap {
 private V179CaveMap(){}
 private static final int MAX_TILES=1764,MAX_COLUMNS=1024,MAX_PROBES=256;
 private static final long BUDGET_NS=1_200_000L;
 // Retain two actual height slices, never mix tiles from different Y or worlds.
 private static final class Layer extends LinkedHashMap<Long,int[]> {
  Layer(){super(128,.75f,true);}
  @Override protected boolean removeEldestEntry(Map.Entry<Long,int[]> e){return size()>MAX_TILES;}
 }
 private static final LinkedHashMap<Integer,Layer> LAYERS=new LinkedHashMap<>(4,.75f,true){
  @Override protected boolean removeEldestEntry(Map.Entry<Integer,Layer> e){return size()>2;}
 };
 private static Layer TILES=new Layer();
 private static WeakReference<ClientLevel> owner=new WeakReference<>(null);
 private static int slice=Integer.MIN_VALUE,revision,cursor,refresh,centerX,centerZ;
 private static int candidateY=Integer.MIN_VALUE,candidateTicks;
 private static long lastSampleTick=Long.MIN_VALUE;
 private static int pendingX,pendingZ,pendingColumn;
 private static int[] pending;
 private static final BlockPos.MutableBlockPos POS=new BlockPos.MutableBlockPos();
 // AUTO uses the existing client heightmap, with a single loaded-column
 // fallback for tree canopy. Ordinary roofs retain the fast heightmap path.
 private static WeakReference<ClientLevel> autoWorld=new WeakReference<>(null);
 private static int autoMode=-1,autoSamples;
 private static boolean autoActive,autoCandidate,autoInitialized;
 private static long autoLastTick=Long.MIN_VALUE;
 private static final BlockPos.MutableBlockPos ROOF_POS=new BlockPos.MutableBlockPos();
 private static final int[] LEAF_DX={1,-1,0,0},LEAF_DZ={0,0,1,-1};
 private static boolean nearLeaves(ClientLevel world,int x,int y,int z){
  for(int i=0;i<4;i++){
   int nx=x+LEAF_DX[i],nz=z+LEAF_DZ[i];
   if(world.hasChunk(nx>>4,nz>>4)&&world.getBlockState(ROOF_POS.set(nx,y,nz)).is(BlockTags.LEAVES))return true;
  }
  return false;
 }
 private static boolean roofCovered(ClientLevel world,BlockPos at,int eyeY){
  int x=at.getX(),z=at.getZ();
  int top=world.getHeight(Heightmap.Types.MOTION_BLOCKING,x,z)-1;
  if(top<eyeY)return false;
  BlockState highest=world.getBlockState(ROOF_POS.set(x,top,z));
  if(!highest.is(BlockTags.LEAVES)&&!highest.is(BlockTags.LOGS))return true;
  // Leaves and foliage-adjacent logs are not roofs. Keep checking beneath
  // a tree so an actual roof/cave below its canopy still activates AUTO.
  // At most one loaded column, bounded by the world's vertical extent.
  int lastLeafY=Integer.MAX_VALUE;
  for(int y=top;y>=Math.max(eyeY,world.getMinY());y--){
   BlockState block=world.getBlockState(ROOF_POS.set(x,y,z));
   if(block.isAir())continue;
   if(block.is(BlockTags.LEAVES)){lastLeafY=y;continue;}
   if(block.is(BlockTags.LOGS)&&((lastLeafY!=Integer.MAX_VALUE&&lastLeafY-y<=3)||nearLeaves(world,x,y,z)))continue;
   ROOF_POS.set(x,y,z);
   if(!block.getCollisionShape(world,ROOF_POS).isEmpty()||!block.getFluidState().isEmpty())return true;
  }
  return false;
 }
 public static boolean active(ClientLevel world){
  if(world==null)return false;
  int mode=V178ClaimsClient.caveMode();
  if(autoWorld.get()!=world||autoMode!=mode){
   autoWorld=new WeakReference<>(world);autoMode=mode;
   autoSamples=0;autoInitialized=false;autoActive=false;
   autoLastTick=Long.MIN_VALUE;
  }
  if(mode==0)return false;
  if(mode==1)return true;
  if(Level.NETHER.equals(world.dimension()))return true;
  var player=Minecraft.getInstance().player;
  if(player==null)return false;
  long now=world.getGameTime();
  if(autoLastTick!=Long.MIN_VALUE&&now>=autoLastTick&&now-autoLastTick<4)return autoActive;
  autoLastTick=now;
  BlockPos at=player.blockPosition();
  if(!world.hasChunk(at.getX()>>4,at.getZ()>>4))return autoActive;
  boolean covered=roofCovered(world,at,(int)Math.floor(player.getEyeY()));
  if(!autoInitialized){
   autoInitialized=true;autoActive=autoCandidate=covered;autoSamples=0;
  }else if(covered!=autoCandidate){
   autoCandidate=covered;autoSamples=1;
  }else if(autoSamples<3){
   autoSamples++;
  }
  if(autoSamples>=3)autoActive=autoCandidate;
  return autoActive;
 }
 public static int revision(){return revision;}
 private static long key(int x,int z){return ((long)x<<32)|(z&0xffffffffL);}
 public static int[] pixels(int x,int z){return TILES.get(key(x,z));}
 private static int shade(int c,int strength){
  return 0xff000000|(((c>>16&255)*strength/255)<<16)
       |(((c>>8&255)*strength/255)<<8)|((c&255)*strength/255);
 }
 private static int color(ClientLevel world,int x,int z){
  POS.set(x,slice,z);
  BlockState state=world.getBlockState(POS);
  if(!state.getFluidState().isEmpty()){
   int c=state.getMapColor(world,POS).col;
   return shade(c==0?0x985136:c,230);
  }
  // Solid walls dark; open passage is colored by the nearest real floor.
  if(!state.getCollisionShape(world,POS).isEmpty()){
   int c=state.getMapColor(world,POS).col;
   return shade(c==0?0x505058:c,76);
  }
  int bottom=Math.max(world.getMinY(),slice-5);
  for(int y=slice-1;y>=bottom;y--){
   POS.set(x,y,z);state=world.getBlockState(POS);
   if(!state.getFluidState().isEmpty()||!state.getCollisionShape(world,POS).isEmpty()){
    int c=state.getMapColor(world,POS).col;
    return shade(c==0?0x777780:c,Math.max(130,255-(slice-y-1)*25));
   }
  }
  return 0xff26303a; // actual empty space below the slice
 }
 // Center-out rings, same square traversal as the established surface map.
 private static long offset(int index){
  if(index==0)return 0L;
  int r=(int)((Math.sqrt(index)+1)/2),side=2*r,k=index-(side-1)*(side-1);
  int x,z;
  if(k<side){x=-r+k;z=-r;}
  else if(k<2*side){x=r;z=-r+k-side;}
  else if(k<3*side){x=r-(k-2*side);z=r;}
  else{x=-r;z=r-(k-3*side);}
  return key(x,z);
 }
 private static boolean start(ClientLevel w,int x,int z,boolean overwrite){
  if(!w.hasChunk(x,z)||(!overwrite&&TILES.containsKey(key(x,z))))return false;
  pending=new int[256];pendingX=x;pendingZ=z;pendingColumn=0;return true;
 }
 public static boolean tick(ClientLevel world){
  var player=Minecraft.getInstance().player;
  if(player==null)return false;
  int y=player.blockPosition().getY(),cx=player.blockPosition().getX()>>4,cz=player.blockPosition().getZ()>>4;
  boolean newWorld=owner.get()!=world;
  long tick=world.getGameTime();
  if(newWorld){
   LAYERS.clear();TILES=new Layer();pending=null;slice=Integer.MIN_VALUE;
   candidateY=Integer.MIN_VALUE;candidateTicks=0;lastSampleTick=Long.MIN_VALUE;
   owner=new WeakReference<>(world);
  }
  // Normal jumps are airborne for less than one second: retain the
  // last grounded slice instead of repeatedly rebuilding the map at the apex.
  if(!newWorld&&tick==lastSampleTick)return false;
  lastSampleTick=tick;
  if(candidateY!=y){candidateY=y;candidateTicks=1;}
  else candidateTicks=Math.min(12,candidateTicks+1);
  boolean grounded=player.onGround();
  boolean stableGround=grounded&&candidateTicks>=3;
  boolean stableAir=!grounded&&candidateTicks>=12;
  // Large real vertical travel (falling, flying, elevators) must still update.
  boolean largeTravel=slice!=Integer.MIN_VALUE&&Math.abs(y-slice)>=6;
  boolean changed=newWorld||slice==Integer.MIN_VALUE||
      (y!=slice&&(stableGround||stableAir||largeTravel));
  if(changed){
   slice=y;TILES=LAYERS.computeIfAbsent(y,k->new Layer());
   pending=null;cursor=refresh=0;revision++;
  }
  if(centerX!=cx||centerZ!=cz){
   cursor=0;centerX=cx;centerZ=cz;
   if(pending!=null&&(Math.abs(pendingX-cx)>1||Math.abs(pendingZ-cz)>1))pending=null;
  }
  int radius=Math.max(2,Math.min(20,(V178MiniPreferences.requestedCropPixels()+31)/32+2));
  int count=(radius*2+1)*(radius*2+1),probes=0,columns=0;
  long start=System.nanoTime();
  while(columns<MAX_COLUMNS&&probes<MAX_PROBES&&System.nanoTime()-start<BUDGET_NS){
   if(pending==null){
    // Prioritize the current chunk before any background refresh.
    boolean started=false;
    if(!TILES.containsKey(key(cx,cz)))started=start(world,cx,cz,false);
    if(!started&&columns==0&&(tick&3L)==0L){
     // Alternate nearby edits with a full visible-area refresh.
     int index=(refresh&1)==0?(refresh>>>1)%25:(refresh>>>1)%count;
     refresh=(refresh+1)%(count*50);
     long o=offset(index);
     int rx=cx+(int)(o>>32),rz=cz+(int)o;
     if(TILES.containsKey(key(rx,rz)))started=start(world,rx,rz,true);
    }
    while(!started&&probes<MAX_PROBES&&System.nanoTime()-start<BUDGET_NS){
     long o=offset(cursor);cursor=(cursor+1)%count;probes++;
     started=start(world,cx+(int)(o>>32),cz+(int)o,false);
    }
    if(!started)break;
   }
   if(!world.hasChunk(pendingX,pendingZ)){pending=null;probes++;continue;}
   int i=pendingColumn;
   pending[i]=color(world,(pendingX<<4)+(i&15),(pendingZ<<4)+(i>>4));
   pendingColumn++;columns++;
   if(pendingColumn==256){
    int[] old=TILES.put(key(pendingX,pendingZ),pending);
    if(!Arrays.equals(old,pending))revision++;
    pending=null;
   }
  }
  return changed;
 }
}
''',"utf8")
assert p.read_text("utf8").count('world.getHeight(')==1
assert 'Heightmap.Types.MOTION_BLOCKING' in p.read_text("utf8")
assert 'mode==0)return false' in p.read_text("utf8")
assert 'world.hasChunk(' in p.read_text("utf8")
print("V179_CAVE_MINIMAP_NETHER_AUTO_ALTITUDE_SLICE_BOUNDED_CLIENT_PASS")


# V179 player markers: nearby vanilla interpolation plus a throttled
# same-dimension position snapshot for players outside entity tracking.
once(claims,"V178MapMarkers.player(g,px,py,mc.player.getYRot());",
'''V179MiniPlayerHeads.draw(g,mc,px,py,7*step);
     V178MapMarkers.player(g,px,py,mc.player.getYRot());''')
p=J/"V179MiniPlayerHeads.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.claims.V179PlayerPositions;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.PlayerFaceExtractor;
import net.minecraft.client.multiplayer.ClientLevel;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V179MiniPlayerHeads {
 private V179MiniPlayerHeads(){}
 private static java.lang.ref.WeakReference<ClientLevel> markerWorld=new java.lang.ref.WeakReference<>(null);
 private static V179PlayerPositions snapshot;
 private static long received=Long.MIN_VALUE,nextRequest=Long.MIN_VALUE;
 @SubscribeEvent public static void payload(RegisterClientPayloadHandlersEvent event){
  event.register(V179PlayerPositions.TYPE,(message,context)->{
   var mc=Minecraft.getInstance();
   if(mc.level!=null&&markerWorld.get()==mc.level&&
      message.dimension().equals(mc.level.dimension().identifier().toString())){
    snapshot=message;received=mc.level.getGameTime();
   }
  });
 }
 @SubscribeEvent public static void tick(ClientTickEvent.Post event){
  var mc=Minecraft.getInstance();
  if(markerWorld.get()!=mc.level||mc.player==null){
   markerWorld=new java.lang.ref.WeakReference<>(mc.level);snapshot=null;received=nextRequest=Long.MIN_VALUE;
  }
  if(mc.level==null||mc.player==null||mc.screen!=null||
      !V178ClaimsClient.option("minimap")||!V178ClaimsClient.option("player"))return;
  long now=mc.level.getGameTime();
  if(nextRequest!=Long.MIN_VALUE&&now>=nextRequest-20&&now<nextRequest)return;
  nextRequest=now+20;
  ClientPacketDistributor.sendToServer(new V179PlayerPositions.Request());
 }
 // Project onto the selected map perimeter without changing the bearing.
 static double edgeFactor(double dx,double dz,int radius,boolean circle){
  double extent=circle?Math.hypot(dx,dz):Math.max(Math.abs(dx),Math.abs(dz));
  return extent>radius?radius/extent:1.0;
 }
 private static void face(GuiGraphicsExtractor g,net.minecraft.world.entity.player.PlayerSkin skin,
       int cx,int cy,double dx,double dz,int radius,boolean circle){
  double factor=edgeFactor(dx,dz,radius,circle);
  int px=cx+(int)Math.round(dx*factor),py=cy+(int)Math.round(dz*factor);
  boolean edge=factor<1.0;
  if(edge){
   g.fill(px-3,py-3,px+4,py+4,0x99111923);
   PlayerFaceExtractor.extractRenderState(g,skin,px-2,py-2,5);
   // Mute edge icons rather than altering the vanilla skin texture.
   g.fill(px-2,py-2,px+3,py+3,0x440f1720);
  }else{
   g.fill(px-4,py-4,px+4,py+4,0xff111923);
   PlayerFaceExtractor.extractRenderState(g,skin,px-3,py-3,6);
  }
 }
 public static void draw(GuiGraphicsExtractor g,Minecraft mc,int cx,int cy,int size){
  if(mc.level==null||mc.player==null||size<12)return;
  float partial=mc.getDeltaTracker().getGameTimeDeltaPartialTick(false);
  double x=mc.player.xo+(mc.player.getX()-mc.player.xo)*partial;
  double z=mc.player.zo+(mc.player.getZ()-mc.player.zo)*partial;
  double scale=(double)size/Math.max(1,V178MiniPreferences.cropPixels());
  int radius=size/2-5;
  boolean circle=V178MiniPreferences.circle();
  long now=mc.level.getGameTime();
  if(markerWorld.get()==mc.level&&snapshot!=null&&now>=received&&now-received<=60){
   for(var marker:snapshot.players()){
    if(marker.id().equals(mc.player.getUUID())||mc.level.getPlayerByUUID(marker.id())!=null)continue;
    var info=mc.player.connection.getPlayerInfo(marker.id());
    // No identity or skin lookup outside the server's visible player list.
    if(info==null)continue;
    face(g,info.getSkin(),cx,cy,(marker.x()-x)*scale,(marker.z()-z)*scale,radius,circle);
   }
  }
  for(var other:mc.level.players()){
   if(other==mc.player||!other.isAlive()||other.isSpectator()||other.isInvisibleTo(mc.player))continue;
   double dx=(other.xo+(other.getX()-other.xo)*partial-x)*scale;
   double dz=(other.zo+(other.getZ()-other.zo)*partial-z)*scale;
   face(g,other.getSkin(),cx,cy,dx,dz,radius,circle);
  }
 }
}
''',"utf8")
# Protocol lives on the common side; only the client marker class imports GUI.
p=J.parent/"claims/V179PlayerPositions.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.claims;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.WeakHashMap;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
@EventBusSubscriber(modid="obsidiannetwork")
public record V179PlayerPositions(String dimension,List<Marker> players) implements CustomPacketPayload {
 private static final int MAX_PLAYERS=128;
 private static final WeakHashMap<ServerPlayer,Long> LAST=new WeakHashMap<>();
 public record Marker(UUID id,int x,int z){}
 public record Request() implements CustomPacketPayload {
  public static final Type<Request> TYPE=new Type<>(Identifier.fromNamespaceAndPath("obsidiannetwork","v179_player_positions_request"));
  public static final StreamCodec<RegistryFriendlyByteBuf,Request> CODEC=StreamCodec.of((b,p)->{},b->new Request());
  @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 }
 public static final Type<V179PlayerPositions> TYPE=new Type<>(Identifier.fromNamespaceAndPath("obsidiannetwork","v179_player_positions"));
 public static final StreamCodec<RegistryFriendlyByteBuf,V179PlayerPositions> CODEC=StreamCodec.of((b,p)->{
  b.writeUtf(p.dimension,150);b.writeVarInt(p.players.size());
  for(var m:p.players){b.writeUUID(m.id);b.writeInt(m.x);b.writeInt(m.z);}
 },b->{
  String dim=b.readUtf(150);int n=b.readVarInt();
  if(n<0||n>MAX_PLAYERS)throw new IllegalArgumentException("invalid minimap player count");
  var markers=new ArrayList<Marker>(n);
  for(int i=0;i<n;i++)markers.add(new Marker(b.readUUID(),b.readInt(),b.readInt()));
  return new V179PlayerPositions(dim,List.copyOf(markers));
 });
 @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 @SubscribeEvent public static void register(RegisterPayloadHandlersEvent event){
  var registrar=event.registrar("1");
  registrar.playToClient(TYPE,CODEC);
  registrar.playToServer(Request.TYPE,Request.CODEC,(request,context)->{
   if(context.player() instanceof ServerPlayer player)send(player);
  });
 }
 private static void send(ServerPlayer player){
  long now=player.level().getServer().getTickCount();
  Long last=LAST.get(player);
  if(last!=null&&now>=last&&now-last<20)return;
  LAST.put(player,now);
  var markers=new ArrayList<Marker>();
  for(var other:player.level().players()){
   if(other==player||!other.isAlive()||other.isSpectator()||other.isInvisibleTo(player))continue;
   // Four-block quantization is sufficient for distant directional markers.
   markers.add(new Marker(other.getUUID(),(other.blockPosition().getX()>>2)*4+2,
       (other.blockPosition().getZ()>>2)*4+2));
   if(markers.size()>=MAX_PLAYERS)break;
  }
  PacketDistributor.sendToPlayer(player,new V179PlayerPositions(
      player.level().dimension().identifier().toString(),List.copyOf(markers)));
 }
}
''',"utf8")
assert "V179MiniPlayerHeads.draw(g,mc,px,py,7*step);" in claims.read_text("utf8")
print("V179_MINIMAP_PLAYER_HEADS_EDGE_AND_BOUNDED_SNAPSHOT_SOURCE_PASS")

# V179 mob heads: cached type classification at the existing sample frequency,
# single static atlas, no live model rendering or additional entity scans.
mob=J/"V178MapMobCache.java"
once(mob,"private record Mark(int x,int z,boolean hostile){}",
     "private record Mark(int x,int z,boolean hostile,int head){}")
once(mob,"out.add(new Mark(e.blockPosition().getX(),e.blockPosition().getZ(),hostile));",
     "out.add(new Mark(e.blockPosition().getX(),e.blockPosition().getZ(),hostile,V179MobHeads.icon(e.getType(),hostile)));")
ms=mob.read_text("utf8")
begin=ms.index("public static void drawMini(")
end=ms.index("public static void drawWorld(",begin)
mini=ms[begin:end]
mini,n=re.subn(r'g\.fill\(x,y,x\+2,y\+2,m\.hostile\(\)\?0xfff76368:0xffd3e6a3\);',
'''if(x<left+4||y<top+4||x>=left+7*step-4||y>=top+7*step-4)continue;
   if(V178MiniPreferences.circle()){
    int mx=x-left-7*step/2,my=y-top-7*step/2,radius=7*step/2-5;
    if(mx*mx+my*my>radius*radius)continue;
   }
   V179MobHeads.draw(g,x,y,m.head(),m.hostile());''',mini)
assert n==1,("V179_MOB_MINI_DRAW_DRIFT",n)
mob.write_text(ms[:begin]+mini+ms[end:],"utf8")
from PIL import Image
heads=[["hostile",["87964a","48552d","f44f4f"],[".bbbbbb.","baaaaaab","baaaaaab","bccaaccb","baaaaaab","baabbbab","baaaaaab",".bbbbbb."]],["passive",["bba98c","6c5740","292322"],[".bbbbbb.","baaaaaab","baaaaaab","bacaacab","baaaaaab","baabbaab","baaaaaab",".bbbbbb."]],["zombie",["559b49","315c30","263424"],[".bbbbbb.","baaaaaab","baaaaaab","bccaaccb","baaaaaab","baccccab","baaaaaab",".bbbbbb."]],["skeleton",["d4d1c1","85847d","302f32"],[".bbbbbb.","baaaaaab","baaaaaab","bccaaccb","baaaaaab","bcbabacb","baaaaaab",".bbbbbb."]],["creeper",["65bb42","357832","16281b"],[".bbbbbb.","baaaaaab","baaaaaab","bccaaccb","baaccaab","baccccab","baccccab",".bbbbbb."]],["spider",["55464b","292328","e95555"],["bb....bb","baaaaaab","baaaaaab","bccccccb","baaaaaab","baaccaab","baaaaaab","........"]],["enderman",["29232c","100d14","dc82ff"],[".bbbbbb.","baaaaaab","baaaaaab","bccaaccb","baaaaaab","baaaaaab","baaaaaab",".bbbbbb."]],["pig",["e7a0a2","b66e7b","513b43"],["bb....bb","baaaaaab","baaaaaab","bacaacab","baaaaaab","babccbab","baaaaaab",".bbbbbb."]],["cow",["98684d","4c372f","e9d7b3"],["bb....bb","baaaaaab","baaaaaab","bcaacacb","baaaaaab","bccccccb","baaaaaab",".bbbbbb."]],["sheep",["eee9df","b7b4af","695650"],[".bbbbbb.","baaaaaab","baaaaaab","bacaccab","baaaaaab","baccccab","baaaaaab",".bbbbbb."]],["chicken",["f3f1e8","b8b5b1","d49a3a"],[".bbbbbb.","baaaaaab","baaaaaab","bbaaaabb","baaaaaab","baccccab","baaaaaab",".bbbbbb."]],["villager",["c9a27b","805d44","3f5437"],[".bbbbbb.","baaaaaab","baaaaaab","bccaaccb","baaaaaab","baabbaab","baaaaaab",".bbbbbb."]],["wolf",["c5c6c6","787e83","34353a"],["bb....bb","baaaaaab","baaaaaab","bacaacab","baaaaaab","baccccab","baaaaaab",".bbbbbb."]],["cat",["d7a568","8b5c38","46735b"],["bb....bb","baaaaaab","baaaaaab","bccaaccb","baaaaaab","baabbaab","baaaaaab",".bbbbbb."]],["slime",["83cb64","4b8737","274b24"],[".bbbbbb.","baaaaaab","baaaaaab","bccaaccb","baaaaaab","baaccaab","baaaaaab",".bbbbbb."]],["blaze",["f9cb55","b7771d","713d14"],[".bbbbbb.","baaaaaab","baaaaaab","bccaaccb","baaaaaab","baaccaab","baaaaaab",".bbbbbb."]],["ghast",["e9e6e7","b2adb2","a33442"],[".bbbbbb.","baaaaaab","baaaaaab","bccaaccb","baaaaaab","baaccaab","baaaaaab",".bbbbbb."]],["witch",["b1a087","625746","516a3e"],["...bb...","..bbbb..","bbbbbbbb","bccaaccb","baaaaaab","baabbaab","baaaaaab",".bbbbbb."]],["guardian",["7eada5","497b77","e3ac54"],[".bbbbbb.","baaaaaab","baaaaaab","baaccaab","baaaaaab","baccccab","baaaaaab",".bbbbbb."]],["rabbit",["b89672","75583f","47352e"],[".bb..bb.",".ab..ab.","baaaaaab","bacaacab","baaaaaab","baabbaab","baaaaaab",".bbbbbb."]],["horse",["ac805b","684b37","382c24"],["bb....bb","baaaaaab","baaaaaab","bacaacab","baaaaaab","baccccab","baaaaaab",".bbbbbb."]],["bear",["ece8df","aba8a1","3e3937"],["bb....bb","baaaaaab","baaaaaab","bacaacab","baaaaaab","baccccab","baaaaaab",".bbbbbb."]],["fox",["e98c41","a14d24","4a352c"],["bb....bb","baaaaaab","baaaaaab","bacaacab","baaaaaab","baabbaab","baaaaaab",".bbbbbb."]],["bee",["f5cd4d","886120","322b26"],[".bbbbbb.","baaaaaab","baaaaaab","bccaaccb","baaaaaab","baaccaab","baaaaaab",".bbbbbb."]],["fish",["69b5ac","356b72","e6bd6c"],[".bbbbbb.","baaaaaab","baaaaaab","bacaacab","baaaaaab","baabbaab","baaaaaab",".bbbbbb."]],["golem",["b8b7a0","737562","9d5045"],[".bbbbbb.","baaaaaab","baaaaaab","bccaaccb","baaaaaab","baabbaab","baaaaaab",".bbbbbb."]]]
atlas=Image.new("RGBA",(128,16),(0,0,0,0))
for i,(name,colors,rows) in enumerate(heads):
 assert len(rows)==8 and all(len(row)==8 and set(row)<=set(".abc") for row in rows),(name,rows)
 palette={key:tuple(bytes.fromhex(c))+(255,) for key,c in zip("abc",colors)}
 for y,row in enumerate(rows):
  for x,c in enumerate(row):
   if c!=".":atlas.putpixel(((i%16)*8+x,(i//16)*8+y),palette[c])
tex=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork/textures/gui/minimap_mob_heads.png"
tex.parent.mkdir(parents=True,exist_ok=True);atlas.save(tex,optimize=True)
p=J/"V179MobHeads.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.client;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntityType;
public final class V179MobHeads {
 private V179MobHeads(){}
 private static final Identifier ATLAS=Identifier.fromNamespaceAndPath("obsidiannetwork","textures/gui/minimap_mob_heads.png");
 public static int icon(EntityType<?> type,boolean hostile){
  var id=BuiltInRegistries.ENTITY_TYPE.getKey(type);
  if(!"minecraft".equals(id.getNamespace()))return hostile?0:1;
  return switch(id.getPath()){
   case "zombie","husk","drowned","zombie_villager","zombified_piglin"->2;
   case "skeleton","stray","wither_skeleton","bogged","parched"->3;
   case "creeper"->4;
   case "spider","cave_spider"->5;
   case "enderman"->6;
   case "pig","piglin","piglin_brute","hoglin","zoglin"->7;
   case "cow","mooshroom"->8;
   case "sheep"->9;
   case "chicken"->10;
   case "villager","wandering_trader","pillager","vindicator","evoker","illusioner"->11;
   case "wolf"->12;
   case "cat","ocelot"->13;
   case "slime","magma_cube"->14;
   case "blaze","breeze"->15;
   case "ghast","happy_ghast"->16;
   case "witch"->17;
   case "guardian","elder_guardian"->18;
   case "rabbit"->19;
   case "horse","donkey","mule","skeleton_horse","zombie_horse","camel","llama","trader_llama"->20;
   case "polar_bear","panda"->21;
   case "fox"->22;
   case "bee"->23;
   case "cod","salmon","pufferfish","tropical_fish","tadpole","axolotl","dolphin","squid","glow_squid"->24;
   case "iron_golem","snow_golem"->25;
   default->hostile?0:1;
  };
 }
 public static void draw(GuiGraphicsExtractor g,int x,int y,int head,boolean hostile){
  g.fill(x-4,y-4,x+4,y+4,hostile?0xb070292c:0xb0131920);
  g.blit(RenderPipelines.GUI_TEXTURED,ATLAS,x-3,y-3,(float)((head%16)*8),(float)((head/16)*8),6,6,8,8,128,16);
 }
}
''',"utf8")
print("V179_CACHED_MOB_HEAD_ATLAS_MINIMAP_PASS")
