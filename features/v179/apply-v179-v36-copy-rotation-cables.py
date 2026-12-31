#!/usr/bin/env python3
"""Native framed camo rotation, staged material matching and safe cable copies."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a[:160],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;p.write_text(fn(p.read_text("utf8")),"utf8")
p=J/"building/V36CableCopy.java";assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.building;
import dev.obsidiannetwork.ObsidianNetwork;
import dev.obsidiannetwork.block.*;
import dev.obsidiannetwork.blockentity.*;
import dev.obsidiannetwork.item.CableFacadeItem;
import dev.obsidiannetwork.schematic.V177SchematicStore;
import java.util.*;
import java.nio.charset.StandardCharsets;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;

/** Only cable type, installed conduit layers, facade material and orientation.
 * Never copies upgrades, stored resources, network identities or side filters. */
public final class V36CableCopy{
 private V36CableCopy(){}
 public record Data(int layers,BlockState facade,int rotation){}
 public static boolean cable(BlockState s){
  return s.getBlock() instanceof ThinNetworkCableBlock
      ||s.getBlock() instanceof EnergyCableBlock||s.getBlock() instanceof LogisticsCableBlock
      ||s.getBlock() instanceof ConduitBundleBlock;
 }
 private static boolean bundle(BlockState s){return s.getBlock() instanceof ConduitBundleBlock;}
 public static V33FramedWand.Payload capture(Level w,BlockPos p,BlockState s){
  if(!cable(s)||!(w.getBlockEntity(p) instanceof FacadeCable f))return null;
  return payload(s,new Data(f instanceof ConduitBundleBlockEntity b?b.layersMask():0,f.facadeState(),f.facadeRotation()));
 }
 private static ItemStack layer(ConduitBundleBlockEntity.Layer l){
  return switch(l){
   case NETWORK->new ItemStack(ObsidianNetwork.NETWORK_CABLE_ITEM.get());
   case ITEM->new ItemStack(ObsidianNetwork.ITEM_CABLE_ITEM.get());
   case FLUID->new ItemStack(ObsidianNetwork.FLUID_CABLE_ITEM.get());
   case ENERGY->new ItemStack(ObsidianNetwork.ENERGY_CABLE_ITEM.get());
  };
 }
 private static V33FramedWand.Payload payload(BlockState s,Data d){
  if(!cable(s)||d.rotation()<0||d.rotation()>3||d.layers()<0||d.layers()>15
      ||(bundle(s)?d.layers()==0:d.layers()!=0))return null;
  var cost=new ArrayList<ItemStack>();
  if(bundle(s)){
   for(var l:ConduitBundleBlockEntity.Layer.values())if((d.layers()&(1<<l.ordinal()))!=0)cost.add(layer(l));
  }else cost.add(new ItemStack(s.getBlock().asItem()));
  if(!d.facade().isAir()){
   if(!(d.facade().getBlock().asItem() instanceof BlockItem bi)||!CableFacadeItem.suitable(bi))return null;
   cost.add(CableFacadeItem.forBlock(d.facade()));
  }
  if(cost.isEmpty()||cost.stream().anyMatch(ItemStack::isEmpty))return null;
  return new V33FramedWand.Payload(d,cost);
 }
 public static String encode(Data d){
  return "c."+d.layers()+"."+d.rotation()+"."+Base64.getUrlEncoder().withoutPadding()
    .encodeToString(V177SchematicStore.serialize(d.facade()).getBytes(StandardCharsets.UTF_8));
 }
 public static V33FramedWand.Payload decode(BlockState s,String raw){
  try{
   if(raw.length()>8192)return null;
   String[] parts=raw.split("\\.",4);
   if(parts.length!=4||!parts[0].equals("c"))return null;
   String name=new String(Base64.getUrlDecoder().decode(parts[3]),StandardCharsets.UTF_8);
   if(name.length()>1024)return null;
   BlockState f=V177SchematicStore.toState(name);
   if(f.isAir()&&!name.equals("minecraft:air"))return null;
   return payload(s,new Data(Integer.parseInt(parts[1]),f,Integer.parseInt(parts[2])));
  }catch(RuntimeException ex){return null;}
 }
 public static V33FramedWand.Payload transform(BlockState state,Data d,Mirror mirror,Rotation rotation,int turns){
  BlockState f=d.facade().mirror(mirror).rotate(rotation);
  int rot=f.isAir()||f.hasProperty(BlockStateProperties.AXIS)?0:Math.floorMod((mirror==Mirror.NONE?d.rotation():-d.rotation())+turns,4);
  return payload(state,new Data(d.layers(),f,rot));
 }
 public static BlockState placement(BlockState s,Data d){
  // Connection arms are recomputed at destination, never copied from source.
  BlockState state=s.getBlock().defaultBlockState();
  for(var property:state.getProperties())if(property instanceof BooleanProperty b&&b.getName().equals("facaded"))
   state=state.setValue(b,!d.facade().isAir());
  return state;
 }
 public static boolean matches(Level w,BlockPos p,Data d){
  if(!(w.getBlockEntity(p) instanceof FacadeCable f))return false;
  return f.facadeState()==d.facade()&&f.facadeRotation()==d.rotation()
      &&(f instanceof ConduitBundleBlockEntity b?b.layersMask()==d.layers():d.layers()==0);
 }
 public static boolean safeUndo(Level w,BlockPos p,Data d){
  if(!matches(w,p,d))return false;
  var be=w.getBlockEntity(p);
  if(be instanceof ConduitBundleBlockEntity b&&!b.containedUpgradeDrops().isEmpty())return false;
  if(be instanceof LogisticsCableBlockEntity l)for(Direction side:Direction.values())
   for(int i=0;i<2;i++)if(!l.upgrade(side,i).isEmpty())return false;
  return true;
 }
 public static boolean apply(Level w,BlockPos p,Data d){
  if(!(w.getBlockEntity(p) instanceof FacadeCable f))return false;
  if(f instanceof ConduitBundleBlockEntity b){
   for(var l:ConduitBundleBlockEntity.Layer.values())if((d.layers()&(1<<l.ordinal()))!=0&&!b.has(l))b.add(l);
   for(var l:ConduitBundleBlockEntity.Layer.values())if((d.layers()&(1<<l.ordinal()))==0&&b.has(l))b.remove(l);
   b.setFacade(d.facade(),d.rotation());
  }else if(f instanceof NetworkCableBlockEntity b)b.xsxCopyFacade(d.facade(),d.rotation());
  else if(f instanceof LogisticsCableBlockEntity b)b.xsxCopyFacade(d.facade(),d.rotation());
  else if(f instanceof EnergyCableBlockEntity b)b.xsxCopyFacade(d.facade(),d.rotation());
  else return false;
  return matches(w,p,d);
 }
 public static void refresh(ServerLevel w,BlockPos p){
  // Work only on already loaded neighbours, no world scans or chunk loads.
  if(!w.hasChunkAt(p))return;
  BlockState state=w.getBlockState(p);
  if(!cable(state))return;
  if(w.getBlockEntity(p) instanceof ConduitBundleBlockEntity b)b.forceConnectionSync();
  else{
   for(Direction side:Direction.values())if(!w.hasChunkAt(p.relative(side)))return;
   BlockState connected=Block.updateFromNeighbourShapes(state,w,p);
   if(connected.getBlock()==state.getBlock()&&connected!=state)w.setBlock(p,connected,3);
  }
 }
 public static void refreshAround(ServerLevel w,BlockPos p){
  refresh(w,p);
  for(Direction side:Direction.values())refresh(w,p.relative(side));
 }
}
''',"utf8")
for cls in ("NetworkCableBlockEntity","EnergyCableBlockEntity","LogisticsCableBlockEntity"):
 def setter(s):
  s,n=re.subn(r'(public void setFacadeState\s*\(BlockState\s+\w+\)\s*\{)',r'public void xsxCopyFacade(BlockState state,int rotation){this.facadeRotation=rotation&3;setFacadeState(state);}\n \1',s)
  assert n==1,(cls,n)
  # The original facade setter can implement an interface. Move its
  # annotation back to that setter, not the newly injected helper.
  s=re.sub(r'@Override\s+(public void xsxCopyFacade\([^\n]+\n\s*)(public void setFacadeState)',r'\1@Override \2',s)
  return s
 edit("blockentity/"+cls+".java",setter)

def frame(s):
 s=once(s," public static boolean framed(BlockState s){",r''' public static boolean special(BlockState s){return framed(s)||V36CableCopy.cable(s);}
 public static Payload transform(Payload original,BlockState before,BlockState after,net.minecraft.world.level.block.Mirror mirror,net.minecraft.world.level.block.Rotation rotation,int turns){
  if(original==null)return null;
  if(original.data() instanceof V36CableCopy.Data cable)return V36CableCopy.transform(after,cable,mirror,rotation,turns);
  if(mirror==net.minecraft.world.level.block.Mirror.NONE&&rotation==net.minecraft.world.level.block.Rotation.NONE)return original;
  Api a=Lazy.API;if(a==null)return null;
  try{
   Object data=original.data();
   Class<?> dataClass=data.getClass();
   Class<?> listClass=Class.forName("io.github.xfacthd.framedblocks.api.camo.CamoList");
   Class<?> camoClass=Class.forName("io.github.xfacthd.framedblocks.api.camo.CamoContainer");
   Class<?> doubleClass=Class.forName("io.github.xfacthd.framedblocks.api.block.IFramedDoubleBlock");
   Object camos=dataClass.getMethod("camos").invoke(data);
   var rotated=new ArrayList<Object>();
   Method adjust=camoClass.getMethod("adjustForCarrierRotation",net.minecraft.world.level.block.Mirror.class,net.minecraft.world.level.block.Rotation.class);
   for(Object camo:(Iterable<?>)camos)rotated.add(adjust.invoke(camo,mirror,rotation));
   if(rotated.size()==2&&doubleClass.isInstance(before.getBlock())){
    Method parts=doubleClass.getMethod("calculateParts",BlockState.class);
    Object oldParts=parts.invoke(before.getBlock(),before),newParts=parts.invoke(after.getBlock(),after);
    Method one=oldParts.getClass().getMethod("stateOne"),two=oldParts.getClass().getMethod("stateTwo");
    BlockState oldOne=((BlockState)one.invoke(oldParts)).mirror(mirror).rotate(rotation);
    BlockState oldTwo=((BlockState)two.invoke(oldParts)).mirror(mirror).rotate(rotation);
    BlockState newOne=(BlockState)one.invoke(newParts),newTwo=(BlockState)two.invoke(newParts);
    if(oldOne==newTwo&&oldTwo==newOne&&!(oldOne==newOne&&oldTwo==newTwo))Collections.swap(rotated,0,1);
   }
   Object newList=listClass.getMethod("of",List.class).invoke(null,rotated);
   var components=dataClass.getRecordComponents();
   Class<?>[] types=new Class<?>[components.length];Object[] values=new Object[components.length];
   for(int i=0;i<components.length;i++){
    types[i]=components[i].getType();
    values[i]=components[i].getName().equals("camos")?newList:components[i].getAccessor().invoke(data);
   }
   return payload(a,dataClass.getConstructor(types).newInstance(values),after);
  }catch(ReflectiveOperationException|RuntimeException|LinkageError ex){return null;}
 }
 public static boolean framed(BlockState s){''')
 s=once(s," public static Payload capture(Level w,BlockPos pos,BlockState state){"," public static Payload capture(Level w,BlockPos pos,BlockState state){\n  if(V36CableCopy.cable(state))return V36CableCopy.capture(w,pos,state);")
 s=once(s,'  if(payload==null||Lazy.API==null)return "";','  if(payload!=null&&payload.data() instanceof V36CableCopy.Data cable)return V36CableCopy.encode(cable);\n  if(payload==null||Lazy.API==null)return "";')
 s=once(s," public static Payload decode(Level w,BlockState state,String raw){"," public static Payload decode(Level w,BlockState state,String raw){\n  if(V36CableCopy.cable(state))return V36CableCopy.decode(state,raw);")
 s=once(s," public static boolean matches(Level w,BlockPos pos,Payload expected){"," public static boolean matches(Level w,BlockPos pos,Payload expected){\n  if(expected!=null&&expected.data() instanceof V36CableCopy.Data cable)return V36CableCopy.matches(w,pos,cable);")
 s=once(s," public static boolean apply(Level w,BlockPos pos,Payload payload){"," public static boolean apply(Level w,BlockPos pos,Payload payload){\n  if(payload!=null&&payload.data() instanceof V36CableCopy.Data cable)return V36CableCopy.apply(w,pos,cable);")
 # Native FramedBlueprintItem uses item identity, not full component equality.
 # Allow ordinary state variations only; never consume different custom data,
 # pre-filled frames, different facade materials or valuable equipment.
 s=once(s,"  private boolean take(ItemStack wanted){",r'''  private String missing="";
  public String missing(){return missing;}
  private static boolean materialMatches(ItemStack stack,ItemStack wanted){
   if(stack.isEmpty()||!ItemStack.isSameItem(stack,wanted))return false;
   if(ItemStack.isSameItemSameComponents(stack,wanted))return true;
   if(!(wanted.getItem() instanceof net.minecraft.world.item.BlockItem))return false;
   ItemStack actual=stack.copy(),required=wanted.copy();
   actual.remove(net.minecraft.core.component.DataComponents.BLOCK_STATE);
   required.remove(net.minecraft.core.component.DataComponents.BLOCK_STATE);
   return ItemStack.isSameItemSameComponents(actual,required);
  }
  private int takeBag(ItemStack bag,ItemStack wanted,int left){
   var descriptor=codec.describe(wanted);
   long amount=Math.min(left,V176BackpackCells.count(bag,descriptor.key()));
   if(amount>0)left-=(int)V176BackpackCells.extract(world,bag,descriptor,amount).accepted();
   if(left==0||!(wanted.getItem() instanceof net.minecraft.world.item.BlockItem))return left;
   // Use the real stored descriptor for variants, not a fabricated key.
   for(var entry:V176BackpackCells.entries(bag)){
    if(left==0)break;
    var d=entry.descriptor();
    if(!d.itemId().equals(descriptor.itemId())||d.key().equals(descriptor.key()))continue;
    ItemStack candidate;
    try{candidate=codec.recreate(d,1);}catch(RuntimeException ex){continue;}
    if(!materialMatches(candidate,wanted))continue;
    long n=Math.min(left,entry.count());
    left-=(int)V176BackpackCells.extract(world,bag,d,n).accepted();
   }
   return left;
  }
  private boolean take(ItemStack wanted){''')
 s=once(s,'if(!stack.isEmpty()&&ItemStack.isSameItemSameComponents(stack,wanted)){','if(materialMatches(stack,wanted)){')
 a=s.index("   var descriptor=codec.describe(wanted);",s.index("  private boolean take(ItemStack wanted){"))
 b=s.index("   return left==0;",a)
 s=s[:a]+r'''   if(worn!=null){
    if(wornAfter==null){wornBefore=worn.stack().copy();wornAfter=worn.stack().copy();}
    left=takeBag(wornAfter,wanted,left);
   }
   for(int n=-1;n<36&&left>0;n++){
    int slot=n<0?36:n;ItemStack stack=view(slot);
    if(!(stack.getItem() instanceof NetworkBackpackItem))continue;
    left=takeBag(edit(slot),wanted,left);
   }
   if(left>0)missing=left+"x "+wanted.getHoverName().getString();
'''+s[b:]
 s=once(s,"   for(ItemStack required:materials)if(!result.take(required))return null;","   for(ItemStack required:materials)if(!result.take(required))return result;")
 s=once(s,"  public boolean commit(){","  public boolean commit(){\n   if(!missing.isEmpty())return false;")
 return s
edit("building/V33FramedWand.java",frame)
def planner(s):
 s=once(s,'     if(V33FramedWand.framed(state)){','     if(V33FramedWand.special(state)){')
 s=once(s,'}else if(V33FramedWand.framed(states[k]))return List.of();','}else if(V33FramedWand.special(states[k]))return List.of();')
 # Rotate saved palette entries once per plan, not once for every block.
 a='   var changes=new ArrayList<V179BuilderJobs.Change>();\n   int i=0;'
 s=once(s,a,r'''   var transformed=new V33FramedWand.Payload[keys.length];
   var oriented=new BlockState[keys.length];
   var reflection=mirrored?net.minecraft.world.level.block.Mirror.FRONT_BACK:net.minecraft.world.level.block.Mirror.NONE;
   var rotation=switch(turn){case 1->net.minecraft.world.level.block.Rotation.CLOCKWISE_90;case 2->net.minecraft.world.level.block.Rotation.CLOCKWISE_180;case 3->net.minecraft.world.level.block.Rotation.COUNTERCLOCKWISE_90;default->net.minecraft.world.level.block.Rotation.NONE;};
   for(int k=0;k<keys.length;k++){
    if(framed[k]==null)continue;
    BlockState before=states[k];
    BlockState after=before.mirror(reflection).rotate(rotation);
    transformed[k]=V33FramedWand.transform(framed[k],before,after,reflection,rotation,turn);
    if(transformed[k]==null)return List.of();
    if(transformed[k].data() instanceof V36CableCopy.Data cable)after=V36CableCopy.placement(after,cable);
    oriented[k]=after;
   }
   var changes=new ArrayList<V179BuilderJobs.Change>();
   int i=0;''')
 s=once(s,'    if(mirrored)state=state.mirror(net.minecraft.world.level.block.Mirror.FRONT_BACK);\n    state=state.rotate(switch(turn){case 1->net.minecraft.world.level.block.Rotation.CLOCKWISE_90;case 2->net.minecraft.world.level.block.Rotation.CLOCKWISE_180;case 3->net.minecraft.world.level.block.Rotation.COUNTERCLOCKWISE_90;default->net.minecraft.world.level.block.Rotation.NONE;});',
 '''    if(transformed[index]!=null)state=oriented[index];
    else{
     if(mirrored)state=state.mirror(reflection);
     state=state.rotate(rotation);
    }''')
 s=once(s,'state,face,framed[index]));','state,face,transformed[index]));')
 # Existing ordinary cable plans without a payload can be re-copied.
 return s
edit("building/V179BuildingTool.java",planner)
def jobs(s):
 s=once(s,'if(oldFrame!=V33FramedWand.framed(c.old())||newFrame!=V33FramedWand.framed(c.replacement()))return false;',
 '''if(oldFrame!=V33FramedWand.special(c.old())||newFrame!=V33FramedWand.special(c.replacement()))return false;
  boolean cable=c.framed()!=null&&c.framed().data() instanceof V36CableCopy.Data;
  boolean oldCable=c.oldFramed()!=null&&c.oldFramed().data() instanceof V36CableCopy.Data;
  // Do not overwrite installed cables or undo after a player adds upgrades.
  if(cable&&!c.old().isAir()||oldCable&&(!removing||!V36CableCopy.safeUndo(w,pos,(V36CableCopy.Data)c.oldFramed().data())))return false;''')
 s=once(s,'if(payment==null){j.failure="Missing frame or camo materials.";return false;}','if(!payment.missing().isEmpty()){j.failure="Missing material: "+payment.missing();return false;}')
 s=once(s,'  w.markAndNotifyBlock(pos,w.getChunkAt(pos),c.old(),w.getBlockState(pos),3,512);\n  return true;\n }\n private static boolean apply(Job j,Change c){',
 '''  w.markAndNotifyBlock(pos,w.getChunkAt(pos),c.old(),w.getBlockState(pos),3,512);
  if(cable||oldCable)V36CableCopy.refreshAround(w,pos);
  return true;
 }
 private static boolean apply(Job j,Change c){''')
 # Neighbours may legitimately change the connection state between paste and undo.
 s=once(s,'if(!allowed(w,p,pos)||w.getBlockState(pos)!=c.old()){j.failure="Framed target changed or protected.";return false;}',
 '''if(!allowed(w,p,pos)||(V36CableCopy.cable(c.old())?w.getBlockState(pos).getBlock()!=c.old().getBlock():w.getBlockState(pos)!=c.old())){j.failure="Framed target changed or protected.";return false;}''')
 s=once(s,'if(!allowed(w,p,pos)||w.getBlockState(pos)!=c.old()||(oldFrame&&!V33FramedWand.matches(w,pos,c.oldFramed())))return false;',
 '''if(!allowed(w,p,pos)||(oldCable?w.getBlockState(pos).getBlock()!=c.old().getBlock():w.getBlockState(pos)!=c.old())||(oldFrame&&!V33FramedWand.matches(w,pos,c.oldFramed())))return false;''')
 return s
edit("building/V179BuilderJobs.java",jobs)
edit("building/V179BuildingStates.java",lambda s:once(s,'||(V33FramedWand.framed(s)&&w.getBlockState(pos)==s&&V33FramedWand.capture(w,pos,s)!=null)', '||(V33FramedWand.special(s)&&w.getBlockState(pos)==s&&V33FramedWand.capture(w,pos,s)!=null)'))
print("V36_FRAMED_CARRIER_ROTATION_CABLE_FACADE_LAYER_COPY_EXACT_STAGED_MATERIALS_PASS")
