#!/usr/bin/env python3
"""v40 silicon cables and dedicated, power-scaled fuel rod machine."""
import os,json,re
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
O="obsidiannetwork:";M="minecraft:"
NAME="network_fuel_rod_fabricator"
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def inject(rel,a,b):
 p=J/rel;p.write_text(once(p.read_text("utf8"),a,b+a),"utf8")
def add(rel,s):
 p=J/rel;assert not p.exists(),p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def read(p):return json.loads(p.read_text("utf8"))
inject("ObsidianNetwork.java","   public static final DeferredBlock<dev.obsidiannetwork.painting.PaintingMachineBlock> NETWORK_PAINTING_MACHINE =",r'''   public static final DeferredItem<net.minecraft.world.item.Item> V40_SILICON =
     ITEMS.registerItem("silicon",net.minecraft.world.item.Item::new);
   public static final DeferredBlock<dev.obsidiannetwork.fabricator.FuelRodFabricatorBlock> NETWORK_FUEL_ROD_FABRICATOR =
     BLOCKS.registerBlock("network_fuel_rod_fabricator",dev.obsidiannetwork.fabricator.FuelRodFabricatorBlock::new,
       p->p.mapColor(MapColor.METAL).strength(4F,12F).requiresCorrectToolForDrops());
   public static final DeferredItem<BlockItem> NETWORK_FUEL_ROD_FABRICATOR_ITEM =
     ITEMS.registerSimpleBlockItem("network_fuel_rod_fabricator",NETWORK_FUEL_ROD_FABRICATOR);
''')
inject("ObsidianNetwork.java","            output.accept((ItemLike)NETWORK_PAINTING_MACHINE_ITEM.get());",r'''            output.accept((ItemLike)V40_SILICON.get());
            output.accept((ItemLike)NETWORK_FUEL_ROD_FABRICATOR_ITEM.get());
''')
inject("registry/ModBlockEntities.java","   public static final DeferredHolder<BlockEntityType<?>,BlockEntityType<dev.obsidiannetwork.painting.PaintingMachineBE>> NETWORK_PAINTING_MACHINE =",r'''   public static final DeferredHolder<BlockEntityType<?>,BlockEntityType<dev.obsidiannetwork.fabricator.FuelRodFabricatorBE>> NETWORK_FUEL_ROD_FABRICATOR =
     TYPES.register("network_fuel_rod_fabricator",()->new BlockEntityType(
       dev.obsidiannetwork.fabricator.FuelRodFabricatorBE::new,new Block[]{(Block)ObsidianNetwork.NETWORK_FUEL_ROD_FABRICATOR.get()}));
''')
inject("registry/ModMenus.java","   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.inventory.MenuType<?>,net.minecraft.world.inventory.MenuType<dev.obsidiannetwork.painting.PaintingMachineMenu>> NETWORK_PAINTING_MACHINE =",r'''   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.inventory.MenuType<?>,net.minecraft.world.inventory.MenuType<dev.obsidiannetwork.fabricator.FuelRodFabricatorMenu>> NETWORK_FUEL_ROD_FABRICATOR =
     TYPES.register("network_fuel_rod_fabricator",()->new net.minecraft.world.inventory.MenuType<>(
       dev.obsidiannetwork.fabricator.FuelRodFabricatorMenu::new,net.minecraft.world.flag.FeatureFlags.DEFAULT_FLAGS));
''')
# Keep the established claims, menu, native energy and transactional cable APIs.
def clone(name):
 s=(J/("painting/PaintingMachine"+name+".java")).read_text("utf8")
 return s.replace("dev.obsidiannetwork.painting","dev.obsidiannetwork.fabricator").replace("PaintingMachine","FuelRodFabricator").replace("NETWORK_PAINTING_MACHINE","NETWORK_FUEL_ROD_FABRICATOR").replace("Network Painting Machine","Network Fuel Rod Fabricator")
