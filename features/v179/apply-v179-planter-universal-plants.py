#!/usr/bin/env python3
"""1.7.9: generic virtual plant cultivation; native loot and bounded compatibility."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
p=J/"blockentity/NetworkPlanterModCrops.java"
s=p.read_text("utf8")
def change(old,new):
 global s
 assert s.count(old)==1,("V179_PLANTER_DRIFT",old[:150],s.count(old))
 s=s.replace(old,new,1)
change("public static boolean accepts(ItemStack seed){",'''private static TagKey<Block> plantTag(String namespace,String path){
  return TagKey.create(Registries.BLOCK,Identifier.fromNamespaceAndPath(namespace,path));
 }
 private static final List<TagKey<Block>> PLANT_TAGS=List.of(
  plantTag("minecraft","flowers"),plantTag("minecraft","saplings"),
  plantTag("minecraft","small_flowers"),plantTag("minecraft","tall_flowers"),
  plantTag("c","plants"),plantTag("c","flowers"),plantTag("c","mushrooms"),
  plantTag("c","grasses"),plantTag("c","saplings"),plantTag("obsidiannetwork","planter/plants"));
 private static final TagKey<Block> SAPLINGS=plantTag("minecraft","saplings"),
  LOGS=plantTag("minecraft","logs"),LEAVES=plantTag("minecraft","leaves");
 private static final java.util.Set<String> VANILLA_PLANTS=java.util.Set.of(
  "brown_mushroom","red_mushroom","short_grass","tall_grass","fern","large_fern",
  "dead_bush","short_dry_grass","tall_dry_grass","bush","firefly_bush","leaf_litter",
  "vine","weeping_vines","twisting_vines","glow_lichen","hanging_roots","spore_blossom",
  "lily_pad","kelp","seagrass","sea_pickle","big_dripleaf","small_dripleaf",
  "pink_petals","wildflowers","cactus_flower","torchflower","pitcher_plant",
  "moss_carpet","pale_moss_carpet","pale_hanging_moss","eyeblossom","open_eyeblossom","closed_eyeblossom",
  "moss_block","pale_moss_block");
 private static Block genericPlant(ItemStack seed){
  if(seed.isEmpty()||NetworkPlanterBlock.Plant.valid(seed)||
     !(seed.getItem() instanceof BlockItem bi))return null;
  Block plant=bi.getBlock();
  BlockState base=plant.defaultBlockState();
  if(base.hasBlockEntity())return null;
  var id=BuiltInRegistries.BLOCK.getKey(plant);
  if(id!=null&&"minecraft".equals(id.getNamespace())&&VANILLA_PLANTS.contains(id.getPath()))return plant;
  for(var tag:PLANT_TAGS)if(base.is(tag))return plant;
  // Bonemealable vegetation with no solid collision; don't replicate
  // arbitrary full blocks (grass blocks, nylium, etc.) as seed items.
  if(plant instanceof net.minecraft.world.level.block.BonemealableBlock){
   try{
    if(base.getCollisionShape(net.minecraft.world.level.EmptyBlockGetter.INSTANCE,BlockPos.ZERO).isEmpty())
     return plant;
   }catch(RuntimeException unsupported){return null;}
  }
  return null;
 }
 private static Block resolved(ItemStack seed){
  Block plant=crop(seed);
  if(plant==null)plant=taggedCrop(seed);
  if(plant==null)plant=genericPlant(seed);
  return plant;
 }
 private static boolean sapling(Block plant){
  return plant instanceof net.minecraft.world.level.block.SaplingBlock||
      plant.defaultBlockState().is(SAPLINGS);
 }
 private static Block treePart(Block plant,boolean log){
  if(plant==null||!sapling(plant))return null;
  var id=BuiltInRegistries.BLOCK.getKey(plant);
  if(id==null)return null;
  String name=id.getPath();
  String stem=name.endsWith("_sapling")?name.substring(0,name.length()-8):
              name.endsWith("_propagule")?name.substring(0,name.length()-10):name;
  for(String suffix:log?new String[]{"_log","_stem","_trunk"}:new String[]{"_leaves","_foliage","_wart_block"}){
   Block b=BuiltInRegistries.BLOCK.getOptional(Identifier.fromNamespaceAndPath(id.getNamespace(),stem+suffix)).orElse(null);
   if(b!=null&&b.defaultBlockState().is(log?LOGS:LEAVES)&&b.asItem()!=net.minecraft.world.item.Items.AIR)return b;
  }
  return null;
 }
 public static BlockState treeModel(ItemStack seed,boolean log){
  Block b=treePart(resolved(seed),log);
  return b==null?net.minecraft.world.level.block.Blocks.AIR.defaultBlockState():b.defaultBlockState();
 }
 // Native survival check against a tiny immutable virtual pot, never against
 // the actual world. Unsupported custom world-dependent rules fail closed.
 private static boolean survives(Block plant,ItemStack soil){
  var blocks=net.minecraft.world.level.block.Blocks.AIR;
  BlockState air=blocks.defaultBlockState();
  boolean aquatic=soil.is(net.minecraft.world.item.Items.WATER_BUCKET);
  BlockState water=net.minecraft.world.level.block.Blocks.WATER.defaultBlockState();
  BlockState substrate=aquatic?net.minecraft.world.level.block.Blocks.SAND.defaultBlockState():
       soil.getItem() instanceof BlockItem bi?bi.getBlock().defaultBlockState():air;
  if(substrate.isAir())return false;
  BlockPos origin=new BlockPos(0,1,0),below=origin.below();
  BlockState planted=plant.defaultBlockState();
  try{
   var view=(net.minecraft.world.level.LevelReader)java.lang.reflect.Proxy.newProxyInstance(
      net.minecraft.world.level.LevelReader.class.getClassLoader(),
      new Class<?>[]{net.minecraft.world.level.LevelReader.class},(proxy,method,args)->{
       String name=method.getName();
       if(name.equals("getBlockState")||name.equals("getFluidState")||name.equals("isEmptyBlock")||name.equals("isWaterAt")){
        BlockPos q=(BlockPos)args[0];
        BlockState state=q.equals(below)?substrate:q.equals(origin)?planted:aquatic?water:air;
        return switch(name){
         case "getBlockState"->state;
         case "getFluidState"->state.getFluidState();
         case "isEmptyBlock"->state.isAir();
         default->state.getFluidState().is(net.minecraft.tags.FluidTags.WATER);
        };
       }
       return switch(name){
        case "getBlockEntity"->null;
        case "getRawBrightness","getMaxLocalRawBrightness","getBrightness"->9;
        case "getMinY","getMinSectionY","getSeaLevel"->0;
        case "getHeight","getMaxY"->256;
        case "isOutsideBuildHeight","isClientSide"->false;
        case "hasChunk","hasChunkAt","hasChunksAt","isLoaded","canSeeSky"->true;
        default->throw new UnsupportedOperationException(name);
       };
      });
   return planted.canSurvive(view,origin);
  }catch(RuntimeException unsupported){return false;}
 }
 public static boolean accepts(ItemStack seed){''')
change("return crop(seed)!=null||taggedCrop(seed)!=null;","return resolved(seed)!=null;")
change("if(!accepts(seed)||soil.isEmpty())return false;",
       '''if(soil.isEmpty())return false;
  Block plant=resolved(seed);
  if(plant==null)return false;
  if(crop(seed)==null&&taggedCrop(seed)==null)return survives(plant,soil);''')
a=s.index(" public static boolean acceptsSoil(ItemStack soil){")
b=s.index(" public static BlockState growthState",a)
s=s[:a]+''' public static boolean acceptsLegacySoil(ItemStack soil){
  return !soil.isEmpty()&&soil.getItem() instanceof BlockItem bi&&
    (bi.getBlock() instanceof FarmlandBlock||bi.getBlock().defaultBlockState().is(COMMON_FARMLANDS));
 }
 private static final List<TagKey<Block>> SOIL_TAGS=List.of(
  plantTag("minecraft","dirt"),plantTag("minecraft","sand"),
  plantTag("minecraft","nylium"),plantTag("c","farmlands"),
  plantTag("c","dirts"),plantTag("c","sands"),plantTag("c","gravels"),
  plantTag("obsidiannetwork","planter/soils"));
 public static boolean acceptsSoil(ItemStack soil){
  if(soil.isEmpty())return false;
  if(soil.is(net.minecraft.world.item.Items.WATER_BUCKET))return true;
  if(!(soil.getItem() instanceof BlockItem bi))return false;
  BlockState state=bi.getBlock().defaultBlockState();
  if(acceptsLegacySoil(soil))return true;
  var id=BuiltInRegistries.BLOCK.getKey(bi.getBlock());
  if(id!=null&&"minecraft".equals(id.getNamespace())&&
     java.util.Set.of("mycelium","soul_sand","soul_soil","mud","clay","gravel",
        "moss_block","pale_moss_block","farmland").contains(id.getPath()))return true;
  for(var tag:SOIL_TAGS)if(state.is(tag))return true;
  return false;
 }
'''+s[b:]
change("Block tagged=taggedCrop(seed);","Block tagged=resolved(seed);")
change("if(age==null)return net.minecraft.world.level.block.Blocks.AIR.defaultBlockState();\n  int max=age.getPossibleValues().stream().mapToInt(Integer::intValue).max().orElse(0);\n  return tagged.defaultBlockState().setValue(age,Math.max(0,(max*stage+1)/3));",
       '''if(age==null)return tagged.defaultBlockState();
  int max=age.getPossibleValues().stream().mapToInt(Integer::intValue).max().orElse(0);
  int desired=(max*stage+1)/3;
  int actual=age.getPossibleValues().stream().min(java.util.Comparator.comparingInt(v->Math.abs(v-desired))).orElse(0);
  return tagged.defaultBlockState().setValue(age,actual);''')
change("List<ItemStack> rolled=Block.getDrops(mature,world,pos,null);",
       '''Block plant=mature.getBlock();
  Block log=treePart(plant,true),leaves=treePart(plant,false);
  List<ItemStack> rolled;
  if(log!=null){
   // Same virtual-tree yield as existing vanilla trees, but only registered
   // same-species tagged log/leaf blocks, never another mod's guessed output.
   rolled=new ArrayList<>();
   rolled.add(new ItemStack(log.asItem(),1+world.getRandom().nextInt(3)));
   if(leaves!=null&&world.getRandom().nextFloat()<.34F)
    rolled.add(new ItemStack(leaves.asItem(),1+world.getRandom().nextInt(3)));
   if(world.getRandom().nextFloat()<.12F)rolled.add(seed.copyWithCount(1));
  }else{
   // Use real mature loot, including shears-only vegetation. No fallback
   // cloning of arbitrary seeds or blocks when a loot table is absent.
   rolled=genericPlant(seed)!=null?Block.getDrops(mature,world,pos,null,null,new ItemStack(net.minecraft.world.item.Items.SHEARS)):Block.getDrops(mature,world,pos,null);
   if(rolled.isEmpty())rolled=Block.getDrops(mature,world,pos,null);
  }''')
p.write_text(s,"utf8")
p=J/"blockentity/NetworkPlanterBlockEntity.java"
s=p.read_text("utf8")
change("private static boolean soil(ItemStack s){","private static boolean legacySoil(ItemStack s){")
change("||NetworkPlanterModCrops.acceptsSoil(s);","||NetworkPlanterModCrops.acceptsLegacySoil(s);")
change("private static boolean seed(ItemStack s){",
       '''private static boolean soil(ItemStack s){return legacySoil(s)||NetworkPlanterModCrops.acceptsSoil(s);}
 private Item cachedSoil,cachedSeed;
 private long cachedPairEpoch=Long.MIN_VALUE;
 private boolean cachedPair;
 private boolean genericPair(){
  long epoch=level==null?0:level.getGameTime()/200;
  if(cachedSoil!=soil.getItem()||cachedSeed!=seed.getItem()||cachedPairEpoch!=epoch){
   cachedSoil=soil.getItem();cachedSeed=seed.getItem();cachedPairEpoch=epoch;
   cachedPair=NetworkPlanterModCrops.canGrow(soil,seed);
  }
  return cachedPair;
 }
 public boolean hasPlantPair(){return pair();}
 private Item cachedRenderSeed;
 private int cachedRenderPhase=-1;
 private BlockState cachedRenderPlant,cachedRenderLog,cachedRenderLeaves;
 private void resolveRender(int phase){
  if(cachedRenderSeed==seed.getItem()&&cachedRenderPhase==phase)return;
  cachedRenderSeed=seed.getItem();cachedRenderPhase=phase;
  cachedRenderPlant=NetworkPlanterModCrops.growthState(seed,phase);
  cachedRenderLog=NetworkPlanterModCrops.treeModel(seed,true);
  cachedRenderLeaves=NetworkPlanterModCrops.treeModel(seed,false);
 }
 public BlockState genericPlantModel(int phase){resolveRender(phase);return cachedRenderPlant;}
 public BlockState genericTreeModel(int phase,boolean log){resolveRender(phase);return log?cachedRenderLog:cachedRenderLeaves;}
 private static boolean seed(ItemStack s){''')
change("return NetworkPlanterModCrops.canGrow(soil,seed);","return genericPair();")
change("return !soil.is(Blocks.SOUL_SAND.asItem());",
       '''return (legacySoil(soil)&&!soil.is(Blocks.SOUL_SAND.asItem()))||
    (plant==NetworkPlanterBlock.Plant.CACTUS&&soil.getItem() instanceof net.minecraft.world.item.BlockItem bi&&
      bi.getBlock().defaultBlockState().is(net.minecraft.tags.BlockTags.SAND));''')
# Reuse old transactional output. Failed harvest attempts are throttled so
# unsupported special plants or full output never roll loot every tick.
change("java.util.List<ItemStack> batch=NetworkPlanterModCrops.harvest(world,pos,be.seed);",
       '''if(be.stalled&&world.getGameTime()%20L!=0)return;
    java.util.List<ItemStack> batch=NetworkPlanterModCrops.harvest(world,pos,be.seed);''')
# One shared classification for server validation, shift-click and client prediction.
# Soil takes priority for dual-use blocks (e.g. moss), never ordinary seeds.
change("return slot==0?soil(s):slot==1?seed(s):",
       "return acceptsInputSlot(slot,s);\n }\n public static boolean acceptsInputSlot(int slot,ItemStack s){\n  if(s.isEmpty())return false;\n  return slot==0?soil(s):slot==1?!soil(s)&&seed(s):")
p.write_text(s,"utf8")
p=J/"client/NetworkPlanterScreen.java"
s=p.read_text("utf8")
change("return active&&slotId<3;",
       "return active&&dev.obsidiannetwork.blockentity.NetworkPlanterBlockEntity.acceptsInputSlot(slotId,stack);")
change('    @Override public boolean mayPlace(net.minecraft.world.item.ItemStack stack){',
       '''    @Override public int getMaxStackSize(){return slotId==2?16:slotId<2?1:64;}
    @Override public int getMaxStackSize(net.minecraft.world.item.ItemStack stack){
     return Math.min(super.getMaxStackSize(stack),getMaxStackSize());
    }
    @Override public boolean mayPlace(net.minecraft.world.item.ItemStack stack){''')
p.write_text(s,"utf8")
p=J/"client/NetworkPlanterRenderer.java"
s=p.read_text("utf8")
change('''if(be.seedStack().isEmpty())return;
   BlockState modded=dev.obsidiannetwork.blockentity.NetworkPlanterModCrops.growthState(
     be.seedStack(),out.age);
   if(modded.isAir())return;
   resolver.update(out.plantModel,modded,DISPLAY_CONTEXT);
   out.tree=false;out.active=true;return;''',
       '''if(!be.hasPlantPair())return;
   BlockState modded=be.genericPlantModel(out.age);
   if(modded.isAir())return;
   resolver.update(out.plantModel,modded,DISPLAY_CONTEXT);
   BlockState log=be.genericTreeModel(out.age,true),leaves=be.genericTreeModel(out.age,false);
   out.tree=!log.isAir()&&!leaves.isAir();
   if(out.tree&&out.age>=2){
    resolver.update(out.trunkModel,log,DISPLAY_CONTEXT);
    resolver.update(out.leafModel,leaves,DISPLAY_CONTEXT);
   }
   out.active=true;return;''')
p.write_text(s,"utf8")
print("V179_PLANTER_GENERIC_VEGETATION_NATIVE_LOOT_VIRTUAL_SOIL_CACHED_MODELS_PASS")
