#!/usr/bin/env python3
"""v19: uranium harvest, bacon, explicit horse armor recycling, hunger overflow."""
import os,re,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
A=R/"assets/obsidiannetwork"
D=R/"data/obsidiannetwork/recipe"
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+"\n","utf8")
def add(rel,s):
 p=J/rel;assert not p.exists(),rel
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf8")
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)

p=J/"ObsidianNetwork.java";s=p.read_text("utf8")
for ident,hardness in (("uranium_ore","3.0F"),("deepslate_uranium_ore","4.5F")):
 m=re.search(r'BLOCKS\.registerBlock\(\s*"'+ident+r'"\s*,[^;]+;',s)
 assert m,ident
 old=m.group()
 new,n=re.subn(r'\.strength\([^)]*\)',".strength("+hardness+",3.0F)",old)
 assert n==1 and ".requiresCorrectToolForDrops()" in new,(ident,old)
 s=replace(s,old,new)
for tag in ("mineable/pickaxe","needs_iron_tool"):
 ptag=R/"data/minecraft/tags/block"/(tag+".json")
 v=json.loads(ptag.read_text("utf8"))
 for name in ("uranium_ore","deepslate_uranium_ore"):
  ident="obsidiannetwork:"+name
  if ident not in v["values"]:v["values"].append(ident)
 put(ptag,v)

anchor="   public static final DeferredItem<net.minecraft.world.item.Item> V179_BAKED_BREAD ="
tab="            output.accept((ItemLike)V179_BAKED_BREAD.get());"
for name,label,nutrition,modifier in (("raw_bacon","Raw Bacon",1,"0.225F"),("bacon","Bacon",2,"0.8F")):
 field="V179_"+name.upper()
 s=replace(s,anchor,f'''   public static final DeferredItem<net.minecraft.world.item.Item> {field} =
     ITEMS.registerSimpleItem("{name}",props->props.stacksTo(64).food(
       new net.minecraft.world.food.FoodProperties.Builder().nutrition({nutrition}).saturationModifier({modifier}).build()));
'''+anchor)
 s=replace(s,tab,tab+"\n            output.accept((ItemLike)"+field+".get());")
 put(A/"models/item"/(name+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+name}})
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
 for locale in ("en_us","de_de"):
  lang=A/"lang"/(locale+".json");v=json.loads(lang.read_text("utf8"))
  v["item.obsidiannetwork."+name]=label;put(lang,v)
 raw=name=="raw_bacon"
 im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
 dark="#773f41" if raw else "#58291e"
 meat="#d67c80" if raw else "#aa4c29"
 light="#f0a2a3" if raw else "#d47541"
 fat="#f8d4bd" if raw else "#e7b77e"
 d.polygon([(1,11),(2,8),(4,7),(6,4),(9,4),(11,1),(14,1),(15,4),(13,7),(11,8),(9,11),(6,11),(4,15),(1,14)],fill=dark)
 d.polygon([(2,11),(3,9),(5,8),(7,5),(9,5),(12,2),(14,2),(14,4),(12,7),(10,7),(8,10),(6,10),(3,14),(2,13)],fill=meat)
 d.line([(2,12),(4,10),(6,9),(8,6),(10,6),(13,3)],fill=fat,width=2)
 d.line([(4,13),(6,11),(8,10),(11,7),(13,6)],fill=light)
 im.save(A/"textures/item"/(name+".png"))
put(D/"raw_bacon.json",{"type":"minecraft:crafting_shapeless","category":"misc","ingredients":["minecraft:porkchop"],"result":{"id":"obsidiannetwork:raw_bacon","count":4}})
for kind,t in (("smelting",200),("smoking",100),("campfire_cooking",600)):
 put(D/("bacon_"+kind+".json"),{"type":"minecraft:"+kind,"category":"food","ingredient":"obsidiannetwork:raw_bacon","result":"obsidiannetwork:bacon","experience":0.025,"cookingtime":t})

