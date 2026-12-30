#!/usr/bin/env python3
"""64k Music Disc Cell uses the existing exact-descriptor storage lane.
Prioritize dedicated cells on exact insert; retain ordinary cell overflow."""
import os,re,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a[:150],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
def store(s):
 s=once(s," private boolean xsxPotion;",r''' private boolean xsxPotion;
 private boolean xsxMusicDisc;
 public static boolean xsxIsMusicDisc(ItemKey key){
  String id=key.itemId();
  if(id.startsWith("minecraft:music_disc_"))return true;
  if(id.startsWith("minecraft:"))return false;
  try{
   var item=net.minecraft.core.registries.BuiltInRegistries.ITEM.getOptional(net.minecraft.resources.Identifier.parse(id)).orElse(null);
   return item!=null&&item.components().has(net.minecraft.core.component.DataComponents.JUKEBOX_PLAYABLE);
  }catch(RuntimeException invalid){return false;}
 }
 public boolean xsxMusicDisc(){return xsxMusicDisc;}
 public EquipmentCellStore xsxSelectMusicDisc(boolean music){
  if(music&&(xsxPotion||xsxEnchanting||used>CAPACITY||a.keySet().stream().anyMatch(k->!xsxIsMusicDisc(k))))
   throw new IllegalArgumentException("Wrong Music Disc Cell contents");
  if(!music&&a.keySet().stream().anyMatch(k->xsxIsMusicDisc(k)&&!EquipmentEligibility.isEquipment(k)))
   throw new IllegalArgumentException("Music disc payload requires a Music Disc Cell");
  xsxMusicDisc=music;return this;
 }''')
 s=once(s,"return xsxPotion?xsxIsPotion(key):xsxEnchanting?xsxIsBook(key):(EquipmentEligibility.isEquipment(key)||xsxIsBook(key));",
 "return xsxMusicDisc?xsxIsMusicDisc(key):xsxPotion?xsxIsPotion(key):xsxEnchanting?xsxIsBook(key):(!xsxIsMusicDisc(key)&&(EquipmentEligibility.isEquipment(key)||xsxIsBook(key)));")
 i=s.index("static EquipmentCellStore decode(")
 part,n=re.subn(r'\(xsxIsPotion\((\w+)\)\|\|xsxIsBook\(\1\)\|\|EquipmentEligibility\.isEquipment\(\1\)\)',r'(xsxIsMusicDisc(\1)||xsxIsPotion(\1)||xsxIsBook(\1)||EquipmentEligibility.isEquipment(\1))',s[i:])
 assert n==1,n
 return s[:i]+part
edit("core/EquipmentCellStore.java",store)
def network(s):
 s,n=re.subn(r'EquipmentCellStore\.xsxIsPotion\((\w+)\)\|\|EquipmentCellStore\.xsxIsBook\(\1\)\|\|EquipmentEligibility\.isEquipment\(\1\)',r'EquipmentCellStore.xsxIsMusicDisc(\1)||EquipmentCellStore.xsxIsPotion(\1)||EquipmentCellStore.xsxIsBook(\1)||EquipmentEligibility.isEquipment(\1)',s);assert n>=2,n
 s,n=re.subn(r'if\s*\((\w+)\.xsxPotion\(\)\|\|\1\.xsxEnchanting\(\)\)',r'if (\1.xsxMusicDisc()||\1.xsxPotion()||\1.xsxEnchanting())',s);assert n==1,n
 # Legacy simple-key insert API must also respect music-disc priority.
 m=re.search(r'public long insert\(ItemKey (\w+), long (\w+)\)\s*\{',s);assert m
 key,count=m.groups()
 s=s[:m.end()]+f'''
      if(EquipmentCellStore.xsxIsMusicDisc({key})&&{key}.equals(ItemKey.simple({key}.itemId())))
         return insertExact({key},new byte[0],{count});
'''+s[m.end():]
 return s
edit("core/StorageNetwork.java",network)
def item(s):
 s,n=re.subn(r'\.xsxSelectPotion\(this instanceof PotionCellItem\)',r'.xsxSelectPotion(this instanceof PotionCellItem).xsxSelectMusicDisc(this instanceof MusicDiscCellItem)',s);assert n==2,n
 return s
edit("item/EquipmentCellItem.java",item)
(J/"item/MusicDiscCellItem.java").write_text(r'''package dev.obsidiannetwork.item;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.TooltipDisplay;
public final class MusicDiscCellItem extends EquipmentCellItem {
 public MusicDiscCellItem(Properties p){super(p.stacksTo(1));}
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay d,Consumer<Component> text,TooltipFlag f){
  super.appendHoverText(s,c,d,line->{
   String value=line.getString();
   if(value.startsWith("Tools/Armor:"))
    text.accept(Component.literal("Music Discs:"+value.substring("Tools/Armor:".length())).setStyle(line.getStyle()));
   else text.accept(line);
  },f);
  text.accept(Component.literal("Music Discs only - 64,000 capacity"));
 }
}
''',"utf8")
def registration(s):
 m=re.search(r'(?m)^([ \t]*)public static final DeferredItem<[^;\n]+>\s+POTION_CELL\s*=',s);assert m
 s=s[:m.start()]+'''   public static final DeferredItem<dev.obsidiannetwork.item.MusicDiscCellItem> MUSIC_DISC_CELL =
      ITEMS.registerItem("music_disc_cell",dev.obsidiannetwork.item.MusicDiscCellItem::new);
'''+s[m.start():]
 m=re.search(r'(?m)^([ \t]*)output\.accept\([^\n;]*POTION_CELL[^\n;]*\);',s);assert m
 return s[:m.end()]+"\n"+m.group(1)+"output.accept((ItemLike)MUSIC_DISC_CELL.get());"+s[m.end():]
