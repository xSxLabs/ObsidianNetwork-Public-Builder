#!/usr/bin/env python3
"""v24: full-height chunk-section cave cache; loaded chunks only, shared time budget.
Foreground retains the exact Y view. Background builds 16 Y levels per
section using one vertical pass per column, rather than six probes per slice.
"""
import os
from pathlib import Path
p=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/client/V179CaveMap.java"
s=p.read_text("utf8")
a=s.index(" private static final int MAX_TILES=")
b=s.index(" // AUTO uses",a)
s=s[:a]+r'''
 private static final int MAX_SECTIONS=3072,NEAR_RADIUS=3,MAX_PROBES=128;
 private static final int MAX_FOREGROUND_COLUMNS=512,MAX_BACKGROUND_STATES=4096;
 private static final long BUDGET_NS=1_200_000L;
 private record SectionKey(int x,int z,int y){}
 private static final class Section {
  final int[][] layers=new int[16][];
  boolean complete;
 }
 // At most 48 MiB of color payload even if every retained section is full.
 // Chunk/section identity is independent of the player's current Y.
 private static final LinkedHashMap<SectionKey,Section> SECTIONS=
    new LinkedHashMap<>(128,.75f,true){
     @Override protected boolean removeEldestEntry(Map.Entry<SectionKey,Section> e){
      return size()>MAX_SECTIONS;
     }
    };
 private static WeakReference<ClientLevel> owner=new WeakReference<>(null);
 private static int slice=Integer.MIN_VALUE,revision,desired=Integer.MIN_VALUE;
 private static int candidateY=Integer.MIN_VALUE,candidateTicks;
 private static int centerX=Integer.MIN_VALUE,centerZ=Integer.MIN_VALUE,centerSection=Integer.MIN_VALUE;
 private static int activeCursor,refreshCursor,prefetchCursor;
 private static long lastSampleTick=Long.MIN_VALUE,lastRefresh=Long.MIN_VALUE,lastSectionRefresh=Long.MIN_VALUE;
 private static final BlockPos.MutableBlockPos POS=new BlockPos.MutableBlockPos();
 private static final class TileTask {
  final int x,z,y;
  final int[] pixels=new int[256];
  int column;
  TileTask(int x,int z,int y){this.x=x;this.z=z;this.y=y;}
 }
 private static TileTask foreground;
 private static final class SectionTask {
  final SectionKey key;
  final Section data=new Section();
  int column,y,lowest,top,bottom,floorY,floorColor;
  SectionTask(SectionKey key,ClientLevel world){
   this.key=key;bottom=Math.max(world.getMinY(),key.y()*16);
   top=Math.min(world.getMinY()+world.getHeight()-1,key.y()*16+15);
   lowest=Math.max(world.getMinY(),bottom-5);
   y=lowest;floorY=Integer.MIN_VALUE;
   for(int h=bottom;h<=top;h++)data.layers[Math.floorMod(h,16)]=new int[256];
  }
  // One state per step. Carry the last floor across adjacent heights,
  // exactly reproducing the original five-block floor search.
  boolean step(ClientLevel world){
   int x=(key.x()<<4)+(column&15),z=(key.z()<<4)+(column>>4);
   POS.set(x,y,z);
   BlockState state=world.getBlockState(POS);
   boolean fluid=!state.getFluidState().isEmpty();
   boolean solid=!fluid&&!state.getCollisionShape(world,POS).isEmpty();
   int pixel;
   if(fluid||solid){
    floorY=y;floorColor=state.getMapColor(world,POS).col;
    pixel=fluid?shade(floorColor==0?0x985136:floorColor,230)
               :shade(floorColor==0?0x505058:floorColor,76);
   }else if(floorY!=Integer.MIN_VALUE&&y-floorY<=5){
    pixel=shade(floorColor==0?0x777780:floorColor,Math.max(130,255-(y-floorY-1)*25));
   }else pixel=0xff26303a;
   if(y>=bottom)data.layers[Math.floorMod(y,16)][column]=pixel;
   if(++y>top){
    column++;y=lowest;floorY=Integer.MIN_VALUE;floorColor=0;
   }
   return column==256;
  }
 }
 private static SectionTask background;
'''+s[b:]
a=s.index(" public static int[] pixels(")
b=s.index(" private static int shade(",a)
s=s[:a]+r'''
 private static SectionKey sectionKey(int x,int z,int y){
  return new SectionKey(x,z,Math.floorDiv(y,16));
 }
 private static int[] exact(int x,int z,int y){
  Section section=SECTIONS.get(sectionKey(x,z,y));
  return section==null?null:section.layers[Math.floorMod(y,16)];
 }
 public static int[] pixels(int x,int z){
  if(slice==Integer.MIN_VALUE)return null;
  int[] current=exact(x,z,slice);
  if(current!=null)return current;
  // Same-world neighboring heights only; do not substitute surface terrain.
  for(int d=1;d<=2;d++){
   int[] lower=exact(x,z,slice-d);if(lower!=null)return lower;
   int[] upper=exact(x,z,slice+d);if(upper!=null)return upper;
  }
  return null;
 }
 private static void put(TileTask task){
  Section section=SECTIONS.computeIfAbsent(sectionKey(task.x,task.z,task.y),k->new Section());
  int at=Math.floorMod(task.y,16);
  int[] old=section.layers[at];section.layers[at]=task.pixels;
  if(task.y==slice&&!Arrays.equals(old,task.pixels))revision++;
 }
 private static void publish(SectionTask task){
  // Keep freshly sampled active data rather than replacing it with an older
  // partial snapshot assembled over several client ticks.
  Section old=SECTIONS.get(task.key);
  if(old!=null&&Math.floorDiv(slice,16)==task.key.y()){
   int index=Math.floorMod(slice,16);
   if(old.layers[index]!=null)task.data.layers[index]=old.layers[index];
  }
  task.data.complete=true;
  if(Math.floorDiv(slice,16)==task.key.y()){
   int index=Math.floorMod(slice,16);
   if(old==null||!Arrays.equals(old.layers[index],task.data.layers[index]))revision++;
  }
  SECTIONS.put(task.key,task.data);
 }
'''+s[b:]
a=s.index(" private static boolean start(ClientLevel w,")
s=s[:a]+r'''
 private static boolean startTile(ClientLevel w,int x,int z,int y,boolean overwrite){
  if(!w.hasChunk(x,z)||(!overwrite&&exact(x,z,y)!=null))return false;
  foreground=new TileTask(x,z,y);return true;
 }
 private static void sampleForeground(ClientLevel w,int y,int cx,int cz,int count,long tick,long deadline){
  int probes=0,columns=0;
  while(columns<MAX_FOREGROUND_COLUMNS&&probes<MAX_PROBES&&System.nanoTime()<deadline){
   if(foreground==null){
    boolean started=startTile(w,cx,cz,y,false);
    if(!started&&columns==0&&(lastRefresh==Long.MIN_VALUE||tick-lastRefresh>=4L)){
     lastRefresh=tick;
     int index=(refreshCursor&1)==0?(refreshCursor>>>1)%25:(refreshCursor>>>1)%count;
     refreshCursor=(refreshCursor+1)%(count*50);
     long o=offset(index);
     int x=cx+(int)(o>>32),z=cz+(int)o;
     if(exact(x,z,y)!=null)started=startTile(w,x,z,y,true);
    }
    while(!started&&probes++<MAX_PROBES&&System.nanoTime()<deadline){
     long o=offset(activeCursor);activeCursor=(activeCursor+1)%count;
     started=startTile(w,cx+(int)(o>>32),cz+(int)o,y,false);
    }
    if(!started)break;
   }
   if(!w.hasChunk(foreground.x,foreground.z)){foreground=null;continue;}
   int i=foreground.column;
   foreground.pixels[i]=color(w,(foreground.x<<4)+(i&15),(foreground.z<<4)+(i>>4),foreground.y);
   columns++;
   if(++foreground.column==256){put(foreground);foreground=null;}
  }
 }
 // Center section, then alternating sections above and below. Within
 // each band build the nearby chunks center-out. This reaches top AND
 // bottom without ever issuing chunk load requests.
 private static int sectionOffset(int index){return index==0?0:(index%2==1?(index+1)/2:-index/2);}
 private static void sampleBackground(ClientLevel w,int cx,int cz,int sy,long tick,long deadline){
  int min=Math.floorDiv(w.getMinY(),16),max=Math.floorDiv(w.getMinY()+w.getHeight()-1,16);
  int near=(NEAR_RADIUS*2+1)*(NEAR_RADIUS*2+1);
  int span=(2*Math.max(sy-min,max-sy)+1)*near;
  int probes=0,states=0;
  while(states<MAX_BACKGROUND_STATES&&probes<MAX_PROBES&&System.nanoTime()<deadline){
   if(background==null){
    SectionKey selected=null;
    while(probes++<MAX_PROBES&&System.nanoTime()<deadline){
     int i=prefetchCursor;prefetchCursor=(prefetchCursor+1)%span;
     int yy=sy+sectionOffset(i/near);
     if(yy<min||yy>max)continue;
     long o=offset(i%near);
     int x=cx+(int)(o>>32),z=cz+(int)o;
     if(!w.hasChunk(x,z))continue;
     SectionKey k=new SectionKey(x,z,yy);
     Section section=SECTIONS.get(k);
     if(section==null||!section.complete){selected=k;break;}
    }
    // Refresh a nearby cached section occasionally after initial coverage.
    // This shares the original budget, and never clears the visible cache.
    if(selected==null&&(lastSectionRefresh==Long.MIN_VALUE||tick-lastSectionRefresh>=120)){
     lastSectionRefresh=tick;
     if(w.hasChunk(cx,cz))selected=new SectionKey(cx,cz,sy);
    }
    if(selected==null)break;
    background=new SectionTask(selected,w);
   }
   if(!w.hasChunk(background.key.x(),background.key.z())){background=null;continue;}
   if(background.step(w)){publish(background);background=null;}
   states++;
  }
 }
 public static boolean tick(ClientLevel world){
  var player=Minecraft.getInstance().player;if(player==null)return false;
  int y=player.blockPosition().getY(),cx=player.blockPosition().getX()>>4,cz=player.blockPosition().getZ()>>4;
  y=Math.max(world.getMinY(),Math.min(world.getMinY()+world.getHeight()-1,y));
  int sy=Math.floorDiv(y,16);
  long tick=world.getGameTime();
  boolean newWorld=owner.get()!=world;
  if(newWorld){
   SECTIONS.clear();foreground=null;background=null;owner=new WeakReference<>(world);
   slice=desired=Integer.MIN_VALUE;candidateY=Integer.MIN_VALUE;candidateTicks=0;
   centerX=centerZ=centerSection=Integer.MIN_VALUE;
   lastSampleTick=lastRefresh=lastSectionRefresh=Long.MIN_VALUE;
   activeCursor=refreshCursor=prefetchCursor=0;revision++;
  }
  if(!newWorld&&tick==lastSampleTick)return false;
  lastSampleTick=tick;
  if(candidateY!=y){candidateY=y;candidateTicks=1;}
  else candidateTicks=Math.min(12,candidateTicks+1);
  if(desired==Integer.MIN_VALUE||Math.abs(y-desired)>=6
     ||(player.onGround()?candidateTicks>=3:candidateTicks>=12)){
   if(desired!=y){
    desired=y;activeCursor=refreshCursor=0;
    // A vertical move does NOT clear cached layers or the full-height task.
    if(foreground!=null&&foreground.y!=desired)foreground=null;
   }
  }
  if(cx!=centerX||cz!=centerZ||sy!=centerSection){
   boolean horizontal=cx!=centerX||cz!=centerZ;
   centerX=cx;centerZ=cz;centerSection=sy;prefetchCursor=0;
   if(horizontal){activeCursor=0;if(foreground!=null&&(Math.abs(foreground.x-cx)>1||Math.abs(foreground.z-cz)>1))foreground=null;}
   if(background!=null&&(Math.abs(background.key.x()-cx)>NEAR_RADIUS||Math.abs(background.key.z()-cz)>NEAR_RADIUS))background=null;
  }
  int radius=Math.max(2,Math.min(20,(V178MiniPreferences.requestedCropPixels()+31)/32+2));
  int count=(radius*2+1)*(radius*2+1);
  long begin=System.nanoTime(),deadline=begin+BUDGET_NS;
  boolean ready=exact(cx,cz,desired)!=null;
  long activeDeadline=begin+(ready?400_000L:750_000L);
  sampleForeground(world,desired,cx,cz,count,tick,activeDeadline);
  sampleBackground(world,cx,cz,sy,tick,deadline);
  // Switch to already cached height data; never clear the entire raster
  // merely because the player ascended or descended.
  boolean changed=slice!=desired&&(slice==Integer.MIN_VALUE||exact(cx,cz,desired)!=null);
  if(changed){slice=desired;revision++;}
  return changed||newWorld;
 }
}
'''
# A dug shaft may expose the exact player column to the sky. Recognize
# surrounding terrain as well, without mistaking a single cliff or tree
# for an underground area. Use only loaded columns and a bounded number
# of heightmap lookups; no additional chunk requests or render work.
old="  boolean covered=roofCovered(world,at,(int)Math.floor(player.getEyeY()));"
assert s.count(old)==1
s=s.replace(old,r'''  int eyeY=(int)Math.floor(player.getEyeY());
  boolean covered=roofCovered(world,at,eyeY);
  if(!covered)covered=xsxEnclosedShaft(world,at,eyeY);''',1)
