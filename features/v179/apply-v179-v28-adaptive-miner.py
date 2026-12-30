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
 private V28MinerBudget(){}
 public static long allowance(double ms){
  if(!Double.isFinite(ms)||ms>=45D)return 1_300_000L;
  if(ms>=35D)return 2_000_000L;
  if(ms>=25D)return 3_000_000L;
  return 5_000_000L;
 }
 public static long allowance(){return allowance(Math.max(averageMs,lastMs));}
 @SubscribeEvent public static void begin(ServerTickEvent.Pre event){started=System.nanoTime();}
 @SubscribeEvent public static void end(ServerTickEvent.Post event){
  if(started==0L)return;
  double measured=Math.max(0L,System.nanoTime()-started)/1_000_000D;
  started=0L;lastMs=measured;averageMs=averageMs*.9D+measured*.1D;
 }
 @SubscribeEvent public static void stop(ServerStoppedEvent event){started=0L;averageMs=lastMs=30D;}
}
''',"utf8")
p=J/"V178MiningBuilderBE.java";s=p.read_text("utf8")
def once(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
once("GLOBAL_MINER_TIME_BUDGET_NS=1_300_000L","GLOBAL_MINER_TIME_BUDGET_NS=3_000_000L")
once("t.deadline=System.nanoTime()+GLOBAL_MINER_TIME_BUDGET_NS;",
     "t.deadline=System.nanoTime()+V28MinerBudget.allowance();")
# Keep all existing world/claim gates and the fixed operation caps.
assert 'Integer.getInteger("xsxlabs.mining.globalBreaks",128)' in s
assert "scanRemain=2048" in s
assert "V178Claims.mayMachineMine" in s
p.write_text(s,"utf8")
print("V179_V28_MINER_ADAPTIVE_13_2_3_5_MS_SOURCE_PASS")
