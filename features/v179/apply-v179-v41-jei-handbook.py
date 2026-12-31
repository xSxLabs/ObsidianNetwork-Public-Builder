#!/usr/bin/env python3
"""v41 optional JEI handbook: actual registry and tooltips, native painting
recipes, built-in village offers, illustrative Mob Chamber outputs.
No tick handler, level search, loot roll or server dependency."""
import os,json
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
D=R/"data/obsidiannetwork"
A=R/"assets/obsidiannetwork"
# Derive trade rows from the same resources that are actually shipped, not
# another hand-written price table. These are base offers, not server discounts.
prof={"network_technician":"Network Technician","network_engineer":"Network Engineer","network_nuclear_engineer":"Network Nuclear Engineer"}
trade=[]
for p in sorted((D/"villager_trade").rglob("*.json")):
 rel=p.relative_to(D/"villager_trade").parts
 if rel[0] not in prof:continue
 v=json.loads(p.read_text("utf8"));w,g=v["wants"],v["gives"]
 trade.append((prof[rel[0]],int(rel[1].removeprefix("level_")),w["id"],w["count"],g["id"],g["count"],v["max_uses"]))
assert len(trade)==30
rows=",\n".join("  new TradeSpec("+",".join(json.dumps(x) for x in r)+")" for r in trade)
# Data-driven descriptions keyed by item path. Include exact recipes where
# available and call current tooltips for numeric values; never scan chunks.
info={
"network_cable":["Connects components of an item/fluid/energy storage network. Uses the network connection system, not a standalone logistics pipe."],
"energy_cable":["Transfers FE between connected energy handlers. Configure connection sides using the Network Wrench."],
"item_cable":["Transfers items between compatible inventories. Configure input and output sides; filters and upgrade behavior depend on the cable settings."],
"fluid_cable":["Transfers fluids between compatible tanks. Configure input and output sides using the cable settings."],
"network_wrench":["Configure network connections, cable sides and supported machine settings."],
"network_controller":["Central network component. Connect storage, terminals and other network devices with Network Cable and supply FE."],
"storage_drive":["Install storage cells to provide network storage. Cell contents remain associated with the cell."],
"crafting_terminal":["Access network items and the crafting grid. JEI recipes can be transferred using the existing terminal integration."],
"template_creator":["Create processing and crafting templates. Use the template manager and network autocrafting system for programmed recipes."],
"template_manager":["Manage templates for network autocrafting."],
"standalone_autocrafter":["Independent powered crafting machine. Configure up to 16 recipes; supply ingredients and extract completed items."],
"storage_monitor":["Displays a configured item and its stored amount on the connected network."],
"ore_refinery":["Converts supported raw ores into refined dust. The Ore Refining category shows eligible inputs and actual outputs."],
"electric_furnace":["Powered smelting machine. See the vanilla Smelting category for recipes, including Silicon. Speed settings change throughput."],
"network_fuel_rod_fabricator":["Converts two uranium ingots into a Single Uranium Fuel Rod, two Single rods into a Dual rod, and two Dual rods into a Quad rod.","100,000 FE buffer. Up to 16 Speed Upgrades; at maximum speed processing takes one quarter of the base time and uses twice the FE per operation."],
"silicon":["Smelt one Nether Quartz into one Silicon. Six Silicon are used in each of the four cable recipes."],
"uranium_ingot":["Feed two Uranium Ingots into the Network Fuel Rod Fabricator to produce one Single Uranium Fuel Rod."],
"uranium_rod":["Single Uranium Fuel Rod. Made in the Network Fuel Rod Fabricator or obtained through built-in Nuclear Engineer trades. Reactor fuel; combine two in the Fabricator to make a Dual rod."],
"dual_uranium_rod":["Dual Uranium Fuel Rod. Fabricate from two Single rods. Combine two Dual rods in the Fabricator to make a Quad rod."],
"quad_uranium_rod":["Quad Uranium Fuel Rod. Fabricate from two Dual rods. Compatible reactor fuel."],
"network_painting_machine":["Combines an eligible full-cube decorative block and one Glowstone Dust to make a Luminous Block.","Only blocks accepted by the actual machine are listed in Luminous Painting. The output preserves the source block appearance and emits light level 15."],
"luminous_block":["Produced by the Network Painting Machine. Preserves an eligible source block's appearance and emits light level 15. Does not require continuous power."],
"network_mob_chamber":["Install a filled Mob Cell, supply FE, extract drops and liquid experience. The mob is simulated, not spawned. Failed attempts can still consume energy.","Looting, Beheading and Spawn Egg upgrades have separate slots. Actual drops and XP depend on the server's entity loot table and conditions."],
"mob_cell":["Sneak + right-click a supported mob with an empty cell to capture it. Insert the filled cell into the Network Mob Chamber. Bosses, unsupported entities and protected mobs cannot be captured."],
"mob_chamber_looting_upgrade":["Applies Looting III to the simulated mob loot context. Install in the Mob Chamber looting slot."],
"mob_chamber_beheading_upgrade":["Enables the extra head/skull roll for supported mob types. Install in the Mob Chamber beheading slot."],
"mob_chamber_spawn_egg_upgrade":["Enables a matching spawn egg roll after a successful simulation. Install in the dedicated Mob Chamber slot."],
"network_structure_scanner":["Search for registered structures with registry suggestions. The scanner consumes FE for valid scans; results are shown with a temporary world marker.","Mod structures: obsidiannetwork:single, obsidiannetwork:double and obsidiannetwork:triple. These generate in new chunks. The village workshop is not a separate locate target."],
"network_biome_scanner":["Search for registered biomes with registry suggestions. Valid scans consume FE. The temporary world marker lasts ten seconds."],
"network_measuring_tool":["Right-click a block to set Point A, right-click another block to finish the measurement. Sneak-use in air to clear it. An accepted completed measurement consumes FE."],
"network_time_controller":["Control the time of day using its GUI and redstone-pulse mode."],
"network_weather_controller":["Control weather using its GUI and redstone-pulse mode."],
"network_building_wand":["Place a surface of matching blocks. Uses materials from supported inventories and consumes FE. Configure operation limits in its GUI."],
"network_exchanger":["Replace blocks with selected materials. Uses FE and supports the configured selection and placement rules."],
"network_copy_paster":["Copy and paste block selections; supports rotation, mirroring, preview and undo. Uses materials and FE."],
"reactor_controller":["Controller of the nuclear reactor multiblock. Insert compatible fuel rods. Output and fuel behavior depend on the assembled reactor and configuration.","Abandoned reactor sites may contain reactor workers and loot. The Mob Chamber treats captured reactor workers as ordinary zombies."],
"powerbank_controller":["Controller of a powerbank multiblock. Capacity and transfer depend on assembled components and settings."],
"liquid_experience_bucket":["Liquid experience can be stored and transferred by the fluid network. It is also generated by the Mob Chamber."],
"deconstruction_terminal":["Reverses supported recipes using the server's current recipe and item-condition rules. The terminal preview is authoritative. Shift-click Deconstruct processes the available stack.","JEI does not invent reverse recipes or guaranteed refunds for unsupported items, damaged tools or custom server recipes."],
"speed_upgrade":["Install in compatible machines. The supported maximum and effect vary by machine; the machine GUI and tooltip are authoritative."],
}
# Associate the actual structure loot / workshop information with relevant
# registered devices even when the structure has no item representation.
info["storage_drive"].append("Network Technician workstation; built-in trades are shown in Network Villager Trades.")
info["template_creator"].append("Network Engineer workstation; built-in trades are shown in Network Villager Trades.")
info["reactor_controller"].append("Network Nuclear Engineer workstation; built-in trades are shown in Network Villager Trades.")
infos="\n".join("  put(m,"+json.dumps(k)+","+",".join(json.dumps(v) for v in val)+");" for k,val in info.items())
source=r'''package dev.obsidiannetwork.compat.jei;

import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.core.EnergyTool;
import dev.obsidiannetwork.building.V39PoweredDevice;
import dev.obsidiannetwork.fabricator.FuelRodFabricatorBE;
import dev.obsidiannetwork.painting.LuminousBlockItem;
import dev.obsidiannetwork.painting.PaintingMachineBE;
import dev.obsidiannetwork.mobchamber.MobCellItem;
import dev.obsidiannetwork.mobchamber.MobChamberBE;
import dev.obsidiannetwork.mobchamber.MobChamberLoot;
import dev.obsidiannetwork.fluidcell.FluidCellItem;
import dev.obsidiannetwork.fluidcell.LiquidExperience;
import mezz.jei.api.IModPlugin;
import mezz.jei.api.JeiPlugin;
import mezz.jei.api.gui.builder.IRecipeLayoutBuilder;
import mezz.jei.api.gui.drawable.IDrawable;
import mezz.jei.api.helpers.IGuiHelper;
import mezz.jei.api.recipe.IFocusGroup;
import mezz.jei.api.recipe.category.IRecipeCategory;
import mezz.jei.api.recipe.types.IRecipeType;
import mezz.jei.api.registration.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.TooltipDisplay;
import java.util.*;

@JeiPlugin
public final class V41HandbookJeiPlugin implements IModPlugin{
 private static final String MOD="obsidiannetwork";
 private static final Identifier ID=Identifier.fromNamespaceAndPath(MOD,"handbook");
 private static final IRecipeType<PaintRow> PAINT=IRecipeType.create(Identifier.fromNamespaceAndPath(MOD,"luminous_painting"),PaintRow.class);
 private static final IRecipeType<TradeRow> TRADE=IRecipeType.create(Identifier.fromNamespaceAndPath(MOD,"network_villager_trades"),TradeRow.class);
 private static final IRecipeType<MobRow> MOB=IRecipeType.create(Identifier.fromNamespaceAndPath(MOD,"mob_chamber_examples"),MobRow.class);
 private record PaintRow(ItemStack input,ItemStack output){}
 private record TradeRow(TradeSpec spec,ItemStack input,ItemStack output){}
 private record TradeSpec(String profession,int level,String input,int count,String output,int amount,int uses){}
 private record MobRow(ItemStack cell,String name,List<ItemStack> outputs){}
 private static final List<TradeSpec> TRADES=List.of(
__TRADES__
 );
 @Override public Identifier getPluginUid(){return ID;}
 private static ItemStack stack(String id,int amount){
  var key=Identifier.tryParse(id);
  if(key==null)return ItemStack.EMPTY;
  return BuiltInRegistries.ITEM.getOptional(key).map(i->new ItemStack(i,amount)).orElse(ItemStack.EMPTY);
 }
 private static ItemStack mod(String id){return stack(MOD+":"+id,1);}
 private static String num(long n){return String.format(Locale.ROOT,"%,d",n);}
 private static Component line(String s){return Component.literal(s);}
 private static void put(Map<String,List<String>> m,String id,String... lines){m.put(id,List.of(lines));}
 private static Map<String,List<String>> handbook(){
  Map<String,List<String>> m=new HashMap<>();
__INFO__
  return Map.copyOf(m);
 }
 private static final Map<String,List<String>> INFO=handbook();
 @Override public void registerCategories(IRecipeCategoryRegistration r){
  IGuiHelper g=r.getJeiHelpers().getGuiHelper();
  r.addRecipeCategories(new Painting(g),new Trades(g),new MobExamples(g));
 }
 @Override public void registerRecipeCatalysts(IRecipeCatalystRegistration r){
  r.addCraftingStation(PAINT,ObsidianNetwork.NETWORK_PAINTING_MACHINE.get());
  r.addCraftingStation(MOB,ObsidianNetwork.V179_MOB_CHAMBER.get());
  for(String id:List.of("storage_drive","template_creator","reactor_controller")){
   ItemStack s=mod(id);if(!s.isEmpty())r.addCraftingStation(TRADE,s.getItem());
  }
  ItemStack furnace=mod("electric_furnace");
  if(!furnace.isEmpty())r.addCraftingStation(mezz.jei.api.constants.RecipeTypes.SMELTING,furnace.getItem());
 }
 @Override public void registerRecipes(IRecipeRegistration r){
  // All work happens during JEI registration/reload, never during game ticks.
  registerInformation(r);
  List<PaintRow> paint=new ArrayList<>();
  for(Identifier id:BuiltInRegistries.ITEM.keySet()){
   ItemStack s=stack(id.toString(),1);
   if(!(s.getItem() instanceof BlockItem))continue;
   try{
    if(!LuminousBlockItem.accepts(s))continue;
    ItemStack output=LuminousBlockItem.make(((BlockItem)s.getItem()).getBlock().defaultBlockState());
    if(!output.isEmpty())paint.add(new PaintRow(s,output));
   }catch(RuntimeException ignored){/* incompatible modded block, not a recipe */}
  }
  r.addRecipes(PAINT,paint);
  List<TradeRow> trades=new ArrayList<>();
  for(TradeSpec t:TRADES){
   ItemStack a=stack(t.input(),t.count()),b=stack(t.output(),t.amount());
   if(!a.isEmpty()&&!b.isEmpty())trades.add(new TradeRow(t,a,b));
  }
  r.addRecipes(TRADE,trades);
  // Examples only. Server loot tables can be modified by data packs; never
  // evaluate loot or spawn a mob in JEI and never promise quantities/chances.
  List<MobRow> mobs=new ArrayList<>();
  example(mobs,EntityType.ZOMBIE,"Zombie",Items.ROTTEN_FLESH);
  example(mobs,EntityType.SKELETON,"Skeleton",Items.BONE,Items.ARROW);
  example(mobs,EntityType.CREEPER,"Creeper",Items.GUNPOWDER);
  example(mobs,EntityType.SPIDER,"Spider",Items.STRING,Items.SPIDER_EYE);
  example(mobs,EntityType.COW,"Cow",Items.BEEF,Items.LEATHER);
  example(mobs,EntityType.PIG,"Pig",Items.PORKCHOP);
  example(mobs,EntityType.CHICKEN,"Chicken",Items.CHICKEN,Items.FEATHER);
  example(mobs,EntityType.ENDERMAN,"Enderman",Items.ENDER_PEARL);
  example(mobs,EntityType.BLAZE,"Blaze",Items.BLAZE_ROD);
  example(mobs,EntityType.SLIME,"Slime",Items.SLIME_BALL);
  example(mobs,EntityType.MAGMA_CUBE,"Magma Cube",Items.MAGMA_CREAM);
  r.addRecipes(MOB,mobs);
 }
 private static void example(List<MobRow> rows,EntityType<?> type,String name,Item... outputs){
  if(!MobCellItem.allowedType(type))return;
  try{
   ItemStack cell=MobCellItem.filled(type);
   List<ItemStack> out=Arrays.stream(outputs).map(ItemStack::new).toList();
   rows.add(new MobRow(cell,name,out));
  }catch(RuntimeException ignored){}
 }
 private static void registerInformation(IRecipeRegistration r){
  for(Identifier id:BuiltInRegistries.ITEM.keySet()){
   if(!MOD.equals(id.getNamespace()))continue;
   ItemStack s=stack(id.toString(),1);if(s.isEmpty())continue;
   String path=id.getPath();
   List<Component> lines=new ArrayList<>();
   List<String> guide=INFO.get(path);
   if(guide!=null)for(String v:guide)lines.add(line(v));
   else if(path.startsWith("storage_cell_")||path.startsWith("item_storage_cell_"))
    lines.add(line("Item storage cell. Install in a compatible Storage Drive; capacity and type limit are shown by the item's current tooltip."));
   else if(path.startsWith("fluid_cell_"))
    lines.add(line("Fluid storage cell. Install in a compatible Storage Drive."));
   else if(path.startsWith("network_backpack_mk"))
    lines.add(line("Portable network storage. Can be equipped or placed; installed storage cells and upgrades determine available storage and functions."));
   else if(path.contains("powerbank"))
    lines.add(line("Powerbank multiblock component. See the controller for the assembled system's capacity and output."));
   else if(path.contains("reactor"))
    lines.add(line("Nuclear reactor component or related item. The controller determines assembled reactor operation."));
   else if(path.contains("upgrade")||path.contains("power_card"))
    lines.add(line("Upgrade or module. Install only in a compatible device; the device GUI and tooltip specify its limit and effect."));
   else if(path.contains("power_suit")||path.contains("powersuit"))
    lines.add(line("Powered armor equipment. Use the Armor Station and compatible modules; inspect the current item tooltip for installed functions."));
   else if(path.contains("generator"))
    lines.add(line("Energy generator. Supply its supported fuel or resource and connect a compatible energy consumer or network."));
   else if(path.contains("importer"))
    lines.add(line("Imports the supported resource from an adjacent compatible inventory or tank into the network."));
   else if(path.contains("exporter"))
    lines.add(line("Exports configured resources from the network into an adjacent compatible inventory or tank."));
   else if(path.contains("terminal"))
    lines.add(line("Network terminal or access device. Connect or link to the appropriate network and open its GUI."));
   else if(path.contains("template"))
    lines.add(line("Template item or device for configuring supported network operations."));
   else if(path.contains("scanner"))
    lines.add(line("Scanner device. Inspect the current tooltip for operating requirements."));
   else if(path.contains("cable")||path.contains("conduit"))
    lines.add(line("Network or logistics connection component. Use the matching cable and configuration tools."));
   if(s.getItem() instanceof FluidCellItem fluid)
    lines.add(line("Fluid capacity: "+num(fluid.capacity())+" mB."));
   if(s.getItem() instanceof V39PoweredDevice){
    lines.add(line("Energy capacity: "+num(EnergyTool.capacity(s))+" FE."));
    lines.add(line(path.contains("measuring")?num(V39PoweredDevice.MEASURE_COST)+" FE per completed measurement.":num(V39PoweredDevice.SCAN_COST)+" FE per valid scan."));
   }
   if(path.equals("network_mob_chamber")){
    lines.add(line("Energy buffer: "+num(MobChamberBE.ENERGY_CAPACITY)+" FE; "+num(MobChamberBE.ENERGY_COST)+" FE per attempt."));
    lines.add(line("Base cycle: "+MobChamberBE.BASE_TICKS/20+" s; liquid XP tank: "+num(MobChamberBE.TANK_CAPACITY)+" mB."));
    lines.add(line("Attempt success range: "+MobChamberLoot.MIN_SUCCESS_CHANCE+"-"+MobChamberLoot.MAX_SUCCESS_CHANCE+"%; XP conversion: "+LiquidExperience.MB_PER_XP+" mB per XP."));
   }
   if(path.equals("mob_chamber_beheading_upgrade"))lines.add(line(MobChamberLoot.HEAD_CHANCE+"% head roll on a successful simulation for supported types."));
   if(path.equals("mob_chamber_spawn_egg_upgrade"))lines.add(line(MobChamberLoot.SPAWN_EGG_CHANCE+"% matching spawn egg roll after successful simulation."));
   if(path.equals("network_painting_machine"))
    lines.add(line(num(PaintingMachineBE.ENERGY_COST)+" FE per block; buffer "+num(PaintingMachineBE.ENERGY_CAPACITY)+" FE; max "+PaintingMachineBE.MAX_SPEED_UPGRADES+" Speed Upgrades."));
   if(path.equals("network_fuel_rod_fabricator"))
    lines.add(line("Base cycles: "+FuelRodFabricatorBE.duration(0,0)/20+" / "+FuelRodFabricatorBE.duration(1,0)/20+" / "+FuelRodFabricatorBE.duration(2,0)/20+" s, "+FuelRodFabricatorBE.cost(0,0)+" / "+FuelRodFabricatorBE.cost(1,0)+" / "+FuelRodFabricatorBE.cost(2,0)+" FE."));
   // Reuse live item logic rather than duplicate storage limits, upgrade
   // capacities, FE and other existing tooltip values. Default stack only.
   try{
    List<Component> tip=new ArrayList<>();
    s.getItem().appendHoverText(s,Item.TooltipContext.EMPTY,TooltipDisplay.DEFAULT,tip::add,TooltipFlag.NORMAL);
    Set<String> seen=new HashSet<>();
    for(Component v:lines)seen.add(v.getString());
    for(Component v:tip)if(v!=null&&!v.getString().isBlank()&&seen.add(v.getString()))lines.add(v.copy());
   }catch(RuntimeException ignored){/* one tooltip cannot prevent all JEI info */}
   if(lines.isEmpty())lines.add(line("Registered xSxLabs Network Storage item. Use JEI Recipes and Uses to inspect available crafting and processing recipes."));
   lines.add(line("Registry ID: "+id));
   r.addItemStackInfo(s,lines.toArray(Component[]::new));
  }
 }
 private static abstract class Base<T> implements IRecipeCategory<T>{
  final IDrawable icon,arrow;final IRecipeType<T> type;final Component title;
  Base(IGuiHelper g,IRecipeType<T> type,String title,String machine){
   this.type=type;this.title=line(title);icon=g.createDrawableItemLike(mod(machine).getItem());arrow=g.getRecipeArrow();
  }
  @Override public IRecipeType<T> getRecipeType(){return type;}
  @Override public Component getTitle(){return title;}
  @Override public IDrawable getIcon(){return icon;}
  @Override public int getWidth(){return 168;}
  @Override public int getHeight(){return 58;}
  void text(GuiGraphicsExtractor g,String value,int x,int y){g.text(Minecraft.getInstance().font,value,x,y,0xff404040);}
 }
 private static final class Painting extends Base<PaintRow>{
  Painting(IGuiHelper g){super(g,PAINT,"Luminous Painting","network_painting_machine");}
  @Override public void setRecipe(IRecipeLayoutBuilder b,PaintRow r,IFocusGroup f){
   b.addInputSlot(10,5).setStandardSlotBackground().addItemStacks(List.of(r.input()));
   b.addInputSlot(31,5).setStandardSlotBackground().addItemStacks(List.of(new ItemStack(Items.GLOWSTONE_DUST)));
   b.addOutputSlot(139,5).setOutputSlotBackground().add(r.output());
  }
  @Override public void draw(PaintRow r,mezz.jei.api.gui.ingredient.IRecipeSlotsView slots,GuiGraphicsExtractor g,double mx,double my){
   arrow.draw(g,77,5);text(g,num(PaintingMachineBE.ENERGY_COST)+" FE | Light level 15",8,31);
   text(g,"Preserves source appearance",8,43);
  }
 }
 private static final class Trades extends Base<TradeRow>{
  Trades(IGuiHelper g){super(g,TRADE,"Network Villager Trades","storage_drive");}
  @Override public void setRecipe(IRecipeLayoutBuilder b,TradeRow r,IFocusGroup f){
   b.addInputSlot(10,5).setStandardSlotBackground().addItemStacks(List.of(r.input()));
   b.addOutputSlot(139,5).setOutputSlotBackground().add(r.output());
  }
  @Override public void draw(TradeRow r,mezz.jei.api.gui.ingredient.IRecipeSlotsView slots,GuiGraphicsExtractor g,double mx,double my){
   arrow.draw(g,76,5);text(g,r.spec().profession(),8,27);
   text(g,"Level "+r.spec().level()+" | Base uses "+r.spec().uses(),8,38);
   text(g,"Base offer; discounts may vary",8,49);
  }
 }
 private static final class MobExamples extends Base<MobRow>{
  MobExamples(IGuiHelper g){super(g,MOB,"Mob Chamber (examples)","network_mob_chamber");}
  @Override public int getHeight(){return 70;}
  @Override public void setRecipe(IRecipeLayoutBuilder b,MobRow r,IFocusGroup f){
   b.addInputSlot(10,5).setStandardSlotBackground().addItemStacks(List.of(r.cell()));
   int x=110;for(ItemStack s:r.outputs()){b.addOutputSlot(x,5).setOutputSlotBackground().add(s);x+=20;}
  }
  @Override public void draw(MobRow r,mezz.jei.api.gui.ingredient.IRecipeSlotsView slots,GuiGraphicsExtractor g,double mx,double my){
   arrow.draw(g,64,5);text(g,r.name()+" | Cell retained",8,27);
   text(g,"Possible drops; not guaranteed",8,38);
   text(g,"Server loot tables and XP vary",8,49);
   text(g,num(MobChamberBE.ENERGY_COST)+" FE / attempt",8,60);
  }
 }
}
'''
source=source.replace("__TRADES__",rows).replace("__INFO__",infos)
p=J/"compat/jei/V41HandbookJeiPlugin.java";assert not p.exists();p.write_text(source,"utf8")
print("V41_JEI_HANDBOOK_ALL_REGISTERED_ITEMS_NATIVE_PAINTING_30_TRADES_MOB_EXAMPLES_SOURCE_PASS")
