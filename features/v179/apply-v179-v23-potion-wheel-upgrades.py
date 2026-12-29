#!/usr/bin/env python3
"""Regular v23. Dedicated exact-descriptor potion storage and portable armor menu."""
import os,re,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a[:140],s.count(a))
 return s.replace(a,b,1)
def edit(p,fn):
 p=J/p;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
def store(s):
 s=once(s," private boolean xsxEnchanting;",r''' private boolean xsxEnchanting;
 private boolean xsxPotion;
 public static final long POTION_CAPACITY=16000L;
 public long xsxCapacity(){return xsxPotion?POTION_CAPACITY:CAPACITY;}
 public static boolean xsxIsPotion(ItemKey key){
  String id=key.itemId();
  if(id.equals("minecraft:potion")||id.equals("minecraft:splash_potion")||id.equals("minecraft:lingering_potion"))return true;
  if(id.startsWith("minecraft:"))return false;
  try{
   var item=net.minecraft.core.registries.BuiltInRegistries.ITEM.getOptional(net.minecraft.resources.Identifier.parse(id)).orElse(null);
   return item instanceof net.minecraft.world.item.PotionItem;
  }catch(RuntimeException ignored){return false;}
 }
 public boolean xsxPotion(){return xsxPotion;}
 public EquipmentCellStore xsxSelectPotion(boolean potion){
  if(potion&&(used>POTION_CAPACITY||xsxEnchanting||a.keySet().stream().anyMatch(k->!xsxIsPotion(k))))
   throw new IllegalArgumentException("Wrong Potion Cell contents");
  if(!potion&&a.keySet().stream().anyMatch(k->xsxIsPotion(k)&&!EquipmentEligibility.isEquipment(k)))
   throw new IllegalArgumentException("Potion payload requires a Potion Cell");
  xsxPotion=potion;return this;
 }''')
 s=once(s,"return xsxEnchanting?xsxIsBook(key):(EquipmentEligibility.isEquipment(key)||xsxIsBook(key));",
 "return xsxPotion?xsxIsPotion(key):xsxEnchanting?xsxIsBook(key):(EquipmentEligibility.isEquipment(key)||xsxIsBook(key));")
 s,n=re.subn(r'return\s+CAPACITY\s*-\s*used\s*;', 'return xsxCapacity()-used;',s);assert n==1
 i=s.index("static EquipmentCellStore decode(");part=s[i:]
 part,n=re.subn(r'\(xsxIsBook\((\w+)\)\|\|EquipmentEligibility\.isEquipment\(\1\)\)',r'(xsxIsPotion(\1)||xsxIsBook(\1)||EquipmentEligibility.isEquipment(\1))',part);assert n==1
 return s[:i]+part
edit("core/EquipmentCellStore.java",store)
def network(s):
 s,n=re.subn(r'EquipmentCellStore\.xsxIsBook\((\w+)\)\|\|EquipmentEligibility\.isEquipment\(\1\)',r'EquipmentCellStore.xsxIsPotion(\1)||EquipmentCellStore.xsxIsBook(\1)||EquipmentEligibility.isEquipment(\1)',s);assert n>=2
 s,n=re.subn(r'if\s*\((\w+)\.xsxEnchanting\(\)\)',r'if (\1.xsxPotion()||\1.xsxEnchanting())',s);assert n==1
 return s
edit("core/StorageNetwork.java",network)
def item(s):
 s,n=re.subn(r'\.xsxSelectEnchanting\(this instanceof EnchantingCellItem\)',r'.xsxSelectEnchanting(this instanceof EnchantingCellItem).xsxSelectPotion(this instanceof PotionCellItem)',s);assert n==2
 return s
