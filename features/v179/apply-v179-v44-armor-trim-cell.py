#!/usr/bin/env python3
"""64k Armor Trim Cell. Exact descriptors use existing specialized storage lane.
Dedicated cells are prioritized ahead of general item cells, then overflow."""
import os,re,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
O="obsidiannetwork:";NAME="armor_trim_cell"
def once(s,a,b):
 assert s.count(a)==1,(a[:180],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;p.write_text(fn(p.read_text("utf8")),"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def store(s):
 s=once(s," private boolean xsxMusicDisc;",r''' private boolean xsxMusicDisc;
 private boolean xsxArmorTrim;
 private static final net.minecraft.tags.TagKey<net.minecraft.world.item.Item> XSX_TRIM_TEMPLATES=
  net.minecraft.tags.TagKey.create(net.minecraft.core.registries.Registries.ITEM,net.minecraft.resources.Identifier.parse("obsidiannetwork:armor_trim_templates"));
 public static boolean xsxIsArmorTrim(ItemKey key){
  String id=key.itemId();
  if(id.equals("minecraft:netherite_upgrade_smithing_template"))return false;
  // Vanilla template names are stable and work even before tags bind on load.
  if(id.startsWith("minecraft:"))return id.endsWith("_armor_trim_smithing_template");
  try{
   var item=net.minecraft.core.registries.BuiltInRegistries.ITEM.getOptional(net.minecraft.resources.Identifier.parse(id)).orElse(null);
   return item!=null&&item.builtInRegistryHolder().is(XSX_TRIM_TEMPLATES);
  }catch(RuntimeException invalid){return false;}
 }
 public boolean xsxArmorTrim(){return xsxArmorTrim;}
 public EquipmentCellStore xsxSelectArmorTrim(boolean trim){
  if(trim&&(xsxPotion||xsxEnchanting||xsxMusicDisc||used>CAPACITY||a.keySet().stream().anyMatch(k->!xsxIsArmorTrim(k))))
   throw new IllegalArgumentException("Wrong Armor Trim Cell contents");
  if(!trim&&a.keySet().stream().anyMatch(EquipmentCellStore::xsxIsArmorTrim))
   throw new IllegalArgumentException("Armor trim payload requires an Armor Trim Cell");
  xsxArmorTrim=trim;return this;
 }''')
 s=once(s,"return xsxMusicDisc?xsxIsMusicDisc(key):xsxPotion?xsxIsPotion(key):xsxEnchanting?xsxIsBook(key):(!xsxIsMusicDisc(key)&&(EquipmentEligibility.isEquipment(key)||xsxIsBook(key)));",
 "return xsxArmorTrim?xsxIsArmorTrim(key):xsxMusicDisc?xsxIsMusicDisc(key):xsxPotion?xsxIsPotion(key):xsxEnchanting?xsxIsBook(key):(!xsxIsArmorTrim(key)&&!xsxIsMusicDisc(key)&&(EquipmentEligibility.isEquipment(key)||xsxIsBook(key)));")
 i=s.index("static EquipmentCellStore decode(")
 part,n=re.subn(r'\(xsxIsMusicDisc\((\w+)\)\|\|xsxIsPotion\(\1\)\|\|xsxIsBook\(\1\)\|\|EquipmentEligibility\.isEquipment\(\1\)\)',r'(xsxIsArmorTrim(\1)||xsxIsMusicDisc(\1)||xsxIsPotion(\1)||xsxIsBook(\1)||EquipmentEligibility.isEquipment(\1))',s[i:]);assert n==1,n
 return s[:i]+part
edit("core/EquipmentCellStore.java",store)
def network(s):
 s,n=re.subn(r'EquipmentCellStore\.xsxIsMusicDisc\((\w+)\)\|\|EquipmentCellStore\.xsxIsPotion\(\1\)',r'EquipmentCellStore.xsxIsArmorTrim(\1)||EquipmentCellStore.xsxIsMusicDisc(\1)||EquipmentCellStore.xsxIsPotion(\1)',s);assert n>=2,n
 s,n=re.subn(r'if\s*\((\w+)\.xsxMusicDisc\(\)\|\|\1\.xsxPotion\(\)\|\|\1\.xsxEnchanting\(\)\)',r'if (\1.xsxArmorTrim()||\1.xsxMusicDisc()||\1.xsxPotion()||\1.xsxEnchanting())',s);assert n==1,n
 s,n=re.subn(r'if\(EquipmentCellStore\.xsxIsMusicDisc\((\w+)\)&&\1\.equals\(ItemKey\.simple\(\1\.itemId\(\)\)\)\)',r'if((EquipmentCellStore.xsxIsArmorTrim(\1)||EquipmentCellStore.xsxIsMusicDisc(\1))&&\1.equals(ItemKey.simple(\1.itemId())))',s);assert n==1,n
 return s
edit("core/StorageNetwork.java",network)
def item(s):
 s,n=re.subn(r'\.xsxSelectMusicDisc\(this instanceof MusicDiscCellItem\)',r'.xsxSelectMusicDisc(this instanceof MusicDiscCellItem).xsxSelectArmorTrim(this instanceof ArmorTrimCellItem)',s);assert n==2,n
 return s
edit("item/EquipmentCellItem.java",item)
(J/"item/ArmorTrimCellItem.java").write_text(r'''package dev.obsidiannetwork.item;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.TooltipDisplay;
public final class ArmorTrimCellItem extends EquipmentCellItem {
 public ArmorTrimCellItem(Properties p){super(p.stacksTo(1));}
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay d,Consumer<Component> text,TooltipFlag f){
  super.appendHoverText(s,c,d,line->{
   String value=line.getString();
   if(value.startsWith("Tools/Armor:"))
    text.accept(Component.literal("Armor Trims:"+value.substring("Tools/Armor:".length())).setStyle(line.getStyle()));
   else text.accept(line);
  },f);
  text.accept(Component.literal("Armor Trim Templates only - 64,000 capacity"));
  text.accept(Component.literal("Preferred over regular item cells"));
 }
}
''',"utf8")
def registration(s):
 m=re.search(r'(?m)^([ \t]*)public static final DeferredItem<[^;\n]+>\s+MUSIC_DISC_CELL\s*=',s);assert m
 s=s[:m.start()]+'''   public static final DeferredItem<dev.obsidiannetwork.item.ArmorTrimCellItem> ARMOR_TRIM_CELL =
      ITEMS.registerItem("armor_trim_cell",dev.obsidiannetwork.item.ArmorTrimCellItem::new);
'''+s[m.start():]
 m=re.search(r'(?m)^([ \t]*)output\.accept\([^\n;]*MUSIC_DISC_CELL[^\n;]*\);',s);assert m
 return s[:m.end()]+"\n"+m.group(1)+"output.accept((ItemLike)ARMOR_TRIM_CELL.get());"+s[m.end():]
edit("ObsidianNetwork.java",registration)
# Dedicated cell icon, same size and silhouette as the equipment cell.
im=Image.open(A/"textures/item/equipment_cell_64k.png").convert("RGBA");w,h=im.size
for y in range(h):
 for x in range(w):
  r,g,b,alpha=im.getpixel((x,y))
  if alpha and max(r,g,b)>60:
   v=max(r,g,b);im.putpixel((x,y),(int(v*.48),min(255,int(v*1.08)),int(v*.81),alpha))
d=ImageDraw.Draw(im);d.polygon([(w*5//16,h*4//16),(w*11//16,h*4//16),(w*12//16,h*6//16),(w*11//16,h*12//16),(w*5//16,h*12//16),(w*4//16,h*6//16)],fill="#27685e",outline="#d9bc79")
d.line((w*6//16,h*6//16,w*10//16,h*6//16),fill="#e9ce91")
d.line((w//2,h*6//16,w//2,h*10//16),fill="#e9ce91")
im.save(A/"textures/item"/(NAME+".png"))
put(A/"models/item"/(NAME+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":O+"item/"+NAME}})
put(A/"items"/(NAME+".json"),{"model":{"type":"minecraft:model","model":O+"item/"+NAME}})
# Define our own stable recipe tag: Vanilla no longer exposes trim_templates
# in 26.1.2. Include optional convention tags for modded trim templates.
trim_names=("sentry","dune","coast","wild","ward","eye","vex","tide","snout","rib","spire","wayfinder","shaper","silence","raiser","host","flow","bolt")
put(D/"tags/item/armor_trim_templates.json",{"replace":False,"values":[{"id":"minecraft:"+n+"_armor_trim_smithing_template","required":False} for n in trim_names]+[{"id":"#c:armor_trim_templates","required":False},{"id":"#minecraft:trim_templates","required":False}]})
put(D/"recipe"/(NAME+".json"),{"type":"minecraft:crafting_shaped","pattern":["DOD","RTR","DOD"],"key":{"D":"minecraft:diamond_block","O":"minecraft:obsidian","R":"minecraft:redstone_block","T":"#obsidiannetwork:armor_trim_templates"},"result":{"id":O+NAME,"count":1}})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork."+NAME]="64K Armor Trim Storage Cell";put(p,v)
def fixture(s):
 a='System.out.println("V179_V24_MUSIC_DISC_64K_MIXED_DRIVE_PASS");'
 return once(s,a,a+r'''
                       {
                        var trim44=new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.COAST_ARMOR_TRIM_SMITHING_TEMPLATE);
                        var desc44=new dev.obsidiannetwork.platform.MinecraftItemStackCodec(level.registryAccess()).describe(trim44);
                        var key44=desc44.key();var payload44=desc44.canonicalPayload();
                        var test44=new dev.obsidiannetwork.core.EquipmentCellStore().xsxSelectArmorTrim(true);
                        var iron44=dev.obsidiannetwork.core.ItemKey.simple("minecraft:iron_ingot");
                        var upgrade44=dev.obsidiannetwork.core.ItemKey.simple("minecraft:netherite_upgrade_smithing_template");
                        if(test44.previewInsertExact(iron44,new byte[0],1L)!=0L||test44.previewInsertExact(upgrade44,new byte[0],1L)!=0L||
                           test44.previewInsertExact(key44,payload44,64001L)!=64000L||test44.insertExact(key44,payload44,64001L)!=64000L||test44.free()!=0L)
                         throw new IllegalStateException("Armor Trim Cell filter/capacity");
                        var round44=dev.obsidiannetwork.core.EquipmentCellStore.decode(test44.encode()).xsxSelectArmorTrim(true);
                        if(round44.amount(key44)!=64000L||!java.util.Arrays.equals(round44.descriptor(key44),payload44))
                         throw new IllegalStateException("Armor Trim Cell persistence");
                        // Real drive slot and ordinary cells remain connected.
                        var saved44=mixed22.removeCellAt(1);
                        var trimItem44=ObsidianNetwork.ARMOR_TRIM_CELL.get();
                        if(!mixed22.insertCellAt(1,new net.minecraft.world.item.ItemStack(trimItem44)))
                         throw new IllegalStateException("Armor Trim Cell attach");
                        rt.descriptors().registerKnown(key44,payload44);
                        if(storage22.previewInsertExact(key44,payload44,2L)!=2L||
                           storage22.insertExact(key44,payload44,1L)!=1L||
                           storage22.insertExactFollowingPreview(key44,payload44,1L)!=1L||
                           trimItem44.readStore(mixed22.cellStack(1)).amount(key44)!=2L||
                           storage22.cells().stream().anyMatch(c->c.amount(key44)>0L))
                         throw new IllegalStateException("Armor Trim Cell mixed Drive priority");
                        var shell44=mixed22.removeCellAt(1);
                        if(trimItem44.readStore(shell44).amount(key44)!=2L||
                           !mixed22.insertCellAt(1,shell44)||storage22.extract(key44,2L)!=2L)
                         throw new IllegalStateException("Armor Trim Cell detach / extract");
                        mixed22.removeCellAt(1);
                        if(!mixed22.insertCellAt(1,saved44))throw new IllegalStateException("Armor Trim Cell fixture restore");
                        System.out.println("V44_ARMOR_TRIM_64K_MIXED_DRIVE_PASS");
                       }
''')
edit("build103/Build103GameTests.java",fixture)
print("V44_ARMOR_TRIM_CELL_64K_SOURCE_PASS")
