#!/usr/bin/env python3
"""V47: JEI search prefixes, normal uranium smelting, new foods, huge fungi,
and ordinary eggs/wool from successful mob-chamber simulations."""
import os,re,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork";D=R/"data/obsidiannetwork/recipe"
def once(s,a,b):
 assert s.count(a)==1,(a[:160],s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");n=fn(s);assert n!=s,rel;p.write_text(n,"utf8")
def put(p,v):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+"\n","utf8")
def endbrace(s,i):
 depth=1;i+=1
 while depth:
  if s[i]=="{":depth+=1
  elif s[i]=="}":depth-=1
  i+=1
 return i

# All ordinary queries retain the previous matcher. Prefix groups are ANDed,
# with spaces inside mod names and enchantment names preserved.
def query(s):
 m=re.search(r'private\s+static\s+boolean\s+matches\(\s*ItemKey\s+(\w+)\s*,\s*String\s+(\w+)\s*\)\s*\{',s);assert m
 k,q=m.groups()
 s=s[:m.start()]+r'''private static boolean xsxPrefix(char c){return "@#$&%^".indexOf(c)>=0;}
   private static boolean matches(ItemKey key,String query){
      if(query.isEmpty())return true;
      boolean prefixed=false;
      for(int i=0;i<query.length();i++)
         if((i==0||Character.isWhitespace(query.charAt(i-1)))&&xsxPrefix(query.charAt(i))){prefixed=true;break;}
      if(!prefixed)return xsxLegacyMatches(key,query);
      int start=0;boolean quoted=false;
      for(int i=0;i<=query.length();i++){
         if(i<query.length()&&query.charAt(i)=='"')quoted=!quoted;
         if(i==query.length()||(!quoted&&i>0&&Character.isWhitespace(query.charAt(i-1))&&xsxPrefix(query.charAt(i)))){
            String term=query.substring(start,i).trim();start=i;
            if(term.isEmpty())continue;
            char prefix=term.charAt(0);
            String value=xsxPrefix(prefix)?term.substring(1).trim():term;
            if(value.isEmpty())continue;
            if(prefix=='@'){if(!xsxModQuery(key,value))return false;}
            else if(prefix=='&'){if(!key.itemId().toLowerCase(java.util.Locale.ROOT).contains(value.replace("\"","")))return false;}
            else if(prefix=='#'){if(!xsxTagMatches(key,value.replace("\"","")))return false;}
            else if("$%^".indexOf(prefix)>=0){if(!metadataMatcher.test(key,prefix+value.replace("\"","")))return false;}
            else if(!xsxLegacyMatches(key,value.replace("\"","")))return false;
         }
      }
      return true;
   }
   private static boolean xsxTagMatches(ItemKey key,String value){
      try{
         var id=net.minecraft.resources.Identifier.tryParse(key.itemId());
         if(id==null)return false;
         var item=net.minecraft.core.registries.BuiltInRegistries.ITEM.getOptional(id).orElse(null);
         if(item==null)return false;
         return item.builtInRegistryHolder().tags().anyMatch(t->t.location().toString().contains(value));
      }catch(RuntimeException ex){return false;}
   }
   '''+s[m.start():m.end()].replace("boolean matches(","boolean xsxLegacyMatches(")+s[m.end():]
 return s
