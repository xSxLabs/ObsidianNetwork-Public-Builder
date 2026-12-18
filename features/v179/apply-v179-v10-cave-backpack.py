#!/usr/bin/env python3
"""v1.7.9 v10: bounded adjacent cave slices and real-cell backpack toss."""
import os
from pathlib import Path

root=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
cave=root/"client/V179CaveMap.java"
menu=root/"backpack/V176BackpackMenu.java"
screen=root/"client/V176BackpackScreen.java"
c=cave.read_text("utf8")
m=menu.read_text("utf8")
s=screen.read_text("utf8")
def once(src,old,new):
    assert src.count(old)==1,("V179_V10_SOURCE_DRIFT",old[:160],src.count(old))
    return src.replace(old,new,1)

c=once(c,"// Retain two actual height slices, never mix tiles from different Y or worlds.",
"""// Nine height slices, with independent cursors and pending tiles.""")
c=once(c,"  Layer(){super(128,.75f,true);}",
"""  int cursor,refresh,centerX=Integer.MIN_VALUE,centerZ;
  int pendingX,pendingZ,pendingColumn;
  int[] pending;
  long lastRefresh=Long.MIN_VALUE;
  Layer(){super(128,.75f,true);}""")
c=once(c,"new LinkedHashMap<>(4,.75f,true){","new LinkedHashMap<>(12,.75f,true){")
c=once(c,"return size()>2;","return size()>9;")
c=once(c,"private static int slice=Integer.MIN_VALUE,revision,cursor,refresh,centerX,centerZ;",
"""private static int slice=Integer.MIN_VALUE,revision,prefetchPhase,switchWait;
 private static int travelDirection=-1;
 private static int observedY=Integer.MIN_VALUE;
 // Always service both immediate neighbors; favor descent even while idle.
 private static final int[] PREFETCH_DOWN={-1,1,-1,-2,1,-3,2,-4,-1,1,-2,3,-3,2,-4,4};
 private static final int[] PREFETCH_UP={1,-1,1,2,-1,-2,3,-3,1,-1,2,-2,4,-4,3,-3};""")
c=once(c," private static int pendingX,pendingZ,pendingColumn;\n private static int[] pending;\n","")
c=once(c,"private static int color(ClientLevel world,int x,int z){","private static int color(ClientLevel world,int x,int z,int sampleY){")
a=c.index("private static int color(")
b=c.index("// Center-out rings",a)
assert c[a:b].count("slice")==5
c=c[:a]+c[a:b].replace("slice","sampleY")+c[b:]
a=c.index(" private static boolean start(ClientLevel w,")
assert c.count(" public static boolean tick(ClientLevel world){")==1 and c.rstrip().endswith("}")
c=c[:a]+r''' private static boolean start(ClientLevel w,Layer layer,int x,int z,boolean overwrite){
  if(!w.hasChunk(x,z)||(!overwrite&&layer.containsKey(key(x,z))))return false;
  layer.pending=new int[256];layer.pendingX=x;layer.pendingZ=z;layer.pendingColumn=0;return true;
 }
 private static Layer layerAt(int y){return LAYERS.computeIfAbsent(y,k->new Layer());}
 private static boolean visibleReady(Layer layer,int x,int z,int crop){
  int left=x-crop/2,top=z-crop/2;
  for(int cz=top>>4;cz<=((top+crop-1)>>4);cz++)
   for(int cx=left>>4;cx<=((left+crop-1)>>4);cx++)
    if(!layer.containsKey(key(cx,cz)))return false;
  return true;
 }
 // Never read live ClientLevel from a worker. Active and background
 // layers share the original 1.2ms target; background cannot dirty the GPU raster.
 private static void sample(ClientLevel world,Layer layer,int y,int cx,int cz,int count,
                            long tick,long deadline,int maxColumns,int maxProbes,boolean active){
  if(layer.centerX!=cx||layer.centerZ!=cz){
   layer.cursor=0;layer.centerX=cx;layer.centerZ=cz;
   if(layer.pending!=null&&(Math.abs(layer.pendingX-cx)>1||Math.abs(layer.pendingZ-cz)>1))
    layer.pending=null;
  }
  int probes=0,columns=0;
  while(columns<maxColumns&&probes<maxProbes&&System.nanoTime()<deadline){
   if(layer.pending==null){
    boolean started=false;
    if(!layer.containsKey(key(cx,cz)))started=start(world,layer,cx,cz,false);
    long cadence=active?4L:24L;
    if(!started&&columns==0&&(layer.lastRefresh==Long.MIN_VALUE
       ||tick<layer.lastRefresh||tick-layer.lastRefresh>=cadence)){
     layer.lastRefresh=tick;
     int index=(layer.refresh&1)==0?(layer.refresh>>>1)%25:(layer.refresh>>>1)%count;
     layer.refresh=(layer.refresh+1)%(count*50);
     long o=offset(index);
     int rx=cx+(int)(o>>32),rz=cz+(int)o;
     if(layer.containsKey(key(rx,rz)))started=start(world,layer,rx,rz,true);
    }
    while(!started&&probes<maxProbes&&System.nanoTime()<deadline){
     long o=offset(layer.cursor);layer.cursor=(layer.cursor+1)%count;probes++;
     started=start(world,layer,cx+(int)(o>>32),cz+(int)o,false);
    }
    if(!started)break;
   }
   if(!world.hasChunk(layer.pendingX,layer.pendingZ)){layer.pending=null;probes++;continue;}
   int i=layer.pendingColumn;
   layer.pending[i]=color(world,(layer.pendingX<<4)+(i&15),(layer.pendingZ<<4)+(i>>4),y);
   layer.pendingColumn++;columns++;
   if(layer.pendingColumn==256){
    int[] old=layer.put(key(layer.pendingX,layer.pendingZ),layer.pending);
    if(active&&!Arrays.equals(old,layer.pending))revision++;
    layer.pending=null;
   }
  }
 }
 public static boolean tick(ClientLevel world){
  var player=Minecraft.getInstance().player;
  if(player==null)return false;
  int y=player.blockPosition().getY(),cx=player.blockPosition().getX()>>4,cz=player.blockPosition().getZ()>>4;
  boolean newWorld=owner.get()!=world;
  long tick=world.getGameTime();
  if(newWorld){
   LAYERS.clear();TILES=new Layer();slice=Integer.MIN_VALUE;
   candidateY=Integer.MIN_VALUE;candidateTicks=0;lastSampleTick=Long.MIN_VALUE;
   prefetchPhase=switchWait=0;travelDirection=-1;observedY=Integer.MIN_VALUE;owner=new WeakReference<>(world);
  }
  if(!newWorld&&tick==lastSampleTick)return false;
  lastSampleTick=tick;
  if(candidateY!=y){candidateY=y;candidateTicks=1;}
  else candidateTicks=Math.min(12,candidateTicks+1);
  boolean grounded=player.onGround();
  boolean stableGround=grounded&&candidateTicks>=3;
  boolean stableAir=!grounded&&candidateTicks>=12;
  boolean largeTravel=slice!=Integer.MIN_VALUE&&Math.abs(y-slice)>=6;
  boolean changed=newWorld||slice==Integer.MIN_VALUE||
      (y!=slice&&(stableGround||stableAir||largeTravel));
  // Do not let a normal jump change descent prediction. Descending or
  // climbing grounded steps update the direction; idle starts with down.
  if(observedY!=Integer.MIN_VALUE&&y!=observedY&&(grounded||y<observedY||largeTravel))
   travelDirection=y>observedY?1:-1;
  observedY=y;
  int radius=Math.max(2,Math.min(20,(V178MiniPreferences.requestedCropPixels()+31)/32+2));
  int count=(radius*2+1)*(radius*2+1);
  long begin=System.nanoTime(),deadline=begin+BUDGET_NS;
  // Reserve more of the existing budget for nearby layers when the
  // visible active crop is already available. Never increase total work.
  long activeDeadline=begin+(visibleReady(TILES,player.blockPosition().getX(),
        player.blockPosition().getZ(),V178MiniPreferences.requestedCropPixels())?400_000L:750_000L);
  if(slice!=Integer.MIN_VALUE)LAYERS.get(slice);
  if(changed){
   Layer next=layerAt(y);
   // A cold target may keep the previous raster for at most three ticks,
   // then switch even if the loaded terrain is not complete.
   if(!newWorld&&slice!=Integer.MIN_VALUE&&!next.containsKey(key(cx,cz))
      &&world.hasChunk(cx,cz)&&switchWait<3){
    sample(world,next,y,cx,cz,count,tick,deadline,MAX_COLUMNS,MAX_PROBES,false);
    if(!next.containsKey(key(cx,cz))){switchWait++;return false;}
    slice=y;TILES=next;switchWait=0;revision++;return true;
   }
   slice=y;TILES=next;switchWait=0;revision++;
   // A shaft may have just been excavated since the prefetched sample.
   TILES.lastRefresh=Long.MIN_VALUE;TILES.refresh=0;
  }else switchWait=0;
  sample(world,TILES,slice,cx,cz,count,tick,activeDeadline,512,128,true);
  // Prefetch the current player's next levels in BOTH directions, even
  // when stationary. Start at the closest missing tiles, especially below.
  int phase=prefetchPhase++&15;
  int offset=(travelDirection<0?PREFETCH_DOWN:PREFETCH_UP)[phase];
  int nextY=slice+offset;
  if(nextY>=world.getMinY()&&nextY<world.getMinY()+world.getHeight()&&System.nanoTime()<deadline){
   Layer next=layerAt(nextY);
   sample(world,next,nextY,cx,cz,count,tick,deadline,512,128,false);
  }
  return changed;
 }
}
'''
# Missing tiles on a cold vertical transition may temporarily reuse actual
# same-world cached terrain from the nearest adjacent layer (max 2 blocks).
# Never discard the user's crop/zoom or pull surface terrain into cave mode.
c=once(c,"public static int[] pixels(int x,int z){return TILES.get(key(x,z));}",
r'''public static int[] pixels(int x,int z){
  long k=key(x,z);
  int[] current=TILES.get(k);
  if(current!=null)return current;
  int distance=3;int[] fallback=null;
  for(var entry:LAYERS.entrySet()){
   int d=Math.abs(entry.getKey()-slice);
   if(d==0||d>=distance)continue;
   int[] tile=entry.getValue().get(k);
   if(tile!=null){distance=d;fallback=tile;}
  }
  return fallback;
 }''')
