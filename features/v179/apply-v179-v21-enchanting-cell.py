#!/usr/bin/env python3
"""v21 dedicated 64k Enchanting Cell using the canonical descriptor storage lane."""
import os,json,re
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
# Do not globally classify enchanted books as equipment. Reuse the existing
# drive attachment, exact descriptor indexing, serialization and extraction.
def store(s):
 a=s.index("{",s.index("class EquipmentCellStore"))+1
 s=s[:a]+r'''
 private boolean xsxEnchanting;
 public static boolean xsxIsBook(ItemKey key){return "minecraft:enchanted_book".equals(key.itemId());}
 private boolean xsxAccepts(ItemKey key){return xsxEnchanting?xsxIsBook(key):(EquipmentEligibility.isEquipment(key)||xsxIsBook(key));}
 public EquipmentCellStore xsxSelectEnchanting(boolean enchanting){
  if(enchanting&&!xsxEnchanting&&used!=0)throw new IllegalArgumentException("Wrong cell contents for storage type");
  xsxEnchanting=enchanting;return this;
 }
 public boolean xsxEnchanting(){return xsxEnchanting;}
'''+s[a:]
 # Preview and insert use per-store policy; persisted records can be decoded
 # in either lane, but must be homogeneous and retain their kind on reattach.
 start=s.index("long previewInsertExact(");end=s.index("long insertExact(",start)
 region=s[start:end]
 region,n=re.subn(r'EquipmentEligibility\.isEquipment\((\w+)\)',r'xsxAccepts(\1)',region)
 assert n==1
 s=s[:start]+region+s[end:]
 start=s.index("static EquipmentCellStore decode(")
 part=s[start:]
 m=re.search(r'EquipmentEligibility\.isEquipment\((\w+)\)',part);assert m
 key=m.group(1)
 part=part[:m.start()]+"(xsxIsBook("+key+")||EquipmentEligibility.isEquipment("+key+"))"+part[m.end():]
 # Decode validates before direct map insertion. Mark decoded stores using
 # the first record, reject mixed-mode serialized payloads.
 m=re.search(r'(\w+)\.used\s*(?:\+|=)',part);assert m,"decode store local"
 # first used capacity check precedes a direct insertion
 owner=m.group(1)
 insert=part.rfind(";",0,m.start())+1
 # locate the preceding if with the capacity check (rather than inserting inside it)
 check=re.search(r'if\s*\(\s*'+re.escape(owner)+r'\.used\s*\+',part)
 assert check,"decode capacity check"
 at=check.start()
 part=part[:at]+f'if({owner}.used==0L){owner}.xsxEnchanting=xsxIsBook({key});\n      else if(!xsxIsBook({key})){owner}.xsxEnchanting=false;\n      '+part[at:]
 s=s[:start]+part
 return s
edit("core/EquipmentCellStore.java",store)
def network(s):
 # The old specialized lane handles both, with each store rejecting wrong keys.
 s,n=re.subn(r'EquipmentEligibility\.isEquipment\((\w+)\)',r'(EquipmentCellStore.xsxIsBook(\1)||EquipmentEligibility.isEquipment(\1))',s)
 assert n>=2,n
 return s
edit("core/StorageNetwork.java",network)
def item(s):
 s=once(s,"public final class EquipmentCellItem","public class EquipmentCellItem")
 # readStore validates the lane for the shell even when the payload is empty.
 begin=s.index("EquipmentCellStore readStore(");end=s.index("void writeStore(",begin)
 part=s[begin:end]
 part,n=re.subn(r'new EquipmentCellStore\(\)(?!\.xsxSelectEnchanting)',r'new EquipmentCellStore().xsxSelectEnchanting(this instanceof EnchantingCellItem)',part)
 assert n==1,n
 part,n=re.subn(r'EquipmentCellStore\.decode\(([^;]+?)\)(?=\s*;)',r'EquipmentCellStore.decode(\1).xsxSelectEnchanting(this instanceof EnchantingCellItem)',part)
 assert n==1,n
 s=s[:begin]+part+s[end:]
 return s
edit("item/EquipmentCellItem.java",item)
p=J/"item/EnchantingCellItem.java"
p.write_text(r'''package dev.obsidiannetwork.item;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.TooltipDisplay;
public final class EnchantingCellItem extends EquipmentCellItem {
 public EnchantingCellItem(Properties p){super(p.stacksTo(1));}
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay d,Consumer<Component> text,TooltipFlag f){
  super.appendHoverText(s,c,d,line->{
   String value=line.getString();
   if(value.startsWith("Tools/Armor:")){
    text.accept(Component.literal("Enchanted Books:"+value.substring("Tools/Armor:".length())).setStyle(line.getStyle()));
   }else text.accept(line);
  },f);
  text.accept(Component.literal("Enchanted Books only - 64,000 capacity"));
 }
}
''',"utf8")
def register(s):
 m=re.search(r'(?m)^([ \t]*)public static final DeferredItem<[^;\n]+>\s+EQUIPMENT_CELL_64K\s*=',s);assert m
 i=m.start()
 s=s[:i]+'''   public static final DeferredItem<dev.obsidiannetwork.item.EnchantingCellItem> ENCHANTING_CELL =
      ITEMS.registerItem("enchanting_cell",dev.obsidiannetwork.item.EnchantingCellItem::new);
'''+s[i:]
 m=re.search(r'(?m)^([ \t]*)output\.accept\([^\n;]*EQUIPMENT_CELL_64K[^\n;]*\);',s);assert m
 s=s[:m.end()]+"\n"+m.group(1)+"output.accept((ItemLike)ENCHANTING_CELL.get());"+s[m.end():]
 return s
edit("ObsidianNetwork.java",register)
# Existing equipment geometry, distinguish by a violet/gold book motif.
src=A/"textures/item/equipment_cell_64k.png"
im=Image.open(src).convert("RGBA");w,h=im.size
d=ImageDraw.Draw(im)
# recolor only nontransparent pixels, preserving tier silhouette
for y in range(h):
 for x in range(w):
  r,g,b,a=im.getpixel((x,y))
  if a and max(r,g,b)>60:
   value=max(r,g,b)
   im.putpixel((x,y),(min(255,int(value*.88)),min(255,int(value*.52)),min(255,int(value*1.12)),a))
d=ImageDraw.Draw(im);x0,y0,x1,y1=w//4,h//3,w*3//4,h*2//3
d.rectangle((x0,y0,x1,y1),fill="#603892",outline="#efc95a",width=max(1,w//32))
d.line((w//2,y0,w//2,y1),fill="#fff2b1",width=max(1,w//32))
im.save(A/"textures/item/enchanting_cell.png")
put(A/"models/item/enchanting_cell.json",{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/enchanting_cell"}})
put(A/"items/enchanting_cell.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/enchanting_cell"}})
put(D/"recipe/enchanting_cell.json",{"type":"minecraft:crafting_shaped","pattern":["DOD","RBR","DOD"],"key":{"D":"minecraft:diamond_block","O":"minecraft:obsidian","R":"minecraft:redstone_block","B":"minecraft:enchanted_book"},"result":{"id":"obsidiannetwork:enchanting_cell","count":1}})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork.enchanting_cell"]="Enchanting Cell";put(p,v)
print("V179_V21_ENCHANTING_CELL_SPECIALIZED_64K_SOURCE_PASS")
