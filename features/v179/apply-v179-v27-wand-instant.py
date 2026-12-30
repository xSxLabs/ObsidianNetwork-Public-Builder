#!/usr/bin/env python3
"""Immediate Wand execution with shared tick cap and demand-driven authorized FE.
No elapsed-time throttle on Wand placement; all other tools retain their budget."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
p=J/"building/V179BuilderJobs.java";s=p.read_text("utf8")
def once(a,b):
 global s
 assert s.count(a)==1,(a[:160],s.count(a))
 s=s.replace(a,b,1)
once("NORMAL_TICK_NS=1_300_000L,WAND_TICK_NS=10_000_000L;",
     """NORMAL_TICK_NS=1_300_000L;
 private static int xsxWandTick=Integer.MIN_VALUE,xsxWandRemaining=WAND_PER_TICK;
 private static boolean xsxDraining;
 private static void xsxBeginWandTick(int tick){
  if(xsxWandTick!=tick){xsxWandTick=tick;xsxWandRemaining=WAND_PER_TICK;}
 }""")
once("Job predecessor;boolean finished;","Job predecessor;boolean finished;int xsxChargeTick=Integer.MIN_VALUE;")
once("  JOBS.addLast(job);return true;","""  JOBS.addLast(job);
  // NeoForge owns the snapshot capture during Item.useOn. Queue until the
  // normal server tick rather than entering a nested block transaction.
  if(fastWand(job)&&!xsxWorldBusy(w))xsxDrain(true,w.getServer().getTickCount());
  return true;""")
once("JOBS.clear();HISTORY.clear();","JOBS.clear();HISTORY.clear();xsxWandTick=Integer.MIN_VALUE;xsxWandRemaining=WAND_PER_TICK;xsxDraining=false;")
once(""" @SubscribeEvent public static void tick(ServerTickEvent.Post e){
  if(JOBS.isEmpty())return;
  boolean fast=false;
  for(Job j:JOBS)if(fastWand(j)){fast=true;break;}
  int budget=fast?WAND_PER_TICK:PER_TICK,normalBudget=PER_TICK,paused=0;
  long start=System.nanoTime();
  long deadline=start+(fast?WAND_TICK_NS:NORMAL_TICK_NS);
  while(budget>0&&!JOBS.isEmpty()&&System.nanoTime()<deadline){""",
""" @SubscribeEvent public static void tick(ServerTickEvent.Post e){
  xsxDrain(false,e.getServer().getTickCount());
 }
 private static void xsxDrain(boolean wandOnly,int tick){
  if(JOBS.isEmpty()||xsxDraining)return;
  xsxBeginWandTick(tick);
  xsxDraining=true;
  try{
  int normalBudget=PER_TICK,paused=0;
  long start=System.nanoTime();
  while(!JOBS.isEmpty()&&(xsxWandRemaining>0||
       (!wandOnly&&normalBudget>0&&System.nanoTime()-start<NORMAL_TICK_NS))){""")
once("   if(!fastWand(j)&&(normalBudget<=0||System.nanoTime()-start>=NORMAL_TICK_NS)){",
"""   if((fastWand(j)&&xsxWandRemaining<=0)||
      (!fastWand(j)&&(wandOnly||normalBudget<=0||System.nanoTime()-start>=NORMAL_TICK_NS))){""")
once("   if(!xsxHasEnergy(j)){","""   if(fastWand(j)&&j.xsxChargeTick!=tick){
    j.xsxChargeTick=tick;
    long needed=Math.min(dev.obsidiannetwork.core.EnergyTool.capacity(j.liveTool),
        (long)(j.changes.size()-j.index)*V179BuildingConfig.cost());
    if(dev.obsidiannetwork.core.EnergyTool.energy(j.liveTool)<needed)
     dev.obsidiannetwork.wireless.WirelessPlayerCharging.xsxSupplyActiveWand(j.player,j.liveTool,needed);
   }
   if(!xsxHasEnergy(j)){""")
once("   budget--;\n   if(!fastWand(j))normalBudget--;",
     "   if(fastWand(j))xsxWandRemaining--;else normalBudget--;")
# The preceding overlay inserts a blank line before xsxSameTool.
# Match the method boundary, irrespective of indentation and blank lines.
pattern=r'(?m)^([ \t]*)\}\s*\n[ \t]*\}\s*\n([ \t]*private static boolean xsxSameTool\(Job j\)\{)'
s,n=re.subn(pattern,lambda m:m.group(1)+"}\n  }finally{xsxDraining=false;}\n }\n\n"+m.group(2),s)
assert n==1,("xsxDrain closing boundary",n)
# A queued job must not consume its cursor, materials or FE while another
# operation owns the world snapshot transaction. Keep the existing global
# caps and round-robin skip behavior. Never clear another owner's snapshots.
once(" private static boolean xsxSameTool(Job j){",r''' private static boolean xsxWorldBusy(ServerLevel w){
  return w.captureBlockSnapshots||!w.capturedBlockSnapshots.isEmpty()||w.restoringBlockSnapshots;
 }
 private static boolean xsxSameTool(Job j){''')
once("   if(fastWand(j)&&j.xsxChargeTick!=tick){",r'''   if(xsxWorldBusy(j.world)){
    JOBS.addLast(j);
    if(++paused>=JOBS.size())break;
    continue;
   }
   if(fastWand(j)&&j.xsxChargeTick!=tick){''')
# If a protection or placement callback starts capture after the precheck,
# preserve the attempted cell and retry on a later tick. Count the attempt
# against the existing work cap; stop this drain to avoid a busy-spin.
once('   if(j.index<j.changes.size())JOBS.addLast(j);',r'''   if(j.failure.equals("World edit busy.")){
    j.index--;j.failure="";JOBS.addLast(j);break;
   }
   if(j.index<j.changes.size())JOBS.addLast(j);''')
# The pre-existing apply() guard remains the final owner check.
once('if(w.captureBlockSnapshots||!w.capturedBlockSnapshots.isEmpty()){',
     'if(xsxWorldBusy(w)){')
assert s.index("if(xsxWorldBusy(j.world))")<s.index("Change c=j.changes.get(j.index++);")
assert "if(fastWand(job)&&!xsxWorldBusy(w))" in s
# Updating the private comparison snapshot does not mutate the live tool.
# Avoid copying it on every successful placement while FE changes.
once("  var before=j.tool.copy();","  var before=j.tool;")
assert "EnergyTool.consume(j.liveTool,V179BuildingConfig.cost())" in s
assert "if(held!=j.liveTool)return false;" in s and "ItemStack.matches(held,before)" in s
assert "MAX_WAND_PER_PLAYER=2" in s and "WAND_PER_TICK=1024" in s
assert "WAND_TICK_NS" not in s
p.write_text(s,"utf8")
p=J/"wireless/WirelessPlayerCharging.java";s=p.read_text("utf8")
once(" static int chargeOne(ServerPlayer player,String network,ItemStack stack,int budget){",
r''' // Active Wand demand only. The player must have authorized hotbar
 // charging; the existing transactional draw still enforces source stock,
 // network isolation and transmitter limits. No free FE or forced chunks.
 public static void xsxSupplyActiveWand(ServerPlayer player,ItemStack stack,long needed){
  if(player.getMainHandItem()!=stack
     ||!(stack.getItem() instanceof dev.obsidiannetwork.building.V179BuildingTool tool)
     ||tool.kind()!=dev.obsidiannetwork.building.V179BuildingTool.Kind.WAND)return;
  long target=Math.min(needed,EnergyTool.capacity(stack));
  int remaining=(int)Math.min(Integer.MAX_VALUE,Math.max(0L,target-EnergyTool.energy(stack)));
  if(remaining<=0)return;
  var server=player.level().getServer();
  for(var network:WirelessNetworkData.get(server).available(player)){
   if((network.chargingMask()&WirelessNetworkData.HOTBAR)==0||
      WirelessEnergyRuntime.available(server,network.id())<=0)continue;
   remaining-=chargeOne(player,network.id(),stack,remaining);
   if(remaining<=0)break;
  }
 }
 static int chargeOne(ServerPlayer player,String network,ItemStack stack,int budget){''')
p.write_text(s,"utf8")
print("V179_V27_INSTANT_WAND_SHARED_TICK_CAP_AUTHORIZED_DEMAND_CHARGE_SOURCE_PASS")
