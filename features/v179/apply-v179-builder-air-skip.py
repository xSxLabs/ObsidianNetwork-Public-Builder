#!/usr/bin/env python3
"""1.7.9: air does not exhaust the mining quota; bounded shared scan work."""
import os
from pathlib import Path
p=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/mining/V178MiningBuilderBE.java"
s=p.read_text("utf8")
def change(old,new):
    global s
    assert s.count(old)==1,("MINER_AIR_SCAN_DRIFT",old,s.count(old))
    s=s.replace(old,new,1)
# Retain the same real-break budget and same 1.3ms per-world time deadline.
# A separate, shared scan cap also limits many simultaneous empty-area jobs.
change("int remain=GLOBAL_BLOCK_BUDGET;",
       "int remain=GLOBAL_BLOCK_BUDGET,scanRemain=2048;")
change("t.tick=tick;t.remain=GLOBAL_BLOCK_BUDGET;",
       "t.tick=tick;t.remain=GLOBAL_BLOCK_BUDGET;t.scanRemain=2048;")
change("private static boolean budget(ServerLevel world){",
       """// Reserve one inspected position, never a paid mining operation.
 private static boolean scanBudget(ServerLevel world){
  if(!canMineThisTick(world))return false;
  TickBudget t=BUDGETS.get(world);
  if(t.scanRemain<=0)return false;
  --t.scanRemain;return true;
 }
 private static boolean budget(ServerLevel world){""")
change("visitLimit=Math.max(MAX_VISITS,breakLimit);",
       "visitLimit=Math.max(MAX_VISITS,breakLimit)*16;")
change("while(visited++<visitLimit&&mined<breakLimit&&machine.cursor<machine.bounds.volume()){",
       """while(visited++<visitLimit&&mined<breakLimit&&machine.cursor<machine.bounds.volume()){
    // Charge inspections (including migrated prefixes) to the shared scan/time
    // budget before any target lookup. Actual breaks still use budget(world).
    if(!scanBudget(world))return;""")
# Preserve minecart collection even if the block at the target is air.
# Do not skip an entire empty chunk section: entities can occupy it.
air=s.index("if(current.isAir()")
assert s.rfind("machine.b1861Minecart(world,target)",0,air)>=0
a=s.index("++machine.cursor;continue;",air)
assert a-air<500
for token in ("GLOBAL_MINER_TIME_BUDGET_NS=1_300_000L",
              'Integer.getInteger("xsxlabs.mining.globalBreaks",128)',
              "V178MiningChunkTickets.ready(world,at,target)",
              "machine.bounds.chunkAt(machine.cursor)",
              "V178Claims.mayMachineMine(world,target,machine.owner)",
              "if(!budget(world))return;",
              "mined<breakLimit",
              "machine.energy.set("):
    assert token in s,token
# Air advances the cursor but neither increments mined nor deducts energy.
assert "mined++" not in s[air:a] and "energy.set(" not in s[air:a]
p.write_text(s,"utf8")
print("V179_MINER_AIR_FREE_BREAK_QUOTA_SHARED_SCAN_2048_TIME_GUARD_PASS")
