#!/usr/bin/env python3
"""v39: chargeable locator and measuring tools, server registry suggestions, smaller marker."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def edit(path,a,b):
 p=J/path;s=p.read_text("utf8");assert s.count(a)==1,(path,a,s.count(a));p.write_text(s.replace(a,b,1),"utf8")
def update(path,fn):
 p=J/path;s=p.read_text("utf8");v=fn(s);assert v!=s,path;p.write_text(v,"utf8")
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def energy(s):
 for name,expr in (("capacity","return 10000L;"),("upgraded","return true;"),("eligible","return true;")):
  m=re.search(r'public static (?:long|boolean) '+name+r'\s*\(\s*ItemStack\s+(\w+)\s*\)\s*\{',s);assert m,name
  s=s[:m.end()]+"\n      if ("+m.group(1)+".getItem() instanceof dev.obsidiannetwork.building.V39PoweredDevice) "+expr+s[m.end():]
 return s
update("core/EnergyTool.java",energy)
def dead(s):
 m=re.search(r'private static boolean dead\s*\(\s*ItemStack\s+(\w+)\s*\)\s*\{',s);assert m
 return s[:m.end()]+"\n      if ("+m.group(1)+".getItem() instanceof dev.obsidiannetwork.building.V39PoweredDevice) return false;"+s[m.end():]
update("core/EnergyToolEvents.java",dead)
# Native item FE component, not a second battery system. New devices start empty.
p=J/"building/V39PoweredDevice.java";assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.building;
import dev.obsidiannetwork.core.EnergyTool;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.TooltipDisplay;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Player;
import java.util.function.Consumer;
public abstract class V39PoweredDevice extends Item {
 public static final long CAPACITY=10000L, SCAN_COST=500L, MEASURE_COST=100L;
 protected V39PoweredDevice(Properties p){super(p);}
 protected abstract long operationCost();
 @Override public boolean isBarVisible(ItemStack s){return true;}
 @Override public int getBarWidth(ItemStack s){return EnergyTool.barWidth(s);}
 @Override public int getBarColor(ItemStack s){return 0x48B8FF;}
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay d,Consumer<Component> text,TooltipFlag f){
  text.accept(Component.literal(String.format(java.util.Locale.ROOT,"%,d / 10,000 FE",EnergyTool.energy(s))));
  text.accept(Component.literal(operationCost()+" FE per "+(operationCost()==SCAN_COST?"scan":"measurement")));
 }
 public static boolean hasEnergy(Player p,ItemStack s,long cost){
  if(EnergyTool.energy(s)>=cost)return true;
  p.sendOverlayMessage(Component.literal("Not enough energy ("+cost+" FE required)."));return false;
 }
 public static boolean spend(Player p,ItemStack s,long cost){
  if(!hasEnergy(p,s,cost)||!EnergyTool.consume(s,cost))return false;
  p.getInventory().setChanged();return true;
 }
}
''',"utf8")
edit("building/V37LocatorItem.java","extends Item{","extends V39PoweredDevice{")
edit("building/V37LocatorItem.java"," public final boolean structure;"," @Override protected long operationCost(){return SCAN_COST;}\n public final boolean structure;")
edit("building/V37MeasuringTool.java","extends Item{","extends V39PoweredDevice{")
edit("building/V37MeasuringTool.java"," private static final String A="," @Override protected long operationCost(){return MEASURE_COST;}\n private static final String A=")
edit("building/V37MeasuringTool.java","  if(p.isShiftKeyDown()||a==null||point(s,true)!=null||!sameDimension(c.getLevel(),s)){","  if(p.isShiftKeyDown()||a==null||point(s,true)!=null||!sameDimension(c.getLevel(),s)){\n   if(!hasEnergy(p,s,MEASURE_COST))return InteractionResult.SUCCESS;")
edit("building/V37MeasuringTool.java","   NetworkBlueprintItem.write(s,B,encode(hit));","   if(!spend(p,s,MEASURE_COST))return InteractionResult.SUCCESS;\n   NetworkBlueprintItem.write(s,B,encode(hit));")
# Server validates a requested registry ID before charging. Every valid use costs
# FE, including a cached result or a search without a hit. No charge for GUI.
edit("building/V37LocatorNet.java","  BlockPos origin=p.blockPosition();",'''  var reg=w.registryAccess();
  boolean valid=item.structure?reg.lookupOrThrow(Registries.STRUCTURE).get(ResourceKey.create(Registries.STRUCTURE,id)).isPresent():
   reg.lookupOrThrow(Registries.BIOME).get(ResourceKey.create(Registries.BIOME,id)).isPresent();
  if(!valid){p.sendOverlayMessage(Component.literal("Unknown target: "+id));return;}
  if(!V39PoweredDevice.spend(p,p.getMainHandItem(),V39PoweredDevice.SCAN_COST))return;
  BlockPos origin=p.blockPosition();''')
# Data is obtained from the server registry, never from world searches.
edit("building/V37LocatorNet.java"," @SubscribeEvent public static void register(RegisterPayloadHandlersEvent e){",r''' public record SuggestionsRequest(boolean structure) implements CustomPacketPayload{
  public static final Type<SuggestionsRequest> TYPE=new Type<>(Identifier.parse("obsidiannetwork:v39_suggestions_request"));
  public static final StreamCodec<RegistryFriendlyByteBuf,SuggestionsRequest> CODEC=StreamCodec.of((b,v)->b.writeBoolean(v.structure),b->new SuggestionsRequest(b.readBoolean()));
  @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 }
 public record Suggestions(boolean structure,java.util.List<String> ids) implements CustomPacketPayload{
  public static final Type<Suggestions> TYPE=new Type<>(Identifier.parse("obsidiannetwork:v39_suggestions"));
  public static final StreamCodec<RegistryFriendlyByteBuf,Suggestions> CODEC=StreamCodec.of((b,v)->{
   b.writeBoolean(v.structure);b.writeVarInt(v.ids.size());for(String id:v.ids)b.writeUtf(id,128);
  },b->{
   boolean structure=b.readBoolean();int count=b.readVarInt();if(count<0||count>4096)throw new IllegalArgumentException("Invalid scanner suggestions size");
   var ids=new java.util.ArrayList<String>(count);for(int i=0;i<count;i++)ids.add(b.readUtf(128));
   return new Suggestions(structure,java.util.List.copyOf(ids));
  });
  @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 }
 private static void suggestions(ServerPlayer p,boolean structure){
  if(p.isRemoved()||!p.isAlive()||!(p.getMainHandItem().getItem() instanceof V37LocatorItem item)||item.structure!=structure)return;
  var reg=p.level().registryAccess();
  java.util.List<String> ids=(structure?reg.lookupOrThrow(Registries.STRUCTURE).listElementIds().map(k->k.identifier().toString()):
   reg.lookupOrThrow(Registries.BIOME).listElementIds().map(k->k.identifier().toString()))
   .filter(id->id.length()<=128).sorted().limit(4096).toList();
  PacketDistributor.sendToPlayer(p,new Suggestions(structure,ids));
 }
 @SubscribeEvent public static void register(RegisterPayloadHandlersEvent e){''')
edit("building/V37LocatorNet.java",'  r.playToServer(Request.TYPE,Request.CODEC,(msg,c)->{if(c.player() instanceof ServerPlayer p)scan(p,msg.target());});','''  r.playToServer(Request.TYPE,Request.CODEC,(msg,c)->{if(c.player() instanceof ServerPlayer p)scan(p,msg.target());});
  r.playToServer(SuggestionsRequest.TYPE,SuggestionsRequest.CODEC,(msg,c)->{if(c.player() instanceof ServerPlayer p)suggestions(p,msg.structure());});
  r.playToClient(Suggestions.TYPE,Suggestions.CODEC,(msg,c)->dev.obsidiannetwork.client.V37LocatorClient.suggestions(msg));''')
# Only change the marker geometry, not the text, font, or position label.
edit("client/V37LocatorClient.java","5_000_000_000L","10_000_000_000L")
edit("client/V37LocatorClient.java","  g.fill(x-2,y-10,x+2,y-3,c);g.fill(x-2,y+4,x+2,y+11,c);g.fill(x-10,y-2,x-3,y+2,c);g.fill(x+4,y-2,x+11,y+2,c);g.fill(x-2,y-2,x+2,y+2,0xffffffff);","  g.fill(x-1,y-5,x+1,y-2,c);g.fill(x-1,y+2,x+1,y+6,c);g.fill(x-5,y-1,x-2,y+1,c);g.fill(x+2,y-1,x+6,y+1,c);g.fill(x-1,y-1,x+1,y+1,0xffffffff);")
edit("client/V37LocatorClient.java"," public static void open(V37LocatorItem item,ItemStack stack){Minecraft.getInstance().setScreen(new Select(item,stack));}"," public static void open(V37LocatorItem item,ItemStack stack){Minecraft.getInstance().setScreen(new Select(item,stack));ClientPacketDistributor.sendToServer(new V37LocatorNet.SuggestionsRequest(item.structure));}\n public static void suggestions(V37LocatorNet.Suggestions data){if(Minecraft.getInstance().screen instanceof Select s&&s.device.structure==data.structure())s.receive(data.ids());}")
def screen(s):
 a=s.index(" private static final class Select extends Screen{")
 return s[:a]+r''' private static final class Select extends Screen{
  private final V37LocatorItem device;private final String initial;private EditBox field;
  private java.util.List<String> ids=java.util.List.of(),matches=java.util.List.of();
  private Button scan;private Button[] rows;private int selected,offset,top,left,bw;
  private boolean ready;
  Select(V37LocatorItem i,ItemStack stack){super(Component.literal(i.structure?"Structure Scanner":"Biome Scanner"));device=i;initial=i.selected(stack);}
  @Override protected void init(){
   bw=Math.min(320,width-24);left=(width-bw)/2;top=Math.max(25,(height-188)/2);
   String current=field==null?initial:field.getValue();
   field=new EditBox(font,left,top,bw,20,Component.literal("Registry ID"));field.setMaxLength(128);field.setValue(current);addRenderableWidget(field);
   rows=new Button[5];
   for(int i=0;i<rows.length;i++){final int row=i;rows[i]=addRenderableWidget(Button.builder(Component.empty(),b->choose(offset+row)).bounds(left,top+25+i*19,bw,18).build());}
   scan=addRenderableWidget(Button.builder(Component.literal("Scan (500 FE)"),b->submit()).bounds(left,top+125,bw,20).build());
   addRenderableWidget(Button.builder(Component.literal("Cancel"),b->onClose()).bounds(left,top+150,bw,20).build());
   field.setResponder(v->filter());filter();setInitialFocus(field);
  }
  void receive(java.util.List<String> data){ids=java.util.List.copyOf(data);ready=true;if(field!=null)filter();}
  private String resolve(){
   if(field==null)return null;String q=field.getValue().strip().toLowerCase(java.util.Locale.ROOT);
   if(ids.contains(q))return q;
   if(!q.contains(":")&&ids.contains("minecraft:"+q))return "minecraft:"+q;
   if(!q.contains(":")){
    String found=null;for(String id:ids)if(id.substring(id.indexOf(':')+1).equals(q)){if(found!=null)return null;found=id;}
    return found;
   }
   return null;
  }
  private void filter(){
   String q=field.getValue().strip().toLowerCase(java.util.Locale.ROOT);
   matches=ids.stream().filter(id->id.contains(q)||id.replace('_',' ').contains(q)).sorted(java.util.Comparator.<String>comparingInt(id->id.startsWith(q)||id.substring(id.indexOf(':')+1).startsWith(q)?0:1).thenComparing(java.util.Comparator.naturalOrder())).toList();
   selected=0;offset=0;refresh();
  }
  private void refresh(){
   for(int i=0;i<rows.length;i++){int n=offset+i;Button b=rows[i];b.visible=n<matches.size();b.active=b.visible;
    if(b.visible)b.setMessage(Component.literal((n==selected?"> ":"")+matches.get(n)));}
   scan.active=ready&&resolve()!=null;
  }
  private void choose(int index){if(index<0||index>=matches.size())return;field.setValue(matches.get(index));setFocused(field);field.setFocused(true);}
  private void move(int delta){
   if(matches.isEmpty())return;selected=Math.max(0,Math.min(matches.size()-1,selected+delta));
   if(selected<offset)offset=selected;else if(selected>=offset+rows.length)offset=selected-rows.length+1;refresh();
  }
  private void submit(){String id=resolve();if(id==null)return;ClientPacketDistributor.sendToServer(new V37LocatorNet.Request(id));onClose();}
  @Override public boolean keyPressed(net.minecraft.client.input.KeyEvent e){
   if(field!=null&&field.isFocused()){
    int k=e.key();if(k==264){move(1);return true;}if(k==265){move(-1);return true;}
    if(k==258&&!matches.isEmpty()){choose(selected);return true;}
    if(k==257&&resolve()!=null){submit();return true;}
   }
   return super.keyPressed(e);
  }
  @Override public boolean mouseScrolled(double x,double y,double sx,double sy){
   if(x>=left&&x<=left+bw&&y>=top+25&&y<top+120&&sy!=0){move(sy>0?-1:1);return true;}
   return super.mouseScrolled(x,y,sx,sy);
  }
  @Override public void extractBackground(GuiGraphicsExtractor g,int x,int y,float dt){
   super.extractBackground(g,x,y,dt);
   String t=device.structure?"STRUCTURE SCANNER":"BIOME SCANNER";
   g.text(font,t,(width-font.width(t))/2,top-15,0xffa6eaff);
   String hint=!ready?"Loading registry...":matches.isEmpty()?"No matching registry IDs":matches.size()+" matches | Arrow keys / Tab / scroll";
   g.text(font,hint,Math.max(2,(width-font.width(hint))/2),top+175,0xffd4dce8);
  }
  @Override public boolean isPauseScreen(){return false;}
 }
}
'''
update("client/V37LocatorClient.java",screen)
print("V39_NATIVE_FE_10K_SCANNER_500_MEASURE_100_REGISTRY_SUGGESTIONS_SMALL_10S_MARKER_SOURCE_PASS")