# Server validates the virtual list slot and commits to the real cells first.
anchor="   if(type==ContainerInput.QUICK_MOVE){shiftWithdraw(server,slotId);return;}"
m=once(m,anchor,'''   if(type==ContainerInput.THROW){
    if((button!=0&&button!=1)||server.isSpectator()||server.containerMenu!=this
        ||!getCarried().isEmpty())return;
    var entry=storage.viewed(slotId);
    if(entry==null)return;
    var codec=new dev.obsidiannetwork.platform.MinecraftItemStackCodec(server.level().registryAccess());
    ItemStack output=codec.recreate(entry.descriptor(),1);
    int wanted=(int)Math.min(entry.count(),button==0?1:output.getMaxStackSize());
    if(output.isEmpty()||wanted<=0)return;
    ItemStack candidate=storage.source.current().copy();
    var transfer=V176BackpackCells.extract(server.level(),candidate,entry.descriptor(),wanted);
    long removed=transfer.accepted();
    if(removed<=0||removed>wanted||!storage.source.save(candidate))return;
    output.setCount((int)removed);
    server.drop(output,false);
    // Keep the frozen descriptor positions but reflect this committed withdrawal.
    if(storage.xsxShiftLayoutFrozen){
     int position=storage.page*9+slotId-4;
     var frozen=new java.util.ArrayList<>(storage.xsxShiftEntries);
     if(position>=0&&position<frozen.size()){
      long remaining=entry.count()-removed;
      // Entry enforces positive counts. A tombstone hides the exhausted
      // preview without shifting any still-visited descriptor positions.
      if(remaining<=0||removed<wanted)storage.xsxDropEmpty.add(position);
      else{
       frozen.set(position,new V176BackpackCells.Entry(entry.descriptor(),remaining));
       storage.xsxShiftEntries=java.util.List.copyOf(frozen);
      }
     }
    }
    broadcastChanges();
    return;
   }
'''+anchor)
m=once(m,"private boolean xsxShiftLayoutFrozen=false;",
"""private boolean xsxShiftLayoutFrozen=false;
   private final java.util.Set<Integer> xsxDropEmpty=new java.util.HashSet<>();""")
m=once(m,"if(freeze&&!xsxShiftLayoutFrozen){",
"""if(freeze!=xsxShiftLayoutFrozen)xsxDropEmpty.clear();
    if(freeze&&!xsxShiftLayoutFrozen){""")
m=once(m,"int position=page*9+slot-4;",
"""int position=page*9+slot-4;
   if(xsxShiftLayoutFrozen&&xsxDropEmpty.contains(position))return null;""")
# Native THROW packets; the existing Shift snapshot also keeps Ctrl+Drop
# list positions stable. No per-frame packets or client-owned real items.
assert s.count("xsxSyncShiftLayout(event.hasShiftDown());")>=2
s=s.replace("xsxSyncShiftLayout(event.hasShiftDown());",
            "xsxSyncShiftLayout(event.hasShiftDown()||xsxDropHeld);")