# Server config is synced by NeoForge. No per-player maps, packets or timers.
m=re.search(r'public\s+ObsidianNetwork\s*\(\s*(?:[\w.]+\.)?IEventBus\s+\w+\s*,\s*(?:[\w.]+\.)?ModContainer\s+(\w+)\s*\)\s*\{',s)
assert m,"mod constructor drift"
s=s[:m.end()]+"\n      dev.obsidiannetwork.food.V179HungerConfig.register("+m.group(1)+");"+s[m.end():]
p.write_text(s,"utf8")
add("food/V179HungerConfig.java",r'''package dev.obsidiannetwork.food;
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
public final class V179HungerConfig {
 private static final ModConfigSpec SPEC;
 private static final ModConfigSpec.BooleanValue ENABLED;
 static {
  var builder=new ModConfigSpec.Builder();
  ENABLED=builder.comment("Keep nutrition exceeding 20 when eating from below full hunger.").define("hungerOverflow",true);
  SPEC=builder.build();
 }
 public static void register(ModContainer container){
  container.registerConfig(ModConfig.Type.SERVER,SPEC,"xsxlabs-network-storage-hunger-server.toml");
 }
 public static boolean enabled(){return !SPEC.isLoaded()||ENABLED.get();}
}
''')
# Store total food in vanilla's existing persisted/synchronized integer.
# Clamp only during vanilla tick so equality-based regen and saturation remain vanilla.
add("mixin/V179HungerOverflowMixin.java",r'''package dev.obsidiannetwork.mixin;
import dev.obsidiannetwork.food.V179HungerConfig;
import net.minecraft.world.food.FoodData;
import net.minecraft.server.level.ServerPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(FoodData.class)
public abstract class V179HungerOverflowMixin {
 @Shadow private int foodLevel;
 @Unique private int xsxBeforeFood;
 @Unique private int xsxTickReserve;
 @Unique private boolean xsxEnabledForMeal;
 @Inject(method="add(IF)V",at=@At("HEAD"))
 private void xsxBeforeMeal(int food,float saturation,CallbackInfo ci){
  xsxEnabledForMeal=V179HungerConfig.enabled();
  xsxBeforeFood=foodLevel;
  if(foodLevel>20)foodLevel=20;
 }
 @Inject(method="add(IF)V",at=@At("RETURN"))
 private void xsxAfterMeal(int food,float saturation,CallbackInfo ci){
  if(!xsxEnabledForMeal)return;
  if(xsxBeforeFood>=20){
   // Always-edible snacks must not allow infinite reserve stacking.
   foodLevel=(int)Math.max(0L,(long)xsxBeforeFood+Math.min(0,food));
  }else if(food>0){
   foodLevel=(int)Math.min(Integer.MAX_VALUE,Math.max((long)foodLevel,(long)xsxBeforeFood+food));
  }
 }
 @Inject(method="tick",at=@At("HEAD"))
 private void xsxBeforeTick(ServerPlayer player,CallbackInfo ci){
  xsxTickReserve=0;
  if(foodLevel>20){
   if(V179HungerConfig.enabled())xsxTickReserve=foodLevel-20;
   foodLevel=20;
  }
 }
 @Inject(method="tick",at=@At("RETURN"))
 private void xsxAfterTick(ServerPlayer player,CallbackInfo ci){
  if(xsxTickReserve>0){
   foodLevel=(int)Math.min(Integer.MAX_VALUE,(long)foodLevel+xsxTickReserve);
   xsxTickReserve=0;
  }
 }
}
''')
add("mixin/V179HungerHudMixin.java",r'''package dev.obsidiannetwork.mixin;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Gui;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(Gui.class)
public abstract class V179HungerHudMixin {
 @Shadow @Final private static Identifier FOOD_EMPTY_SPRITE;
 @Shadow @Final private static Identifier FOOD_HALF_SPRITE;
 @Shadow @Final private static Identifier FOOD_FULL_SPRITE;
 @Shadow @Final private static Identifier FOOD_EMPTY_HUNGER_SPRITE;
 @Shadow @Final private static Identifier FOOD_HALF_HUNGER_SPRITE;
 @Shadow @Final private static Identifier FOOD_FULL_HUNGER_SPRITE;
 @Unique private static int xsxRows(int food,int y){
  return (int)Math.min(Math.max(0,y/10),((long)Math.max(0,food-20)+19)/20);
 }
 @Inject(method="extractFood",at=@At("RETURN"))
 private void xsxExtraFood(GuiGraphicsExtractor g,Player player,int y,int right,CallbackInfo ci){
  int food=player.getFoodData().getFoodLevel();
  if(food<=20)return;
  boolean hungry=player.hasEffect(MobEffects.HUNGER);
  Identifier empty=hungry?FOOD_EMPTY_HUNGER_SPRITE:FOOD_EMPTY_SPRITE;
  Identifier half=hungry?FOOD_HALF_HUNGER_SPRITE:FOOD_HALF_SPRITE;
  Identifier full=hungry?FOOD_FULL_HUNGER_SPRITE:FOOD_FULL_SPRITE;
  int rows=xsxRows(food,y);
  for(int r=0;r<rows;r++){
   int remaining=food-20-r*20,yy=y-(r+1)*10;
   for(int i=0;i<10;i++){
    int x=right-i*8-9;
    g.blitSprite(RenderPipelines.GUI_TEXTURED,empty,x,yy,9,9);
    int units=remaining-i*2;
    if(units>0)g.blitSprite(RenderPipelines.GUI_TEXTURED,units>=2?full:half,x,yy,9,9);
   }
  }
 }
 @ModifyVariable(method="extractAirBubbles",at=@At("HEAD"),argsOnly=true,ordinal=1)
 private int xsxMoveAirAboveReserve(int y){
  var player=Minecraft.getInstance().player;
  if(player==null||player.getVehicle() instanceof LivingEntity)return y;
  return y-10*xsxRows(player.getFoodData().getFoodLevel(),y+10);
 }
}
''')
mixin=R/"obsidiannetwork.mixins.json";v=json.loads(mixin.read_text("utf8"))
v["mixins"].append("V179HungerOverflowMixin");v["client"].append("V179HungerHudMixin");put(mixin,v)