for name in ("Block","Capabilities"):add("fabricator/FuelRodFabricator"+name+".java",clone(name))
s=clone("BE")
s=once(s,"ENERGY_CAPACITY=100000,ENERGY_COST=1000","ENERGY_CAPACITY=100000")
s=once(s,"{ItemStack.EMPTY,ItemStack.EMPTY,ItemStack.EMPTY,ItemStack.EMPTY}","{ItemStack.EMPTY,ItemStack.EMPTY,ItemStack.EMPTY}")
s=once(s,"private int energy,workCredit;","private int energy,progress,activeRecipe=-1,activeSpeed;")
s=once(s,"(index==2||accepts(index,r.toStack(1)))","(index==1||accepts(index,r.toStack(1)))")
s=once(s,"return index<2?super.insert(i,r,n,tx):0;","return index==0?super.insert(i,r,n,tx):0;")
s=once(s,"return index==2?super.extract(i,r,n,tx):0;","return index==1?super.extract(i,r,n,tx):0;")
s=once(s,"new Port[]{new Port(0),new Port(1),new Port(2)}","new Port[]{new Port(0),new Port(1)}")
a=s.index(" public static boolean accepts(");b=s.index(" @Override protected void saveAdditional",a)
s=s[:a]+r''' public static int recipe(ItemStack s){
  if(s.is(dev.obsidiannetwork.ObsidianNetwork.URANIUM_INGOT.get()))return 0;
  if(s.is(dev.obsidiannetwork.ObsidianNetwork.URANIUM_ROD.get()))return 1;
  if(s.is(dev.obsidiannetwork.ObsidianNetwork.V179_DUAL_ROD.get()))return 2;
  return -1;
 }
 public static ItemStack input(int recipe){
  return switch(recipe){
   case 0->new ItemStack(dev.obsidiannetwork.ObsidianNetwork.URANIUM_INGOT.get(),2);
   case 1->new ItemStack(dev.obsidiannetwork.ObsidianNetwork.URANIUM_ROD.get(),2);
   case 2->new ItemStack(dev.obsidiannetwork.ObsidianNetwork.V179_DUAL_ROD.get(),2);
   default->ItemStack.EMPTY;
  };
 }
 public static ItemStack output(int recipe){
  return switch(recipe){
   case 0->new ItemStack(dev.obsidiannetwork.ObsidianNetwork.URANIUM_ROD.get());
   case 1->new ItemStack(dev.obsidiannetwork.ObsidianNetwork.V179_DUAL_ROD.get());
   case 2->new ItemStack(dev.obsidiannetwork.ObsidianNetwork.V179_QUAD_ROD.get());
   default->ItemStack.EMPTY;
  };
 }
 public static boolean accepts(int i,ItemStack stack){
  return i==0?recipe(stack)>=0:i==2&&stack.is(dev.obsidiannetwork.ObsidianNetwork.SPEED_UPGRADE.get());
 }
 private int speed(){return accepts(2,stacks[2])?Math.min(MAX_SPEED_UPGRADES,stacks[2].getCount()):0;}
 public static int duration(int recipe,int speed){return ((100<<recipe)*(64-3*Math.clamp(speed,0,16))+63)/64;}
 public static int cost(int recipe,int speed){return (2000<<recipe)*(16+Math.clamp(speed,0,16))/16;}
 public int progress(){return activeRecipe<0?0:progress*1000/duration(activeRecipe,activeSpeed);}
 public int installedSpeed(){return speed();}
 public int rate(){int r=recipe(stacks[0]);if(r<0)return 0;int n=activeRecipe==r?activeSpeed:speed();return (cost(r,n)+duration(r,n)-1)/duration(r,n);}
 private void reset(){progress=0;activeRecipe=-1;activeSpeed=0;}
 public static void tick(Level l,BlockPos p,BlockState s,FuelRodFabricatorBE be){
  if(!(l instanceof ServerLevel))return;
  int r=recipe(be.stacks[0]);
  if(r<0||be.stacks[0].getCount()<2){if(be.activeRecipe!=-1){be.reset();be.setChanged();}return;}
  if(be.activeRecipe!=-1&&be.activeRecipe!=r){be.reset();be.setChanged();}
  ItemStack result=output(r),old=be.stacks[1];
  if(!old.isEmpty()&&(!ItemStack.isSameItemSameComponents(old,result)||old.getCount()>=old.getMaxStackSize()))return;
  // Snapshot speed per operation; changing upgrades cannot reduce the cost of an ongoing recipe.
  int n=be.activeRecipe==r?be.activeSpeed:be.speed(),time=duration(r,n),total=cost(r,n),step=be.progress;
  int fe=(int)((long)total*(step+1)/time-(long)total*step/time);
  if(be.energy<fe)return;
  be.activeRecipe=r;be.activeSpeed=n;be.energy-=fe;be.progress++;
  if(be.progress>=time){
   be.stacks[0].shrink(2);if(be.stacks[0].isEmpty())be.stacks[0]=ItemStack.EMPTY;
   if(old.isEmpty())be.stacks[1]=result;else old.grow(1);
   be.reset();
  }
  be.setChanged();
 }
'''+s[b:]
s=once(s,'super.saveAdditional(out);out.putInt("energy",energy);','super.saveAdditional(out);out.putInt("energy",energy);out.putInt("progress",progress);out.putInt("activeRecipe",activeRecipe);out.putInt("activeSpeed",activeSpeed);')
s=s.replace("i<4","i<3").replace("getContainerSize(){return 4;}","getContainerSize(){return 3;}")
s=once(s,"&&stacks[3].isEmpty()","")
s=once(s,'  for(int i=0;i<3;i++)stacks[i]=in.read("slot"+i,ItemStack.CODEC).orElse(ItemStack.EMPTY);','''  for(int i=0;i<3;i++)stacks[i]=in.read("slot"+i,ItemStack.CODEC).orElse(ItemStack.EMPTY);
  activeRecipe=in.getIntOr("activeRecipe",-1);activeSpeed=Math.clamp(in.getIntOr("activeSpeed",0),0,16);
  progress=in.getIntOr("progress",0);
  if(activeRecipe<0||activeRecipe>2||progress<0||progress>=duration(activeRecipe,activeSpeed)||recipe(stacks[0])!=activeRecipe)reset();''')
