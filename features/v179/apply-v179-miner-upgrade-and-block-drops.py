#!/usr/bin/env python3
"""Lossless live upgrade merges, ordinary block entity loot, exact mining bounds."""
import os,re,subprocess,tempfile
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
mp=J/"mining/V178MiningBuilderMenu.java"
bp=J/"mining/V178MiningBuilderBE.java"
cp=J/"mining/V178MiningShapeCard.java"
m=mp.read_text("utf8");s=bp.read_text("utf8");c=cp.read_text("utf8")
def once(src,old,new):
 assert src.count(old)==1,(old[:150],src.count(old))
 return src.replace(old,new,1)

# Vanilla Slot.safeInsert and moveItemStackTo mutate the existing destination
# stack in place. A defensive copy here consumes the cursor without updating
# the machine. Return the live stack only from the authorized upgrade slot.
m=once(m,"return be.installedSpeedUpgrades().copy();","return be.installedSpeedUpgrades();")
m=once(m,"    be.setSpeedUpgrades(player,next);setChanged();\n   }","""    be.setSpeedUpgrades(player,next);setChanged();
   }
   @Override public void setChanged(){
    // In-place native merges must dirty the real block entity for saves.
    if(be.canOperate(player))be.setChanged();
    super.setChanged();
   }""")
assert "return be.installedCard().copy();" in m
assert "return V178MiningSpeed.MAX_UPGRADES;" in m
assert "moveItemStackTo(held,1,2,false)" in m
assert "source.setByPlayer(held)" in m
assert "other==player&&be.canOperate(player)" in m

# Drop calculation already receives the real tile and the installed card's
# enchanted pickaxe. Remove the blanket tile veto, not the loot/cargo
# transaction. Unbreakable blocks and claim checks remain in force.
pat=r"(?m)^[ \t]*// Avoid silently voiding arbitrary tile inventories in third-party mods\.\n[ \t]*BlockEntity tile=world.getBlockEntity\(target\);\n[ \t]*if\(tile!=null && !\(tile instanceof net\.minecraft\.world\.Container\)\n[ \t]*&& !\(tile instanceof net\.minecraft\.world\.level\.block\.entity\.ShulkerBoxBlockEntity\)\)\{\n[ \t]*\+\+machine\.cursor;continue;\n[ \t]*\}"
s,nsub=re.subn(pat,"""    // Sculk catalysts, shriekers and other breakable block entities use
    // their actual loot table, including the selected Silk Touch card.
    BlockEntity tile=world.getBlockEntity(target);""",s)
assert nsub==1,("V179_MINER_TILE_GUARD_DRIFT",nsub)

# Exact inclusive three-axis bounds, checked BEFORE chunk tickets, claims,
# entity collection, fluid removal or a block edit. Never use world minY as
# a substitute for the saved Shape Card's lower Y coordinate.
c=once(c,"  public BlockPos chunkAt(long index){","""  public boolean contains(BlockPos pos){
   return pos.getX()>=minX&&pos.getX()<=maxX
       &&pos.getY()>=minY&&pos.getY()<=maxY
       &&pos.getZ()>=minZ&&pos.getZ()<=maxZ;
  }
  public BlockPos chunkAt(long index){""")
s=once(s,"    BlockPos target=machine.bounds.chunkAt(machine.cursor);","""    BlockPos target=machine.bounds.chunkAt(machine.cursor);
    if(!machine.bounds.contains(target)||!world.isInWorldBounds(target)){
     V178MiningChunkTickets.releaseTarget(world,at);
     return; // invalid cursor mapping: fail closed without changing terrain
    }""")
# A cart whose AABB intersects a selected voxel but whose actual block position
# is outside the region is not owned by this operation.
s=once(s,"   for(var cart:carts){","""   for(var cart:carts){
    if(!bounds.contains(cart.blockPosition())||!cart.blockPosition().equals(target))continue;""")
for token in ("V178Claims.mayMachineMine(world,target,machine.owner)",
              "current.getDestroySpeed(world,target)<0",
              "Block.getDrops(current,world,target,tile,null,machine.effectivePickaxe(world))",
              "b1861StoreAll(contents,tx)","if(!fits)return;",
              "if(!budget(world))return;","world.destroyBlock(target,false)",
              "tx.commit();","GLOBAL_MINER_TIME_BUDGET_NS=1_300_000L",
              "if(!V178MiningShapeCard.validInWorld(machine.bounds,world))return;",
              "bounds=V178MiningShapeCard.read(card);"):
 assert token in s,token
assert s.index("!machine.bounds.contains(target)")<s.index("V178MiningChunkTickets.ready(world,at,target)")
# Run the actual generated coordinate record with only a stub BlockPos.
record=c[c.index("public record Bounds"):c.index("public V178MiningShapeCard(Properties")]
harness='''public class ExactMiningBoundsTest {
 record BlockPos(int x,int y,int z){
  int getX(){return x;}int getY(){return y;}int getZ(){return z;}
 }
 '''+record+'''
 static void check(boolean ok){if(!ok)throw new AssertionError("out of selection");}
 public static void main(String[] args){
  int[][] regions={{-19,45,-17,19,48,17},{15,100,15,16,100,16},{-1,-30,-1,0,-20,0},{0,60,0,0,60,0}};
  for(int[] a:regions){
   var b=new Bounds("test",a[0],a[1],a[2],a[3],a[4],a[5]);
   java.util.HashSet<BlockPos> seen=new java.util.HashSet<>();
   for(long i=0;i<b.volume();i++){var p=b.chunkAt(i);check(b.contains(p));check(seen.add(p));}
   check(seen.size()==b.volume());
   check(!b.contains(new BlockPos(a[0],a[1]-1,a[2])));
   check(!b.contains(new BlockPos(a[0],a[4]+1,a[2])));
   check(!b.contains(new BlockPos(a[0]-1,a[1],a[2])));
   check(!b.contains(new BlockPos(a[0],a[1],a[5]+1)));
  }
  System.out.println("V179_MINER_EXACT_XYZ_BOUNDS_JAVA_PASS");
 }
}'''
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/"ExactMiningBoundsTest.java";p.write_text(harness,"utf8")
 subprocess.run(["java",str(p)],check=True)
mp.write_text(m,"utf8");bp.write_text(s,"utf8");cp.write_text(c,"utf8")
print("V179_MINER_LIVE_SPEED_MERGE_TILE_LOOT_EXACT_SELECTION_PASS")