a=s.index(" @Override public boolean keyPressed(net.minecraft.client.input.KeyEvent event){")
# End at the actual keyReleased method, NOT at button(): v177 inserts
# its search queue fields and methods between keyReleased and button.
release=s.index(" @Override public boolean keyReleased(net.minecraft.client.input.KeyEvent event){",a)
end=s.index("  return super.keyReleased(event);",release)
b=s.index("\n }",end)+len("\n }")
assert s[a:b].count("keyReleased(")==2 and "super.keyPressed(event)" in s[a:b]
assert "private void xsxQueueSearch(String value)" in s[b:]
assert "private void xsxFlushSearch()" in s[b:]
s=s[:a]+r''' private boolean xsxDropHeld=false;
 private int xsxDropKey=-1;
 private final java.util.Set<Integer> xsxDropVisited=new java.util.HashSet<>();
 private int xsxHoveredListSlot(){
  var slot=getHoveredSlot();
  int id=slot==null?-1:menu.slots.indexOf(slot);
  return id>=4&&id<49?id:-1;
 }
 private void xsxDropAt(int id,boolean whole){
  if(filterEditor||id<4||id>=49||!menu.getCarried().isEmpty()
     ||menu.getSlot(id).getItem().isEmpty())return;
  var mc=net.minecraft.client.Minecraft.getInstance();
  if(mc.screen!=this||mc.gameMode==null||mc.player==null||mc.player.containerMenu!=menu)return;
  if(whole&&!xsxDropVisited.add(id))return;
  mc.gameMode.handleContainerInput(menu.containerId,id,whole?1:0,
      net.minecraft.world.inventory.ContainerInput.THROW,mc.player);
 }
 private boolean xsxPhysicalKey(int key){
  long window=org.lwjgl.glfw.GLFW.glfwGetCurrentContext();
  return window!=0&&key>=0
    &&org.lwjgl.glfw.GLFW.glfwGetWindowAttrib(window,org.lwjgl.glfw.GLFW.GLFW_FOCUSED)==org.lwjgl.glfw.GLFW.GLFW_TRUE
    &&org.lwjgl.glfw.GLFW.glfwGetKey(window,key)==org.lwjgl.glfw.GLFW.GLFW_PRESS;
 }
 private boolean xsxDropKeysDown(){
  return xsxPhysicalKey(xsxDropKey)&&
    (xsxPhysicalKey(org.lwjgl.glfw.GLFW.GLFW_KEY_LEFT_CONTROL)||
     xsxPhysicalKey(org.lwjgl.glfw.GLFW.GLFW_KEY_RIGHT_CONTROL));
 }
 private boolean xsxPhysicalShift(){
  return xsxPhysicalKey(org.lwjgl.glfw.GLFW.GLFW_KEY_LEFT_SHIFT)||
         xsxPhysicalKey(org.lwjgl.glfw.GLFW.GLFW_KEY_RIGHT_SHIFT);
 }
 private void xsxEndDrop(boolean shift){
  if(!xsxDropHeld)return;
  xsxDropHeld=false;xsxDropKey=-1;xsxDropVisited.clear();
  xsxSyncShiftLayout(shift);
 }
 @Override public void mouseMoved(double mx,double my){
  super.mouseMoved(mx,my);
  if(!xsxDropHeld)return;
  if(!xsxDropKeysDown()){xsxEndDrop(xsxPhysicalShift());return;}
  double x=mx-getLeftPos(),y=my-getTopPos();
  if(x>=8&&x<170&&y>=38&&y<128){
   int col=(int)(x-8)/18,row=(int)(y-38)/18;
   if((x-8)-col*18<16&&(y-38)-row*18<16)xsxDropAt(4+row*9+col,true);
  }
 }
 @Override public boolean keyPressed(net.minecraft.client.input.KeyEvent event){
  var mc=net.minecraft.client.Minecraft.getInstance();
  if(!filterEditor&&mc.options.keyDrop.matches(event)){
   int id=xsxHoveredListSlot();
   if(event.hasControlDown()){
    if(!xsxDropHeld){
     xsxDropHeld=true;xsxDropKey=event.key();xsxDropVisited.clear();
     xsxSyncShiftLayout(true);
    }
    if(id>=4){xsxDropAt(id,true);return true;}
   }else if(id>=4&&getFocused()!=searchBox){
    xsxDropAt(id,false);return true;
   }
  }
  xsxSyncShiftLayout(event.hasShiftDown()||xsxDropHeld);
  return super.keyPressed(event);
 }
 @Override public boolean keyReleased(net.minecraft.client.input.KeyEvent event){
  if(xsxDropHeld&&(event.key()==xsxDropKey||!event.hasControlDown()))
   xsxEndDrop(event.hasShiftDown());
  xsxSyncShiftLayout(event.hasShiftDown()||xsxDropHeld);
  return super.keyReleased(event);
 }
'''+s[b:]
s=once(s,"  super.containerTick();",'''  super.containerTick();
  if(xsxDropHeld&&!xsxDropKeysDown())xsxEndDrop(xsxPhysicalShift());''')
# A new scroll/search/filter click during a sweep would invalidate the mapping.
s=once(s,"  double mx=event.x(),my=event.y(); int button=event.button();",
"""  if(xsxDropHeld)return true;
  double mx=event.x(),my=event.y(); int button=event.button();""")
s=once(s," @Override public boolean mouseScrolled(double mx,double my,double scrollX,double scrollY){",
""" @Override public boolean mouseScrolled(double mx,double my,double scrollX,double scrollY){
  if(xsxDropHeld)return true;""")
assert s.count("public void mouseMoved(")==1
assert s.count("private void xsxQueueSearch(String value)")==1
assert s.count("private void xsxFlushSearch()")==1
assert s.count("private String xsxPendingSearch=null;")==1
assert s.count("private long xsxLastSearchPacketTick=Long.MIN_VALUE;")==1
assert m.index("!storage.source.save(candidate)",m.index("if(type==ContainerInput.THROW)"))<m.index("server.drop(output,false);")
assert "return size()>9;" in c and "if(active&&!Arrays.equals(old,layer.pending))revision++;" in c
assert "world.hasChunk(layer.pendingX,layer.pendingZ)" in c
# Replaced vanilla Slot instances must retain their protocol index. Without
# this, their default index is 0 (magnet), including vanilla release handling.
def repair_slot_indices(src,needle):
    a=src.index(needle)
    b=src.index("});",a)+3
    return src[:b]+"\n   "+("this.menu." if needle.startswith("this.menu.") else "")+"slots.get(i).index=i;"+src[b:]
m=repair_slot_indices(m,"slots.set(i,new Slot(storage,i,sx,sy){")
s=repair_slot_indices(s,"this.menu.slots.set(i,new net.minecraft.world.inventory.Slot(")
# Module removal is explicit pickup only. Virtual list operations cannot
# perform vanilla drag/quick-move/throw/pickup-all on the module container.
m=once(m,"  // Only actual detached side-slot clicks may touch module 0..3.",
"""  if(slotId>=0&&slotId<4&&type!=ContainerInput.PICKUP)return;
  if(slotId>=49&&slotId<54)return;
  // Only actual detached side-slot clicks may touch module 0..3.""")
s=once(s," private boolean xsxDropHeld=false;"," private boolean xsxDropHeld=false;\n private boolean xsxListGesture=false;")
s=once(s,"  if(!event.hasShiftDown() || button!=0)xsxShiftVisited.clear();",
"""  xsxListGesture=false;
  if(!event.hasShiftDown() || button!=0)xsxShiftVisited.clear();""")
s=once(s,"    if(id>=4&&id<49)xsxShiftVisited.add(id);",
"""    if(id>=4&&id<49){xsxListGesture=true;xsxShiftVisited.add(id);}""")
s=once(s,"     int id=4+row*9+col;\n     var game=",
"""     int id=4+row*9+col;
     xsxListGesture=true;
     var game=""")
s=once(s,"  return super.mouseDragged(event,dx,dy);",
"""  if(xsxListGesture)return true;
  return super.mouseDragged(event,dx,dy);""")
s=once(s,"  return super.mouseReleased(event);",
"""  if(xsxListGesture){xsxListGesture=false;return true;}
  return super.mouseReleased(event);""")
assert "slots.get(i).index=i;" in m and "this.menu.slots.get(i).index=i;" in s
assert "if(xsxListGesture)return true;" in s
# v11: custom list mouse presses already send their complete transaction.
# With corrected native slot indices, forwarding a normal release to
# ContainerScreen can send another PICKUP for that same real list index.
# This returns the just-withdrawn cursor stack to storage. Own the complete
# gesture for both ordinary buttons as well as Shift-Drag.
s=once(s,"    int entry=row*9+col;",
"""    int entry=row*9+col;
    xsxListGesture=true;""")
