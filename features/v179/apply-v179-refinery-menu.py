#!/usr/bin/env python3
"""Native synced refinery GUI. No client world polling or custom per-tick packets."""
import os,re,json
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
def edit(rel,old,new):
 p=J/rel;s=p.read_text("utf8");assert s.count(old)==1,(rel,old,s.count(old));p.write_text(s.replace(old,new,1),"utf8")
p=J/"registry/ModMenus.java";s=p.read_text("utf8")
m=re.search(r"\bclass\s+ModMenus\s*\{",s);assert m
# Deferred supplier executes after the TYPES field has been initialized.
# Insert directly before existing first menu registration, not before TYPES.
m=re.search(r"(?m)^\s*public static final DeferredHolder<MenuType<\?>,\s*MenuType<",s)
assert m, "V179_MENU_REGISTRY_ANCHOR"
s=s[:m.start()]+"""
   public static final net.neoforged.neoforge.registries.DeferredHolder<net.minecraft.world.inventory.MenuType<?>,net.minecraft.world.inventory.MenuType<dev.obsidiannetwork.refinery.V179OreRefineryMenu>> V179_ORE_REFINERY =
    TYPES.register("ore_refinery",()->new net.minecraft.world.inventory.MenuType<>(
     dev.obsidiannetwork.refinery.V179OreRefineryMenu::new,net.minecraft.world.flag.FeatureFlags.DEFAULT_FLAGS));
"""+s[m.start():];p.write_text(s,"utf8")
edit("refinery/V179OreRefineryBE.java","public EnergyHandler energy(){return energyPort;}",
"""public EnergyHandler energy(){return energyPort;}
 public int energyStored(){return energy;}
 public int progressTicks(){return progress;}
 public int redstoneMode(){return redstone;}""")