edit("item/EquipmentCellItem.java",item)
(J/"item/PotionCellItem.java").write_text(r'''package dev.obsidiannetwork.item;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.TooltipDisplay;
public final class PotionCellItem extends EquipmentCellItem {
 public PotionCellItem(Properties p){super(p.stacksTo(1));}
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay d,Consumer<Component> text,TooltipFlag f){
  long used=0;
  try{var contents=s.get(dev.obsidiannetwork.registry.ModDataComponents.EQUIPMENT_CELL_CONTENTS.get());if(contents!=null)used=contents.used();}catch(RuntimeException ignored){}
  text.accept(Component.literal(String.format(java.util.Locale.ROOT,"%,d / 16,000 Potions",used)));
  text.accept(Component.literal("Potion, Splash Potion and Lingering Potion only"));
 }
}
''',"utf8")
def registration(s):
 m=re.search(r'(?m)^([ \t]*)public static final DeferredItem<[^;\n]+>\s+ENCHANTING_CELL\s*=',s);assert m
 s=s[:m.start()]+'''   public static final DeferredItem<dev.obsidiannetwork.item.PotionCellItem> POTION_CELL =
      ITEMS.registerItem("potion_cell",dev.obsidiannetwork.item.PotionCellItem::new);
'''+s[m.start():]
 m=re.search(r'(?m)^([ \t]*)output\.accept\([^\n;]*ENCHANTING_CELL[^\n;]*\);',s);assert m
 return s[:m.end()]+"\n"+m.group(1)+"output.accept((ItemLike)POTION_CELL.get());"+s[m.end():]
edit("ObsidianNetwork.java",registration)
im=Image.open(A/"textures/item/equipment_cell_64k.png").convert("RGBA");w,h=im.size
for y in range(h):
 for x in range(w):
  r,g,b,a=im.getpixel((x,y))
  if a and max(r,g,b)>60:
   v=max(r,g,b);im.putpixel((x,y),(int(v*.44),int(v*.83),min(255,int(v*1.12)),a))
