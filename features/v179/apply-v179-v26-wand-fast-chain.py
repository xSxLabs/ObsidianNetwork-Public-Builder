#!/usr/bin/env python3
"""Faster server-side Building Wand chaining, with bounded global work."""
import os
from pathlib import Path
p=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/building/V179BuilderJobs.java"
s=p.read_text("utf8")
def once(a,b):
 global s
 assert s.count(a)==1,(a[:150],s.count(a))
 s=s.replace(a,b,1)
once("private static final int WAND_PER_TICK=512;","private static final int WAND_PER_TICK=1024,MAX_WAND_PER_PLAYER=2;")
once("WAND_TICK_NS=8_000_000L","WAND_TICK_NS=10_000_000L")
once("final ItemStack tool;final ItemStack liveTool;","final ItemStack tool;final ItemStack liveTool;Job predecessor;boolean finished;")
once('''  for(Job j:JOBS)if(j.player==p)return false;
  if(!(tool.getItem() instanceof V179BuildingTool)||changes.isEmpty())return false;
  JOBS.addLast(new Job(p,w,tool,changes,false));return true;''',r'''  if(!(tool.getItem() instanceof V179BuildingTool t)||changes.isEmpty())return false;
  Job predecessor=null;
  int own=0;
  for(Job j:JOBS){
   if(j.player!=p)continue;
   // Only the exact same live wand may chain. Undo and other tools retain
   // exclusive jobs. Do not enqueue repeated clicks on the same plan.
   if(t.kind()!=V179BuildingTool.Kind.WAND||!fastWand(j)
      ||j.world!=w||j.liveTool!=tool||!xsxSameTool(j)
      ||j.changes.equals(changes))return false;
   if(++own>=MAX_WAND_PER_PLAYER)return false;
   predecessor=j;
  }
  Job job=new Job(p,w,tool,changes,false);
  job.predecessor=predecessor;
  JOBS.addLast(job);return true;''')
once(" private static void finish(Job j){"," private static void finish(Job j){\n  j.finished=true;j.predecessor=null;")
once("   Job j=JOBS.removeFirst();",r'''   Job j=JOBS.removeFirst();
   if(j.predecessor!=null){
    if(!j.predecessor.finished){
     JOBS.addLast(j);
     if(++paused>=JOBS.size())break;
     continue;
    }
    j.predecessor=null;
   }''')
# Keep the existing native validation, material/FE consumption and history.
# Global cap applies across all players, not separately to each click.
assert "normalBudget=PER_TICK" in s and "NORMAL_TICK_NS=1_300_000L" in s
assert "budget--;" in s and "System.nanoTime()" in s
assert "xsxSameTool(j)" in s and "xsxHasEnergy(j)" in s
assert "MAX_JOBS=32" in s
p.write_text(s,"utf8")
print("V179_V26_WAND_CHAIN_1024_SHARED_ATTEMPTS_10MS_SOURCE_PASS")