s=once(s,"Arrays.fill(stacks,ItemStack.EMPTY);setChanged();","Arrays.fill(stacks,ItemStack.EMPTY);reset();setChanged();")
add("fabricator/FuelRodFabricatorBE.java",s)
s=clone("Menu").replace("new SimpleContainer(4)","new SimpleContainer(3)").replace("i<4","i<3")
s=once(s,"i==0?25:i==1?68:i==2?132:184","i==0?25:i==1?132:184")
s=once(s,"index==3?16:64","index==2?16:64")
s=once(s,"new SimpleContainerData(2)","new SimpleContainerData(5)")
s=once(s,"return i==0?machine.stored()&65535:machine.stored()>>>16;","return switch(i){case 0->machine.stored()&65535;case 1->machine.stored()>>>16;case 2->machine.progress();case 3->machine.installedSpeed();default->machine.rate();};")
s=once(s,"getCount(){return 2;}","getCount(){return 5;}")
s=once(s," @Override public boolean stillValid"," public int progress(){return data.get(2);}\n public int speed(){return data.get(3);}\n public int rate(){return data.get(4);}\n @Override public boolean stillValid")
s=once(s,"moveItemStackTo(live,4,slots.size(),true)","moveItemStackTo(live,3,slots.size(),true)")
s=once(s,"FuelRodFabricatorBE.accepts(3,live)","FuelRodFabricatorBE.accepts(2,live)")
s=once(s,"moveItemStackTo(live,3,4,false)","moveItemStackTo(live,2,3,false)")
s=once(s,"  else if(FuelRodFabricatorBE.accepts(1,live)){if(!moveItemStackTo(live,1,2,false))return ItemStack.EMPTY;}\n","")
add("fabricator/FuelRodFabricatorMenu.java",s)
s=(J/"client/PaintingMachineScreen.java").read_text("utf8").replace("dev.obsidiannetwork.painting","dev.obsidiannetwork.fabricator").replace("PaintingMachine","FuelRodFabricator").replace("NETWORK_PAINTING_MACHINE","NETWORK_FUEL_ROD_FABRICATOR")
s=once(s,"slot(g,x+68,y+34);","")
s=once(s,"  g.fill(x+8,y+65,x+168,y+70,0xff08141f);","""  g.fill(x+50,y+38,x+120,y+46,0xff08141f);
  g.fill(x+50,y+38,x+50+Math.clamp(menu.progress(),0,1000)*70/1000,y+46,0xff69df83);
  g.fill(x+8,y+65,x+168,y+70,0xff08141f);""")
