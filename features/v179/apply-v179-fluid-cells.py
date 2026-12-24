#!/usr/bin/env python3
"""v17: dedicated multi-fluid physical cells, native XP fluid and atomic fluid ports."""
import os,re,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork";R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork"
F="dev.obsidiannetwork.fluidcell.FluidCellItem";X="dev.obsidiannetwork.experience.ExperienceCellItem"
tiers=(("1k",1000),("4k",4000),("16k",16000),("64k",64000),("256k",256000),("512k",512000),("1m",1000000),("2m",2000000),("4m",4000000))
def read(p):return json.loads(p.read_text("utf8"))
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def add(rel,s):
 p=J/rel;assert not p.exists(),rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,"utf8")
def one(s,a,b):
 assert s.count(a)==1,(a[:140],s.count(a));return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");t=fn(s);assert t!=s,rel;p.write_text(t,"utf8")
def replace_method(s,signature,body):
 m=re.search(signature,s);assert m,signature
 start=s.index("{",m.start());end=start+1;depth=1
 while depth:
  if s[end]=="{":depth+=1
  elif s[end]=="}":depth-=1
  end+=1
 return s[:start]+body+s[end:]
# All new cells use the already tested, non-destructive specialized physical slot
# path. Do NOT make them subclasses of StorageCellItem or index them as items.
def broaden(s):
 pattern=r"((?:\w+(?:\([^()\n]*\))?\.)+getItem\(\)) instanceof "+re.escape(X)
 s,n=re.subn(pattern,lambda m:"("+m.group(1)+" instanceof "+X+" || "+m.group(1)+" instanceof "+F+")",s)
 assert n>=3,("special cell admission",n)
 s=s.replace(X+".valid(",F+".validSpecial(")
 return s
edit("blockentity/StorageDriveBlockEntity.java",broaden)
edit("menu/DriveMenu.java",broaden)
# Java registration and creative inventory. Fluid bucket/flowing block have
# their own registry IDs and native source, no water alias or infinite source.
def register(s):
 a="   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY ="
 decl='''   public static final DeferredBlock<net.minecraft.world.level.block.LiquidBlock> V179_LIQUID_EXPERIENCE =
     BLOCKS.registerBlock("liquid_experience",p->new net.minecraft.world.level.block.LiquidBlock(
       dev.obsidiannetwork.fluidcell.LiquidExperience.SOURCE.get(),p),
       p->p.liquid().noLootTable().noCollision().replaceable().strength(100.0F).lightLevel(st->5));
   public static final DeferredItem<net.minecraft.world.item.BucketItem> V179_LIQUID_EXPERIENCE_BUCKET =
     ITEMS.registerItem("liquid_experience_bucket",p->new net.minecraft.world.item.BucketItem(
       dev.obsidiannetwork.fluidcell.LiquidExperience.SOURCE.get(),p.stacksTo(1).craftRemainder(net.minecraft.world.item.Items.BUCKET)));
'''
 for tier,capacity in tiers:
  decl+=f'''   public static final DeferredItem<{F}> V179_FLUID_CELL_{tier.upper()} =
     ITEMS.registerItem("fluid_cell_{tier}",p->new {F}(p.stacksTo(1),{capacity}));
'''
 s=one(s,a,decl+a)
 anchor="            output.accept((ItemLike)V179_EXPERIENCE_CELL.get());"
 s=one(s,anchor,anchor+"\n            output.accept((ItemLike)V179_LIQUID_EXPERIENCE_BUCKET.get());\n"+ "\n".join(f"            output.accept((ItemLike)V179_FLUID_CELL_{tier.upper()}.get());" for tier,_ in tiers))
 anchor="      dev.obsidiannetwork.nutrition.NutriPasteFluids.register(modEventBus);"
 return one(s,anchor,anchor+"\n      dev.obsidiannetwork.fluidcell.LiquidExperience.register(modEventBus);")
