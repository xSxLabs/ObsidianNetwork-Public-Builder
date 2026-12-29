#!/usr/bin/env python3
"""v21 Fill Card: use existing bounded mining, claims and transactional output."""
import os,json,re
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
# Earlier Fortune/Silk card overlay may already have opened the class.
p=J/"mining/V178MiningShapeCard.java";s=p.read_text("utf8")
s=s.replace("public final class V178MiningShapeCard","public class V178MiningShapeCard")
assert "public class V178MiningShapeCard" in s;p.write_text(s,"utf8")
p=J/"mining/V179FillCard.java"
p.write_text(r'''package dev.obsidiannetwork.mining;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.TooltipDisplay;
public final class V179FillCard extends V178MiningShapeCard {
 public V179FillCard(Properties p){super(p);}
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay d,Consumer<Component> text,TooltipFlag f){
  super.appendHoverText(s,c,d,text,f);
  text.accept(Component.literal("Mine selected blocks and fill blocks, fluids and air with Dirt"));
  text.accept(Component.literal("Supply Dirt in an adjacent inventory or via an Item Exporter"));
 }
}
''',"utf8")
def register(s):
 m=re.search(r'(?m)^[ \t]*public static final DeferredItem<[^\n;]+>\s+V178_SHAPE_CARD\s*=',s);assert m
 s=s[:m.start()]+'''   public static final DeferredItem<dev.obsidiannetwork.mining.V179FillCard> V179_FILL_CARD =
      ITEMS.registerItem("fill_card",dev.obsidiannetwork.mining.V179FillCard::new);
'''+s[m.start():]
 m=re.search(r'(?m)^([ \t]*)output\.accept\([^\n;]*V178_SHAPE_CARD\.get\(\)[^\n;]*\);',s);assert m
 return s[:m.end()]+"\n"+m.group(1)+"output.accept((ItemLike)V179_FILL_CARD.get());"+s[m.end():]
edit("ObsidianNetwork.java",register)
# Fill mode uses the same inventory transaction as the existing loot buffer.
# On failure nothing is consumed and cursor doesn't advance. Existing dirt is
# a net-zero exchange; air in fill mode is a paid placement. Never mine or place outside claims.
def builder(s):
 anchor="private static void mineTick(Level level,BlockPos at,BlockState state,V178MiningBuilderBE machine){"
 s=once(s,anchor,r'''
 private long xsxDirtRetry;
 private boolean xsxFill(){return card.getItem() instanceof V179FillCard;}
 private boolean xsxReserveDirt(ServerLevel w,Transaction tx,BlockPos target){
  if(!xsxFill())return true;
  if(w.getGameTime()<xsxDirtRetry)return false;
  var dirt=ItemResource.of(new ItemStack(Items.DIRT));
  if(output.extract(dirt,1,tx)==1)return true;
  for(Direction side:SIDES){
   BlockPos near=worldPosition.relative(side);
   if(near.equals(target)||!w.hasChunkAt(near)||!V178Claims.mayModify(w,near,owner))continue;
   var src=w.getCapability(Capabilities.Item.BLOCK,near,side.getOpposite());
   if(src==null||src==output)continue;
   if(src.extract(dirt,1,tx)==1)return true;
  }
  xsxDirtRetry=w.getGameTime()+20L;return false;
 }
 '''+anchor)
 # Existing output is drained only on a bounded cadence. While filling, keep
 # dirt in the buffer as supply; never export it out and immediately re-import.
 # This also permits feeding an ordinary adjacent inventory by an exporter.
 s=once(s,"if(what.isEmpty())continue;","if(what.isEmpty()||(xsxFill()&&what.equals(ItemResource.of(new ItemStack(Items.DIRT)))))continue;")
 # Air remains free to skip with ordinary cards. Fill Card uses the same
 # bounded, paid, claim-checked no-loot branch for both air and liquids.
 s=once(s,"if(current.isAir()||","if((current.isAir()&&!machine.xsxFill())||")
 s=once(s,"if(current.getBlock() instanceof net.minecraft.world.level.block.LiquidBlock){",
 "if((machine.xsxFill()&&current.isAir())||current.getBlock() instanceof net.minecraft.world.level.block.LiquidBlock){")
 # Air/liquid branch has no drops but uses the same transactional debit.
 s=once(s,"if(!world.setBlock(target,net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(),3))return;",
 r'''try(Transaction fillTx=Transaction.openRoot()){
       if(!machine.xsxReserveDirt(world,fillTx,target))return;
       if(!world.setBlock(target,(machine.xsxFill()?net.minecraft.world.level.block.Blocks.DIRT:net.minecraft.world.level.block.Blocks.AIR).defaultBlockState(),3))return;
       fillTx.commit();
      }''')
 s=once(s,"// Supply the real tile to loot tables (important for shulker item contents).",
 r'''// Fill cannot replace Dirt with identical Dirt (net zero), but advances.
    if(machine.xsxFill()&&current.is(net.minecraft.world.level.block.Blocks.DIRT)){
     ++machine.cursor;continue;
    }
    // Supply the real tile to loot tables (important for shulker item contents).''')
 s=once(s,"boolean fits=true;\n     for(ItemStack drop:drops)if(!machine.b1861Store(drop,tx))","boolean fits=machine.xsxReserveDirt(world,tx,target);\n     if(!fits)return;\n     for(ItemStack drop:drops)if(!machine.b1861Store(drop,tx))")
 s=once(s,"if(!world.destroyBlock(target,false)){","if(!(machine.xsxFill()?world.setBlock(target,net.minecraft.world.level.block.Blocks.DIRT.defaultBlockState(),3):world.destroyBlock(target,false))){")
 # Clear retry on card replacement and show shortage without polling inventories.
 s=once(s,"card=incoming.copyWithCount(1);","xsxDirtRetry=0L;card=incoming.copyWithCount(1);")
 m=re.search(r'(public String workState\(ServerLevel world\)\s*\{)',s)
 if m:s=s[:m.end()]+'\n  if(xsxFill()&&world.getGameTime()<xsxDirtRetry)return "WAITING FOR DIRT";'+s[m.end():]
 return s
edit("mining/V178MiningBuilderBE.java",builder)
im=Image.open(A/"textures/item/mining_shape_card.png").convert("RGBA");w,h=im.size
d=ImageDraw.Draw(im);d.rectangle((w//4,h//3,w*3//4,h*2//3),fill="#795334",outline="#c4a36c")
d.rectangle((w//4,h//3,w*3//4,h//3+max(1,h//10)),fill="#5d9d43")
im.save(A/"textures/item/fill_card.png")
put(A/"models/item/fill_card.json",{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/fill_card"}})
put(A/"items/fill_card.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/fill_card"}})
put(D/"recipe/fill_card.json",{"type":"minecraft:crafting_shapeless","ingredients":["obsidiannetwork:mining_shape_card","minecraft:dirt","minecraft:piston"],"result":{"id":"obsidiannetwork:fill_card","count":1}})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork.fill_card"]="Fill Card";put(p,v)
print("V179_V21_FILL_CARD_TRANSACTIONAL_DIRT_SOURCE_PASS")