s=once(s,'g.text(font,"Block",20,22,0xffe0e6ee);\n  g.text(font,"Glowstone",60,22,0xffe0e6ee);g.text(font,"Luminous",121,22,0xffffd26b);','g.text(font,"Input",20,22,0xffe0e6ee);\n  g.text(font,"Output",121,22,0xff9bf6a1);')
s=once(s,'  g.text(font,"+",48,38,0xffe0e6ee);g.text(font,"->",102,38,0xffffd26b);','  g.text(font,(menu.progress()/10)+"%",75,25,0xff9bf6a1);')
s=once(s,'g.text(font,menu.energy()+" / 100000 FE",8,54,0xffe0e6ee);','g.text(font,menu.energy()+" / 100000 FE",8,54,0xffe0e6ee);g.text(font,menu.rate()+" FE/t",112,54,0xffe0e6ee);')
add("client/FuelRodFabricatorScreen.java",s)
# Dedicated optional JEI category, using the same methods as the existing refinery plugin.
add("compat/jei/V40FabricatorJeiPlugin.java",r'''package dev.obsidiannetwork.compat.jei;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.fabricator.FuelRodFabricatorBE;
import mezz.jei.api.IModPlugin;
import mezz.jei.api.JeiPlugin;
import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.types.IRecipeType;
import mezz.jei.api.recipe.category.IRecipeCategory;
import mezz.jei.api.registration.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.ItemStack;
import java.util.List;
@JeiPlugin
public final class V40FabricatorJeiPlugin implements IModPlugin{
 private static final Identifier ID=Identifier.fromNamespaceAndPath("obsidiannetwork","fuel_rod_fabricating");
 public record Row(int recipe,ItemStack input,ItemStack output){}
 private static final IRecipeType<Row> TYPE=IRecipeType.create(ID,Row.class);
 @Override public Identifier getPluginUid(){return ID;}
 @Override public void registerCategories(IRecipeCategoryRegistration r){r.addRecipeCategories(new Category(r.getJeiHelpers().getGuiHelper()));}
 @Override public void registerRecipes(IRecipeRegistration r){
  r.addRecipes(TYPE,java.util.stream.IntStream.range(0,3).mapToObj(i->new Row(i,FuelRodFabricatorBE.input(i),FuelRodFabricatorBE.output(i))).toList());
 }
 @Override public void registerRecipeCatalysts(IRecipeCatalystRegistration r){r.addCraftingStation(TYPE,ObsidianNetwork.NETWORK_FUEL_ROD_FABRICATOR.get());}
 private static final class Category implements IRecipeCategory<Row>{
  private final IDrawable icon,arrow;
  Category(IGuiHelper g){icon=g.createDrawableItemLike(ObsidianNetwork.NETWORK_FUEL_ROD_FABRICATOR.get());arrow=g.getRecipeArrow();}
  @Override public IRecipeType<Row> getRecipeType(){return TYPE;}
  @Override public Component getTitle(){return Component.literal("Fuel Rod Fabricating");}
  @Override public int getWidth(){return 152;}
  @Override public int getHeight(){return 45;}
  @Override public IDrawable getIcon(){return icon;}
  @Override public void setRecipe(IRecipeLayoutBuilder b,Row r,IFocusGroup f){
   b.addInputSlot(10,5).setStandardSlotBackground().addItemStacks(List.of(r.input()));
   b.addOutputSlot(125,5).setOutputSlotBackground().add(r.output());
  }
  @Override public void draw(Row r,mezz.jei.api.gui.ingredient.IRecipeSlotsView slots,GuiGraphicsExtractor g,double mx,double my){
   arrow.draw(g,63,5);g.text(Minecraft.getInstance().font,FuelRodFabricatorBE.cost(r.recipe(),0)+" FE | "+FuelRodFabricatorBE.duration(r.recipe(),0)/20+" s base",10,32,0xff404040);
  }
 }
}
''')
# Replace recipes, not IDs. The vanilla smelting recipe is also available to the electric furnace.
for name,mid,keys in (
 ("network_cable","QRQ",{"Q":M+"quartz","R":M+"redstone"}),
 ("energy_cable","CRC",{"C":M+"copper_ingot","R":M+"redstone"}),
 ("item_cable","IRI",{"I":M+"iron_ingot","R":M+"redstone"}),
 ("fluid_cable","GKG",{"G":M+"glass","K":M+"bucket"})):
 p=D/"recipe"/(name+".json");v=read(p);assert v["result"]["count"]==8
 v["pattern"]=["SSS",mid,"SSS"];v["key"]={"S":O+"silicon",**keys};put(p,v)