edit("ObsidianNetwork.java",registration)
im=Image.open(A/"textures/item/equipment_cell_64k.png").convert("RGBA");w,h=im.size
for y in range(h):
 for x in range(w):
  r,g,b,alpha=im.getpixel((x,y))
  if alpha and max(r,g,b)>60:
   v=max(r,g,b);im.putpixel((x,y),(min(255,int(v*1.12)),int(v*.76),int(v*.40),alpha))
d=ImageDraw.Draw(im)
d.ellipse((w*5//16,h*5//16,w*11//16,h*11//16),fill="#23242c",outline="#dfac59")
d.ellipse((w*7//16,h*7//16,w*9//16,h*9//16),fill="#d7a356")
d.point((w//2,h//2),fill="#272535")
im.save(A/"textures/item/music_disc_cell.png")
put(A/"models/item/music_disc_cell.json",{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/music_disc_cell"}})
put(A/"items/music_disc_cell.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/music_disc_cell"}})
put(D/"recipe/music_disc_cell.json",{"type":"minecraft:crafting_shaped","pattern":["DOD","RJR","DOD"],"key":{"D":"minecraft:diamond_block","O":"minecraft:obsidian","R":"minecraft:redstone_block","J":"minecraft:jukebox"},"result":{"id":"obsidiannetwork:music_disc_cell","count":1}})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork.music_disc_cell"]="Music Disc Cell";put(p,v)
# Craft vanilla Elytra; endgame ingredient requirement is intentional.
put(D/"recipe/elytra.json",{"type":"minecraft:crafting_shaped","pattern":["NSN","PDP","NSN"],"key":{"P":"minecraft:phantom_membrane","S":"minecraft:shulker_shell","N":"minecraft:netherite_ingot","D":"minecraft:dragon_breath"},"result":{"id":"minecraft:elytra","count":1}})
def fixture(s):
 a='System.out.println("V179_V23_POTION_16K_MIXED_DRIVE_PASS");'
 return once(s,a,a+r'''
                       {
                        var disc24=new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.MUSIC_DISC_CAT);
                        disc24.set(net.minecraft.core.component.DataComponents.CUSTOM_NAME,net.minecraft.network.chat.Component.literal("Music Disc Cell regression"));
                        var desc24=new dev.obsidiannetwork.platform.MinecraftItemStackCodec(level.registryAccess()).describe(disc24);
                        var key24=desc24.key();var payload24=desc24.canonicalPayload();
                        var store24=new dev.obsidiannetwork.core.EquipmentCellStore().xsxSelectMusicDisc(true);
                        if(store24.previewInsertExact(key24,payload24,64001L)!=64000L||
                           store24.insertExact(key24,payload24,64001L)!=64000L||store24.free()!=0L)
                         throw new IllegalStateException("Music Disc Cell capacity");
                        var round24=dev.obsidiannetwork.core.EquipmentCellStore.decode(store24.encode()).xsxSelectMusicDisc(true);
                        if(round24.amount(key24)!=64000L||!java.util.Arrays.equals(round24.descriptor(key24),payload24))
                         throw new IllegalStateException("Music Disc Cell payload");
                        var wrong24=new dev.obsidiannetwork.core.EquipmentCellStore().xsxSelectMusicDisc(true);
                        if(wrong24.previewInsertExact(book22,payload22,1L)!=0L||
                           wrong24.previewInsertExact(d23.key(),d23.canonicalPayload(),1L)!=0L)
                         throw new IllegalStateException("Music Disc Cell wrong item");
                        var saved24=mixed22.removeCellAt(1);
                        var musicItem24=ObsidianNetwork.MUSIC_DISC_CELL.get();
                        if(!mixed22.insertCellAt(1,new net.minecraft.world.item.ItemStack(musicItem24)))
                         throw new IllegalStateException("Music Disc Cell attach");
                        rt.descriptors().registerKnown(key24,payload24);
                        if(storage22.previewInsertExact(key24,payload24,2L)!=2L||
                           storage22.insertExact(key24,payload24,1L)!=1L||
                           storage22.insertExactFollowingPreview(key24,payload24,1L)!=1L||
                           musicItem24.readStore(mixed22.cellStack(1)).amount(key24)!=2L||
                           storage22.cells().stream().anyMatch(c->c.amount(key24)>0))
                         throw new IllegalStateException("Music Disc mixed Drive priority");
                        var shell24=mixed22.removeCellAt(1);
                        if(musicItem24.readStore(shell24).amount(key24)!=2L||
                           !mixed22.insertCellAt(1,shell24)||storage22.extract(key24,2L)!=2L)
                         throw new IllegalStateException("Music Disc detach / extract");
                        mixed22.removeCellAt(1);
                        if(!mixed22.insertCellAt(1,saved24))throw new IllegalStateException("Music Disc fixture restore");
                        System.out.println("V179_V24_MUSIC_DISC_64K_MIXED_DRIVE_PASS");
                       }
''')
edit("build103/Build103GameTests.java",fixture)
print("V179_V24_MUSIC_DISC_CELL_64K_ELYTRA_SOURCE_PASS")