# Guard against a later change reintroducing native release for this gesture.
assert s.index("xsxListGesture=true;",s.index("int entry=row*9+col;")) < s.index("boolean shifting=event.hasShiftDown();")
assert "if(xsxListGesture){xsxListGesture=false;return true;}" in s
print("V179_V11_BACKPACK_NORMAL_CURSOR_PICKUP_SINGLE_GESTURE_PASS")
cave.write_text(c,"utf8")
menu.write_text(m,"utf8")
screen.write_text(s,"utf8")
print("V179_V10_NINE_LAYER_BOUNDED_PREFETCH_AND_REAL_BACKPACK_THROW_PASS")

# Portable Network Tank: use the existing typed block-entity data format,
# exactly as playerWillDestroy does. removeBlock(false) does not run that
# player-break drop path; commit the hotbar item only after successful removal.
import re
tank=root/"block/NetworkTankBlock.java"
t=tank.read_text("utf8")
assert "saveCustomOnly(" in t and "BLOCK_ENTITY_DATA" in t and "TypedEntityData.of(" in t
open_pattern=r"private\s+InteractionResult\s+open\s*\(\s*Level\s+(\w+)\s*,\s*BlockPos\s+(\w+)\s*,\s*Player\s+(\w+)\s*\)\s*\{"
hits=list(re.finditer(open_pattern,t))
assert len(hits)==1,("V179_TANK_OPEN_DRIFT",len(hits))
match=hits[0]
w,p,u=match.groups()
t=t[:match.end()]+f"""
  if({u}.isShiftKeyDown())return xsxPickupTank({w},{p},{u});
"""+t[match.end():]
# Keep normal bucket interactions; sneaking with a held main-hand item
# must not run fluid transfer before the pickup's empty-hotbar check.
use_pattern=r"\buseItemOn\s*\(\s*ItemStack\s+\w+\s*,\s*BlockState\s+\w+\s*,\s*Level\s+(\w+)\s*,\s*BlockPos\s+(\w+)\s*,\s*Player\s+(\w+)\s*,\s*InteractionHand\s+(\w+)\s*,\s*BlockHitResult\s+\w+\s*\)\s*\{"
hits=list(re.finditer(use_pattern,t))
assert len(hits)==1,("V179_TANK_USE_DRIFT",len(hits))
match=hits[0]
w,p,u,hand=match.groups()
t=t[:match.end()]+f"""
  if({u}.isShiftKeyDown())return {hand}==InteractionHand.MAIN_HAND
      ?xsxPickupTank({w},{p},{u}):InteractionResult.PASS;
"""+t[match.end():]
end=t.rfind("}")
assert end>0
t=t[:end]+r'''
 // V179_TANK_SELECTED_HOTBAR_PICKUP: server owns all mutations.
 public static InteractionResult xsxPickupTank(Level world,BlockPos pos,Player player){
  if(world.isClientSide())return InteractionResult.SUCCESS;
  if(!(world instanceof net.minecraft.server.level.ServerLevel serverWorld)
     ||!(player instanceof net.minecraft.server.level.ServerPlayer server)
     ||server.isSpectator()
     ||!dev.obsidiannetwork.claims.V178Claims.mayModify(serverWorld,pos,server.getUUID())
     ||!(world.getBlockEntity(pos) instanceof NetworkTankBlockEntity tank))
   return InteractionResult.FAIL;
  var inventory=server.getInventory();
  int selected=inventory.getSelectedSlot();
  if(!net.minecraft.world.entity.player.Inventory.isHotbarSlot(selected)
     ||!inventory.getItem(selected).isEmpty())return InteractionResult.FAIL;
  var block=world.getBlockState(pos).getBlock();
  if(!(block instanceof NetworkTankBlock))return InteractionResult.FAIL;
  ItemStack original=new ItemStack(block.asItem());
  if(original.isEmpty())return InteractionResult.FAIL;
  original.set(net.minecraft.core.component.DataComponents.BLOCK_ENTITY_DATA,
   net.minecraft.world.item.component.TypedEntityData.of(
    dev.obsidiannetwork.registry.ModBlockEntities.NETWORK_TANK.get(),
    tank.saveCustomOnly(world.registryAccess())));
  if(!world.removeBlock(pos,false))return InteractionResult.FAIL;
  inventory.setItem(selected,original);
  inventory.setChanged();
  return InteractionResult.SUCCESS;
 }
'''+t[end:]
assert t.count("xsxPickupTank(")==3
tank.write_text(t,"utf8")
print("V179_TANK_SELECTED_HOTBAR_TYPED_DATA_PICKUP_PASS")

# V179: Action Wheel magnet toggle shares the real persisted backpack state.
# No new tick listener, no packet traffic except an explicit action, and no
# changes to storage cells, whitelist/blacklist filters or placed backpacks.
compat=root/"backpack/V176BackpackCuriosCompat.java"
cs=compat.read_text("utf8")
needle=" public static void save(ServerPlayer player,int index,ItemStack expected,ItemStack bag){"
cs=once(cs,needle,r''' public static Found firstInstalledMagnet(net.minecraft.world.entity.player.Player player){
  var opt=CuriosApi.getCuriosInventory(player);
  if(opt.isEmpty())return null;
  var handler=opt.get().getStacksHandler("back");
  if(handler.isEmpty())return null;
  var slots=handler.get().getStacks();
  for(int i=0;i<slots.getSlots();i++){
   ItemStack candidate=slots.getStackInSlot(i);
   if(V179BackpackMagnetWheel.hasMagnet(candidate))return new Found(i,candidate);
  }
  return null;
 }
'''+needle)
compat.write_text(cs,"utf8")
helper=root/"backpack/V179BackpackMagnetWheel.java"
assert not helper.exists()
helper.write_text(r'''package dev.obsidiannetwork.backpack;

import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.fml.ModList;
import dev.obsidiannetwork.backpack.V176BackpackEquipped.Located;
import dev.obsidiannetwork.backpack.V176BackpackEquipped.Where;

/** Shared client display/server-owned mutation of the existing module. */
public final class V179BackpackMagnetWheel {
 private V179BackpackMagnetWheel(){}
 public static boolean hasMagnet(ItemStack bag){
  return bag.getItem() instanceof NetworkBackpackItem&&!V176BackpackCells.magnet(bag).isEmpty();
 }
 // Stable priority, including OFF magnets so they can be re-enabled.
 // Chest > Curios back > main hand > offhand > inventory.
 public static Located target(Player player){
  if(player==null||!player.isAlive()||player.isSpectator())return null;
  ItemStack bag=player.getItemBySlot(EquipmentSlot.CHEST);
  if(hasMagnet(bag))return new Located(Where.CHEST,-1,bag);
  if(ModList.get().isLoaded("curios")){
   try{
    var found=V176BackpackCuriosCompat.firstInstalledMagnet(player);
    if(found!=null)return new Located(Where.CURIOS_BACK,found.index(),found.stack());
   }catch(LinkageError|RuntimeException ignored){
    // Optional Curios can be absent; continue with ordinary inventory.
   }
  }
  bag=player.getItemInHand(InteractionHand.MAIN_HAND);
  if(hasMagnet(bag))return new Located(Where.MAIN_HAND,-1,bag);
  bag=player.getItemInHand(InteractionHand.OFF_HAND);
  if(hasMagnet(bag))return new Located(Where.OFF_HAND,-1,bag);
  var inventory=player.getInventory();
  for(int i=0;i<inventory.getContainerSize();i++){
   bag=inventory.getItem(i);
   if(hasMagnet(bag))return new Located(Where.INVENTORY,i,bag);
  }
  return null;
 }
 public static int toggle(ServerPlayer player){
  // The wheel is used outside menus; never invalidate an open menu snapshot.
  if(player.containerMenu!=player.inventoryMenu)return 0;
  var location=target(player);
  if(location==null){
   player.sendOverlayMessage(Component.literal("Backpack Magnet unavailable"));
   return 0;
  }
  var original=location.stack();
  boolean enabled=!V176BackpackCells.magnetEnabled(original);
  ItemStack updated=original.copy();
  V176BackpackCells.magnetSettings(updated,enabled,V176BackpackCells.magnetWhitelist(original));
  try{location.persist(player,updated);}
  catch(RuntimeException failure){return 0;}
  player.getInventory().setChanged();
  player.sendOverlayMessage(Component.literal(enabled?"Backpack Magnet ON":"Backpack Magnet OFF"));
  return 1;
 }
}
''',"utf8")
commands=root/"backpack/V176BackpackCommands.java"
cs=commands.read_text("utf8")
needle='    .then(Commands.literal("magnet")'
cs=once(cs,needle,'''    .then(Commands.literal("magnettoggle").executes(ctx->
       V179BackpackMagnetWheel.toggle(ctx.getSource().getPlayerOrException())))
'''+needle)
commands.write_text(cs,"utf8")
client=root/"client/V179BackpackMagnetWheelClient.java"
assert not client.exists()
client.write_text(r'''package dev.obsidiannetwork.client;
import net.minecraft.client.Minecraft;
import dev.obsidiannetwork.backpack.V179BackpackMagnetWheel;
import dev.obsidiannetwork.backpack.V176BackpackCells;
public final class V179BackpackMagnetWheelClient {
 public static final int ACTION=13;
 private V179BackpackMagnetWheelClient(){}
 public static int[] withMagnet(int[] order){
  if(V179BackpackMagnetWheel.target(Minecraft.getInstance().player)==null)return order;
  int[] extended=java.util.Arrays.copyOf(order,order.length+1);
  extended[order.length]=ACTION;
  return extended;
 }
 public static String label(){
  var target=V179BackpackMagnetWheel.target(Minecraft.getInstance().player);
  return target==null?"MAGNET LOCKED":V176BackpackCells.magnetEnabled(target.stack())?"MAGNET OFF":"MAGNET ON";
 }
 public static void toggle(){
  var player=Minecraft.getInstance().player;
  if(player!=null&&player.connection!=null&&V179BackpackMagnetWheel.target(player)!=null)
   player.connection.sendCommand("networkbackpack magnettoggle");
 }
}
''',"utf8")
wheel=root/"client/NetworkActionWheelClient.java"
ws=wheel.read_text("utf8")
ws=once(ws,"return V178WheelPreferences.customize(V178FlyModuleClient.withFly(V177JarvisClient.withJarvis(base)));",
    "return V178WheelPreferences.customize(V179BackpackMagnetWheelClient.withMagnet(V178FlyModuleClient.withFly(V177JarvisClient.withJarvis(base))));")