edit("core/TerminalQuery.java",query)
# The screen already owns exact stack payloads. Cache indexed lines by
# exact ItemKey and field; a missing payload must never poison the cache.
def screen(s):
 m=re.search(r'(?:private\s+)?boolean\s+xsxMetadataMatches\s*\([^)]*\)\s*\{',s);assert m,"missing screen metadata matcher"
 b=endbrace(s,m.end()-1)
 return s[:m.start()]+r'''private record V47SearchKey(dev.obsidiannetwork.core.ItemKey key,char field){}
   private final java.util.Map<V47SearchKey,java.util.List<String>> v47SearchCache=new java.util.LinkedHashMap<>(256,.75F,true){
      @Override protected boolean removeEldestEntry(java.util.Map.Entry<V47SearchKey,java.util.List<String>> entry){return size()>8192;}
   };
   private boolean xsxMetadataMatches(dev.obsidiannetwork.core.ItemKey key,String query){
      if(query==null||query.isEmpty())return true;
      if(minecraft==null||minecraft.level==null)return false;
      char prefix=query.charAt(0);
      if("$%^".indexOf(prefix)<0)prefix='$';else query=query.substring(1);
      String needle=query.toLowerCase(java.util.Locale.ROOT).trim();
      if(needle.isEmpty())return true;
      var cacheKey=new V47SearchKey(key,prefix);
      var cached=v47SearchCache.get(cacheKey);
      if(cached!=null)return cached.stream().anyMatch(line->line.contains(needle));
      try{
         byte[] payload=stackVisualPayloads.get(key);
         net.minecraft.world.item.ItemStack stack;
         if(payload!=null){
            stack=new dev.obsidiannetwork.platform.MinecraftItemStackCodec(minecraft.level.registryAccess())
               .recreate(new dev.obsidiannetwork.core.ExactStackDescriptor(key.itemId(),payload),1);
         }else{
            if(!key.equals(dev.obsidiannetwork.core.ItemKey.simple(key.itemId())))return false;
            var item=net.minecraft.core.registries.BuiltInRegistries.ITEM.getOptional(net.minecraft.resources.Identifier.parse(key.itemId())).orElse(null);
            if(item==null)return false;
            stack=new net.minecraft.world.item.ItemStack(item);
         }
         if(stack.isEmpty())return false;
         var lines=new java.util.ArrayList<String>();
         if(prefix=='$'){
            for(var line:stack.getTooltipLines(net.minecraft.world.item.Item.TooltipContext.of(minecraft.level),
                   minecraft.player,net.minecraft.world.item.TooltipFlag.Default.NORMAL))
               lines.add(line.getString().toLowerCase(java.util.Locale.ROOT));
            // Include exact enchantments even when a tooltip is hidden.
            for(var kind:java.util.List.of(net.minecraft.core.component.DataComponents.ENCHANTMENTS,
                                          net.minecraft.core.component.DataComponents.STORED_ENCHANTMENTS)){
               var ench=stack.get(kind);
               if(ench!=null)for(var entry:ench.entrySet()){
                  var holder=entry.getKey();int level=entry.getIntValue();
                  lines.add(net.minecraft.world.item.enchantment.Enchantment.getFullname(holder,level).getString().toLowerCase(java.util.Locale.ROOT));
                  holder.unwrapKey().ifPresent(id->lines.add(id.identifier().toString()+" "+level));
               }
            }
         }else if(prefix=='%'){
            for(var tab:net.minecraft.world.item.CreativeModeTabs.allTabs())
               if(tab.shouldDisplay()&&tab.getType()==net.minecraft.world.item.CreativeModeTab.Type.CATEGORY&&tab.contains(stack))
                  lines.add(tab.getDisplayName().getString().toLowerCase(java.util.Locale.ROOT));
         }else if(net.neoforged.fml.ModList.get().isLoaded("jei")){
            lines.addAll(V177JeiSearchFocusBridge.v47Colors(stack));
         }
         if(prefix!='$'&&lines.isEmpty())return false;
         cached=java.util.List.copyOf(lines);
         v47SearchCache.put(cacheKey,cached);
         return cached.stream().anyMatch(line->line.contains(needle));
      }catch(RuntimeException ex){return false;}
   }'''+s[b:]
edit("client/StorageTerminalScreen.java",screen)
def jei(s):
 i=s.rfind("}")
 return s[:i]+r''' static java.util.List<String> v47Colors(net.minecraft.world.item.ItemStack stack){
  IJeiRuntime active=runtime;
  if(active==null)return java.util.List.of();
  var helper=active.getJeiHelpers().getColorHelper();
  return helper.getColors(stack,2).stream().map(helper::getClosestColorName)
      .map(name->name.toLowerCase(java.util.Locale.ROOT)).distinct().toList();
 }
'''+s[i:]
edit("client/V177JeiSearchFocusBridge.java",jei)

# Dragon Egg's two legal single-stack outputs participate in the existing
# recipe-choice selector. Do not serialize illegal >64 item stacks.
for item,count in (("netherite_ingot",32),("diamond",64)):
 put(D/("dragon_egg_to_"+item+".json"),{"type":"minecraft:crafting_shapeless","category":"misc","ingredients":["minecraft:dragon_egg"],"result":{"id":"minecraft:"+item,"count":count}})