old=" public static boolean active(ClientLevel world){"
assert s.count(old)==1
s=s.replace(old,r''' private static boolean xsxEnclosedShaft(ClientLevel world,BlockPos at,int eyeY){
  int x=at.getX(),z=at.getZ(),loaded=0,high=0,quadrants=0;
  // Tight freshly dug shafts: detect their actual walls even if the
  // heightmap has not yet caught up with the block update.
  int walls=0;
  for(int d=0;d<4;d++){
   int nx=x+(d==0?1:d==1?-1:0),nz=z+(d==2?1:d==3?-1:0);
   if(!world.hasChunk(nx>>4,nz>>4))continue;
   BlockState side=world.getBlockState(ROOF_POS.set(nx,eyeY,nz));
   BlockState above=world.getBlockState(ROOF_POS.set(nx,eyeY+1,nz));
   if(side.is(BlockTags.LEAVES)||side.is(BlockTags.LOGS)||!side.getFluidState().isEmpty()
      ||side.getCollisionShape(world,ROOF_POS.set(nx,eyeY,nz)).isEmpty())continue;
   if(above.is(BlockTags.LEAVES)||above.is(BlockTags.LOGS)||!above.getFluidState().isEmpty()
      ||above.getCollisionShape(world,ROOF_POS.set(nx,eyeY+1,nz)).isEmpty())continue;
   walls++;
  }
  if(walls>=3)return true;
  // Eight samples around a 5x5 area, only when directly overhead is open.
  for(int dz=-2;dz<=2;dz+=2)for(int dx=-2;dx<=2;dx+=2){
   if(dx==0&&dz==0)continue;
   int nx=x+dx,nz=z+dz;
   if(!world.hasChunk(nx>>4,nz>>4))continue;
   loaded++;
   int top=world.getHeight(Heightmap.Types.MOTION_BLOCKING,nx,nz)-1;
   if(top<eyeY+1)continue;
   BlockState surface=world.getBlockState(ROOF_POS.set(nx,top,nz));
   if(surface.is(BlockTags.LEAVES)||surface.is(BlockTags.LOGS)
      ||!surface.getFluidState().isEmpty())continue;
   if(surface.getCollisionShape(world,ROOF_POS).isEmpty())continue;
   high++;
   if(dx<0)quadrants|=1;if(dx>0)quadrants|=2;
   if(dz<0)quadrants|=4;if(dz>0)quadrants|=8;
  }
  return loaded>=6&&high>=5&&high*4>=loaded*3&&quadrants==15;
 }
 public static boolean active(ClientLevel world){''',1)
assert "if(!covered)covered=xsxEnclosedShaft(world,at,eyeY);" in s
p.write_text(s,"utf8")
assert "MAX_SECTIONS=3072" in s and "NEAR_RADIUS=3" in s
assert "BUDGET_NS=1_200_000L" in s and "SECTIONS.clear()" in s
assert s.count("SECTIONS.clear()")==1 and "if(newWorld)" in s
assert "world.getChunk(" not in s and "w.getChunk(" not in s
assert "floorY!=Integer.MIN_VALUE&&y-floorY<=5" in s
assert "sectionOffset(i/near)" in s
print("V179_V24_CAVE_CHUNK_SECTION_FULL_HEIGHT_BOUNDED_CACHE_SOURCE_PASS")