sig=re.search(r"private\s+static\s+void\s+activate\s*\(\s*int\s+(\w+)\s*\)\s*\{",ws)
assert sig is not None
ws=ws[:sig.end()]+f"""
  if({sig.group(1)}==13){{V179BackpackMagnetWheelClient.toggle();return;}}
"""+ws[sig.end():]
ws=once(ws,'i==12?"WHEEL SETTINGS":ACTIONS[i];',
    'i==12?"WHEEL SETTINGS":i==13?V179BackpackMagnetWheelClient.label():ACTIONS[i];')
# With hidden actions the four-sector shortcut must return the actual ID,
# not a hard-coded legacy armor/portal ID.
ws,n=re.subn(r"return\s+Math\.abs\(dx\)>Math\.abs\(dy\)\?\(dx>0\?1:3\):\(dy>0\?2:0\);",
             "return order[Math.abs(dx)>Math.abs(dy)?(dx>0?1:3):(dy>0?2:0)];",ws)
assert n==1,("V179_WHEEL_FOUR_SECTOR_DRIFT",n)
wheel.write_text(ws,"utf8")
prefs=root/"client/V178WheelPreferences.java"
ps=prefs.read_text("utf8")
ps=once(ps,'"JARVIS Settings","FlyModule","Wheel Settings"','"JARVIS Settings","FlyModule","Wheel Settings","Backpack Magnet"')
assert ps.count("for(int i=0;i<12;i++)")==2
ps=ps.replace("for(int i=0;i<12;i++)","for(int i=0;i<LABELS.length;i++)")
ps=once(ps,'if(!Boolean.parseBoolean(p.getProperty("action."+i,"true")))','if(i!=12&&!Boolean.parseBoolean(p.getProperty("action."+i,"true")))')
ps=once(ps,'p.setProperty("action."+i,Boolean.toString(!hidden.contains(i)));','if(i!=12)p.setProperty("action."+i,Boolean.toString(!hidden.contains(i)));')
ps=once(ps,"ensure();return action>=12||!hidden.contains(action);","ensure();return action==12||!hidden.contains(action);")
ps=once(ps,"ensure();if(action<0||action>=12)return;","ensure();if(action<0||action>=LABELS.length||action==12)return;")
prefs.write_text(ps,"utf8")
settings=root/"client/V178WheelSettingsScreen.java"
ss=settings.read_text("utf8")
ss=once(ss,"for(int id=0;id<12;id++){\n   final int action=id;",
        "for(int id=0;id<13;id++){\n   final int action=id==12?13:id;")
ss=once(ss,"by=top+(id/2)*25;","by=top+(id/2)*22;")
ss=once(ss,"V178WheelPreferences.enabled(id)","V178WheelPreferences.enabled(action)")
ss=once(ss,"V178WheelPreferences.LABELS[id]","V178WheelPreferences.LABELS[action]")
settings.write_text(ss,"utf8")
print("V179_ACTION_WHEEL_BACKPACK_MAGNET_SERVER_PERSIST_AND_SETTINGS_PASS")

# Power Suit upgrade tooltips: use the very same limit queried by both
# Armor Station insertion paths. No second table of balancing values.
station=(root/"powerarmor/ArmorStationMenu.java").read_text("utf8")
assert "public static int maxCardCount(" in station
assert station.count("maxCardCount(")>=3
assert "ArmorStationMenu.maxCardCount(" in (root/"powerarmor/ArmorStationBlock.java").read_text("utf8")
tooltip=root/"powerarmor/V179PowerSuitUpgradeTooltip.java"
assert not tooltip.exists()
tooltip.write_text(r'''package dev.obsidiannetwork.powerarmor;

import net.minecraft.network.chat.Component;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;

/** Always-visible limit for the entire suit, not for each armor piece. */
@EventBusSubscriber(modid="obsidiannetwork")
public final class V179PowerSuitUpgradeTooltip {
 private V179PowerSuitUpgradeTooltip(){}
 @SubscribeEvent public static void itemTooltip(ItemTooltipEvent event){
  if(!(event.getItemStack().getItem() instanceof UpgradeCardItem card))return;
  int maximum="blank".equals(card.upgradeId)?0:ArmorStationMenu.maxCardCount(card.upgradeId);
  event.getToolTip().add(Component.literal("Max. per Power Suit: "+maximum)
      .withStyle(style->style.withColor(0x9dcfe5)));
  if(maximum==0)
   event.getToolTip().add(Component.literal("Not installable")
       .withStyle(style->style.withColor(0xb5b5b5)));
 }
}
''',"utf8")
print("V179_POWER_SUIT_CARD_TOOLTIP_SHARED_INSTALL_LIMIT_PASS")

