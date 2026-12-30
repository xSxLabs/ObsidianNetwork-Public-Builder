#!/usr/bin/env python3
"""Server-only schematics: compact, asynchronously prepared visible shell.
Do not expand a 30-million-voxel plan on the client or the render thread."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a[:150],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
p=J/"schematic/V27SchematicPreview.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.schematic;
import dev.obsidiannetwork.item.NetworkBlueprintItem;
import dev.obsidiannetwork.ObsidianNetwork;
import java.util.*;
import java.util.concurrent.*;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V27SchematicPreview {
 public static final String KEY="xsxlabs_schem_preview_v27";
 public static final int MAX_SAMPLES=1536,MAX_CHARS=60000;
 private static final Set<UUID> PENDING=new HashSet<>();
 private static final ExecutorService WORKER=Executors.newSingleThreadExecutor(r->{
  Thread t=new Thread(r,"xsxlabs-schematic-preview");t.setDaemon(true);return t;
 });
 private V27SchematicPreview(){}
 // Reservoir sample of real exposed blocks, bounded memory irrespective of volume.
 public static String sample(V177SchematicStore.Plan plan){
  int sx=plan.width(),sz=plan.length(),sy=plan.height(),plane=sx*sz;
  int[] chosen=new int[MAX_SAMPLES];int seen=0,size=0;
  var random=new Random(27L);
  int volume=plan.volume();
  boolean[] air=new boolean[plan.states().length];
  String[] serialized=new String[air.length];
  for(int i=0;i<air.length;i++)air[i]=plan.states()[i].isAir();
  int[] indices=plan.indices();
  for(int n=0;n<volume;n++){
   if(air[indices[n]])continue;
   int x=n%sx,z=(n/sx)%sz,y=n/plane;
   if(x>0&&x<sx-1&&z>0&&z<sz-1&&y>0&&y<sy-1
      &&!air[indices[n-1]]&&!air[indices[n+1]]
      &&!air[indices[n-sx]]&&!air[indices[n+sx]]
      &&!air[indices[n-plane]]&&!air[indices[n+plane]])continue;
   seen++;
   if(size<MAX_SAMPLES)chosen[size++]=n;
   else{int r=random.nextInt(seen);if(r<MAX_SAMPLES)chosen[r]=n;}
  }
  Arrays.sort(chosen,0,size);
  StringBuilder out=new StringBuilder("v1;");
  for(int i=0;i<size;i++){
   int n=chosen[i],palette=indices[n];
   String state=serialized[palette];
   if(state==null)serialized[palette]=state=V177SchematicStore.serialize(plan.states()[palette]);
   if(out.length()+state.length()+20>MAX_CHARS)break;
   out.append(n).append('|').append(state).append(';');
  }
  return out.toString();
 }
 public static Map<Integer,BlockState> decode(String raw,int volume){
  if(raw==null||!raw.startsWith("v1;")||raw.length()>MAX_CHARS)return Map.of();
  Map<Integer,BlockState> out=new LinkedHashMap<>();
  for(String entry:raw.substring(3).split(";",MAX_SAMPLES+1)){
   int sep=entry.indexOf('|');if(sep<1)continue;
   try{
    int n=Integer.parseInt(entry.substring(0,sep));
    if(n<0||n>=volume)continue;
    BlockState state=V177SchematicStore.toState(entry.substring(sep+1));
    if(!state.isAir())out.put(n,state);
   }catch(RuntimeException ignored){}
   if(out.size()>=MAX_SAMPLES)break;
  }
  return out;
 }
 @SubscribeEvent public static void tick(PlayerTickEvent.Post event){
  if(!(event.getEntity() instanceof ServerPlayer player)||player.tickCount%20!=0)return;
  ItemStack held=player.getMainHandItem();
  if(!held.is(ObsidianNetwork.NETWORK_BLUEPRINT.get()))return;
  String id=NetworkBlueprintItem.read(held,"xsxlabs_schem_id");
  if(id.isBlank()||!NetworkBlueprintItem.read(held,KEY).isBlank())return;
  UUID owner=player.getUUID();
  if(PENDING.size()>=4||!PENDING.add(owner))return;
  var server=player.level().getServer();
  CompletableFuture.supplyAsync(()->{
   var plan=V177SchematicStore.lookup(id);
   return plan==null?"v1;":sample(plan);
  },WORKER).whenComplete((data,error)->server.execute(()->{
   PENDING.remove(owner);
   if(error!=null||data==null||player.isRemoved())return;
   ItemStack current=player.getMainHandItem();
   if(current.is(ObsidianNetwork.NETWORK_BLUEPRINT.get())
       &&id.equals(NetworkBlueprintItem.read(current,"xsxlabs_schem_id"))
       &&NetworkBlueprintItem.read(current,KEY).isBlank()){
    NetworkBlueprintItem.write(current,KEY,data);
    player.getInventory().setChanged();
   }
  }));
 }
}
''',"utf8")
def expose_parser(s):
 # Earlier overlays may already expose the shared blockstate parser.
 pattern=r'(?m)^([ \t]*)(?:(?:private|public|protected)\s+)?static\s+BlockState\s+toState\s*\(\s*String\s+\w+\s*\)'
 s,n=re.subn(pattern,lambda m:m.group(1)+"public "+re.sub(r'^(?:private|public|protected)\s+','',m.group(0).strip(),count=1),s)
 assert n==1,("schematic state parser declaration",n)
 return s
edit("schematic/V177SchematicStore.java",expose_parser)
# Reuse the existing world renderer's anchor, rotation, mirror, loaded chunk,
# blocked-cell colouring and draw logic. Never call server store on client.
def renderer(s):
 s=once(s," private static java.util.List<Integer> b392Surface=java.util.List.of();"," private static java.util.List<Integer> b392Surface=java.util.List.of();\n private static java.util.Map<Integer,BlockState> xsxV27Preview=java.util.Map.of();")
 s=once(s,"   b392Ids=NetworkBlueprintItem.blocks(held);",r'''   String external=NetworkBlueprintItem.read(held,"xsxlabs_schem_id");
   xsxV27Preview=external.isBlank()?java.util.Map.of():
      dev.obsidiannetwork.schematic.V27SchematicPreview.decode(
       NetworkBlueprintItem.read(held,dev.obsidiannetwork.schematic.V27SchematicPreview.KEY),(int)volume);
   b392Ids=external.isBlank()?NetworkBlueprintItem.blocks(held):java.util.List.of();''')
 s=once(s,"   b392Surface=shell;","   b392Surface=xsxV27Preview.isEmpty()?shell:new java.util.ArrayList<>(xsxV27Preview.keySet());")
 # Legacy renderer obtains an item ID from the decoded plan, then applies
 # serialized state properties. Use sparse state at the same absolute index.
 # Locate exact get(n) expression in the blueprint loop (never expand plan).
 start=s.index("  for(int i=0;i<b392Surface.size()")
 end=s.index("   // B392_BLUEPRINT_BLOCKED_VISIBLE",start)
 loop=s[start:end]
 assert "ids.get(n)" in loop,loop[:2000]
 loop=loop.replace("ids.get(n)","(xsxV27Preview.containsKey(n)?net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(xsxV27Preview.get(n).getBlock()).toString():ids.get(n))")
 # Insert saved state before native mirror/rotation transforms.
 m=re.search(r'(?m)^([ \t]*)(?:if\s*\(rot\s*(?:>=\s*4|>\s*3|&\s*4)|for\s*\(int rotationStep)',loop)
 assert m,loop
 loop=loop[:m.start()]+m.group(1)+"if(xsxV27Preview.containsKey(n))state=xsxV27Preview.get(n);\n"+loop[m.start():]
 return s[:start]+loop+s[end:]
edit("client/V173WorldGhostRenderer.java",renderer)
print("V179_V27_EXTERNAL_SCHEMATIC_BOUNDED_CLIENT_SURFACE_PREVIEW_SOURCE_PASS")
