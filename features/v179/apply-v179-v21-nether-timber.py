#!/usr/bin/env python3
"""v21: plan full connected Nether canopy, then break in bounded server batches."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
p=J/"multitool/MultitoolItem.java";s=p.read_text("utf8")
a=s.index(" private static void xsxNetherTimber(")
s=s[:a]+r'''
 // The former 256-block foliage cap left large Nether crowns unfinished.
 // Keep the existing trunk envelope and bound the connected canopy to it.
 private static final int NETHER_CROWN_LIMIT=2048, NETHER_TICK_BUDGET=16;
 private record TimberJob(ServerLevel world,ServerPlayer player,ItemStack tool,Block stem,
                          boolean crimson,ArrayDeque<BlockPos> stems,ArrayDeque<BlockPos> canopy){}
 private static final ArrayDeque<TimberJob> NETHER_JOBS=new ArrayDeque<>();
 private static void xsxNetherTimber(ServerLevel w,ServerPlayer p,ItemStack tool,BlockState original,BlockPos root){
  if(!xsxTimberAllowed(w,p,root)||NETHER_JOBS.size()>=32)return;
  for(var job:NETHER_JOBS)if(job.player()==p)return;
  boolean crimson=original.is(Blocks.CRIMSON_STEM);
  Block stem=crimson?Blocks.CRIMSON_STEM:Blocks.WARPED_STEM;
  var seen=new HashSet<BlockPos>();
  var trunks=new ArrayDeque<BlockPos>();
  var queue=new ArrayDeque<BlockPos>();
  var foliage=new ArrayDeque<BlockPos>();
  var frontier=new ArrayDeque<BlockPos>();
  var crownSeen=new HashSet<BlockPos>();
  seen.add(root.immutable());queue.add(root.immutable());
  while(!queue.isEmpty()&&trunks.size()<LOG_LIMIT){
   BlockPos at=queue.removeFirst();
   if(!at.equals(root))trunks.addLast(at);
   for(int dx=-1;dx<=1;dx++)for(int dy=-1;dy<=1;dy++)for(int dz=-1;dz<=1;dz++){
    if(dx==0&&dy==0&&dz==0)continue;
    BlockPos next=at.offset(dx,dy,dz);
    if(!xsxTimberBounds(next,root)||!seen.add(next)||!xsxTimberAllowed(w,p,next))continue;
    BlockState n=w.getBlockState(next);
    if(n.is(stem)&&trunks.size()+queue.size()<LOG_LIMIT-1)queue.addLast(next);
    else if(xsxNetherCanopy(n,crimson)&&crownSeen.add(next))frontier.addLast(next);
   }
  }
  if(frontier.isEmpty())return;
  // Plan before changing the blocks, so removal cannot disconnect the next
  // layer of foliage. Keep shroomlights even at the outer edge of a crown.
  while(!frontier.isEmpty()&&foliage.size()<NETHER_CROWN_LIMIT){
   BlockPos at=frontier.removeFirst();foliage.addLast(at);
   for(int dx=-1;dx<=1;dx++)for(int dy=-1;dy<=1;dy++)for(int dz=-1;dz<=1;dz++){
    if(dx==0&&dy==0&&dz==0)continue;
    BlockPos next=at.offset(dx,dy,dz);
    if(!xsxTimberBounds(next,root)||!crownSeen.add(next)||!xsxTimberAllowed(w,p,next))continue;
    if(xsxNetherCanopy(w.getBlockState(next),crimson)&&foliage.size()+frontier.size()<NETHER_CROWN_LIMIT)
     frontier.addLast(next);
   }
  }
  NETHER_JOBS.addLast(new TimberJob(w,p,tool,stem,crimson,trunks,foliage));
 }
 @net.neoforged.fml.common.EventBusSubscriber(modid="obsidiannetwork")
 public static final class NetherTimberEvents {
  @net.neoforged.bus.api.SubscribeEvent
  public static void tick(net.neoforged.neoforge.event.tick.ServerTickEvent.Post event){
   if(NETHER_JOBS.isEmpty())return;
   long deadline=System.nanoTime()+1_300_000L;
   int budget=NETHER_TICK_BUDGET;
   while(budget-->0&&!NETHER_JOBS.isEmpty()&&System.nanoTime()<deadline){
    var job=NETHER_JOBS.removeFirst();
    var p=job.player();var w=job.world();var tool=job.tool();
    if(p.isRemoved()||p.level()!=w||p.getMainHandItem()!=tool||tool.isEmpty()||!p.getAbilities().mayBuild)continue;
    boolean trunk=!job.stems().isEmpty();
    BlockPos at=trunk?job.stems().removeFirst():job.canopy().pollFirst();
    if(at==null)continue;
    if(xsxTimberAllowed(w,p,at)){
     var live=w.getBlockState(at);
     if(trunk?live.is(job.stem()):xsxNetherCanopy(live,job.crimson())){
      CHAIN.set(true);
      try{p.gameMode.destroyBlock(at);}
      finally{CHAIN.remove();}
     }
    }
    if(!job.stems().isEmpty()||!job.canopy().isEmpty())NETHER_JOBS.addLast(job);
   }
  }
  @net.neoforged.bus.api.SubscribeEvent
  public static void stopped(net.neoforged.neoforge.event.server.ServerStoppedEvent event){NETHER_JOBS.clear();}
 }
}
'''
# Wart blocks are hoe-mineable; make the Multitool the right tool too.
a="return s.is(BlockTags.MINEABLE_WITH_PICKAXE)||s.is(BlockTags.MINEABLE_WITH_AXE)||s.is(BlockTags.MINEABLE_WITH_SHOVEL);"
assert s.count(a)==1
s=s.replace(a,a[:-1]+"||xsxNetherCanopy(s,true)||xsxNetherCanopy(s,false);")
p.write_text(s,"utf8")
print("V179_V21_NETHER_TIMBER_FULL_CROWN_2048_BOUNDED_QUEUE_SOURCE_PASS")