for name in ("uranium_rod","dual_uranium_rod","quad_uranium_rod"):
 p=D/"recipe"/(name+".json");assert p.exists();p.unlink()
put(D/"recipe/silicon_smelting.json",{"type":"minecraft:smelting","category":"misc","ingredient":M+"quartz","result":O+"silicon","experience":0.1,"cookingtime":200})
put(A/"items/silicon.json",{"model":{"type":"minecraft:model","model":O+"item/silicon"}})
put(A/"models/item/silicon.json",{"parent":"minecraft:item/generated","textures":{"layer0":O+"item/silicon"}})
im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
d.polygon([(2,7),(6,3),(12,3),(14,6),(14,10),(10,13),(4,13),(2,10)],fill="#252a36")
d.polygon([(3,7),(7,4),(11,4),(13,6),(9,9),(5,9)],fill="#969ba8")
d.polygon([(3,8),(5,10),(9,10),(9,12),(5,12),(3,10)],fill="#535b70")
d.polygon([(10,10),(13,7),(13,10),(10,12)],fill="#717b8e")
d.line((6,5,10,5),fill="#c7cbd3");im.save(A/"textures/item/silicon.png")
# Exact Time Controller casing: model elements and every non-front texture unchanged.
housing=read(A/"models/block/network_time_controller_0.json")
assert len(housing["elements"])==5
housing["textures"]["north"]=O+"block/"+NAME+"_front"
put(A/"models/block"/(NAME+".json"),housing)
put(A/"blockstates"/(NAME+".json"),{"variants":{"facing="+f:{"model":O+"block/"+NAME,**({"y":n} if n else {})} for f,n in (("north",0),("east",90),("south",180),("west",270))}})
put(A/"items"/(NAME+".json"),{"model":{"type":"minecraft:model","model":O+"item/"+NAME}})
put(A/"models/item"/(NAME+".json"),{"parent":O+"block/"+NAME})
with Image.open(A/"textures/block/network_time_controller_0.png") as ref:front=ref.convert("RGBA")
assert front.size==(32,32);d=ImageDraw.Draw(front)
# Recessed industrial chamber, pistons, rails and three glowing rod cores.
d.rectangle((4,4,27,27),fill="#101923");d.rectangle((4,4,27,27),outline="#546879")
d.rectangle((6,6,25,9),fill="#364853");d.line((6,6,25,6),fill="#8497a4")
d.rectangle((13,7,18,12),fill="#879aa4");d.rectangle((14,8,17,11),fill="#344852")
d.rectangle((7,10,24,23),fill="#0a141b",outline="#435b68")
for x in (9,15,21):
 d.rectangle((x,12,x+2,20),fill="#43545a")
 d.rectangle((x+1,13,x+1,19),fill="#8cf66d")
 d.point((x+1,13),fill="#ddffc1");d.point((x+1,20),fill="#d0fa9d")
