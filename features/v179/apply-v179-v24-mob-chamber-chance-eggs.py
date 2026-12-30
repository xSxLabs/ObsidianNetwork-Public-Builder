#!/usr/bin/env python3
"""Independent spawn egg upgrade and probabilistic, paid simulation attempts."""
import os,json,re
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a[:140],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
def registry(s):
 m=re.search(r'(?m)^([ \t]*)public static final DeferredItem<[^;\n]+>\s+V179_MOB_CHAMBER_BEHEADING\s*=',s);assert m
 s=s[:m.start()]+'''    public static final DeferredItem<net.minecraft.world.item.Item> V179_MOB_CHAMBER_SPAWN_EGG =
      ITEMS.registerItem("mob_chamber_spawn_egg_upgrade",p->new dev.obsidiannetwork.mobchamber.MobChamberSpawnEggUpgrade(p.stacksTo(1)));
'''+s[m.start():]
 m=re.search(r'(?m)^([ \t]*)output\.accept\([^\n;]*V179_MOB_CHAMBER_BEHEADING[^\n;]*\);',s);assert m
 return s[:m.end()]+"\n"+m.group(1)+"output.accept((ItemLike)V179_MOB_CHAMBER_SPAWN_EGG.get());"+s[m.end():]
edit("ObsidianNetwork.java",registry)
(J/"mobchamber/MobChamberSpawnEggUpgrade.java").write_text(r'''package dev.obsidiannetwork.mobchamber;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.TooltipDisplay;
public final class MobChamberSpawnEggUpgrade extends Item {
 public MobChamberSpawnEggUpgrade(Properties p){super(p);}
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay d,Consumer<Component> text,TooltipFlag f){
  text.accept(Component.literal("5% chance for a matching Spawn Egg per successful simulation"));
  text.accept(Component.literal("Max installed: 1 per Mob Chamber"));
  text.accept(Component.literal("Compatible with Looting and Beheading"));
 }
}
''',"utf8")
def loot(s):
 return once(s," public static Batch roll(ServerLevel w,BlockPos pos,EntityType<?> type,boolean looting,boolean beheading){",r''' public static final int MIN_SUCCESS_CHANCE=5,MAX_SUCCESS_CHANCE=30,SPAWN_EGG_CHANCE=5;
 // Explicit rolls also permit deterministic boundary tests. A failed
 // simulation returns a paid empty batch, never a free retry.
 public static Batch attempt(ServerLevel w,BlockPos pos,EntityType<?> type,
      boolean looting,boolean beheading,boolean spawnEgg,int chance,int successRoll,int eggRoll){
  if(successRoll>=Math.clamp(chance,MIN_SUCCESS_CHANCE,MAX_SUCCESS_CHANCE))return new Batch(List.of(),0);
  Batch result=roll(w,pos,type,looting,beheading);
  if(!spawnEgg||eggRoll>=SPAWN_EGG_CHANCE)return result;
  var egg=SpawnEggItem.byId(type);
  if(egg.isEmpty())return result;
  ItemStack stack=new ItemStack(egg.get().value());
  if(!SpawnEggItem.spawnsEntity(stack,type)||result.items().size()>=MAX_BATCH+2)return result;
  var out=new ArrayList<ItemStack>(result.items());out.add(stack);
  return new Batch(List.copyOf(out),result.xp());
 }
 public static Batch roll(ServerLevel w,BlockPos pos,EntityType<?> type,boolean looting,boolean beheading){''')
edit("mobchamber/MobChamberLoot.java",loot)
def be(s):
 s=once(s,"LOOTING=29,BEHEADING=30,SLOTS=31;","LOOTING=29,BEHEADING=30,SPAWN_EGG=31,SLOTS=32;")
 s=once(s,"case BEHEADING->s.is(ObsidianNetwork.V179_MOB_CHAMBER_BEHEADING.get());","case BEHEADING->s.is(ObsidianNetwork.V179_MOB_CHAMBER_BEHEADING.get());\n   case SPAWN_EGG->s.is(ObsidianNetwork.V179_MOB_CHAMBER_SPAWN_EGG.get());")
 s=once(s,"MobChamberLoot.roll(w,p,type,accepts(LOOTING,be.stacks[LOOTING]),accepts(BEHEADING,be.stacks[BEHEADING]))",
 "MobChamberLoot.attempt(w,p,type,accepts(LOOTING,be.stacks[LOOTING]),accepts(BEHEADING,be.stacks[BEHEADING]),accepts(SPAWN_EGG,be.stacks[SPAWN_EGG]),MobChamberLoot.MIN_SUCCESS_CHANCE+w.getRandom().nextInt(MobChamberLoot.MAX_SUCCESS_CHANCE-MobChamberLoot.MIN_SUCCESS_CHANCE+1),w.getRandom().nextInt(100),w.getRandom().nextInt(100))")
 s=once(s,"list.size()<=MobChamberLoot.MAX_BATCH+1","list.size()<=MobChamberLoot.MAX_BATCH+2")
 return s
edit("mobchamber/MobChamberBE.java",be)
def menu(s):
 s=once(s,"35+((i-27)/2)*37","35+((i-27)/2)*37")
 s=once(s,"for(int k=27;k<31;k++)","for(int k=27;k<MobChamberBE.SLOTS;k++)")
 return s
