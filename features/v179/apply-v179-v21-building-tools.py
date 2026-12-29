#!/usr/bin/env python3
"""v21 powered building tools, exact 1..500 selection, and plant collection."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
p=J/"building/V179BuildingConfig.java"
p.write_text(r'''package dev.obsidiannetwork.building;
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
public final class V179BuildingConfig {
 private static final ModConfigSpec SPEC;
 private static final ModConfigSpec.IntValue LIMIT,COST;
 static {
  var b=new ModConfigSpec.Builder();
  LIMIT=b.comment("Maximum face-building blocks per action (copy limit remains 512).").defineInRange("maxBlocks",500,1,512);
  COST=b.comment("FE per successful building, exchange, paste or undo operation.").defineInRange("energyPerBlock",100,1,100000);
  SPEC=b.build();
 }
 public static void register(ModContainer c){c.registerConfig(ModConfig.Type.SERVER,SPEC,"xsxlabs-network-storage-building-server.toml");}
 public static int limit(){return SPEC.isLoaded()?LIMIT.get():500;}
 public static int cost(){return SPEC.isLoaded()?COST.get():100;}
}
''',"utf8")
def main(s):
 m=re.search(r'dev\.obsidiannetwork\.food\.V179HungerConfig\.register\((\w+)\);',s);assert m
 return s[:m.end()]+"\n      dev.obsidiannetwork.building.V179BuildingConfig.register("+m.group(1)+");"+s[m.end():]
edit("ObsidianNetwork.java",main)
# Native EnergyTool is already supported by wired charging and wireless FE.
def energy(s):
 for name,expr in (("capacity","return 100000L;"),("upgraded","return true;"),("eligible","return true;")):
  m=re.search(r'public static (?:long|boolean) '+name+r'\s*\(\s*ItemStack\s+(\w+)\s*\)\s*\{',s);assert m,name
  s=s[:m.end()]+"\n      if ("+m.group(1)+".getItem() instanceof dev.obsidiannetwork.building.V179BuildingTool) "+expr+s[m.end():]
 return s
edit("core/EnergyTool.java",energy)
def dead(s):
 m=re.search(r'private static boolean dead\s*\(\s*ItemStack\s+(\w+)\s*\)\s*\{',s);assert m
 return s[:m.end()]+"\n      if ("+m.group(1)+".getItem() instanceof dev.obsidiannetwork.building.V179BuildingTool) return false;"+s[m.end():]
edit("core/EnergyToolEvents.java",dead)
def tool(s):
 s=once(s,"FACE_LIMIT=64,COPY_LIMIT=512","FACE_LIMIT=512,COPY_LIMIT=512")
 s=once(s,'setting(tool,"limit",FACE_LIMIT,FACE_LIMIT)','setting(tool,"limit",Math.min(64,V179BuildingConfig.limit()),V179BuildingConfig.limit())')
 s=once(s,'new int[]{1,8,16,32,64}[action-10]','Math.min(V179BuildingConfig.limit(),new int[]{1,64,128,256,500}[action-10])')
 s=once(s,'else if(action>=10&&action<=14)write(tool,"limit",Integer.toString(Math.min(V179BuildingConfig.limit(),new int[]{1,64,128,256,500}[action-10])));',
 '''else if(action>=10&&action<=14)write(tool,"limit",Integer.toString(Math.min(V179BuildingConfig.limit(),new int[]{1,64,128,256,500}[action-10])));
   else if(action>=22&&action<=25)write(tool,"limit",Integer.toString(Math.clamp(limit(tool)+new int[]{-10,-1,1,10}[action-22],1,V179BuildingConfig.limit())));''')
 # Surface-mode WAND only: retain the four cardinal neighbors first, then
 # enqueue the four corner neighbors in the same plane. No depth traversal.
 s=once(s,'''    if(seen.add(next))pending.addLast(next);
   }
  }
  return changes;''','''    if(seen.add(next))pending.addLast(next);
   }
   if(kind==Kind.WAND&&mode==0){
    for(BlockPos offset:xsxWandDiagonalOffsets(face)){
     BlockPos next=at.offset(offset);
     if(seen.add(next))pending.addLast(next);
    }
   }
  }
  return changes;''')
 s=once(s,' public Kind kind(){return kind;}',r''' // Shared by preview and actual placement through facePlan.
 private static final java.util.List<BlockPos> XSX_DIAGONALS_X=java.util.List.of(
  new BlockPos(0,-1,-1),new BlockPos(0,-1,1),new BlockPos(0,1,-1),new BlockPos(0,1,1));
 private static final java.util.List<BlockPos> XSX_DIAGONALS_Y=java.util.List.of(
  new BlockPos(-1,0,-1),new BlockPos(-1,0,1),new BlockPos(1,0,-1),new BlockPos(1,0,1));
 private static final java.util.List<BlockPos> XSX_DIAGONALS_Z=java.util.List.of(
  new BlockPos(-1,-1,0),new BlockPos(-1,1,0),new BlockPos(1,-1,0),new BlockPos(1,1,0));
 public static java.util.List<BlockPos> xsxWandDiagonalOffsets(Direction face){
  return switch(face.getAxis()){case X->XSX_DIAGONALS_X;case Y->XSX_DIAGONALS_Y;case Z->XSX_DIAGONALS_Z;};
 }
 public Kind kind(){return kind;}''')
 # Offhand selects material only. The flood fill still follows the original
 # clicked block type and local plane; without a block in offhand keep the
 # exact local sampled shapes as before. Capture once per plan, not per node.
 s=once(s,'  int mode=mode(tool),limit=limit(tool);',r'''  int mode=mode(tool),limit=limit(tool);
  BlockState offhand=kind==Kind.WAND?xsxWandOffhand(p.getOffhandItem()):null;''')
 s=once(s,'   BlockState placed=kind==Kind.WAND?V179BuildingStates.placement(local):replacement;',r'''   BlockState placed=kind==Kind.WAND?(offhand==null?V179BuildingStates.placement(local):offhand):replacement;
   if(offhand!=null&&!V179BuilderJobs.supported(world,dest,placed))continue;''')
 s=once(s,' public Kind kind(){return kind;}',r''' public static BlockState xsxWandOffhand(ItemStack off){
  return off.getItem() instanceof net.minecraft.world.item.BlockItem block
    ?V179BuildingStates.placement(block.getBlock().defaultBlockState()):null;
 }
 public Kind kind(){return kind;}''')
 # Native FE bar and tooltip for all three items.
 pos=s.rfind("}")
 s=s[:pos]+r'''
 @Override public boolean isBarVisible(ItemStack s){return true;}
 @Override public int getBarWidth(ItemStack s){return dev.obsidiannetwork.core.EnergyTool.barWidth(s);}
 @Override public int getBarColor(ItemStack s){return 0xBA77FF;}
 @Override public void appendHoverText(ItemStack s,TooltipContext c,net.minecraft.world.item.component.TooltipDisplay d,java.util.function.Consumer<Component> text,net.minecraft.world.item.TooltipFlag f){
  text.accept(Component.literal(String.format(java.util.Locale.ROOT,"%,d / 100,000 FE",dev.obsidiannetwork.core.EnergyTool.energy(s))));
 }
'''+s[pos:]
 # Only the wand ignores plants; exchanger and copy/paste retain existing policy.
 m=re.search(r'if\(kind==Kind\.WAND&&\([^\n]*!world\.getBlockState\(front\)\.isAir\(\)[^\n]*\)\)continue;',s);assert m
 s=s[:m.start()]+m.group(0).replace('!world.getBlockState(front).isAir()','!V179BuildingStates.xsxWandTarget(world.getBlockState(front))')+s[m.end():]
 return s
edit("building/V179BuildingTool.java",tool)
def states(s):
 pos=s.rfind("}")
 return s[:pos]+r'''
 public static boolean xsxPlant(BlockState s){
  if(s.isAir()||s.hasBlockEntity()||!s.getFluidState().isEmpty())return false;
  return s.is(Blocks.LEAF_LITTER)||s.is(Blocks.SHORT_GRASS)||s.is(Blocks.TALL_GRASS)
     ||s.is(Blocks.FERN)||s.is(Blocks.LARGE_FERN)||s.is(net.minecraft.tags.BlockTags.FLOWERS)
     ||(s.canBeReplaced()&&s.getBlock() instanceof net.minecraft.world.level.block.BushBlock);
 }
 // Only free-standing vanilla water/lava, never waterlogged solid blocks or tanks.
 public static boolean xsxWandLiquid(BlockState s){return s.is(Blocks.WATER)||s.is(Blocks.LAVA);}
 public static boolean xsxWandTarget(BlockState s){return s.isAir()||xsxPlant(s)||xsxWandLiquid(s);}
'''+s[pos:]
edit("building/V179BuildingStates.java",states)
def jobs(s):
 # Track same live tool, but permit charge changes during a job. Any other
 # stack/component change still cancels the queued operation.
 s=once(s,"final ItemStack tool;","final ItemStack tool;final ItemStack liveTool;")
 s=once(s,"tool=t.copy();","tool=t.copy();liveTool=t;")
 s=once(s,"if(!ItemStack.matches(j.player.getMainHandItem(),j.tool))","if(!xsxSameTool(j))")
 anchor=" private static BooleanSupplier reserve(Job j,ItemStack wanted,Transaction tx){"
 s=once(s,anchor,r'''
 private static boolean xsxSameTool(Job j){
  var held=j.player.getMainHandItem();
  if(held!=j.liveTool)return false;
  if(ItemStack.matches(held,j.tool))return true;
  var before=j.tool.copy();
  var energy=dev.obsidiannetwork.registry.ModDataComponents.ENERGY_TOOL_FE.get();
  var value=held.get(energy);
  if(value==null)before.remove(energy);else before.set(energy,value);
  return ItemStack.matches(held,before);
 }
 private static boolean xsxHasEnergy(Job j){
  return dev.obsidiannetwork.core.EnergyTool.energy(j.liveTool)>=V179BuildingConfig.cost();
 }
'''+anchor)
 # Fast wand jobs share a bounded server-wide attempt and elapsed-time budget.
 # v24: permit a complete 500-block operation in one tick when cheap,
 # but stop at 8ms even with many players or expensive neighbor updates.
 # Other tools and undo retain their original 16 attempts / 1.3ms allowance.
 s=once(s,"private static final int PER_TICK=16,MAX_JOBS=32;",
 """private static final int PER_TICK=16,MAX_JOBS=32;
 private static final int WAND_PER_TICK=512;
 private static final long NORMAL_TICK_NS=1_300_000L,WAND_TICK_NS=8_000_000L;
 private static boolean fastWand(Job j){return !j.undo&&j.key.kind()==V179BuildingTool.Kind.WAND;}""")
 s=once(s,"  int budget=PER_TICK;\n  long deadline=System.nanoTime()+1_300_000L;",
 """  boolean fast=false;
  for(Job j:JOBS)if(fastWand(j)){fast=true;break;}
  int budget=fast?WAND_PER_TICK:PER_TICK,normalBudget=PER_TICK,paused=0;
  long start=System.nanoTime();
  long deadline=start+(fast?WAND_TICK_NS:NORMAL_TICK_NS);""")
 s=once(s,"   Job j=JOBS.removeFirst();", """   Job j=JOBS.removeFirst();
   if(!fastWand(j)&&(normalBudget<=0||System.nanoTime()-start>=NORMAL_TICK_NS)){
    JOBS.addLast(j);
    if(++paused>=JOBS.size())break;
    continue;
   }""")
 s=once(s,"   budget--;","   budget--;\n   if(!fastWand(j))normalBudget--;")
 s=once(s,"   Change c=j.changes.get(j.index++);",r'''   if(!xsxHasEnergy(j)){
    if(!j.failure.equals("Not enough FE."))j.player.sendOverlayMessage(Component.literal("Building paused: not enough FE."));
    j.failure="Not enough FE.";JOBS.addLast(j);
    if(++paused>=JOBS.size())break;
    continue;
   }
   paused=0;
   if(j.failure.equals("Not enough FE."))j.failure="";
   Change c=j.changes.get(j.index++);''')
 # Prefer the real offhand stack for wand material, then use the established
 # inventory and backpack debit path. Keep exact item/component matching and
 # revalidate at transaction commit. This also covers offhand not in inventory.
 s=once(s,'  int amount=wanted.getCount();\n  var inv=p.getInventory();',r'''  int amount=wanted.getCount();
  var inv=p.getInventory();
  if(j.key.kind()==V179BuildingTool.Kind.WAND){
   ItemStack offBlock=p.getOffhandItem();
   if(offBlock.getCount()>=amount&&ItemStack.isSameItemSameComponents(offBlock,wanted))
    return ()->{if(p.getOffhandItem()!=offBlock||offBlock.getCount()<amount||!ItemStack.isSameItemSameComponents(offBlock,wanted))return false;
     offBlock.shrink(amount);inv.setChanged();return true;};
  }''')
 # Plants collected from the wand target; undo removes the built block but
 # does not replant vegetation that has already been returned to the player.
 s=once(s,"j.done.add(new Change(c.pos(),c.old(),j.world.getBlockState(c.pos()),c.face()))",
 'j.done.add(new Change(c.pos(),j.key.kind()==V179BuildingTool.Kind.WAND&&(V179BuildingStates.xsxPlant(c.old())||V179BuildingStates.xsxWandLiquid(c.old()))?net.minecraft.world.level.block.Blocks.AIR.defaultBlockState():c.old(),j.world.getBlockState(c.pos()),c.face()))')
 s=once(s,"  if(live!=c.old()){\n   if(!j.undo||!V179BuildingStates.undoMatches(c.old(),live))",
 '''  boolean plantTarget=!j.undo&&j.key.kind()==V179BuildingTool.Kind.WAND&&V179BuildingStates.xsxPlant(c.old());
  boolean liquidTarget=!j.undo&&j.key.kind()==V179BuildingTool.Kind.WAND&&V179BuildingStates.xsxWandLiquid(c.old());
  if(live!=c.old()){
   if(!(plantTarget&&live.isAir())&&!(liquidTarget&&(live.isAir()||live.getBlock()==c.old().getBlock()))&&(!j.undo||!V179BuildingStates.undoMatches(c.old(),live)))''')
 s=once(s,"  if((exchange&&V179BuildingStates.secondary(c.old()))||","  if((exchange&&!plantTarget&&V179BuildingStates.secondary(c.old()))||")
 s=once(s,"  if(exchange&&(!supported(w,pos,c.old())||!V179BuildingStates.emptyForExchange(w,pos,c.old())))","  if(exchange&&((!plantTarget&&!supported(w,pos,c.old()))||!V179BuildingStates.emptyForExchange(w,pos,c.old())))")
 s=once(s,"  BlockPos oldMate=exchange?V179BuildingStates.mate(pos,c.old()):null;",
 '''  BlockPos oldMate=exchange?(plantTarget&&V179BuildingStates.secondary(c.old())?V179BuildingStates.primary(pos,c.old()):V179BuildingStates.mate(pos,c.old())):null;''')
 s=once(s,"   if(!V179BuildingStates.matchingMate(pos,c.old(),oldMate,actual)||!V179BuildingStates.emptyForExchange(w,oldMate,actual))return false;",
 '''   boolean matched=plantTarget&&V179BuildingStates.secondary(c.old())?
     actual.getBlock()==c.old().getBlock()&&!V179BuildingStates.secondary(actual)&&pos.equals(V179BuildingStates.mate(oldMate,actual)):
     V179BuildingStates.matchingMate(pos,c.old(),oldMate,actual);
   if(!matched||!V179BuildingStates.emptyForExchange(w,oldMate,actual))return false;''')
 # Use existing atomic placement and refund after successful transaction.
 # Exact material item, even plants with no normal hand-break loot (as if sheared).
 s=once(s,"    if(accepted)accepted=material.getAsBoolean();","    if(accepted)accepted=xsxHasEnergy(j)&&material.getAsBoolean();")
 s=once(s,"   tx.commit();p.getInventory().setChanged();","   tx.commit();\n   dev.obsidiannetwork.core.EnergyTool.consume(j.liveTool,V179BuildingConfig.cost());\n   p.getInventory().setChanged();")
 # A fluid is a displaced target, not an item to exchange/refund. Preserve
 # break/place events, snapshots, revalidation, claim checks, FE and stock.
 s=once(s,"boolean exchange=!c.old().isAir(),removing=c.replacement().isAir();",
          "boolean exchange=!c.old().isAir()&&!liquidTarget,removing=c.replacement().isAir();")
 s=once(s,"if(!cell.getValue().isAir()&&!V179BuildingStates.emptyForExchange(w,cell.getKey(),cell.getValue()))return false;",
          "if(!cell.getValue().isAir()&&!(liquidTarget&&cell.getKey().equals(pos)&&V179BuildingStates.xsxWandLiquid(cell.getValue()))&&!V179BuildingStates.emptyForExchange(w,cell.getKey(),cell.getValue()))return false;")
 return s
edit("building/V179BuilderJobs.java",jobs)
def screen(s):
 s=once(s,"private Button preview,undo;","private Button preview,undo;private final Button[] adjust=new Button[4];")
 assert s.count("int[] counts={1,8,16,32,64};")==2
 s=s.replace("int[] counts={1,8,16,32,64};","int[] counts={1,64,128,256,500};")
 s=once(s,'  copy[0]=button("Copy",0,10,31,114,20);','  String[] adj={"-10","-1","+1","+10"};\n  for(int i=0;i<4;i++)adjust[i]=button(adj[i],22+i,10+i*59,167,56,12);\n  copy[0]=button("Copy",0,10,31,114,20);')
 s=once(s,"  for(Button b:copy)b.visible=isCopy;","  for(Button b:adjust)b.visible=!isCopy;\n  for(Button b:copy)b.visible=isCopy;")
 return s
edit("client/V179BuildingToolScreen.java",screen)
def preview(s):
 # Material choice is relevant to the cached preview even when aim stays still.
 # Cache only the Item identity (not count or copied stacks).
 s=once(s,'private static Direction face,look;private static long last=-1;','private static Direction face,look;private static net.minecraft.world.item.Item offhandMaterial;private static long last=-1;')
 s=once(s,'look=null;last=-1;','look=null;offhandMaterial=null;last=-1;')
 s=once(s,'  boolean changed=world!=mc.level','  var material=mc.player.getOffhandItem().getItem();\n  boolean changed=offhandMaterial!=material||world!=mc.level')
 s=once(s,'look=mc.player.getDirection();last=now;','look=mc.player.getDirection();offhandMaterial=material;last=now;')
 return s
edit("client/V179BuildingPreviewClient.java",preview)

print("V179_V21_BUILDING_TOOLS_100K_FE_500_LIMIT_PLANT_REFUND_SOURCE_PASS")