d.line((8,22,23,22),fill="#7f9299")
d.rectangle((5,24,26,26),fill="#26343c")
for x in (6,8,10,12,14,16,18,20,22,24):
 d.point((x,25),fill="#d7ae4c" if x<16 else "#63d68c")
front.save(A/"textures/block"/(NAME+"_front.png"))
put(D/"recipe"/(NAME+".json"),{"type":"minecraft:crafting_shaped","pattern":["ISI","RFR","ICI"],"key":{"I":M+"iron_ingot","S":O+"silicon","R":M+"redstone","F":O+"electric_furnace","C":M+"copper_block"},"result":{"id":O+NAME,"count":1}})
put(D/"loot_table/blocks"/(NAME+".json"),{"type":"minecraft:block","pools":[{"rolls":1,"entries":[{"type":"minecraft:item","name":O+NAME}],"conditions":[{"condition":"minecraft:survives_explosion"}]}]})
# Mineable as a metal machine, keep existing block tags.
for rel in ("mineable/pickaxe","needs_stone_tool"):
 p=R/"data/minecraft/tags/block"/(rel+".json")
 if p.exists():
  v=read(p)
  if O+NAME not in v["values"]:v["values"].append(O+NAME);put(p,v)
for lang in ("en_us","de_de"):
 p=A/"lang"/(lang+".json");v=read(p);v["item.obsidiannetwork.silicon"]="Silicon";v["block.obsidiannetwork."+NAME]="Network Fuel Rod Fabricator";put(p,v)
# v43 delivery: replace duplicate master trades after the fabricator exists,
# before the JEI handbook reads the real generated villager trade files.
for profession,old,new,price in (
 ("network_engineer","network_copy_paster","standalone_autocrafter",36),
 ("network_nuclear_engineer","quad_uranium_rod",NAME,28),
):
 p=D/"villager_trade"/profession/"level_5/offer_2.json"
 v=read(p)
 assert v["wants"]=={"id":M+"emerald","count":price}
 assert v["gives"]=={"id":O+old,"count":1}
 assert (A/"items"/(new+".json")).is_file(),new
 v["gives"]["id"]=O+new
 put(p,v)
 # Preserve level, limits, discounts, XP and the complete expert offer.
 assert read(D/"villager_trade"/profession/"level_4/offer_1.json")["gives"]["id"]==O+old
print("V43_UNIQUE_MASTER_TRADES_AUTOCRAFTER_FABRICATOR_SOURCE_PASS")
# Assert scheduler bounds and exact accumulated FE for each speed and recipe.
for r in range(3):
 for n in range(17):
  time=((100<<r)*(64-3*n)+63)//64;total=(2000<<r)*(16+n)//16
  assert time>0 and sum(total*(i+1)//time-total*i//time for i in range(time))==total
  if n==16:assert time==(100<<r)//4 and total==(2000<<r)*2 and total//time==160
print("V40_FUEL_FABRICATOR_SILICON_CABLES_SOURCE_PASS")