# Battery Removal Template: clone the working smithing API/codec contract,
# but remove exactly the energy component from a copy of an upgraded tool.
import re,json
from PIL import Image, ImageDraw
resource=Path(os.environ["V1_RESOURCE_ROOT"])
asset=resource/"assets/obsidiannetwork"
recipes=resource/"data/obsidiannetwork/recipe"
p=root/"ObsidianNetwork.java"
src=p.read_text("utf8")
field=re.search(r"(?m)^[ \t]*public static final DeferredItem<[^;\n]+>\s+BATTERY_UPGRADE\s*=[^;]+;",src)
assert field is not None,"V179_BATTERY_REMOVE_REGISTRY_DRIFT"
src=src[:field.end()]+'''
   public static final DeferredItem<net.minecraft.world.item.Item> BATTERY_REMOVAL_TEMPLATE =
      ITEMS.registerSimpleItem("battery_removal_template",props->props.stacksTo(64));
'''+src[field.end():]
tab=re.search(r"(?m)^[ \t]*output\.accept\([^;\n]*\bBATTERY_UPGRADE\.get\(\)[^;\n]*\);",src)
assert tab is not None,"V179_BATTERY_REMOVE_TAB_DRIFT"
src=src[:tab.end()]+"\n            output.accept((ItemLike)BATTERY_REMOVAL_TEMPLATE.get());"+src[tab.end():]
p.write_text(src,"utf8")
p=root/"registry/ModRecipes.java"
src=p.read_text("utf8")
pos=src.rfind("}")
assert pos>=0 and "SERIALIZERS.register(" in src
src=src[:pos]+'''
   public static final net.neoforged.neoforge.registries.DeferredHolder<
       net.minecraft.world.item.crafting.RecipeSerializer<?>,
       net.minecraft.world.item.crafting.RecipeSerializer<dev.obsidiannetwork.recipe.BatteryRemovalSmithingRecipe>>
      BATTERY_REMOVAL=SERIALIZERS.register("battery_removal_smithing",
          ()->dev.obsidiannetwork.recipe.BatteryRemovalSmithingRecipe.SERIALIZER);
'''+src[pos:]
p.write_text(src,"utf8")
original=(root/"recipe/BatteryUpgradeSmithingRecipe.java").read_text("utf8")
src=original.replace("BatteryUpgradeSmithingRecipe","BatteryRemovalSmithingRecipe").replace(
    "ObsidianNetwork.BATTERY_UPGRADE","ObsidianNetwork.BATTERY_REMOVAL_TEMPLATE").replace(
    "ModRecipes.BATTERY_UPGRADE","ModRecipes.BATTERY_REMOVAL").replace(
    "ObsidianNetwork.BATTERY.get()","net.minecraft.world.item.Items.IRON_NUGGET")
def replace_method_body(source,pattern,body):
    m=re.search(pattern,source)
    assert m is not None,("V179_BATTERY_REMOVE_METHOD_DRIFT",pattern)
    depth=1
    for i in range(m.end(),len(source)):
        if source[i]=="{":depth+=1
        elif source[i]=="}":
            depth-=1
            if depth==0:return source[:m.end()]+"\n"+body+"\n }"+source[i+1:]
    raise AssertionError("V179_BATTERY_REMOVE_BRACES")
src=replace_method_body(src,r"public\s+boolean\s+matches\s*\(\s*SmithingRecipeInput\s+(\w+)\s*,\s*Level\s+\w+\s*\)\s*\{",
    '''  return validRemoval(INPUT);'''.replace("INPUT",re.search(r"public\s+boolean\s+matches\s*\(\s*SmithingRecipeInput\s+(\w+)",src).group(1)))
m=re.search(r"public\s+ItemStack\s+assemble\s*\(\s*SmithingRecipeInput\s+(\w+)\s*\)\s*\{",src)
assert m is not None
src=replace_method_body(src,r"public\s+ItemStack\s+assemble\s*\(\s*SmithingRecipeInput\s+\w+\s*\)\s*\{",'''
  if(!validRemoval(INPUT))return ItemStack.EMPTY;
  ItemStack result=INPUT.base().copyWithCount(1);
  result.remove(dev.obsidiannetwork.registry.ModDataComponents.ENERGY_TOOL_FE.get());
  return result;'''.replace("INPUT",m.group(1)))
