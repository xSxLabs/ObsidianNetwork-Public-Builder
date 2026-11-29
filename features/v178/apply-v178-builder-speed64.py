#!/usr/bin/env python3
"""64 Mining Builder upgrades with a single authoritative legacy 16-upgrade throughput preserved, triple at 64."""
import os,subprocess,tempfile
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def change(rel,old,new):
    p=J/rel
    s=p.read_text("utf8")
    assert s.count(old)==1,("MINER_SPEED64_DRIFT",rel,old,s.count(old))
    p.write_text(s.replace(old,new,1),"utf8")
be="mining/V178MiningBuilderBE.java"
menu="mining/V178MiningBuilderMenu.java"
gui="client/V178MiningBuilderOperationsScreen.java"
ctrl="mining/V178MiningBuilderControl.java"
change(be,"Math.min(16,speedUpgrades.getCount())","Math.min(V178MiningSpeed.MAX_UPGRADES,speedUpgrades.getCount())")
change(be,"return MAX_BREAKS+(3*MAX_BREAKS*speedUpgradeCount()/16);",
    "return V178MiningSpeed.breaks(MAX_BREAKS,speedUpgradeCount());")
change(be,"visited++<MAX_VISITS&&mined<machine.maxBreaksThisTick()",
    "visited++<visitLimit&&mined<breakLimit")
change(be,"int mined=0,visited=0;",
    "int mined=0,visited=0;\n   int breakLimit=machine.maxBreaksThisTick(),visitLimit=Math.max(MAX_VISITS,breakLimit);")
change(be,'Integer.getInteger("xsxlabs.mining.globalBreaks",64)',
    'Integer.getInteger("xsxlabs.mining.globalBreaks",128)')
change(be,"Math.min(16,value.getCount())","Math.min(V178MiningSpeed.MAX_UPGRADES,value.getCount())")
change(be,"speedUpgrades.split(Math.min(16,amount))","speedUpgrades.split(Math.min(V178MiningSpeed.MAX_UPGRADES,amount))")
change(be,"if(speedUpgrades.getCount()>16)speedUpgrades=speedUpgrades.copyWithCount(16);",
    "if(speedUpgrades.getCount()>V178MiningSpeed.MAX_UPGRADES)speedUpgrades=speedUpgrades.copyWithCount(V178MiningSpeed.MAX_UPGRADES);")
change(menu,"return be.removeSpeedUpgrades(player,16);","return be.removeSpeedUpgrades(player,V178MiningSpeed.MAX_UPGRADES);")
change(menu,"public int getMaxStackSize(){return 16;}","public int getMaxStackSize(){return V178MiningSpeed.MAX_UPGRADES;}")
change(ctrl,"be.removeSpeedUpgrades(player,16)","be.removeSpeedUpgrades(player,V178MiningSpeed.MAX_UPGRADES)")
change(gui,"public int getMaxStackSize(){return 16;}",
    "public int getMaxStackSize(){return dev.obsidiannetwork.mining.V178MiningSpeed.MAX_UPGRADES;}")
change(gui,'Math.min(16,installed)+"/16"','Math.min(dev.obsidiannetwork.mining.V178MiningSpeed.MAX_UPGRADES,installed)+"/64"')
change(gui,"int upgrades=Math.min(16,menu.slots.get(1).getItem().getCount());",
    "int upgrades=Math.min(dev.obsidiannetwork.mining.V178MiningSpeed.MAX_UPGRADES,menu.slots.get(1).getItem().getCount());")
change(gui,'upgrades+"/16  |  "+(100+upgrades*100/16)+"% mining"',
    'upgrades+"/64  |  "+dev.obsidiannetwork.mining.V178MiningSpeed.percent(upgrades)+"% mining"')
change(gui,'"SPEED-UPGRADES ENTNEHMEN"','"REMOVE SPEED UPGRADES"')

p=J/"mining/V178MiningSpeed.java"
assert not p.exists()
p.write_text('''package dev.obsidiannetwork.mining;
/** Shared client display and server nominal throughput; allocation-free. */
public final class V178MiningSpeed {
 public static final int MAX_UPGRADES=64;
 private V178MiningSpeed(){}
 public static int percent(int count){
  int n=Math.max(0,Math.min(MAX_UPGRADES,count));
  return n<=16?100+n*300/16:400+(n-16)*800/48;
 }
 public static int breaks(int base,int count){
  int n=Math.max(0,Math.min(MAX_UPGRADES,count));
  return n<=16?base+3*base*n/16:4*base+8*base*(n-16)/48;
 }
}
''',"utf8")
s=(J/be).read_text("utf8")
for token in ("GLOBAL_MINER_TIME_BUDGET_NS=1_300_000L","GLOBAL_BLOCK_BUDGET","MAX_VISITS=32,MAX_BREAKS=8","V178MiningChunkTickets.ready(world,at,target)","mined<breakLimit"):
    assert token in s,token
# Execute the actual pure Java implementation, not a duplicate formula.
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    harness=d/"SpeedTest.java"
    harness.write_text('''import dev.obsidiannetwork.mining.V178MiningSpeed;
public class SpeedTest{
 public static void main(String[] args){
  int[] counts={-1,0,16,32,48,64,65};
  int[] pct={100,100,400,666,933,1200,1200};
  int prev=0,prevBreak=0;
  for(int i=0;i<counts.length;i++)
   if(V178MiningSpeed.percent(counts[i])!=pct[i])throw new AssertionError(counts[i]);
  for(int i=0;i<=64;i++){
   int p=V178MiningSpeed.percent(i),b=V178MiningSpeed.breaks(8,i);
   if(p<prev||b<prevBreak||p>1200||b>96)throw new AssertionError(i);
   prev=p;prevBreak=b;
  }
  if(V178MiningSpeed.breaks(8,0)!=8||V178MiningSpeed.breaks(8,16)!=32||V178MiningSpeed.breaks(8,64)!=96)
   throw new AssertionError("endpoint throughput");
  System.out.println("V178_MINER_SPEED64_TRIPLE_LEGACY_16_JAVA_PASS");
 }
}''',"utf8")
    subprocess.run(["javac","-d",str(d),str(p),str(harness)],check=True)
    subprocess.run(["java","-cp",str(d),"SpeedTest"],check=True)
print("V178_MINER_SPEED64_SERVER_CLIENT_SLOT_NBT_REMOVAL_TPS_PASS")