# Same native cooking schema as the existing raw uranium recipe.
for ore in ("uranium_ore","deepslate_uranium_ore"):
 for kind,t in (("smelting",200),("blasting",100)):
  put(D/(ore+"_"+kind+".json"),{"type":"minecraft:"+kind,"category":"misc","ingredient":"obsidiannetwork:"+ore,"result":"obsidiannetwork:uranium_ingot","experience":0.7,"cookingtime":t})

foods=[("grilled_beetroot","Grilled Beetroot",2,"0.6"),("beetroot_burger","Beetroot Burger",22,"0.6"),("beetroot_salad","Beetroot Salad",8,"0.6")]
def register(s):
 anchor="   public static final DeferredItem<net.minecraft.world.item.Item> V179_BAKED_BREAD ="
 tab="            output.accept((ItemLike)V179_BAKED_BREAD.get());"
 for name,label,nutrition,saturation in foods:
  field="V179_"+name.upper()
  s=once(s,anchor,f'''   public static final DeferredItem<net.minecraft.world.item.Item> {field} =
     ITEMS.registerSimpleItem("{name}",props->props.stacksTo(64).food(
       new net.minecraft.world.food.FoodProperties.Builder().nutrition({nutrition}).saturationModifier({saturation}F).build()));
'''+anchor)
  s=once(s,tab,tab+"\n            output.accept((ItemLike)"+field+".get());")
 return s
edit("ObsidianNetwork.java",register)
for name,label,_,_ in foods:
 put(A/"models/item"/(name+".json"),{"parent":"minecraft:item/generated","textures":{"layer0":"obsidiannetwork:item/"+name}})
 put(A/"items"/(name+".json"),{"model":{"type":"minecraft:model","model":"obsidiannetwork:item/"+name}})
 for lang in ("en_us","de_de"):
  p=A/"lang"/(lang+".json");v=json.loads(p.read_text("utf8"));v["item.obsidiannetwork."+name]=label;put(p,v)
 im=Image.new("RGBA",(16,16));d=ImageDraw.Draw(im)
 if name=="grilled_beetroot":
  d.polygon([(5,3),(11,3),(14,6),(13,10),(9,14),(6,15),(6,12),(2,9),(2,6)],fill="#461327")
  d.polygon([(5,4),(10,4),(13,6),(12,10),(8,13),(4,10),(3,6)],fill="#ae3d51")
  d.polygon([(5,5),(10,5),(11,7),(9,10),(5,10),(4,7)],fill="#d9686d")
  for a in (4,7,10):d.line((a,5,a+3,9),fill="#63232c")
  d.line((8,3,9,1),fill="#687b39",width=2)
 elif name=="beetroot_burger":
  d.rounded_rectangle((1,3,14,13),radius=4,fill="#7c3e21")
  d.rounded_rectangle((2,3,13,7),radius=3,fill="#e9ad56")
  d.rectangle((2,7,13,8),fill="#79a53a")
  d.rectangle((1,9,14,10),fill="#9e2a4f")
  d.rounded_rectangle((2,11,13,13),radius=2,fill="#c47d36")
  for xy in ((5,4),(9,4),(11,5)):d.point(xy,fill="#ffdf9d")
 else:
  d.ellipse((1,5,14,14),fill="#784a2f")
  d.ellipse((1,4,14,10),fill="#c19c67")
  d.ellipse((2,4,13,9),fill="#497b36")
  for xy in ((3,5,5,6),(7,4,9,6),(9,7,12,8)):d.rectangle(xy,fill="#e08836")
  for xy in ((5,6,7,8),(10,5,12,6),(3,7,4,8)):d.rectangle(xy,fill="#b83e64")
  d.arc((2,6,13,13),0,180,fill="#e3c29a")
 im.save(A/"textures/item"/(name+".png"))
for kind,t in (("smelting",200),("smoking",100),("campfire_cooking",600)):
 put(D/("grilled_beetroot_"+kind+".json"),{"type":"minecraft:"+kind,"category":"food","ingredient":"minecraft:beetroot","result":"obsidiannetwork:grilled_beetroot","experience":0.1,"cookingtime":t})