pos=src.rfind("}")
src=src[:pos]+'''
 private static boolean validRemoval(SmithingRecipeInput in){
  return in.template().is(ObsidianNetwork.BATTERY_REMOVAL_TEMPLATE.get())
    &&EnergyTool.eligible(in.base())&&EnergyTool.upgraded(in.base())
    &&!(in.base().getItem() instanceof dev.obsidiannetwork.powerarmor.PowerArmorItem)
    &&in.addition().is(net.minecraft.world.item.Items.IRON_NUGGET);
 }
'''+src[pos:]
p=root/"recipe/BatteryRemovalSmithingRecipe.java"
assert not p.exists()
p.write_text(src,"utf8")
def battery_json(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n","utf8")
name="battery_removal_template"
battery_json(recipes/"battery_removal_smithing.json",{"type":"obsidiannetwork:battery_removal_smithing"})
battery_json(recipes/(name+".json"),{"type":"minecraft:crafting_shaped",
  "pattern":[" R ","IPI"," R "],"key":{"R":"minecraft:redstone","I":"minecraft:iron_ingot","P":"minecraft:paper"},
  "result":{"id":"obsidiannetwork:"+name,"count":1}})
battery_json(asset/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
battery_json(asset/"models/item"/(name+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+name}})
for locale in ("en_us","de_de"):
    p=asset/"lang"/(locale+".json")
    data=json.loads(p.read_text("utf8"))
    data["item.obsidiannetwork."+name]="Battery Removal Template"
    battery_json(p,data)
# Reuse the network template silhouette, recolor its active cyan/green
# accents to warning orange and add a bright minus glyph.
im=Image.open(asset/"textures/item/battery_upgrade.png").convert("RGBA")
assert im.size==(16,16)
for y in range(16):
    for x in range(16):
        rr,gg,bb,aa=im.getpixel((x,y))
        if aa and (gg>rr+20 or bb>rr+20):
            light=max(rr,gg,bb)
            im.putpixel((x,y),(light,int(light*.54),int(light*.20),aa))
d=ImageDraw.Draw(im)
d.rectangle((4,6,11,9),fill="#442b20")
d.rectangle((5,7,10,8),fill="#ffe2ac")
im.save(asset/"textures/item"/(name+".png"))
print("V179_BATTERY_REMOVAL_TEMPLATE_SMITHING_COMPONENT_ONLY_PASS")

# Idle item cables: validate REAL, loaded item targets BEFORE querying any
# source slot. Endpoint topology includes air/solid blocks in CONNECTED mode,
# so a nonempty endpoint list is not proof of a usable destination.
# Keep all filters, stack upgrades, exact extraction/rollback and fluid/FE
# transport unchanged. A bounded cursor prevents a rejected huge source from
# scanning thousands of slots in a single failed transfer.
idle=root/"conduit/V179ItemCableIdleGuard.java"
assert not idle.exists()
idle.write_text(r'''package dev.obsidiannetwork.conduit;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.items.IItemHandler;
import dev.obsidiannetwork.backpack.NetworkBackpackBlockEntity;

public final class V179ItemCableIdleGuard {
 private V179ItemCableIdleGuard(){}
 public static final int MAX_FAILED_SOURCE_PROBES=64;
 public static boolean realTarget(Level world,BlockPos cable,Direction side){
  BlockPos target=cable.relative(side);
  if(!world.hasChunkAt(target))return false;
  var raw=world.getCapability(Capabilities.Item.BLOCK,target,side.getOpposite());
  return raw!=null&&IItemHandler.of(raw).getSlots()>0;
 }
 public static boolean backpackSource(Level world,BlockPos cable,Direction side){
  BlockPos target=cable.relative(side);
  return world.hasChunkAt(target)&&world.getBlockEntity(target) instanceof NetworkBackpackBlockEntity;
 }
 // For native Backpack only, the cached resource/amount view is sufficient
 // to reject a candidate. Never simulate a real cell mutation just to learn
 // an item type. Before actual extraction, confirm with the original API.
 public static ItemStack preview(IItemHandler source,int slot,boolean backpack){
  if(!backpack)return source.extractItem(slot,64,true);
  ItemStack peek=source.getStackInSlot(slot);
  return peek.isEmpty()?ItemStack.EMPTY:peek.copyWithCount(Math.min(64,peek.getCount()));
 }
 public static int confirmedAmount(IItemHandler source,int slot,ItemStack sample,int accepted,boolean backpack){
  if(!backpack)return accepted;
  ItemStack exact=source.extractItem(slot,accepted,true);
  return exact.isEmpty()||!ItemStack.isSameItemSameComponents(sample,exact)?0:Math.min(accepted,exact.getCount());
 }
}
''',"utf8")
p=root/"blockentity/LogisticsCableBlockEntity.java"
src=p.read_text("utf8")
a=src.index(" private void transferItem(Direction in){")
b=src.index(" private void transferFluid(Direction in){",a)
body=src[a:b]
old=r'''  var sourceRaw=level.getCapability(Capabilities.Item.BLOCK,
       worldPosition.relative(in),in.getOpposite());
  IItemHandler src=sourceRaw==null?null:IItemHandler.of(sourceRaw);
  if(src==null||src.getSlots()<=0)return;
  java.util.List<Endpoint> destinations=exports();
  if(destinations.isEmpty())return;'''
new=r'''  java.util.List<Endpoint> destinations=new java.util.ArrayList<>(exports());
  destinations.removeIf(e->!dev.obsidiannetwork.conduit.V179ItemCableIdleGuard.realTarget(level,e.pos,e.side));
  if(destinations.isEmpty())return; // V179_NO_ITEM_TARGET_NO_SOURCE_PROBES
  var sourceRaw=level.getCapability(Capabilities.Item.BLOCK,
       worldPosition.relative(in),in.getOpposite());
  IItemHandler src=sourceRaw==null?null:IItemHandler.of(sourceRaw);
  if(src==null||src.getSlots()<=0)return;
  boolean backpackSource=dev.obsidiannetwork.conduit.V179ItemCableIdleGuard.backpackSource(level,worldPosition,in);'''
body=once(body,old,new)
body=once(body,"   for(int j=0;j<nslots&&!progressed;j++){",
'''   if(nslots<=0)break;
   int probeLimit=Math.min(nslots,dev.obsidiannetwork.conduit.V179ItemCableIdleGuard.MAX_FAILED_SOURCE_PROBES);
   for(int j=0;j<probeLimit&&!progressed;j++){''')
# floorMod is currently evaluated together with getSlots; move it after guard.
body=once(body,"   int nslots=src.getSlots(),offset=Math.floorMod(xsxItemInputCursor[side],nslots);\n   if(nslots<=0)break;",
'''   int nslots=src.getSlots();
   if(nslots<=0)break;
   int offset=Math.floorMod(xsxItemInputCursor[side],nslots);''')
body=once(body,"ItemStack sample=src.extractItem(si,64,true);",
    "ItemStack sample=dev.obsidiannetwork.conduit.V179ItemCableIdleGuard.preview(src,si,backpackSource);")
body=once(body,"     ItemStack taken=src.extractItem(si,accepted,false);",
'''     accepted=dev.obsidiannetwork.conduit.V179ItemCableIdleGuard.confirmedAmount(src,si,sample,accepted,backpackSource);
     if(accepted<=0)continue;
     ItemStack taken=src.extractItem(si,accepted,false);''')
body=once(body,"   if(!progressed)break;",
'''   if(!progressed){
    xsxItemInputCursor[side]=(offset+probeLimit)%nslots;
    break;
   }''')
assert body.index("destinations.isEmpty()")<body.index("src.getSlots()")<body.index("IdleGuard.preview(")
standalone=src[:a]+body+src[b:]
p2=root/"conduit/ItemConduitTicker.java"
src=p2.read_text("utf8")
# Copy live endpoint list; never mutate ConduitNetwork's cached topology.
match=re.search(r"(?m)^([ \t]*)for\(var src:sources\)\{",src)
assert match is not None,"V179_IDLE_BUNDLE_SOURCE_LOOP_DRIFT"
prefix=r'''   var validTargets=new java.util.ArrayList<>(targets);
   validTargets.removeIf(dst->!V179ItemCableIdleGuard.realTarget(level,dst.pos(),dst.side()));
   if(validTargets.isEmpty())return; // V179_NO_ITEM_TARGET_NO_SOURCE_PROBES
   for(var src:sources){
    if(!src.config().selfFeed()&&validTargets.stream().noneMatch(dst->
        !dst.pos().equals(src.pos())||dst.side()!=src.side()))continue;
'''
src=src[:match.start()]+prefix.rstrip("\n")+src[match.end():]
a=src.index("   for(var src:sources){")
# Only replace target iteration inside source loop; existing scan stays.
head,body=src[:a],src[a:]
body=once(body,"    if(from==null||from.getSlots()<=0)continue;",
'''    if(from==null||from.getSlots()<=0)continue;
    boolean backpackSource=V179ItemCableIdleGuard.backpackSource(level,src.pos(),src.side());''')
body=once(body,"     int nslots=from.getSlots();",
'''     int nslots=from.getSlots();
     if(nslots<=0)break;
     int probeLimit=Math.min(nslots,V179ItemCableIdleGuard.MAX_FAILED_SOURCE_PROBES);''')
body=once(body,"     for(int offset=0;offset<nslots&&!progressed;offset++){",
    "     for(int offset=0;offset<probeLimit&&!progressed;offset++){")
body=once(body,"ItemStack sample=from.extractItem(si,64,true);",
    "ItemStack sample=V179ItemCableIdleGuard.preview(from,si,backpackSource);")
assert body.count("targets.size()")==4 and body.count("targets.get(")==1
body=body.replace("targets.size()","validTargets.size()").replace("targets.get(","validTargets.get(")
body=once(body,"       ItemStack taken=from.extractItem(si,accepted,false);",
'''       accepted=V179ItemCableIdleGuard.confirmedAmount(from,si,sample,accepted,backpackSource);
       if(accepted<=0)continue;
       ItemStack taken=from.extractItem(si,accepted,false);''')
body=once(body,"     if(!progressed)break;",
'''     if(!progressed){
      sourceSlotCursor.put(slotKey,(firstSlot+probeLimit)%nslots);
      break;
     }''')
bundled=head+body
assert bundled.index("validTargets.isEmpty()")<bundled.index("from.getSlots()")<bundled.index("IdleGuard.preview(")
p.write_text(standalone,"utf8")
p2.write_text(bundled,"utf8")
print("V179_IDLE_ITEM_CABLE_REAL_TARGET_BEFORE_SOURCE_BOUNDED_PROBES_PASS")

# Full backpack ingress: reject using the existing exact committed view
# before touching cells. Remember resource-specific zero-accept results
# only for the same item/container/revision; bound memory per backpack.
p=root/"backpack/NetworkBackpackBlockEntity.java"
src=p.read_text("utf8")
src=once(src," private void xsxRefreshCableView(){",
r''' private record XsxRejectedIngress(net.neoforged.neoforge.transfer.item.ItemResource resource,int count){}
 private final java.util.Set<XsxRejectedIngress> xsxRejectedIngress=new java.util.HashSet<>();
 public boolean xsxCableHasFreeCapacity(){
  if(level==null||backpack.isEmpty())return false;
  xsxRefreshCableView();
  return xsxCableUsed<xsxCableCapacity;
 }
 private void xsxRefreshCableView(){''')
src=once(src,"      &&xsxCableCacheRevision==xsxCableCommitRevision)return;",
'''      &&xsxCableCacheRevision==xsxCableCommitRevision)return;
  xsxRejectedIngress.clear();''')
src=once(src,"     if(requested<=0)return 0;\n     ItemStack before=backpack;",
'''     if(requested<=0||!xsxCableHasFreeCapacity())return 0;
     var rejected=new XsxRejectedIngress(item,requested);
     if(xsxRejectedIngress.contains(rejected))return 0;
     ItemStack before=backpack;''')
src=once(src,"      if(accepted<=0)return 0; // no storage or no remaining capacity",
'''      if(accepted<=0){
       if(xsxRejectedIngress.size()>=128)xsxRejectedIngress.clear();
       xsxRejectedIngress.add(rejected);
       return 0;
      }
      xsxRejectedIngress.clear();''')
src=once(src,"     xsxIngressRuntimeCache.invalidate();\n    }",
'''     xsxIngressRuntimeCache.invalidate();
     xsxRejectedIngress.clear();
    }''')
assert src.index("xsxRejectedIngress.contains(rejected)")<src.index("V176BackpackCells.insertWithRuntime(")
p.write_text(src,"utf8")
# Filter full native backpack endpoints before any source slots are queried.
# Other mods' handlers keep their existing capability contract.
p=root/"conduit/V179ItemCableIdleGuard.java"
src=p.read_text("utf8")
src=once(src,"  if(!world.hasChunkAt(target))return false;\n  var raw=world.getCapability",
'''  if(!world.hasChunkAt(target))return false;
  if(world.getBlockEntity(target) instanceof NetworkBackpackBlockEntity bag
     &&!bag.xsxCableHasFreeCapacity())return false;
  var raw=world.getCapability''')
p.write_text(src,"utf8")
print("V179_FULL_BACKPACK_IDLE_INGRESS_AND_BOUNDED_REJECT_CACHE_PASS")

# v14: turn only the worn backpack around its own vertical axis after
# translating it onto the back. Keep player-facing offset and item/block models.
p=root/"client/V176BackpackWornRenderer.java"
src=p.read_text("utf8")
# Match the final render submission rather than an earlier scale literal.
# All existing translations and scaling stay intact; the local 180-degree
# yaw is applied inside the renderer's existing pushed pose.
import re
matches=list(re.finditer(r"(?m)^([ \t]*)\w+\.submit\(\s*(\w+)\s*,",src))
assert len(matches)==1,("V179_WORN_BACKPACK_SUBMIT_DRIFT",len(matches),src)
match=matches[0]
indent,pose_name=match.groups()
assert re.search(r"\b"+re.escape(pose_name)+r"\.translate\s*\(",src[:match.start()]),("V179_WORN_BACKPACK_TRANSLATE_MISSING",src)
src=src[:match.start()]+indent+pose_name+".mulPose(com.mojang.math.Axis.YP.rotationDegrees(180.0F));\n"+src[match.start():]
p.write_text(src,"utf8")
print("V179_WORN_BACKPACK_LOCAL_YAW_180_PASS")

# v14: standalone Tesseract item relay. Preserve the legacy powered-storage
# importer, but use the receiver's real nine-slot buffer when no network is
# available or the network cannot accept everything. Both sides commit together.
p=root/"blockentity/TesseractBlockEntity.java"
src=p.read_text("utf8")
src=once(src,'''  if(be.channels[0].isBlank())return;
  NetworkRuntime net=WorldTopologyBridge.runtimeForTesseract(level,p);if(net==null||!net.powered())return;
  ImporterRuntime importer=new ImporterRuntime(net,TransferFilter.allowAll());
  if(!be.receiveMode)return;
  for(TesseractBlockEntity src:List.copyOf(all)){
   if(src==be||!be.sameOwner(src)||src.isRemoved()||src.receiveMode||!be.channels[0].equals(src.channels[0]))continue;
   importer.runCycle(new MinecraftExternalItemPort(src.items,new MinecraftItemStackCodec(level.registryAccess())),9,576);
  }
 }''',
r'''  if(!be.receiveMode||be.channels[0].isBlank())return;
  NetworkRuntime net=WorldTopologyBridge.runtimeForTesseract(level,p);
  ImporterRuntime importer=net!=null&&net.powered()?new ImporterRuntime(net,TransferFilter.allowAll()):null;
  // Also drain buffered items into the attached network when it becomes available.
  if(importer!=null){
   for(int i=0;i<be.items.size();i++){
    if(be.items.getAmountAsInt(i)>0){
     importer.runCycle(new MinecraftExternalItemPort(be.items,new MinecraftItemStackCodec(level.registryAccess())),9,576);
     break;
    }
   }
  }
  int remaining=576;
  for(TesseractBlockEntity src:List.copyOf(all)){
   if(src==be||!be.sameOwner(src)||src.isRemoved()||src.receiveMode||!be.channels[0].equalsIgnoreCase(src.channels[0]))continue;
   if(importer!=null)
    importer.runCycle(new MinecraftExternalItemPort(src.items,new MinecraftItemStackCodec(level.registryAccess())),9,576);
   if(remaining>0)remaining-=relayItemsToBuffer(src,be,remaining);
  }
 }
 // No additional ticker, chunk ticket or item-stack copies; a rejected
 // destination never consumes the source. Existing FE/fluid paths unchanged.
 private static int relayItemsToBuffer(TesseractBlockEntity src,TesseractBlockEntity dst,int budget){
  int moved=0;
  for(int i=0;i<src.items.size()&&moved<budget;i++){
   var resource=src.items.getResource(i);
   int available=Math.min(src.items.getAmountAsInt(i),budget-moved);
   if(resource.isEmpty()||available<=0)continue;
   try(var tx=net.neoforged.neoforge.transfer.transaction.Transaction.openRoot()){
    int accepted=0;
    for(int j=0;j<dst.items.size()&&accepted<available;j++){
     var existing=dst.items.getResource(j);
     if(!existing.isEmpty()&&!existing.equals(resource))continue;
     accepted+=dst.items.insert(j,resource,available-accepted,tx);
    }
    if(accepted<=0)continue;
    if(src.items.extract(i,resource,accepted,tx)!=accepted)continue;
    tx.commit();
    moved+=accepted;
   }
  }
  return moved;
 }''')
assert "be.sameOwner(src)" in src and "relayItemsToBuffer" in src
p.write_text(src,"utf8")
print("V179_TESSERACT_TRANSACTIONAL_RECEIVER_BUFFER_PASS")
