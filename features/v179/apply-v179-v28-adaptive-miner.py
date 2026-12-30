#!/usr/bin/env python3
"""Adaptive per-world mining work budget; retain break/scan caps and all guards."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/mining"
p=J/"V28MinerBudget.java";assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.mining;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
@EventBusSubscriber(modid="obsidiannetwork")
public final class V28MinerBudget {
 private static long started;
 private static double averageMs=30D,lastMs=30D;
 private static long usedNs,workStarted;
 private static long tickAllowance=6_000_000L;
 private V28MinerBudget(){}
 public static long allowance(double ms){
  if(!Double.isFinite(ms)||ms>=48D)return 2_500_000L;
  if(ms>=40D)return 4_000_000L;
  if(ms>=32D)return 6_000_000L;
  if(ms>=24D)return 9_000_000L;
  return 12_000_000L;
 }
 public static long allowance(){return tickAllowance;}
 // Shared across all dimensions, but only actual builder execution is charged.
 // Other block entities and time spent between builder invocations do not
 // consume the budget. Single admitted edits may finish atomically.
 public static void startWork(){workStarted=System.nanoTime();}
 public static void finishWork(){
  if(workStarted!=0L){usedNs+=Math.max(0L,System.nanoTime()-workStarted);workStarted=0L;}
 }
 public static boolean available(){
  long current=workStarted==0L?0L:Math.max(0L,System.nanoTime()-workStarted);
  return usedNs+current<tickAllowance;
 }
 @SubscribeEvent public static void begin(ServerTickEvent.Pre event){
  started=System.nanoTime();usedNs=0L;workStarted=0L;
  tickAllowance=allowance(Math.max(averageMs,lastMs));
 }
 @SubscribeEvent public static void end(ServerTickEvent.Post event){
  if(started==0L)return;
  long total=Math.max(0L,System.nanoTime()-started);
  // Estimate the server's non-builder workload so successful mining does
  // not itself collapse the next tick's allowance. A genuinely overloaded
  // tick still reduces the next allowance immediately.
  double measured=Math.max(0L,total-usedNs)/1_000_000D;
  lastMs=total>=50_000_000L?Math.max(measured,40D):measured;
  if(total>=60_000_000L)lastMs=Math.max(lastMs,48D);
  started=0L;averageMs=averageMs*.9D+measured*.1D;
 }
 @SubscribeEvent public static void stop(ServerStoppedEvent event){
  started=usedNs=workStarted=0L;averageMs=lastMs=30D;tickAllowance=6_000_000L;
 }
}
''',"utf8")
p=J/"V178MiningBuilderBE.java";s=p.read_text("utf8")
def once(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
once("GLOBAL_MINER_TIME_BUDGET_NS=1_300_000L","GLOBAL_MINER_TIME_BUDGET_NS=12_000_000L")
# Keep the world-local operation caps but replace its elapsed wall-clock
# deadline with a server-wide meter of actual builder execution.
once("  long deadline;","  // CPU time is tracked centrally by V28MinerBudget.")
once("t.deadline=System.nanoTime()+GLOBAL_MINER_TIME_BUDGET_NS;",
     "// V31: shared actual mining work meter is reset by ServerTickEvent.Pre.")
once("return t.remain>0&&System.nanoTime()<t.deadline;",
     "return t.remain>0&&V28MinerBudget.available();")
once("if(active)mineTick(level,at,state,machine);",
r'''if(active){
    V28MinerBudget.startWork();
    try{mineTick(level,at,state,machine);}
    finally{V28MinerBudget.finishWork();}
   }''')
# Distinguish a normal end-of-tick quota from a genuinely stalled machine.
# Keep real pauses (output, energy, chunk loading, claims) visible immediately.
once('private String xsxPause="";','private String xsxPause="";\\n private int xsxBudgetStallTicks;'.replace('\\n','\n'))
once('return xsxPause.isEmpty()?"MINING":xsxPause;',
     'return xsxPause.isEmpty()||("WAITING FOR TPS BUDGET".equals(xsxPause)&&xsxBudgetStallTicks<10)?"MINING":xsxPause;')
once("if(machine.cursor!=before)machine.setChanged();",
r'''if(machine.cursor!=before)machine.setChanged();
   if("WAITING FOR TPS BUDGET".equals(machine.xsxPause)&&machine.cursor==before)
    machine.xsxBudgetStallTicks=Math.min(10,machine.xsxBudgetStallTicks+1);
   else{
    machine.xsxBudgetStallTicks=0;
    if("WAITING FOR TPS BUDGET".equals(machine.xsxPause))machine.xsxPause="";
   }''')
assert "V28MinerBudget.available()" in s and "V28MinerBudget.finishWork()" in s
assert "System.nanoTime()<t.deadline" not in s
# Keep all existing world/claim gates and the fixed operation caps.
assert 'Integer.getInteger("xsxlabs.mining.globalBreaks",128)' in s
assert "scanRemain=2048" in s
assert "V178Claims.mayMachineMine" in s
p.write_text(s,"utf8")
print("V179_V31_MINER_ACTUAL_WORK_SHARED_25_4_6_9_12_MS_STALL_DEBOUNCE_SOURCE_PASS")