for name,inputs in (("beetroot_burger",["obsidiannetwork:grilled_beetroot","obsidiannetwork:baked_bread","obsidiannetwork:baked_bread"]),("beetroot_salad",["minecraft:carrot","minecraft:carrot","minecraft:beetroot","minecraft:beetroot"])):
 put(D/(name+".json"),{"type":"minecraft:crafting_shapeless","category":"misc","ingredients":inputs,"result":{"id":"obsidiannetwork:"+name,"count":1}})

# Explicit huge-fungus pairs, not the permissive survival rule for small fungi.
def planter(s):
 s=once(s,'"brown_mushroom","red_mushroom",','"crimson_fungus","warped_fungus","brown_mushroom","red_mushroom",')
 s=once(s,'if(plant==null||!sapling(plant))return null;',r'''if(plant==net.minecraft.world.level.block.Blocks.CRIMSON_FUNGUS)
   return log?net.minecraft.world.level.block.Blocks.CRIMSON_STEM:net.minecraft.world.level.block.Blocks.NETHER_WART_BLOCK;
  if(plant==net.minecraft.world.level.block.Blocks.WARPED_FUNGUS)
   return log?net.minecraft.world.level.block.Blocks.WARPED_STEM:net.minecraft.world.level.block.Blocks.WARPED_WART_BLOCK;
  if(plant==null||!sapling(plant))return null;''')
 s=once(s,'if(plant==null)return false;\n  if(crop(seed)==null',r'''if(plant==null)return false;
  if(plant==net.minecraft.world.level.block.Blocks.CRIMSON_FUNGUS)return soil.is(net.minecraft.world.item.Items.CRIMSON_NYLIUM);
  if(plant==net.minecraft.world.level.block.Blocks.WARPED_FUNGUS)return soil.is(net.minecraft.world.item.Items.WARPED_NYLIUM);
  if(crop(seed)==null''')
 s=once(s,'if(log!=null){\n   // Same virtual-tree yield',r'''if(plant==net.minecraft.world.level.block.Blocks.CRIMSON_FUNGUS||plant==net.minecraft.world.level.block.Blocks.WARPED_FUNGUS){
   rolled=new ArrayList<>();
   rolled.add(new ItemStack(log.asItem(),1+world.getRandom().nextInt(3)));
   rolled.add(new ItemStack(leaves.asItem(),1+world.getRandom().nextInt(3)));
   if(world.getRandom().nextFloat()<.15F)rolled.add(new ItemStack(net.minecraft.world.item.Items.SHROOMLIGHT));
   if(world.getRandom().nextFloat()<.12F)rolled.add(seed.copyWithCount(1));
  }else if(log!=null){
   // Same virtual-tree yield''')
 return s
edit("blockentity/NetworkPlanterModCrops.java",planter)

# The legacy vanilla Plant enum already owns both fungi. Explicitly resolve
# these two seeds before genericPlant rejects legacy entries, and route their
# real harvest through the same implementation exercised by the GameTest.
def fungus_resolution(s):
 s=once(s,"private static Block resolved(ItemStack seed){",r'''private static Block resolved(ItemStack seed){
  if(seed.is(net.minecraft.world.item.Items.CRIMSON_FUNGUS))return net.minecraft.world.level.block.Blocks.CRIMSON_FUNGUS;
  if(seed.is(net.minecraft.world.item.Items.WARPED_FUNGUS))return net.minecraft.world.level.block.Blocks.WARPED_FUNGUS;''')
 s=once(s,"public static boolean acceptsSoil(ItemStack soil){",r'''public static boolean acceptsSoil(ItemStack soil){
  if(soil.is(net.minecraft.world.item.Items.CRIMSON_NYLIUM)||soil.is(net.minecraft.world.item.Items.WARPED_NYLIUM))return true;''')
 return s
edit("blockentity/NetworkPlanterModCrops.java",fungus_resolution)
def fungus_entity(s):
 s=once(s,"if(plant==NetworkPlanterBlock.Plant.CRIMSON||plant==NetworkPlanterBlock.Plant.WARPED)\n   return soil.is(Blocks.CRIMSON_NYLIUM.asItem())||soil.is(Blocks.WARPED_NYLIUM.asItem());",r'''if(plant==NetworkPlanterBlock.Plant.CRIMSON||plant==NetworkPlanterBlock.Plant.WARPED)
   return genericPair();''')
 s=once(s,"if(!NetworkPlanterBlock.Plant.valid(be.seed)){",r'''if(!NetworkPlanterBlock.Plant.valid(be.seed)||be.seed.is(Items.CRIMSON_FUNGUS)||be.seed.is(Items.WARPED_FUNGUS)){''')
 return s