d=ImageDraw.Draw(im);k=max(1,w//32)
d.rectangle((w*7//16,h//4,w*9//16,h*3//8),fill="#c0cfe0")
d.polygon([(w*7//16,h*3//8),(w*5//16,h*9//16),(w*5//16,h*11//16),(w*11//16,h*11//16),(w*11//16,h*9//16),(w*9//16,h*3//8)],fill="#13778c",outline="#bcecf9")
d.line((w*6//16,h*9//16,w*6//16,h*10//16),fill="#a5faff",width=k)
im.save(A/"textures/item/potion_cell.png")
put(A/"models/item/potion_cell.json",{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/potion_cell"}})
put(A/"items/potion_cell.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/potion_cell"}})
put(D/"recipe/potion_cell.json",{"type":"minecraft:crafting_shaped","pattern":["DGD","RBR","DGD"],"key":{"D":"minecraft:diamond","G":"minecraft:glass","R":"minecraft:redstone_block","B":"minecraft:brewing_stand"},"result":{"id":"obsidiannetwork:potion_cell","count":1}})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=json.loads(p.read_text());v["item.obsidiannetwork.potion_cell"]="Potion Cell";put(p,v)
# Same menu, same upgrade code, only a different authoritative equipment
# target. Null station is a private server-created portable mode.
def menu(s):
 s=once(s,"station=pos.immutable();","station=pos==null?null:pos.immutable();")
 s=once(s," private boolean valid(){",r''' public static boolean xsxPortableAllowed(ServerPlayer p){
  return p.isAlive()&&!p.isSpectator()&&PowerArmorRuntime.full(p)
    &&!PowerArmorSuitWorld.xsxClassicBusy(p)&&!PowerArmorEntrySequence655.xsxClassicBusy(p)
    &&!PowerArmorExitSequence650.xsxClassicBusy(p)&&!PowerArmorRecall.xsxClassicBusy(p)
    &&!V179NanotechVault.busy(p);
 }
 public static int xsxOpenPortable(ServerPlayer p){
  if(!xsxPortableAllowed(p)){p.sendOverlayMessage(net.minecraft.network.chat.Component.literal("Equip a complete Power Armor first."));return 0;}
  p.openMenu(new net.minecraft.world.SimpleMenuProvider((id,inv,actor)->new ArmorStationMenu(id,inv,p,null),
   net.minecraft.network.chat.Component.literal("Power Armor Upgrades")));
  return 1;
 }
 private ItemStack xsxArmor(net.minecraft.world.entity.EquipmentSlot slot){
  return station==null?owner.getItemBySlot(slot):suit.getItemBySlot(slot);
 }
 private void xsxSetArmor(net.minecraft.world.entity.EquipmentSlot slot,ItemStack stack){
  if(station==null)owner.setItemSlot(slot,stack);else suit.setItemSlot(slot,stack);
 }
 private boolean valid(){
  if(station==null)return xsxPortableAllowed(owner);''')
 # Only replace the old accesses below valid(), not the helper fallback.
 i=s.index(" private boolean valid(){");part=s[i:]
 part=part.replace("suit.getItemBySlot(","xsxArmor(").replace("suit.setItemSlot(","xsxSetArmor(")
 part,n=re.subn(r'if\s*\(\s*suit\s*==\s*null\s*\)',"if(station!=null&&suit==null)",part);assert n>=3
 part=once(part," private ArmorStand resolve(){"," private ArmorStand resolve(){\n  if(station==null)return null;")
 return s[:i]+part
edit("powerarmor/ArmorStationMenu.java",menu)
def commands(s):
 a='.then(Commands.literal("animation")'
 # add a sibling, not a new root command with different permissions
 return once(s,a,'.then(Commands.literal("upgrades").executes(c->ArmorStationMenu.xsxOpenPortable(c.getSource().getPlayerOrException())))\n      '+a)
edit("powerarmor/PowerArmorCommands.java",commands)
def wheel(s):
 m=re.search(r'private\s+static\s+void\s+activate\(\s*int\s+(\w+)\s*\)\s*\{',s);assert m
 v=m.group(1)
 s=s[:m.end()]+f'''
  if({v}==15){{
   var p=net.minecraft.client.Minecraft.getInstance().player;
   if(p!=null&&p.connection!=null)p.connection.sendCommand("powerarmor upgrades");
   return;
  }}
'''+s[m.end():]
 s=once(s," private static String xsxArmorActionLabel(int i){",r''' private static int[] xsxWithUpgrades(int[] base){
  var p=net.minecraft.client.Minecraft.getInstance().player;
  if(p==null)return base;
  int tier=dev.obsidiannetwork.powerarmor.PowerArmorRuntime.tier(p.getItemBySlot(dev.obsidiannetwork.powerarmor.PowerArmorRuntime.SLOTS[0]),0);
  if(tier<=0)return base;
  for(int i=1;i<4;i++)if(dev.obsidiannetwork.powerarmor.PowerArmorRuntime.tier(p.getItemBySlot(dev.obsidiannetwork.powerarmor.PowerArmorRuntime.SLOTS[i]),i)!=tier)return base;
  int[] result=java.util.Arrays.copyOf(base,base.length+1);result[base.length]=15;return result;
 }
 private static String xsxArmorActionLabel(int i){
  if(i==15)return "OPEN ARMOR UPGRADES";''')
 m=re.search(r'return V178WheelPreferences\.customize\(([^;\n]+)\);',s);assert m
 s=s[:m.start()]+"return V178WheelPreferences.customize(xsxWithUpgrades("+m.group(1)+"));"+s[m.end():]
 # Match the real renderer's local name/cx/cy/color arguments. Preserve
 # the center anchor and all HUD transforms outside the individual label.
 m=re.search(r'(\w+)\.text\(\s*mc\.font,\s*(\w+),\s*(\w+)\s*-\s*mc\.font\.width\(\2\)\s*/\s*2,\s*(\w+)\s*-\s*4,\s*([^;]+)\);',s)
 assert m,"wheel label drawing"
 g,label,x,y,color=m.groups()
 return s[:m.start()]+f'''{g}.pose().pushMatrix();
   try{{
    float scale=Math.min(.78F,Math.max(.42F,57F/Math.max(1,mc.font.width({label}))));
    {g}.pose().translate({x},{y});{g}.pose().scale(scale,scale);
    {g}.text(mc.font,{label},-mc.font.width({label})/2,-4,{color});
   }}finally{{{g}.pose().popMatrix();}}'''+s[m.end():]
edit("client/NetworkActionWheelClient.java",wheel)
def prefs(s):
 s=once(s,'"Open Arc Reactor"','"Open Arc Reactor","Open Armor Upgrades"')
 # Use LABELS length consistently for future actions; 12 remains mandatory.
 s=re.sub(r'for\s*\(int i=0;i<\d+;i\+\+\)', 'for(int i=0;i<LABELS.length;i++)',s)
 s,n=re.subn(r'ensure\(\);return [^;]+;', 'ensure();return action==12||!hidden.contains(action);',s);assert n==1
 s,n=re.subn(r'ensure\(\);if\(action<0\|\|[^;]+\)return;', 'ensure();if(action<0||action==12||action>=LABELS.length)return;',s);assert n==1
 return s
edit("client/V178WheelPreferences.java",prefs)
def screen(s):
 m=re.search(r'for\s*\(int\s+(\w+)=0;\1<14;\1\+\+\)',s);assert m
 s=once(s,m.group(0),m.group(0).replace("<14","<15"))
 # Make room for the eighth row while preserving settings buttons.
 s=s.replace("top+157","top+207").replace("top+182","top+207").replace("2*w+26,213","2*w+26,263").replace("y+192","y+242").replace("height-262","height-312")
 return s
edit("client/V178WheelSettingsScreen.java",screen)
# Exact descriptor capacity and overflow in a connected network, without
# changing existing book or equipment payloads.
def fixture(s):
 a='System.out.println("V179_V22_ENCHANTING_MIXED_REAL_DRIVE_PRIORITY_PASS");'
 return once(s,a,a+r'''
                      {
                       var potion23=new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.POTION);
                       potion23.set(net.minecraft.core.component.DataComponents.CUSTOM_NAME,net.minecraft.network.chat.Component.literal("Potion Cell regression"));
                       var d23=new dev.obsidiannetwork.platform.MinecraftItemStackCodec(level.registryAccess()).describe(potion23);
                       var store23=new dev.obsidiannetwork.core.EquipmentCellStore().xsxSelectPotion(true);
                       if(store23.previewInsertExact(d23.key(),d23.canonicalPayload(),16001L)!=16000L
                          ||store23.insertExact(d23.key(),d23.canonicalPayload(),16001L)!=16000L
                          ||store23.free()!=0L||store23.previewInsertExact(book22,payload22,1L)!=0L)
                        throw new IllegalStateException("Potion capacity/filter");
                       var copy23=dev.obsidiannetwork.core.EquipmentCellStore.decode(store23.encode()).xsxSelectPotion(true);
                       if(copy23.amount(d23.key())!=16000L||!java.util.Arrays.equals(copy23.descriptor(d23.key()),d23.canonicalPayload()))
                        throw new IllegalStateException("Potion payload roundtrip");
                       var pnormal23=mixed22.removeCellAt(0);
                       if(!mixed22.insertCellAt(0,new net.minecraft.world.item.ItemStack(ObsidianNetwork.POTION_CELL.get())))
                        throw new IllegalStateException("Potion Drive attach");
                       rt.descriptors().registerKnown(d23.key(),d23.canonicalPayload());
                       if(storage22.previewInsertExact(d23.key(),d23.canonicalPayload(),2L)!=2L
                           ||storage22.insertExact(d23.key(),d23.canonicalPayload(),2L)!=2L
                           ||ObsidianNetwork.POTION_CELL.get().readStore(mixed22.cellStack(0)).amount(d23.key())!=2L
                           ||storage22.extract(d23.key(),2L)!=2L)
                        throw new IllegalStateException("Potion mixed-drive priority");
                       mixed22.removeCellAt(0);
                       if(!mixed22.insertCellAt(0,pnormal23))throw new IllegalStateException("Potion fixture restore");
                       System.out.println("V179_V23_POTION_16K_MIXED_DRIVE_PASS");
                      }
''')
edit("build103/Build103GameTests.java",fixture)
print("V179_V23_POTION_16K_PORTABLE_UPGRADES_WHEEL_SOURCE_PASS")
