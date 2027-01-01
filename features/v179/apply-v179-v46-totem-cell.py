#!/usr/bin/env python3
"""64k Totem Cell. Exact descriptors use existing specialized storage lane.
Dedicated cells are prioritized ahead of general item cells, then overflow."""
import os,re,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
O="obsidiannetwork:";NAME="totem_cell"
def once(s,a,b):
 assert s.count(a)==1,(a[:180],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;p.write_text(fn(p.read_text("utf8")),"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def store(s):
 s=once(s," private boolean xsxArmorTrim;",r''' private boolean xsxArmorTrim;
 private boolean xsxTotem;
 public static boolean xsxIsTotem(ItemKey key){return "minecraft:totem_of_undying".equals(key.itemId());}
 public boolean xsxTotem(){return xsxTotem;}
 public EquipmentCellStore xsxSelectTotem(boolean totem){
  if(totem&&(xsxPotion||xsxEnchanting||xsxMusicDisc||xsxArmorTrim||used>CAPACITY||a.keySet().stream().anyMatch(k->!xsxIsTotem(k))))
   throw new IllegalArgumentException("Wrong Totem Cell contents");
  if(!totem&&a.keySet().stream().anyMatch(EquipmentCellStore::xsxIsTotem))
   throw new IllegalArgumentException("Totem payload requires a Totem Cell");
  xsxTotem=totem;return this;
 }''')
 s=once(s,"return xsxArmorTrim?xsxIsArmorTrim(key):","return xsxTotem?xsxIsTotem(key):xsxArmorTrim?xsxIsArmorTrim(key):")
 s=once(s,"(!xsxIsArmorTrim(key)&&!xsxIsMusicDisc(key)","(!xsxIsTotem(key)&&!xsxIsArmorTrim(key)&&!xsxIsMusicDisc(key)")
 i=s.index("static EquipmentCellStore decode(")
 part,n=re.subn(r'xsxIsArmorTrim\((\w+)\)\|\|xsxIsMusicDisc\(\1\)',r'xsxIsTotem(\1)||xsxIsArmorTrim(\1)||xsxIsMusicDisc(\1)',s[i:]);assert n==1,n
 return s[:i]+part
edit("core/EquipmentCellStore.java",store)
def network(s):
 s,n=re.subn(r'EquipmentCellStore\.xsxIsArmorTrim\((\w+)\)\|\|EquipmentCellStore\.xsxIsMusicDisc\(\1\)',r'EquipmentCellStore.xsxIsTotem(\1)||EquipmentCellStore.xsxIsArmorTrim(\1)||EquipmentCellStore.xsxIsMusicDisc(\1)',s);assert n>=3,n
 s,n=re.subn(r'(\w+)\.xsxArmorTrim\(\)\|\|\1\.xsxMusicDisc\(\)',r'\1.xsxTotem()||\1.xsxArmorTrim()||\1.xsxMusicDisc()',s);assert n==1,n
 return s
edit("core/StorageNetwork.java",network)
def item(s):
 s,n=re.subn(r'\.xsxSelectArmorTrim\(this instanceof ArmorTrimCellItem\)',r'.xsxSelectArmorTrim(this instanceof ArmorTrimCellItem).xsxSelectTotem(this instanceof TotemCellItem)',s);assert n==2,n
 return s
edit("item/EquipmentCellItem.java",item)
(J/"item/TotemCellItem.java").write_text(r'''package dev.obsidiannetwork.item;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.TooltipDisplay;
public final class TotemCellItem extends EquipmentCellItem {
 public TotemCellItem(Properties p){super(p.stacksTo(1));}
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay d,Consumer<Component> text,TooltipFlag f){
  super.appendHoverText(s,c,d,line->{
   String value=line.getString();
   if(value.startsWith("Tools/Armor:"))text.accept(Component.literal("Totems:"+value.substring("Tools/Armor:".length())).setStyle(line.getStyle()));
   else text.accept(line);
  },f);
  text.accept(Component.literal("Totems of Undying only - 64,000 capacity"));
  text.accept(Component.literal("Preferred over regular item cells"));
 }
}
''',"utf8")
def registration(s):
 m=re.search(r'(?m)^([ \t]*)public static final DeferredItem<[^;\n]+>\s+MUSIC_DISC_CELL\s*=',s);assert m
 s=s[:m.start()]+'''   public static final DeferredItem<dev.obsidiannetwork.item.TotemCellItem> TOTEM_CELL =
      ITEMS.registerItem("totem_cell",dev.obsidiannetwork.item.TotemCellItem::new);
'''+s[m.start():]
 m=re.search(r'(?m)^([ \t]*)output\.accept\([^\n;]*MUSIC_DISC_CELL[^\n;]*\);',s);assert m
 return s[:m.end()]+"\n"+m.group(1)+"output.accept((ItemLike)TOTEM_CELL.get());"+s[m.end():]
edit("ObsidianNetwork.java",registration)

im=Image.open(A/"textures/item/equipment_cell_64k.png").convert("RGBA");w,h=im.size
for y in range(h):
 for x in range(w):
  r,g,b,a=im.getpixel((x,y))
  if a and max(r,g,b)>60:
   v=max(r,g,b);im.putpixel((x,y),(int(v*.85),min(255,int(v*1.05)),int(v*.37),a))
d=ImageDraw.Draw(im)
d.rectangle((w*6//16,h*3//16,w*10//16,h*6//16),fill="#e9c45b",outline="#77501e")
d.rectangle((w*3//16,h*6//16,w*13//16,h*8//16),fill="#e9c45b")
d.rectangle((w*6//16,h*7//16,w*10//16,h*12//16),fill="#d6a641")
for x in (w*7//16,w*9//16):d.point((x,h*4//16),fill="#39ea77")
im.save(A/"textures/item"/(NAME+".png"))
put(A/"models/item"/(NAME+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":O+"item/"+NAME}})
put(A/"items"/(NAME+".json"),{"model":{"type":"minecraft:model","model":O+"item/"+NAME}})
put(D/"recipe"/(NAME+".json"),{"type":"minecraft:crafting_shaped","pattern":["DOD","RTR","DOD"],"key":{"D":"minecraft:diamond_block","O":"minecraft:obsidian","R":"minecraft:redstone_block","T":"minecraft:totem_of_undying"},"result":{"id":O+NAME,"count":1}})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork."+NAME]="64K Totem Storage Cell";put(p,v)
def fixture(s):
 a='System.out.println("V44_ARMOR_TRIM_64K_MIXED_DRIVE_PASS");'
 return once(s,a,a+r'''
                       {
                        var trim46=new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.TOTEM_OF_UNDYING);
                        var desc46=new dev.obsidiannetwork.platform.MinecraftItemStackCodec(level.registryAccess()).describe(trim46);
                        var key46=desc46.key();var payload46=desc46.canonicalPayload();
                        var test46=new dev.obsidiannetwork.core.EquipmentCellStore().xsxSelectTotem(true);
                        var iron46=dev.obsidiannetwork.core.ItemKey.simple("minecraft:iron_ingot");
                        var upgrade46=dev.obsidiannetwork.core.ItemKey.simple("minecraft:netherite_upgrade_smithing_template");
                        if(test46.previewInsertExact(iron46,new byte[0],1L)!=0L||test46.previewInsertExact(upgrade46,new byte[0],1L)!=0L||
                           test46.previewInsertExact(key46,payload46,64001L)!=64000L||test46.insertExact(key46,payload46,64001L)!=64000L||test46.free()!=0L)
                         throw new IllegalStateException("Totem Cell filter/capacity");
                        var round46=dev.obsidiannetwork.core.EquipmentCellStore.decode(test46.encode()).xsxSelectTotem(true);
                        if(round46.amount(key46)!=64000L||!java.util.Arrays.equals(round46.descriptor(key46),payload46))
                         throw new IllegalStateException("Totem Cell persistence");
                        // Real drive slot and ordinary cells remain connected.
                        var saved46=mixed22.removeCellAt(1);
                        var trimItem46=ObsidianNetwork.TOTEM_CELL.get();
                        if(!mixed22.insertCellAt(1,new net.minecraft.world.item.ItemStack(trimItem46)))
                         throw new IllegalStateException("Totem Cell attach");
                        rt.descriptors().registerKnown(key46,payload46);
                        if(storage22.previewInsertExact(key46,payload46,2L)!=2L||
                           storage22.insertExact(key46,payload46,1L)!=1L||
                           storage22.insertExactFollowingPreview(key46,payload46,1L)!=1L||
                           trimItem46.readStore(mixed22.cellStack(1)).amount(key46)!=2L||
                           storage22.cells().stream().anyMatch(c->c.amount(key46)>0L))
                         throw new IllegalStateException("Totem Cell mixed Drive priority");
                        var shell46=mixed22.removeCellAt(1);
                        if(trimItem46.readStore(shell46).amount(key46)!=2L||
                           !mixed22.insertCellAt(1,shell46)||storage22.extract(key46,2L)!=2L)
                         throw new IllegalStateException("Totem Cell detach / extract");
                        mixed22.removeCellAt(1);
                        if(!mixed22.insertCellAt(1,saved46))throw new IllegalStateException("Totem Cell fixture restore");
                        System.out.println("V46_TOTEM_64K_MIXED_DRIVE_PASS");
                       }
''')
edit("build103/Build103GameTests.java",fixture)

print("V46_TOTEM_64K_SOURCE_PASS")