edit("ObsidianNetwork.java",register)
add("fluidcell/LiquidExperience.java",r'''package dev.obsidiannetwork.fluidcell;
import dev.obsidiannetwork.ObsidianNetwork;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.fluids.*;
import net.neoforged.neoforge.registries.*;
public final class LiquidExperience {
 private LiquidExperience(){}
 public static final int MB_PER_XP=20;
 public static final DeferredRegister<FluidType> TYPES=DeferredRegister.create(NeoForgeRegistries.FLUID_TYPES,"obsidiannetwork");
 public static final DeferredRegister<Fluid> FLUIDS=DeferredRegister.create(Registries.FLUID,"obsidiannetwork");
 public static final DeferredHolder<FluidType,FluidType> TYPE=TYPES.register("liquid_experience",()->new FluidType(
   FluidType.Properties.create().descriptionId("fluid.obsidiannetwork.liquid_experience").canConvertToSource(false).lightLevel(5)));
 public static final DeferredHolder<Fluid,BaseFlowingFluid.Source> SOURCE=FLUIDS.register("liquid_experience",()->new BaseFlowingFluid.Source(LiquidExperience.PROPERTIES));
 public static final DeferredHolder<Fluid,BaseFlowingFluid.Flowing> FLOWING=FLUIDS.register("flowing_liquid_experience",()->new BaseFlowingFluid.Flowing(LiquidExperience.PROPERTIES));
 public static final BaseFlowingFluid.Properties PROPERTIES=new BaseFlowingFluid.Properties(TYPE,SOURCE,FLOWING)
    .bucket(ObsidianNetwork.V179_LIQUID_EXPERIENCE_BUCKET).block(ObsidianNetwork.V179_LIQUID_EXPERIENCE);
 public static void register(IEventBus bus){TYPES.register(bus);FLUIDS.register(bus);}
}
''')
# Reuse the already compiled fluid-model registration pattern for 26.1.
p=J/"nutrition/client/NutriPasteFluidModels.java";s=p.read_text("utf8")
s=s.replace("package dev.obsidiannetwork.nutrition.client;","package dev.obsidiannetwork.fluidcell;").replace("import dev.obsidiannetwork.nutrition.NutriPasteFluids;","import dev.obsidiannetwork.fluidcell.LiquidExperience;").replace("dev.obsidiannetwork.nutrition.NutriPasteFluids","dev.obsidiannetwork.fluidcell.LiquidExperience").replace("NutriPasteFluidModels","LiquidExperienceModels").replace("NutriPasteFluids","LiquidExperience").replace("nutripaste_still","liquid_experience_still").replace("nutripaste_flowing","liquid_experience_flowing")
add("fluidcell/LiquidExperienceModels.java",s)
add("fluidcell/ExperienceFluidRates.java",r'''package dev.obsidiannetwork.fluidcell;
import java.util.*;
import java.nio.file.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.material.Fluid;
import net.neoforged.fml.loading.FMLPaths;
/** Configurable interoperability. Never use a conversion for unrecognized ordinary fluid.
 * Values are mB per exact XP point; no fractional point is ever rounded away. */
public final class ExperienceFluidRates {
 private ExperienceFluidRates(){}
 private static final Map<Fluid,Integer> CACHE=new IdentityHashMap<>();
 private static final List<net.minecraft.tags.TagKey<Fluid>> TAGS=List.of(
  TagKey.create(Registries.FLUID,Identifier.fromNamespaceAndPath("c","experience")),
  TagKey.create(Registries.FLUID,Identifier.fromNamespaceAndPath("c","xp")),
  TagKey.create(Registries.FLUID,Identifier.fromNamespaceAndPath("forge","experience")));
 private static Properties config;
 private static Properties config(){
  if(config!=null)return config;
  Properties p=new Properties();
  p.setProperty("default_mB_per_xp","20");
  // Individual fluid IDs can override the conventional conversion. 0 disables
  // conversion for that ID; unrecognized fluids keep ordinary fluid storage.
  try{
   Path path=FMLPaths.CONFIGDIR.get().resolve("xsxlabs-experience-fluids.properties");
   if(Files.exists(path)){try(var reader=Files.newBufferedReader(path)){p.load(reader);}}
   else {Files.createDirectories(path.getParent());try(var writer=Files.newBufferedWriter(path)){p.store(writer,
     "Liquid Experience interoperability: fluid registry ID = mB per XP. Default 20 for recognized XP names/tags. Restart after changes. 0 disables conversion.");}}
  }catch(Exception e){System.err.println("[xSxLabs] XP fluid conversion config: "+e.getMessage());}
  config=p;return p;
 }
 public static int rate(Fluid f){
  if(f==LiquidExperience.SOURCE.get()||f==LiquidExperience.FLOWING.get())return LiquidExperience.MB_PER_XP;
  return CACHE.computeIfAbsent(f,ExperienceFluidRates::resolve);
 }
 private static int resolve(Fluid f){
  var id=BuiltInRegistries.FLUID.getKey(f);if(id==null)return 0;
  Properties p=config();String exact=p.getProperty(id.toString());
  String name=id.getPath().toLowerCase(Locale.ROOT);
  boolean experience=name.matches(".*(?:^|[_/.-])(?:experience|xp|exp|essence_of_knowledge)(?:$|[_/.-]).*")
       ||name.contains("experience")||name.equals("essence_of_knowledge");
  if(!experience)for(var tag:TAGS)if(f.defaultFluidState().is(tag)){experience=true;break;}
  if(exact==null&&!experience)return 0;
  try{return Math.clamp(Integer.parseInt(exact==null?p.getProperty("default_mB_per_xp","20"):exact),0,64000);}
  catch(NumberFormatException e){return 0;}
 }
}
''')
add("fluidcell/FluidCellItem.java",r'''package dev.obsidiannetwork.fluidcell;
import dev.obsidiannetwork.experience.ExperienceCellItem;
import java.util.*;
import java.util.function.Consumer;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.RegistryOps;
import net.minecraft.world.item.*;
import net.minecraft.world.item.component.*;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.transfer.fluid.FluidResource;
/** Physical multi-fluid cell, with exact component-aware FluidStack codec.
 * Invalid or missing registry data is preserved, never replaced by empty data. */
public final class FluidCellItem extends Item {
 public static final int MAX_TYPES=128;
 private static final String CONTENTS="xsx_fluid_contents",USED="xsx_fluid_used",TYPES="xsx_fluid_types";
 private final int capacity;
 public FluidCellItem(Properties p,int capacity){super(p);this.capacity=capacity;}
 public int capacity(){return capacity;}
 public static boolean validSpecial(ItemStack s){
  return ExperienceCellItem.valid(s)||(s.getItem() instanceof FluidCellItem&&s.getCount()==1);
 }
 private static CompoundTag tag(ItemStack stack){
  var d=stack.get(DataComponents.CUSTOM_DATA);return d==null?new CompoundTag():d.copyTag();
 }
 public static LinkedHashMap<FluidResource,Integer> read(ItemStack s,HolderLookup.Provider registries){
  if(!(s.getItem() instanceof FluidCellItem cell)||s.getCount()!=1)throw new IllegalArgumentException("not a Fluid Cell");
  var data=tag(s);var out=new LinkedHashMap<FluidResource,Integer>();
  if(!data.contains(CONTENTS))return out;
  var encoded=data.get(CONTENTS);
  if(!(encoded instanceof ListTag list)||list.size()>MAX_TYPES)throw new IllegalArgumentException("invalid fluid cell data");
  var decoded=FluidStack.CODEC.listOf().parse(RegistryOps.create(NbtOps.INSTANCE,registries),encoded).getOrThrow();
  long total=0;
  for(FluidStack stack:decoded){
   if(stack.isEmpty()||stack.getAmount()<=0||out.putIfAbsent(FluidResource.of(stack),stack.getAmount())!=null)
    throw new IllegalArgumentException("invalid fluid cell entry");
   total+=stack.getAmount();
  }
  if(total>cell.capacity)throw new IllegalArgumentException("fluid capacity exceeded");
  return out;
 }
 public static ItemStack write(ItemStack s,Map<FluidResource,Integer> entries,HolderLookup.Provider registries){
  if(!(s.getItem() instanceof FluidCellItem cell)||entries.size()>MAX_TYPES)throw new IllegalArgumentException("invalid fluid cell");
  var list=new ArrayList<FluidStack>();long used=0;
  for(var e:entries.entrySet()){
   if(e.getValue()<=0||e.getKey().isEmpty())throw new IllegalArgumentException("invalid fluid amount");
   list.add(e.getKey().toStack(e.getValue()));used+=e.getValue();
  }
  if(used>cell.capacity)throw new IllegalArgumentException("fluid capacity exceeded");
  ItemStack updated=s.copyWithCount(1);var data=tag(updated);
  data.put(CONTENTS,FluidStack.CODEC.listOf().encodeStart(RegistryOps.create(NbtOps.INSTANCE,registries),list).getOrThrow());
  data.putLong(USED,used);data.putInt(TYPES,entries.size());
  updated.set(DataComponents.CUSTOM_DATA,CustomData.of(data));return updated;
 }
 public static int used(Map<FluidResource,Integer> entries){int n=0;for(int value:entries.values())n+=value;return n;}
 @Override public void appendHoverText(ItemStack s,TooltipContext c,TooltipDisplay display,Consumer<Component> text,TooltipFlag flag){
  var data=tag(s);long used=data.getLongOr(USED,0);
  text.accept(Component.literal(String.format(Locale.ROOT,"Stored: %,d / %,d mB",used,capacity)));
  text.accept(Component.literal(String.format(Locale.ROOT,"Fluid types: %d / %d",data.getIntOr(TYPES,0),MAX_TYPES)));
  text.accept(Component.literal(String.format(Locale.ROOT,"Used: %.2f%%",100.0*used/capacity)));
 }
}
''')
add("fluidcell/FluidCellNetwork.java",r'''package dev.obsidiannetwork.fluidcell;
import dev.obsidiannetwork.blockentity.*;
import dev.obsidiannetwork.core.*;
import dev.obsidiannetwork.experience.ExperienceCellItem;
import dev.obsidiannetwork.network.WorldTopologyBridge;
import java.util.*;
import java.util.function.Predicate;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.fluids.FluidStack;
import net.neoforged.neoforge.transfer.ResourceHandler;
import net.neoforged.neoforge.transfer.fluid.FluidResource;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.transaction.*;
/** One native root transaction for each complete transfer. A failed transfer
 * rolls back both fluid endpoints and physical cell stacks. No background ticker. */
@net.neoforged.fml.common.EventBusSubscriber(modid="obsidiannetwork")
public final class FluidCellNetwork {
 private FluidCellNetwork(){}
 private record Slot(StorageDriveBlockEntity drive,int slot){}
 private static final class Cache {
  long tick=Long.MIN_VALUE;
  final IdentityHashMap<NetworkRuntime,List<Slot>> networks=new IdentityHashMap<>();
 }
 private static final Map<ServerLevel,Cache> CACHE=new WeakHashMap<>();
 @net.neoforged.bus.api.SubscribeEvent public static void stopped(net.neoforged.neoforge.event.server.ServerStoppedEvent e){CACHE.clear();}
 @net.neoforged.bus.api.SubscribeEvent public static void unload(net.neoforged.neoforge.event.level.LevelEvent.Unload e){if(e.getLevel() instanceof ServerLevel w)CACHE.remove(w);}
 private static List<Slot> slots(ServerLevel world,NetworkRuntime rt){
  if(rt==null||!rt.powered())return List.of();
  Cache c=CACHE.computeIfAbsent(world,k->new Cache());long tick=world.getGameTime();
  if(c.tick!=tick){c.tick=tick;c.networks.clear();}
  return c.networks.computeIfAbsent(rt,key->{
   var slots=new ArrayList<Slot>();
   for(var drive:WorldTopologyBridge.xsxCellTerminalDrives(world,rt)){
    var shells=drive.xsxExperienceShells();
    for(int i=0;i<shells.size();i++){
     var item=shells.get(i).getItem();
     if(item instanceof FluidCellItem||item instanceof ExperienceCellItem)slots.add(new Slot(drive,i));
    }
   }
   return List.copyOf(slots);
  });
 }
 private static ItemStack live(ServerLevel w,NetworkRuntime rt,Slot s){
  if(s.drive.isRemoved()||!w.hasChunkAt(s.drive.getBlockPos())||
     WorldTopologyBridge.runtimeForDrive(w,s.drive.getBlockPos())!=rt)return ItemStack.EMPTY;
  return s.drive.cellStack(s.slot);
 }
 private static boolean update(Slot s,ItemStack old,ItemStack next,TransactionContext tx){
  var inv=s.drive.cellInventory();
  if(!ItemStack.matches(old,s.drive.cellStack(s.slot)))return false;
  // Same root as external fluid, tank and cell changes.
  return inv.extract(s.slot,ItemResource.of(old),1,tx)==1&&inv.insert(s.slot,ItemResource.of(next),1,tx)==1;
 }
 private static int xpMove(ServerLevel w,NetworkRuntime rt,FluidResource r,int amount,boolean insert,TransactionContext tx){
  int rate=ExperienceFluidRates.rate(r.value());if(rate<=0)return 0;
  long request=amount/rate,remaining=request;if(remaining==0)return 0;
  for(Slot slot:slots(w,rt)){
   if(remaining==0)break;
   ItemStack s=live(w,rt,slot);if(!ExperienceCellItem.valid(s))continue;
   long old=ExperienceCellItem.points(s);
   long n=Math.min(remaining,insert?ExperienceCellItem.CAPACITY-old:old);
   if(n<=0)continue;
   if(!update(slot,s,ExperienceCellItem.withPoints(s,old+(insert?n:-n)),tx))
    throw new IllegalStateException("XP cell transaction rejected");
   remaining-=n;
  }
  return (int)((request-remaining)*rate);
 }
 public static int insert(ServerLevel w,NetworkRuntime rt,List<NetworkTankBlockEntity> tanks,FluidResource fluid,int amount,TransactionContext tx){
  if(amount<=0||fluid.isEmpty())return 0;
  if(ExperienceFluidRates.rate(fluid.value())>0)return xpMove(w,rt,fluid,amount,true,tx);
  int remaining=amount;
  // The existing tanks have priority. Full tanks are skipped; overflow goes to cells.
  for(var tank:tanks){
   if(remaining==0)break;
   if(!tank.isRemoved())remaining-=tank.tank().insert(fluid,remaining,tx);
  }
  if(remaining==0)return amount;
  for(Slot slot:slots(w,rt)){
   if(remaining==0)break;
   ItemStack s=live(w,rt,slot);if(!(s.getItem() instanceof FluidCellItem cell))continue;
   LinkedHashMap<FluidResource,Integer> data;
   try{data=FluidCellItem.read(s,w.registryAccess());}catch(RuntimeException invalid){continue;}
   if(!data.containsKey(fluid)&&data.size()>=FluidCellItem.MAX_TYPES)continue;
   int n=Math.min(remaining,cell.capacity()-FluidCellItem.used(data));if(n<=0)continue;
   data.merge(fluid,n,Integer::sum);
   if(!update(slot,s,FluidCellItem.write(s,data,w.registryAccess()),tx))throw new IllegalStateException("fluid cell transaction rejected");
   remaining-=n;
  }
  return amount-remaining;
 }
 public static int extract(ServerLevel w,NetworkRuntime rt,List<NetworkTankBlockEntity> tanks,FluidResource fluid,int amount,TransactionContext tx){
  if(amount<=0||fluid.isEmpty())return 0;
  if(fluid.value()==LiquidExperience.SOURCE.get())return xpMove(w,rt,fluid,amount,false,tx);
  int remaining=amount;
  for(var tank:tanks){
   if(remaining==0)break;
   if(!tank.isRemoved())remaining-=tank.tank().extract(fluid,remaining,tx);
  }
  for(Slot slot:slots(w,rt)){
   if(remaining==0)break;
   ItemStack s=live(w,rt,slot);if(!(s.getItem() instanceof FluidCellItem))continue;
   LinkedHashMap<FluidResource,Integer> data;
   try{data=FluidCellItem.read(s,w.registryAccess());}catch(RuntimeException invalid){continue;}
   int old=data.getOrDefault(fluid,0),n=Math.min(remaining,old);if(n<=0)continue;
   if(old==n)data.remove(fluid);else data.put(fluid,old-n);
   if(!update(slot,s,FluidCellItem.write(s,data,w.registryAccess()),tx))throw new IllegalStateException("fluid cell transaction rejected");
   remaining-=n;
  }
  return amount-remaining;
 }
 /** Stable resource order: tanks first, then stored cell types, then native XP. */
 public static LinkedHashSet<FluidResource> resources(ServerLevel w,NetworkRuntime rt,List<NetworkTankBlockEntity> tanks){
  var out=new LinkedHashSet<FluidResource>();
  for(var tank:tanks)if(!tank.isRemoved())for(int i=0;i<tank.tank().size();i++){
   FluidResource r=tank.tank().getResource(i);if(!r.isEmpty()&&tank.tank().getAmountAsLong(i)>0)out.add(r);
  }
  for(Slot slot:slots(w,rt)){
   ItemStack s=live(w,rt,slot);
   if(ExperienceCellItem.valid(s)&&ExperienceCellItem.points(s)>0)out.add(FluidResource.of(LiquidExperience.SOURCE.get()));
   else if(s.getItem() instanceof FluidCellItem)try{out.addAll(FluidCellItem.read(s,w.registryAccess()).keySet());}catch(RuntimeException invalid){}
  }
  return out;
 }
 // Probe with a transaction that closes without commit. Actual extraction and
 // insertion are in the same root; never drain on a failed destination.
 public static boolean transfer(ServerLevel w,NetworkRuntime rt,List<NetworkTankBlockEntity> tanks,
  ResourceHandler<FluidResource> external,boolean importing,int limit,Predicate<FluidStack> filter){
  if(importing){
   for(int i=0;i<external.size();i++){
    FluidResource fluid=external.getResource(i);if(fluid.isEmpty()||!filter.test(fluid.toStack(1)))continue;
    int available=(int)Math.min(limit,external.getAmountAsLong(i));
    int rate=ExperienceFluidRates.rate(fluid.value());if(rate>0)available=available/rate*rate;
    if(available<=0)continue;
    try(var tx=Transaction.openRoot()){
     int drained=external.extract(i,fluid,available,tx);
     if(rate>0&&drained%rate!=0)continue;
     if(drained>0&&insert(w,rt,tanks,fluid,drained,tx)==drained){tx.commit();return true;}
    }
    // Find the partial amount that fits. Probe never commits.
    int accepted;
    try(var probe=Transaction.openRoot()){accepted=insert(w,rt,tanks,fluid,available,probe);}
    if(accepted<=0)continue;
    try(var tx=Transaction.openRoot()){
     int drained=external.extract(i,fluid,accepted,tx);
     if(drained==accepted&&insert(w,rt,tanks,fluid,drained,tx)==drained){tx.commit();return true;}
    }
   }
  }else{
   for(FluidResource fluid:resources(w,rt,tanks)){
    if(!filter.test(fluid.toStack(1)))continue;
    int free;
    try(var probe=Transaction.openRoot()){free=external.insert(fluid,limit,probe);}
    if(fluid.value()==LiquidExperience.SOURCE.get())free=free/LiquidExperience.MB_PER_XP*LiquidExperience.MB_PER_XP;
    if(free<=0)continue;
    try(var tx=Transaction.openRoot()){
     int drained=extract(w,rt,tanks,fluid,free,tx);
     if(drained>0&&external.insert(fluid,drained,tx)==drained){tx.commit();return true;}
    }
   }
  }
  return false;
 }
}
''')
# Replace only the legacy tank-only port work, retaining configuration, GUI,
# redstone/enable and speed/stack upgrade cadence. Do not scan unloaded chunks.
def ports(s):
 s=replace_method(s,r"private void run\(\)\s*\{",r'''{
      if(!(this.level instanceof net.minecraft.server.level.ServerLevel world)||world.getGameTime()<xsxFluidRetry)return;
      var preferred=this.getBlockState().getValue(dev.obsidiannetwork.block.FluidPortBlock.NETWORK_FACING);
      net.minecraft.core.Direction networkFace=null;
      // Honor the configured network side first, then legacy fallback.
      var faces=new net.minecraft.core.Direction[]{preferred,net.minecraft.core.Direction.DOWN,net.minecraft.core.Direction.UP,net.minecraft.core.Direction.NORTH,net.minecraft.core.Direction.SOUTH,net.minecraft.core.Direction.WEST,net.minecraft.core.Direction.EAST};
      for(var face:faces){
         var adjacent=this.worldPosition.relative(face);
         if(!world.hasChunkAt(adjacent)||!dev.obsidiannetwork.network.NetworkSignalRelayBridge.networkWire(world,adjacent))continue;
         var state=world.getBlockState(adjacent);
         if(state.is(dev.obsidiannetwork.ObsidianNetwork.NETWORK_CABLE.get())&&dev.obsidiannetwork.block.ThinNetworkCableBlock.isCut(state,face.getOpposite()))continue;
         networkFace=face;break;
      }
      if(networkFace==null){xsxFluidRetry=world.getGameTime()+20;return;}
      var cable=this.worldPosition.relative(networkFace);
      var rt=dev.obsidiannetwork.network.WorldTopologyBridge.runtimeForAccessory(world,cable);
      var tanks=dev.obsidiannetwork.core.NetworkTankAccess.tanksFromPortCable(world,this.worldPosition,networkFace);
      if(tanks.isEmpty()&&(rt==null||!rt.powered())){xsxFluidRetry=world.getGameTime()+20;return;}
      for(var face:net.minecraft.core.Direction.values()){
         if(face==networkFace)continue;
         var pos=this.worldPosition.relative(face);
         if(!world.hasChunkAt(pos))continue;
         if(world.getBlockEntity(pos) instanceof dev.obsidiannetwork.blockentity.NetworkTankBlockEntity tank&&tanks.contains(tank))continue;
         var external=world.getCapability(net.neoforged.neoforge.capabilities.Capabilities.Fluid.BLOCK,pos,face.getOpposite());
         if(external==null)continue;
         try{
            if(dev.obsidiannetwork.fluidcell.FluidCellNetwork.transfer(world,rt,tanks,external,this.importer,this.configuredAmount(),this::accepts))return;
         }catch(RuntimeException failed){xsxFluidRetry=world.getGameTime()+100;return;}
      }
      xsxFluidRetry=world.getGameTime()+20;
   }''')
 s,n=re.subn(r"(?m)^([ \t]*)private void run\(\)",r"\1private long xsxFluidRetry;\n\1private void run()",s,count=1)
 assert n==1,"fluid retry field"
 return s
