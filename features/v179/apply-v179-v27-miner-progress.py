#!/usr/bin/env python3
"""Reserve mining work before expensive loot calculation, and report real pauses."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/mining"
p=J/"V178MiningBuilderBE.java";s=p.read_text("utf8")
def once(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b,1)
# A single admitted operation may finish even when the time deadline expires
# during loot preparation. Do not restart that same transaction every tick.
# The next operation still checks the unchanged shared deadline and break cap.
once("    var drops=Block.getDrops(current,world,target,tile,null,machine.effectivePickaxe(world));",
     """    if(!budget(world)){machine.xsxPause="WAITING FOR TPS BUDGET";return;}
    var drops=Block.getDrops(current,world,target,tile,null,machine.effectivePickaxe(world));""")
once("if(!budget(world))return; // global lag protection",
     "// Budget reserved before loot calculation; finish this admitted operation.")
# Likewise reserve minecart collection before inventory preparation.
once("    ItemStack[] saved=b1861Contents(cargo);",
     """    if(!budget(world)){xsxPause="WAITING FOR TPS BUDGET";return -1;}
    ItemStack[] saved=b1861Contents(cargo);""")
once("if(!budget(world))return -1;","// Minecart budget reserved before cargo preparation.")
once("if(!b1861Store(vehicle,tx)||!b1861StoreAll(saved,tx))return -1;",
     'if(!b1861Store(vehicle,tx)||!b1861StoreAll(saved,tx)){xsxPause="OUTPUT BLOCKED";return -1;}')
once("public String workState(ServerLevel world){",
     """private String xsxPause="";
 public String workState(ServerLevel world){""")
once('if(bounds==null)return "NO SHAPE CARD";',
     '''if(bounds==null)return "NO SHAPE CARD";
   if(owner==null)return "NO OWNER";
   if(!V178MiningShapeCard.validInWorld(bounds,world))return "INVALID REGION";
   if(!V178Claims.mayMachineMine(world,worldPosition,owner))return "BUILDER CLAIM PROTECTED";''')
# Same non-mutating readiness criterion as ready(), not only hasChunkAt().
once('if(!world.hasChunkAt(target))return "LOADING TARGET CHUNK";',
     'if(!V178MiningChunkTickets.available(world,worldPosition,target))return "LOADING TARGET CHUNK";')
once('return "MINING";','return xsxPause.isEmpty()?"MINING":xsxPause;')
once("  long before=machine.cursor;","  machine.xsxPause=\"\";\n  long before=machine.cursor;")
once("if(!scanBudget(world))return;",'if(!scanBudget(world)){machine.xsxPause="WAITING FOR TPS BUDGET";return;}')
once("if(!V178MiningChunkTickets.ready(world,at,target))return;",
     'if(!V178MiningChunkTickets.ready(world,at,target)){machine.xsxPause="LOADING TARGET CHUNK";return;}')
once("if(!fits)return; // no break or chest mutation until ALL loot fits",
     'if(!fits){machine.xsxPause="OUTPUT BLOCKED";return;} // all loot must fit')
# Explicitly distinguish rejected edits; preserve source restoration.
m=re.search(r'(if\(!\(machine\.xsxFill\(\)\?world\.setBlock\(target,machine\.xsxFillBlock\(\),3\):world\.destroyBlock\(target,false\)\)\)\{)',s)
assert m,"fill/destroy refusal guard"
s=s[:m.end()]+'\n      machine.xsxPause="BLOCK EDIT REJECTED";'+s[m.end():]
assert "GLOBAL_MINER_TIME_BUDGET_NS=1_300_000L" in s
assert s.index('if(!budget(world)){machine.xsxPause="WAITING FOR TPS BUDGET";return;}')<s.index("var drops=Block.getDrops(current,world,target,tile,null,machine.effectivePickaxe(world));")
p.write_text(s,"utf8")
p=J/"V178MiningChunkTickets.java";s=p.read_text("utf8")
once(" static boolean ready(ServerLevel w,BlockPos at,BlockPos target){",r''' static boolean available(ServerLevel w,BlockPos at,BlockPos target){
  long key=ChunkPos.pack(target);
  return w.hasChunkAt(target)&&(key==ChunkPos.pack(at)
      ||w.areEntitiesActuallyLoadedAndTicking(ChunkPos.unpack(key)));
 }
 static boolean ready(ServerLevel w,BlockPos at,BlockPos target){''')
once("return w.hasChunkAt(target)&&w.areEntitiesActuallyLoadedAndTicking(ChunkPos.unpack(key));",
     "return available(w,at,target);")
p.write_text(s,"utf8")
print("V179_V27_MINER_RESERVE_BEFORE_LOOT_REAL_PAUSE_SOURCE_PASS")