edit("mobchamber/MobChamberMenu.java",menu)
def screen(s):
 s=once(s,"for(int i=0;i<4;i++)slot(g,x+190+40*(i%2),y+35+37*(i/2));","for(int i=0;i<5;i++)slot(g,x+190+40*(i%2),y+35+37*(i/2));")
 # Slot 31 is at (190,109). Move Redstone control below the new slot.
 s=once(s,"topPos+113,75,20","topPos+151,75,20")
 s=once(s,'g.text(font,"Redstone",187,102,0xffddc6ff);','g.text(font,"Redstone",187,140,0xffddc6ff);')
 s=once(s,'g.text(font,"Heads",230,61,0xffddc6ff);','g.text(font,"Heads",230,61,0xffddc6ff);\n  g.text(font,"Eggs",190,98,0xffddc6ff);\n  g.text(font,"Success: 5-30%",184,183,0xffaedce3);')
 return s
edit("client/MobChamberScreen.java",screen)
ident="mob_chamber_spawn_egg_upgrade"
im=Image.open(A/"textures/item/mob_chamber_beheading_upgrade.png").convert("RGBA")
d=ImageDraw.Draw(im);d.rectangle((7,7,24,25),fill="#131c29")
d.ellipse((10,8,21,23),fill="#e0c78b",outline="#ffedb5")
for x,y in ((13,13),(17,10),(18,17),(12,19)):d.rectangle((x,y,x+1,y+1),fill="#6a8e54")
im.save(A/"textures/item"/(ident+".png"))
put(A/"models/item"/(ident+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+ident}})
put(A/"items"/(ident+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+ident}})
put(D/"recipe"/(ident+".json"),{"type":"minecraft:crafting_shaped","pattern":["EDE","RGR","EDE"],"key":{"E":"minecraft:emerald_block","D":"minecraft:diamond","R":"minecraft:redstone_block","G":"minecraft:egg"},"result":{"id":"obsidiannetwork:"+ident,"count":1}})
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork."+ident]="Mob Chamber Spawn Egg Upgrade";put(p,v)
def fixture(s):
 s=once(s,"chamber18.setItem(29,looting18);chamber18.setItem(30,head18);","chamber18.setItem(29,looting18);chamber18.setItem(30,head18);\n    var eggUpgrade24=new ItemStack(ObsidianNetwork.V179_MOB_CHAMBER_SPAWN_EGG.get());chamber18.setItem(31,eggUpgrade24);")
 s=once(s,"chamber18.getContainerSize()!=31","chamber18.getContainerSize()!=32||!ItemStack.matches(chamber18.getItem(31),eggUpgrade24)")
 s=once(s,"for(int k=0;k<4;k++)dev.obsidiannetwork.mobchamber.MobChamberBE.tick(w,p18,state18,chamber18);",r'''for(int k=0;k<3;k++)dev.obsidiannetwork.mobchamber.MobChamberBE.tick(w,p18,state18,chamber18);
    var cowType24=net.minecraft.world.entity.EntityType.COW;
    var failed24=dev.obsidiannetwork.mobchamber.MobChamberLoot.attempt(w,p18,cowType24,true,true,true,30,30,0);
    var lowFail24=dev.obsidiannetwork.mobchamber.MobChamberLoot.attempt(w,p18,cowType24,true,true,true,5,5,0);
    if(!failed24.items().isEmpty()||failed24.xp()!=0||!lowFail24.items().isEmpty()||lowFail24.xp()!=0)throw new IllegalStateException("failed simulation generated loot");
    var successful24=dev.obsidiannetwork.mobchamber.MobChamberLoot.attempt(w,p18,cowType24,true,true,true,5,4,4);
    var noEgg24=dev.obsidiannetwork.mobchamber.MobChamberLoot.attempt(w,p18,cowType24,true,true,true,30,29,5);
    var disabledEgg24=dev.obsidiannetwork.mobchamber.MobChamberLoot.attempt(w,p18,cowType24,true,true,false,30,29,0);
    if(successful24.items().stream().noneMatch(st->st.is(Items.COW_SPAWN_EGG))
       ||noEgg24.items().stream().anyMatch(st->st.is(Items.COW_SPAWN_EGG))
       ||disabledEgg24.items().stream().anyMatch(st->st.is(Items.COW_SPAWN_EGG)))
      throw new IllegalStateException("spawn egg chance boundary or disabled upgrade");
    // Commit the same real pending-batch path with deterministic outcomes.
    // Failed attempts consume FE and no XP; no flaky world RNG assertions.
    try{
     var pending24=chamber18.getClass().getDeclaredField("pending");pending24.setAccessible(true);
     var commit24=chamber18.getClass().getDeclaredMethod("commitPending");commit24.setAccessible(true);
     pending24.set(chamber18,failed24);
     if(!(Boolean)commit24.invoke(chamber18)||chamber18.energyStored()!=4000||chamber18.xpStored()!=0)
       throw new IllegalStateException("failed simulation not paid");
     try(var tx=Transaction.openRoot()){if(fe18.insert(4000,tx)!=4000)throw new IllegalStateException("fixture refill");tx.commit();}
     pending24.set(chamber18,successful24);
    }catch(ReflectiveOperationException ex24){throw new IllegalStateException(ex24);}
    dev.obsidiannetwork.mobchamber.MobChamberBE.tick(w,p18,state18,chamber18);
    System.out.println("V179_V24_MOB_CHAMBER_CHANCE_SPAWN_EGG_PAID_FAILURE_PASS");''')
 return s
edit("build103/V179RefineryGameTests.java",fixture)
print("V179_V24_MOB_CHAMBER_CHANCE_SPAWN_EGG_SOURCE_PASS")