edit("blockentity/FluidPortBlockEntity.java",ports)
# Shared c:experience tag, canonical fluid render, bucket sprite and distinct
# cyan/blue cell bodies while preserving the original tier geometry and label.
for tier,capacity in tiers:
 name="fluid_cell_"+tier
 img=Image.open(A/"textures/item"/("storage_cell_"+tier+".png")).convert("RGBA")
 import colorsys
 for y in range(img.height):
  for x in range(img.width):
   r,g,b,a=img.getpixel((x,y));h,s,v=colorsys.rgb_to_hsv(r/255,g/255,b/255)
   if a and s>.22 and v>.2:
    rr,gg,bb=colorsys.hsv_to_rgb(.54,min(1,s*.85+.15),v)
    img.putpixel((x,y),(round(rr*255),round(gg*255),round(bb*255),a))
 # Keep capacity lettering; put a small liquid droplet in the lower body.
 d=ImageDraw.Draw(img);w,h=img.size;cx=w//2;cy=round(h*.70);u=max(1,w//32)
 d.polygon([(cx,cy-4*u),(cx-3*u,cy),(cx-3*u,cy+2*u),(cx,cy+4*u),(cx+3*u,cy+2*u),(cx+3*u,cy)],fill="#32c6f0",outline="#bbfaff")
 img.save(A/"textures/item"/(name+".png"))
 put(A/"models/item"/(name+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+name}})
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
 # Distinct survival recipe: convert a same-tier empty crafted storage-cell
 # component plus copper/iron hardware; no recipe can consume a filled cell.
 # Instead use vanilla materials and the lower fluid tier, avoiding NBT loss.
 idx=[t for t,_ in tiers].index(tier)
 if idx==0:
  recipe={"type":"minecraft:crafting_shaped","pattern":["IGI","CRC","IGI"],"key":{"I":"minecraft:iron_ingot","G":"minecraft:glass","C":"minecraft:copper_ingot","R":"minecraft:redstone"}}
 else:
  material="minecraft:diamond" if idx<5 else "minecraft:diamond_block" if idx<8 else "minecraft:netherite_block"
  recipe={"type":"minecraft:crafting_shaped","pattern":["MGM","RDR","MGM"],"key":{"M":material,"G":"minecraft:glass","R":"minecraft:redstone_block","D":"minecraft:"+("gold_block" if idx%2==0 else "iron_block")}}
  # Use unique combinations instead of overlapping shaped recipes.
  recipe["key"]["D"]=["minecraft:iron_block","minecraft:gold_block","minecraft:emerald_block","minecraft:lapis_block","minecraft:amethyst_block","minecraft:quartz_block","minecraft:obsidian","minecraft:nether_star"][idx-1]
 recipe["result"]={"id":"obsidiannetwork:"+name,"count":1};put(D/"recipe"/(name+".json"),recipe)