edit("blockentity/NetworkPlanterBlockEntity.java",fungus_entity)


# Persist just one validated color string on sheep cells, never arbitrary NBT.
def cell(s):
 a='ItemStack result=filled(target.entityTags().contains("xsxlabs_reactor_worker")?EntityType.ZOMBIE:chamberType(target.getType()));'
 s=once(s,a,a+r'''
  if(target instanceof net.minecraft.world.entity.animal.sheep.Sheep sheep){
   var tag=result.get(DataComponents.CUSTOM_DATA).copyTag();
   tag.putString("xsx_sheep_color",sheep.getColor().getSerializedName());
   result.set(DataComponents.CUSTOM_DATA,CustomData.of(tag));
  }''')
 i=s.index(" public static ItemStack filled(")
 s=s[:i]+r''' public static DyeColor sheepColor(ItemStack stack){
  var data=stack.get(DataComponents.CUSTOM_DATA);
  if(data!=null){
   String value=data.copyTag().getStringOr("xsx_sheep_color","white");
   for(DyeColor color:DyeColor.values())if(color.getSerializedName().equals(value))return color;
  }
  return DyeColor.WHITE;
 }
'''+s[i:]
 return s
edit("mobchamber/MobCellItem.java",cell)
def captureEvents(s):
 old="if(e.getTarget() instanceof LivingEntity target&&e.getItemStack().getItem() instanceof MobCellItem){"
 assert s.count(old)==2,s.count(old)
 return s.replace(old,'''var hit=e.getTarget();
  if(hit instanceof net.neoforged.neoforge.entity.PartEntity<?> part)hit=part.getParent();
  if(hit instanceof LivingEntity target&&e.getItemStack().getItem() instanceof MobCellItem){''')
edit("mobchamber/MobCellCaptureEvents.java",captureEvents)
def loot(s):
 a="boolean looting,boolean beheading,boolean spawnEgg,int chance,int successRoll,int eggRoll){"
 s=once(s,a,a+r'''
  return attempt(w,pos,type,looting,beheading,spawnEgg,chance,successRoll,eggRoll,DyeColor.WHITE);
 }
 public static Batch attempt(ServerLevel w,BlockPos pos,EntityType<?> type,
      boolean looting,boolean beheading,boolean spawnEgg,int chance,int successRoll,int eggRoll,DyeColor sheepColor){''')
 s=once(s,"Batch result=roll(w,pos,type,looting,beheading);","Batch result=roll(w,pos,type,looting,beheading,sheepColor);")
 a="public static Batch roll(ServerLevel w,BlockPos pos,EntityType<?> type,boolean looting,boolean beheading){"
 s=once(s,a,a+r'''
  return roll(w,pos,type,looting,beheading,DyeColor.WHITE);
 }
 public static Batch roll(ServerLevel w,BlockPos pos,EntityType<?> type,boolean looting,boolean beheading,DyeColor sheepColor){''')
 s=once(s,"var key=mob.getLootTable();",r'''if(mob instanceof net.minecraft.world.entity.animal.sheep.Sheep sheep){
   sheep.setColor(sheepColor);sheep.setSheared(false);
  }
  var key=mob.getLootTable();''')
 s=once(s,"if(beheading&&w.getRandom().nextInt(100)<HEAD_CHANCE){",r'''// Existing native loot and chance remain; add renewable outputs once.
   if(type==EntityType.CHICKEN&&out.size()<MAX_BATCH&&out.stream().noneMatch(stack->stack.is(Items.EGG)))
    out.add(new ItemStack(Items.EGG));
   if(type==EntityType.SHEEP){
    var wool=BuiltInRegistries.ITEM.getOptional(Identifier.parse("minecraft:"+sheepColor.getSerializedName()+"_wool")).orElse(Items.WHITE_WOOL);
    xsxEnsureDrop(out,wool);
   }
   if(beheading&&w.getRandom().nextInt(100)<HEAD_CHANCE){''')
 s=once(s,"xsxEnsureDrop(out,Items.DRAGON_EGG);",'''out.removeIf(stack->stack.is(Items.DRAGON_EGG));
    if(w.getRandom().nextInt(1000)==0)xsxEnsureDrop(out,Items.DRAGON_EGG);''')
 s=once(s,"if(type==EntityType.WARDEN)xsxEnsureDrop(out,Items.ECHO_SHARD);",'''if(type==EntityType.WARDEN)xsxEnsureDrop(out,Items.ECHO_SHARD);
   if(type==EntityType.WITHER)xsxEnsureDrop(out,Items.NETHER_STAR);''')
 return s