# Use shared base plan so preview, single and batch use identical outputs.
p=J/"menu/DeconstructionTerminalMenu.java";s=p.read_text("utf8")
m=re.search(r'\bcomputeBasePlan\s*\(\s*(?:[\w.]+\.)?ServerLevel\s+\w+\s*,\s*(?:[\w.]+\.)?ItemStack\s+(\w+)\s*\)\s*\{',s)
assert m
item=m.group(1)
code="\n"
for armor,material in (("IRON_HORSE_ARMOR","IRON_INGOT"),("GOLDEN_HORSE_ARMOR","GOLD_INGOT"),("DIAMOND_HORSE_ARMOR","DIAMOND")):
 code+=f"      if ({item}.is(net.minecraft.world.item.Items.{armor})) return xsxHorseArmorPlan(net.minecraft.world.item.Items.{material});\n"
s=s[:m.end()]+code+s[m.end():]
pos=s.rfind("}")
s=s[:pos]+r'''
 // V179_HORSE_ARMOR_RECYCLING: vanilla horse armor has no crafting recipe.
 private static java.util.Optional<Plan> xsxHorseArmorPlan(net.minecraft.world.item.Item material){
  ItemStack[] out=new ItemStack[9];
  java.util.Arrays.fill(out,ItemStack.EMPTY);
  ItemStack sample=new ItemStack(material);
  for(int i=0;i<7;i++)out[i]=sample.copy();
  return java.util.Optional.of(new Plan(out,1,4,7*value(sample)));
 }
'''+s[pos:]
p.write_text(s,"utf8")
print("V179_V19_URANIUM_BACON_HORSE_ARMOR_HUNGER_OVERFLOW_SOURCE_PASS")

# Real loaded world test uses the existing isolated mob-chamber FakePlayer.
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
anchor="    player18.setShiftKeyDown(true);"
s=replace(s,anchor,r'''
    // v19 native food, harvest and explicit recycling checks.
    var hunger19=player18.getFoodData();
    hunger19.setFoodLevel(16);hunger19.setSaturation(0);
    hunger19.eat(8,0.8F);
    if(hunger19.getFoodLevel()!=24)throw new IllegalStateException("v19 food overflow lost");
    hunger19.setSaturation(0);hunger19.addExhaustion(5);
    hunger19.tick(player18);
    if(hunger19.getFoodLevel()!=23)throw new IllegalStateException("v19 reserve not consumed first");
    hunger19.setFoodLevel(20);hunger19.setSaturation(0);
    var ore19=ObsidianNetwork.URANIUM_ORE.get().defaultBlockState();
    var deep19=ObsidianNetwork.DEEPSLATE_URANIUM_ORE.get().defaultBlockState();
    if(ore19.getDestroySpeed(w,p18)!=3.0F||deep19.getDestroySpeed(w,p18)!=4.5F)
     throw new IllegalStateException("v19 uranium hardness");
    if(!new ItemStack(Items.IRON_PICKAXE).isCorrectToolForDrops(ore19)||
       new ItemStack(Items.STONE_PICKAXE).isCorrectToolForDrops(ore19))
     throw new IllegalStateException("v19 uranium harvest tier");
    try{
     var method=dev.obsidiannetwork.menu.DeconstructionTerminalMenu.class.getDeclaredMethod("computeBasePlan",ServerLevel.class,ItemStack.class);
     method.setAccessible(true);
     var armors19=new net.minecraft.world.item.Item[]{Items.IRON_HORSE_ARMOR,Items.GOLDEN_HORSE_ARMOR,Items.DIAMOND_HORSE_ARMOR};
     var metals19=new net.minecraft.world.item.Item[]{Items.IRON_INGOT,Items.GOLD_INGOT,Items.DIAMOND};
     for(int k=0;k<3;k++){
      var plan19=((java.util.Optional<?>)method.invoke(null,w,new ItemStack(armors19[k]))).orElseThrow();
      var outField19=plan19.getClass().getDeclaredField("out");outField19.setAccessible(true);
      int count19=0;
      for(var part19:(ItemStack[])outField19.get(plan19)){
       if(part19.isEmpty())continue;
       if(!part19.is(metals19[k]))throw new IllegalStateException("v19 horse armor foreign material");
       count19+=part19.getCount();
      }
      if(count19!=7)throw new IllegalStateException("v19 horse armor count");
     }
    }catch(ReflectiveOperationException fail19){throw new IllegalStateException(fail19);}
    System.out.println("V179_V19_REAL_HARVEST_HUNGER_HORSE_ARMOR_PASS");
'''+anchor)
p.write_text(s,"utf8")