for suffix in ("still","flowing"):
 img=Image.open(A/"textures/block"/("nutripaste_"+suffix+".png")).convert("RGBA")
 for y in range(img.height):
  for x in range(img.width):
   r,g,b,a=img.getpixel((x,y));v=max(r,g,b)/255
   rr,gg,bb=colorsys.hsv_to_rgb(.27,.73,max(.30,min(1,v*1.25)))
   img.putpixel((x,y),(round(rr*255),round(gg*255),round(bb*255),a))
 img.save(A/"textures/block"/("liquid_experience_"+suffix+".png"))
img=Image.open(A/"textures/item/nutripaste_bucket_liquid.png").convert("RGBA")
for y in range(img.height):
 for x in range(img.width):
  r,g,b,a=img.getpixel((x,y));v=max(r,g,b)/255
  rr,gg,bb=colorsys.hsv_to_rgb(.27,.78,max(.3,v))
  img.putpixel((x,y),(round(rr*255),round(gg*255),round(bb*255),a))
img.save(A/"textures/item/liquid_experience_bucket_liquid.png")
put(A/"models/item/liquid_experience_bucket.json",{"parent":"minecraft:item/generated","textures":{"layer0":"minecraft:item/bucket","layer1":"obsidiannetwork:item/liquid_experience_bucket_liquid"}})
put(A/"items/liquid_experience_bucket.json",{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/liquid_experience_bucket"}})
put(A/"models/block/liquid_experience.json",{"textures":{"particle":"obsidiannetwork:block/liquid_experience_still"}})
put(A/"blockstates/liquid_experience.json",{"variants":{"":{"model":"obsidiannetwork:block/liquid_experience"}}})
for tag in ("experience","xp"):
 p=R/"data/c/tags/fluid"/(tag+".json");v=read(p) if p.exists() else {"replace":False,"values":[]}
 for id in ("obsidiannetwork:liquid_experience","obsidiannetwork:flowing_liquid_experience"):
  if id not in v["values"]:v["values"].append(id)
 put(p,v)
for loc in ("en_us","de_de"):
 p=A/"lang"/(loc+".json");v=read(p)
 for tier,_ in tiers:v["item.obsidiannetwork.fluid_cell_"+tier]=tier.upper()+" Fluid Cell"
 v["fluid.obsidiannetwork.liquid_experience"]="Liquid Experience"
 v["block.obsidiannetwork.liquid_experience"]="Liquid Experience"
 v["item.obsidiannetwork.liquid_experience_bucket"]="Liquid Experience Bucket";put(p,v)
# Real native Drive regression: mixed water and lava payload retained across
# insertion, transaction rollback, serialization and extraction. Existing
# XP and non-cell admission tests still run unchanged.
p=J/"build103/Build103GameTests.java";s=p.read_text("utf8")
a='System.out.println("V179_DRIVE_ONLY_CELLS_ADMISSION_NO_READ_ERASURE_PASS");'
s=one(s,a,a+r'''
                     {
                        var fluidCell=new net.minecraft.world.item.ItemStack(dev.obsidiannetwork.ObsidianNetwork.V179_FLUID_CELL_4K.get());
                        var water=net.neoforged.neoforge.transfer.fluid.FluidResource.of(net.minecraft.world.level.material.Fluids.WATER);
                        var lava=net.neoforged.neoforge.transfer.fluid.FluidResource.of(net.minecraft.world.level.material.Fluids.LAVA);
                        var data=new java.util.LinkedHashMap<net.neoforged.neoforge.transfer.fluid.FluidResource,Integer>();
                        data.put(water,1500);data.put(lava,500);
                        fluidCell=dev.obsidiannetwork.fluidcell.FluidCellItem.write(fluidCell,data,level.registryAccess());
                        backing.setItem(15,fluidCell);
                        if(!net.minecraft.world.item.ItemStack.matches(backing.getItem(15),fluidCell)||first.drive().cell(15)!=null)
                           throw new IllegalStateException("Fluid Cell not retained as physical slot");
                        first.saveWithoutMetadata(level.registryAccess());
                        var extractedFluid=backing.removeItemNoUpdate(15);
                        if(!dev.obsidiannetwork.fluidcell.FluidCellItem.read(extractedFluid,level.registryAccess()).equals(data)||!backing.getItem(15).isEmpty())
                           throw new IllegalStateException("Fluid Cell mixed fluid payload lost");
                        System.out.println("V179_FLUID_CELL_REAL_DRIVE_MULTIFLUID_ROUNDTRIP_PASS");
                     }
''')
a='if(attached!=50)throw new IllegalStateException("Expected 50 real drives, got "+attached);'
s=one(s,a,a+r'''
                  {
                     var drive17=(dev.obsidiannetwork.blockentity.StorageDriveBlockEntity)level.getBlockEntity(h.absolutePos(new BlockPos(2,2,1)));
                     var backing17=dev.obsidiannetwork.menu.DriveMenu.xsxCellTerminalBacking(drive17);
                     var restore17=backing17.removeItemNoUpdate(15);
                     backing17.setItem(15,new net.minecraft.world.item.ItemStack(dev.obsidiannetwork.ObsidianNetwork.V179_FLUID_CELL_1K.get()));
                     rt.energy().load(rt.energy().capacity());rt.tick();
                     if(!rt.powered())throw new IllegalStateException("Fluid test runtime not powered");
                     var water17=net.neoforged.neoforge.transfer.fluid.FluidResource.of(net.minecraft.world.level.material.Fluids.WATER);
                     var xp17=net.neoforged.neoforge.transfer.fluid.FluidResource.of(dev.obsidiannetwork.fluidcell.LiquidExperience.SOURCE.get());
                     var src17=new net.neoforged.neoforge.transfer.fluid.FluidStacksResourceHandler(1,10000){};
                     var dst17=new net.neoforged.neoforge.transfer.fluid.FluidStacksResourceHandler(1,10000){};
                     var tank17=new dev.obsidiannetwork.blockentity.NetworkTankBlockEntity(drive17.getBlockPos(),dev.obsidiannetwork.ObsidianNetwork.NETWORK_TANK_64K.get().defaultBlockState());
                     try(var tx=net.neoforged.neoforge.transfer.transaction.Transaction.openRoot()){
                        if(src17.insert(water17,2000,tx)!=2000||tank17.tank().insert(water17,63500,tx)!=63500)throw new IllegalStateException("fluid fixture");
                        tx.commit();
                     }
                     if(!dev.obsidiannetwork.fluidcell.FluidCellNetwork.transfer(level,rt,java.util.List.of(tank17),src17,true,1000,f->true))
                        throw new IllegalStateException("tank first transfer failed");
                     if(tank17.tank().getAmountAsLong(0)!=64000||src17.getAmountAsLong(0)!=1000||
                        dev.obsidiannetwork.fluidcell.FluidCellItem.read(backing17.getItem(15),level.registryAccess()).getOrDefault(water17,0)!=500)
                        throw new IllegalStateException("tank priority or overflow conservation failed");
                     if(!dev.obsidiannetwork.fluidcell.FluidCellNetwork.transfer(level,rt,java.util.List.of(),src17,true,1000,f->true)||
                        src17.getAmountAsLong(0)!=500)
                        throw new IllegalStateException("no-tank partial import conservation failed");
                     if(dev.obsidiannetwork.fluidcell.FluidCellNetwork.transfer(level,rt,java.util.List.of(),src17,true,1000,f->true)||
                        src17.getAmountAsLong(0)!=500)
                        throw new IllegalStateException("full cell drained source");
                     if(!dev.obsidiannetwork.fluidcell.FluidCellNetwork.transfer(level,rt,java.util.List.of(),dst17,false,1000,f->true)||
                        dst17.getAmountAsLong(0)!=1000||!dev.obsidiannetwork.fluidcell.FluidCellItem.read(backing17.getItem(15),level.registryAccess()).isEmpty())
                        throw new IllegalStateException("no-tank export conservation failed");
                     backing17.removeItemNoUpdate(15);
                     backing17.setItem(15,new net.minecraft.world.item.ItemStack(dev.obsidiannetwork.ObsidianNetwork.V179_EXPERIENCE_CELL.get()));
                     try(var tx=net.neoforged.neoforge.transfer.transaction.Transaction.openRoot()){
                        if(src17.extract(water17,500,tx)!=500||src17.insert(xp17,1010,tx)!=1010)throw new IllegalStateException("XP fluid fixture");
                        tx.commit();
                     }
                     if(!dev.obsidiannetwork.fluidcell.FluidCellNetwork.transfer(level,rt,java.util.List.of(tank17),src17,true,1010,f->true)||
                        src17.getAmountAsLong(0)!=10||dev.obsidiannetwork.experience.ExperienceCellItem.points(backing17.getItem(15))!=50)
                        throw new IllegalStateException("XP conversion must keep remainder and use XP cell");
                     try(var tx=net.neoforged.neoforge.transfer.transaction.Transaction.openRoot()){dst17.extract(water17,1000,tx);tx.commit();}
                     if(!dev.obsidiannetwork.fluidcell.FluidCellNetwork.transfer(level,rt,java.util.List.of(),dst17,false,1000,f->true)||
                        dst17.getAmountAsLong(0)!=1000||!dst17.getResource(0).equals(xp17)||dev.obsidiannetwork.experience.ExperienceCellItem.points(backing17.getItem(15))!=0)
                        throw new IllegalStateException("XP export conservation failed");
                     backing17.removeItemNoUpdate(15);backing17.setItem(15,restore17);
                     if(drive17.occupiedSlots()!=16)throw new IllegalStateException("fluid fixture did not restore drive");
                     System.out.println("V179_FLUID_REAL_NETWORK_TANK_PRIORITY_NO_TANK_FULL_XP_CONSERVATION_PASS");
                  }
''')
p.write_text(s,"utf8")
print("V179_FLUID_CELLS_NINE_TIERS_NATIVE_XP_BUCKET_TANK_FIRST_ATOMIC_PORTS_PASS")