edit("mobchamber/MobChamberLoot.java",loot)
edit("mobchamber/MobChamberBE.java",lambda s:once(s,"w.getRandom().nextInt(100),w.getRandom().nextInt(100));be.setChanged();","w.getRandom().nextInt(100),w.getRandom().nextInt(100),MobCellItem.sheepColor(be.stacks[CELL]));be.setChanged();"))

# Existing real chamber test also validates native cooking and renewable loot.
def test(s):
 a='System.out.println("V179_MOB_CHAMBER_REAL_CAPTURE_LOOT_UPGRADES_ATOMIC_PORTS_AND_DROP_PASS");'
 s=once(s,"\n        ||dragon24.items().stream().noneMatch(stack->stack.is(Items.DRAGON_EGG)))",")")
 return once(s,a,r'''{
      var chicken47=dev.obsidiannetwork.mobchamber.MobChamberLoot.attempt(w,p18,net.minecraft.world.entity.EntityType.CHICKEN,false,false,false,30,0,99);
      var sheep47=dev.obsidiannetwork.mobchamber.MobChamberLoot.attempt(w,p18,net.minecraft.world.entity.EntityType.SHEEP,false,false,false,30,0,99,net.minecraft.world.item.DyeColor.RED);
      if(chicken47.items().stream().noneMatch(stack->stack.is(Items.EGG))||
         sheep47.items().stream().noneMatch(stack->stack.is(Items.RED_WOOL)))
        throw new IllegalStateException("V47 missing eggs or colored sheep wool");
      for(String ore47:java.util.List.of("uranium_ore","deepslate_uranium_ore")){
       var item47=net.minecraft.core.registries.BuiltInRegistries.ITEM.getOptional(net.minecraft.resources.Identifier.parse("obsidiannetwork:"+ore47)).orElseThrow();
       var input47=new net.minecraft.world.item.crafting.SingleRecipeInput(new ItemStack(item47));
       var result47=w.getServer().getRecipeManager().getRecipeFor(net.minecraft.world.item.crafting.RecipeType.SMELTING,input47,w).orElseThrow().value().assemble(input47);
       if(!net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(result47.getItem()).toString().equals("obsidiannetwork:uranium_ingot")||result47.getCount()!=1)
        throw new IllegalStateException("V47 uranium smelting not 1:1");
      }
      for(var pair47:java.util.List.of(
        new net.minecraft.world.item.Item[]{Items.SMOOTH_SANDSTONE,Items.SAND},
        new net.minecraft.world.item.Item[]{Items.CUT_SANDSTONE,Items.SAND},
        new net.minecraft.world.item.Item[]{Items.CHISELED_SANDSTONE,Items.SAND},
        new net.minecraft.world.item.Item[]{Items.SMOOTH_RED_SANDSTONE,Items.RED_SAND},
        new net.minecraft.world.item.Item[]{Items.CUT_RED_SANDSTONE,Items.RED_SAND},
        new net.minecraft.world.item.Item[]{Items.CHISELED_RED_SANDSTONE,Items.RED_SAND})){
       var recycled47=dev.obsidiannetwork.refinery.V179OreRefineryBE.refineryResult(w,new ItemStack(pair47[0]));
       if(!recycled47.is(pair47[1])||recycled47.getCount()!=4)
        throw new IllegalStateException("V47 sandstone recycling not 1:4 "+pair47[0]);
      }
      System.out.println("V47_SANDSTONE_VARIANTS_4_SAND_PASS");
      System.out.println("V47_RENEWABLE_MOB_DROPS_AND_URANIUM_SMELTING_PASS");
    }
    '''+a)
edit("build103/V179RefineryGameTests.java",test)
print("V47_SEARCH_FOOD_URANIUM_FUNGI_RENEWABLE_MOB_OUTPUT_SOURCE_PASS")