# The client has a dummy container; authoritative mutations only occur on the server.
(J/"refinery/V179OreRefineryMenu.java").write_text(r'''package dev.obsidiannetwork.refinery;
import dev.obsidiannetwork.registry.ModMenus;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

public final class V179OreRefineryMenu extends AbstractContainerMenu {
 private final V179OreRefineryBE machine;
 private final ContainerData synced;
 public V179OreRefineryMenu(int id,Inventory inv){this(id,inv,null);}
 public V179OreRefineryMenu(int id,Inventory inv,V179OreRefineryBE be){
  super(ModMenus.V179_ORE_REFINERY.get(),id);
  machine=be;
  Container c=be==null?new SimpleContainer(27):be;
  synced=be==null?new SimpleContainerData(4):new ContainerData(){
   @Override public int get(int i){return switch(i){
    case 0->be.energyStored()&65535;case 1->be.energyStored()>>>16;
    case 2->be.progressTicks();case 3->be.redstoneMode();default->0;};}
   @Override public void set(int i,int value){}
   @Override public int getCount(){return 4;}
  };
  for(int i=0;i<19;i++){
   final int index=i;
   int x=i==18?194:8+(i%9)*18;
   int y=i==18?51:i<9?28:65;
   addSlot(new Slot(c,i,x,y){
    @Override public boolean mayPlace(ItemStack stack){
     return index<9?V179RefineryMaterials.raw(stack)!=null:index==18&&V179RefineryMaterials.speed(stack);
    }
    @Override public boolean mayPickup(Player p){return machine==null||machine.stillValid(p);}
    @Override public int getMaxStackSize(){return index==18?16:64;}
   });
  }
  for(int row=0;row<3;row++)for(int col=0;col<9;col++)
   addSlot(new Slot(inv,col+row*9+9,8+18*col,128+18*row));
  for(int col=0;col<9;col++)addSlot(new Slot(inv,col,8+18*col,186));
  addDataSlots(synced);
 }
 public int energy(){return ((synced.get(1)&65535)<<16)|(synced.get(0)&65535);}
 public int progress(){return synced.get(2);}
 public int redstone(){return synced.get(3);}
 @Override public boolean stillValid(Player p){return machine==null||machine.stillValid(p);}
 @Override public boolean clickMenuButton(Player p,int id){
  if(id!=0||machine==null||!machine.stillValid(p))return false;
  machine.cycleRedstone();return true;
 }
 @Override public ItemStack quickMoveStack(Player p,int i){
  if(!stillValid(p)||i<0||i>=slots.size())return ItemStack.EMPTY;
  Slot s=slots.get(i);if(!s.hasItem()||!s.mayPickup(p))return ItemStack.EMPTY;
  ItemStack live=s.getItem(),copy=live.copy();
  if(i<19){
   if(!moveItemStackTo(live,19,slots.size(),true))return ItemStack.EMPTY;
  }else if(V179RefineryMaterials.speed(live)){
   if(!moveItemStackTo(live,18,19,false))return ItemStack.EMPTY;
  }else if(V179RefineryMaterials.raw(live)!=null){
   if(!moveItemStackTo(live,0,9,false))return ItemStack.EMPTY;
  }else return ItemStack.EMPTY;
  if(live.isEmpty())s.set(ItemStack.EMPTY);else s.setChanged();
  if(live.getCount()==copy.getCount())return ItemStack.EMPTY;
  s.onTake(p,live);return copy;
 }
}
''',"utf8")
# Slot.setChanged can be called after a direct in-place count change by vanilla
# quick-move. Reconcile input hints on the authoritative container at that point.
p=J/"refinery/V179OreRefineryMenu.java";s=p.read_text("utf8")
s=s.replace("if(live.isEmpty())s.set(ItemStack.EMPTY);else s.setChanged();","if(live.isEmpty())s.set(ItemStack.EMPTY);else s.setChanged();\n  if(machine!=null)machine.refreshInventoryHints();")
s=s.replace("@Override public int getMaxStackSize(){return index==18?16:64;}","@Override public int getMaxStackSize(){return index==18?16:64;}\n    @Override public void setChanged(){super.setChanged();if(machine!=null)machine.refreshInventoryHints();}")
p.write_text(s,"utf8")
edit("refinery/V179OreRefineryBE.java","public int redstoneMode(){return redstone;}","public int redstoneMode(){return redstone;}\n public void refreshInventoryHints(){rebuildInventoryHints();}")
# Register only on the physical client. All displayed values arrive through
# vanilla menu data slots; no per-frame server queries or dynamic world renders.
(J/"client/V179OreRefineryScreen.java").write_text(r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.refinery.V179OreRefineryMenu;
import dev.obsidiannetwork.registry.ModMenus;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Inventory;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterMenuScreensEvent;

@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V179OreRefineryScreen extends AbstractContainerScreen<V179OreRefineryMenu> {
 private static final Component[] MODES={
  Component.translatable("gui.obsidiannetwork.refinery.ignore"),
  Component.translatable("gui.obsidiannetwork.refinery.high"),
  Component.translatable("gui.obsidiannetwork.refinery.low")};
 private static final Component INPUT=Component.translatable("gui.obsidiannetwork.refinery.input");
 private static final Component OUTPUT=Component.translatable("gui.obsidiannetwork.refinery.output");
 private static final Component SPEED=Component.translatable("gui.obsidiannetwork.refinery.speed");
 private Button mode;
 private int lastMode=-1,lastEnergy=-1;
 private String energyText="";
 public V179OreRefineryScreen(V179OreRefineryMenu menu,Inventory inv,Component title){
  super(menu,inv,title);imageWidth=222;imageHeight=210;inventoryLabelY=116;
 }
 @SubscribeEvent public static void screens(RegisterMenuScreensEvent event){
  event.register(ModMenus.V179_ORE_REFINERY.get(),V179OreRefineryScreen::new);
 }
 @Override protected void init(){
  super.init();lastMode=-1;lastEnergy=-1;
  mode=addRenderableWidget(Button.builder(MODES[0],b->{
   if(minecraft!=null&&minecraft.gameMode!=null)minecraft.gameMode.handleInventoryButtonClick(menu.containerId,0);
  }).bounds(leftPos+174,topPos+81,42,19).build());
 }
 @Override protected void containerTick(){
  super.containerTick();
  int r=Math.max(0,Math.min(2,menu.redstone()));
  if(mode!=null&&r!=lastMode){lastMode=r;mode.setMessage(MODES[r]);}
  int e=menu.energy();if(e!=lastEnergy){lastEnergy=e;energyText=e+" / 500000 FE";}
 }
 private static void slot(GuiGraphicsExtractor g,int x,int y){
  g.fill(x-1,y-1,x+17,y+17,0xff526776);g.fill(x,y,x+16,y+16,0xff0b1a26);
 }
 @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float partial){
  int x=leftPos,y=topPos;
  g.fill(x-1,y-1,x+223,y+211,0xff596d82);
  g.fill(x,y,x+222,y+210,0xff172735);
  g.fill(x+5,y+17,x+168,y+85,0xff101e2b);
  for(int i=0;i<9;i++){slot(g,x+8+i*18,y+28);slot(g,x+8+i*18,y+65);}
  slot(g,x+194,y+51);
  for(int r=0;r<3;r++)for(int i=0;i<9;i++)slot(g,x+8+i*18,y+128+r*18);
  for(int i=0;i<9;i++)slot(g,x+8+i*18,y+186);
  g.fill(x+8,y+47,x+170,y+52,0xff08141f);
  g.fill(x+8,y+47,x+8+Math.max(0,Math.min(162,menu.progress()*162/80)),y+52,0xff65d9ea);
  g.fill(x+8,y+104,x+170,y+110,0xff08141f);
  g.fill(x+8,y+104,x+8+(int)Math.max(0,Math.min(162,menu.energy()*162L/500000)),y+110,0xffaf77e6);
 }
 @Override protected void extractLabels(GuiGraphicsExtractor g,int mx,int my){
  g.text(font,title,8,5,0xff79dce9);
  g.text(font,INPUT,8,18,0xffe0e6ee);
  g.text(font,OUTPUT,8,55,0xffe0e6ee);
  g.text(font,SPEED,174,38,0xffe0e6ee);
  g.text(font,energyText,8,92,0xffe0e6ee);
  g.text(font,playerInventoryTitle,8,116,0xffe0e6ee);
 }
}
''',"utf8")
for loc,labels in (("en_us",("Input","Output","Speed","Ignore","High","Low")),("de_de",("Eingang","Ausgang","Tempo","Ignor.","High","Low"))):
 p=R/"lang"/(loc+".json");d=json.loads(p.read_text("utf8"))
 for key,label in zip(("input","output","speed","ignore","high","low"),labels):d["gui.obsidiannetwork.refinery."+key]=label
 p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n","utf8")
print("V179_REFINERY_NATIVE_MENU_SYNC_SCREEN_PASS")
