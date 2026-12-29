#!/usr/bin/env python3
"""v20: normal-cell-only meter, copper horse armor, leather lockout, mob types and beheading."""
import os,json,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
D=R/"data/obsidiannetwork"
def replace(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
def edit(rel,a,b):
 p=J/rel;s=p.read_text("utf8");p.write_text(replace(s,a,b),"utf8")

# Only alter the reporting method, not storage routing or cell capacity.
p=J/"core/StorageNetwork.java";s=p.read_text("utf8")
start=s.index("public long[] xsxStorageMeterTotals()")
end=s.index("return new long[]{occupied,maximum};",start)
body=s[start:end]
body,n=re.subn(r'      for \(EquipmentCellStore cell : this\.equipmentCells\) \{[^{}]*\}\n','',body)
assert n==1
s=s[:start]+body+s[end:]
s=replace(s,"// This includes the parallel equipment-cell lane; disconnected/removed\n   // drives are not counted, and empty drive slots add no capacity.","// V179_V20_NORMAL_CELL_METER: only normal item cells, never equipment cells.\n   // Disconnected drives and empty slots add no capacity.")
p.write_text(s,"utf8")

# Shared reverse plan denies all five leather armor IDs, regardless of components.
p=J/"menu/DeconstructionTerminalMenu.java";s=p.read_text("utf8")
m=re.search(r'\bcomputeBasePlan\s*\(\s*(?:[\w.]+\.)?ServerLevel\s+\w+\s*,\s*(?:[\w.]+\.)?ItemStack\s+(\w+)\s*\)\s*\{',s)
assert m
item=m.group(1)
code="\n      // V179_V20_LEATHER_ARMOR_LOCKOUT\n      if ("+"||".join(f"{item}.is(net.minecraft.world.item.Items.{name})" for name in ("LEATHER_BOOTS","LEATHER_LEGGINGS","LEATHER_CHESTPLATE","LEATHER_HELMET","LEATHER_HORSE_ARMOR"))+") return java.util.Optional.empty();\n"
code+=f"      if ({item}.is(net.minecraft.world.item.Items.COPPER_HORSE_ARMOR)) return xsxHorseArmorPlan(net.minecraft.world.item.Items.COPPER_INGOT);\n"
s=s[:m.end()]+code+s[m.end():];p.write_text(s,"utf8")

# No type blacklist or default-loot-table requirement. Non-mob living entities
# such as the Ender Dragon also use a non-spawned context; players/armor stands
# are not mobs. Retain existing claim, passenger, pet and cargo protections.
p=J/"mobchamber/MobCellItem.java";s=p.read_text("utf8")
s,n=re.subn(r'^ private static final net\.minecraft\.tags\.TagKey<EntityType<\?>> BLACKLIST=.*;\n','',s,flags=re.M);assert n==1
s=replace(s,"return type!=null&&type!=EntityType.PLAYER&&type!=EntityType.ENDER_DRAGON&&type!=EntityType.WITHER&&type.getDefaultLootTable().isPresent()\n   &&!type.builtInRegistryHolder().is(BLACKLIST);","return type!=null&&type!=EntityType.PLAYER&&type!=EntityType.ARMOR_STAND;")
s=replace(s,"!(target instanceof Mob mob)||!target.isAlive()","!target.isAlive()")
s=replace(s,"(mob instanceof TamableAnimal pet&&pet.isTame())","(target instanceof TamableAnimal pet&&pet.isTame())")
p.write_text(s,"utf8")
(D/"tags/entity_type/mob_chamber_blacklist.json").unlink()

p=J/"mobchamber/MobChamberLoot.java";s=p.read_text("utf8")
s=replace(s,"HEAD_CHANCE=10;","HEAD_CHANCE=30;")
s=replace(s,"instanceof Mob mob","instanceof LivingEntity mob")
# Mob Cells store entity type only. A newly constructed Magma Cube defaults
# to the smallest size, which is not eligible for vanilla magma cream loot.
# Simulate a medium cube, without spawning, ticking or splitting entities.
s=replace(s,'  var key=mob.getLootTable().orElseThrow();','''  if(mob instanceof net.minecraft.world.entity.monster.MagmaCube cube)cube.setSize(2,true);
  var key=mob.getLootTable().orElseThrow();''')
s=replace(s,"var key=mob.getLootTable().orElseThrow();","var key=mob.getLootTable();")
s=replace(s,"w.getServer().reloadableRegistries().getLootTable(key).getRandomItems","if(key.isPresent())w.getServer().reloadableRegistries().getLootTable(key.get()).getRandomItems")
s=replace(s,"int xp=mob.getExperienceReward(w,actor);","int xp=type==EntityType.ENDER_DRAGON?500:mob.getExperienceReward(w,actor);")
# v24 chamber-only boss bonus drops. Respect native/datapack loot already
# containing the item. Add at most the three requested item types, before
# the existing pending-batch, output-capacity and FE/XP transaction.
s=replace(s,"   if(beheading&&w.getRandom().nextInt(100)<HEAD_CHANCE){",'''   if(type==EntityType.WARDEN)xsxEnsureDrop(out,Items.ECHO_SHARD);
   if(type==EntityType.ENDER_DRAGON){
    xsxEnsureDrop(out,Items.DRAGON_BREATH);
    xsxEnsureDrop(out,Items.DRAGON_EGG);
   }
   if(beheading&&w.getRandom().nextInt(100)<HEAD_CHANCE){''')
s=replace(s," public static ItemStack head(EntityType<?> type){",''' private static void xsxEnsureDrop(List<ItemStack> out,net.minecraft.world.item.Item item){
  for(ItemStack stack:out)if(stack.is(item))return;
  if(out.size()>=MAX_BATCH)throw new IllegalStateException("Oversized mob loot batch");
  out.add(new ItemStack(item));
 }
 public static ItemStack head(EntityType<?> type){''')
s=replace(s,"if(type==EntityType.SKELETON)return","if(type==EntityType.ENDER_DRAGON)return new ItemStack(Items.DRAGON_HEAD);\n  if(type==EntityType.SKELETON)return")
p.write_text(s,"utf8")
edit("mobchamber/MobChamberUpgrade.java","10% chance","30% chance")
p=D/"recipe/mob_chamber_beheading_upgrade.json";v=json.loads(p.read_text("utf8"))
assert v["key"]["S"]=="minecraft:skeleton_skull" and sum(row.count("S") for row in v["pattern"])==2
v["key"]["S"]="minecraft:diamond_block"
p.write_text(json.dumps(v,indent=2)+"\n","utf8")

# Use the already-loaded 50-drive fixture to verify a filled equipment cell
# changes neither number, while retaining the existing 800 normal-cell test.
p=J/"build103/Build103GameTests.java";s=p.read_text("utf8")
anchor="long[] meter = rt.storage().xsxStorageMeterTotals();"
s=replace(s,anchor,anchor+r'''
                    var v20Equipment=new dev.obsidiannetwork.core.EquipmentCellStore();
                    var v20Key=dev.obsidiannetwork.core.ItemKey.ofCanonicalComponents("minecraft:diamond_sword",new byte[0]);
                    if(v20Equipment.insertExact(v20Key,new byte[0],3L)!=3L)throw new IllegalStateException("v20 equipment fixture");
                    rt.storage().addEquipmentCell(v20Equipment);
                    try{
                      if(!java.util.Arrays.equals(meter,rt.storage().xsxStorageMeterTotals()))
                        throw new IllegalStateException("Equipment cell changed normal storage meter");
                    }finally{rt.storage().removeEquipmentCell(v20Equipment);}
                    System.out.println("V179_V20_EQUIPMENT_METER_EXCLUSION_PASS");
''')
p.write_text(s,"utf8")
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
anchor='System.out.println("V179_V19_REAL_HARVEST_HUNGER_HORSE_ARMOR_PASS");'
s=replace(s,anchor,anchor+r'''
     try{
      var m20=dev.obsidiannetwork.menu.DeconstructionTerminalMenu.class.getDeclaredMethod("computeBasePlan",ServerLevel.class,ItemStack.class);
      m20.setAccessible(true);
      for(var leather20:new net.minecraft.world.item.Item[]{Items.LEATHER_BOOTS,Items.LEATHER_LEGGINGS,Items.LEATHER_CHESTPLATE,Items.LEATHER_HELMET,Items.LEATHER_HORSE_ARMOR})
       if(((java.util.Optional<?>)m20.invoke(null,w,new ItemStack(leather20))).isPresent())throw new IllegalStateException("v20 leather armor not blocked");
      var copper20=((java.util.Optional<?>)m20.invoke(null,w,new ItemStack(Items.COPPER_HORSE_ARMOR))).orElseThrow();
      var field20=copper20.getClass().getDeclaredField("out");field20.setAccessible(true);
      int count20=0;
      for(var part20:(ItemStack[])field20.get(copper20)){
       if(part20.isEmpty())continue;
       if(!part20.is(Items.COPPER_INGOT))throw new IllegalStateException("v20 copper horse armor material");
       count20+=part20.getCount();
      }
      if(count20!=7)throw new IllegalStateException("v20 copper horse armor count");
     }catch(ReflectiveOperationException ex20){throw new IllegalStateException(ex20);}
     var skeleton20=net.minecraft.world.entity.EntityType.WITHER_SKELETON.create(w,net.minecraft.world.entity.EntitySpawnReason.COMMAND);
     if(skeleton20==null)throw new IllegalStateException("v20 skeleton fixture");
     skeleton20.setPos(p18.getX()+.5,p18.getY()+.5,p18.getZ()+.5);
     player18.setShiftKeyDown(true);
     player18.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND,new ItemStack(ObsidianNetwork.V179_MOB_CELL.get()));
     var capture20=dev.obsidiannetwork.mobchamber.MobCellItem.capture(player18.getMainHandItem(),player18,skeleton20,net.minecraft.world.InteractionHand.MAIN_HAND);
     if(capture20!=net.minecraft.world.InteractionResult.SUCCESS||!skeleton20.isRemoved()||dev.obsidiannetwork.mobchamber.MobCellItem.type(player18.getMainHandItem())!=net.minecraft.world.entity.EntityType.WITHER_SKELETON)
      throw new IllegalStateException("v20 wither skeleton capture");
     player18.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND,ItemStack.EMPTY);
     player18.setShiftKeyDown(false);
     for(var type20:new net.minecraft.world.entity.EntityType<?>[]{net.minecraft.world.entity.EntityType.WITHER_SKELETON,net.minecraft.world.entity.EntityType.WITHER,net.minecraft.world.entity.EntityType.ENDER_DRAGON}){
      if(!dev.obsidiannetwork.mobchamber.MobCellItem.allowedType(type20)||dev.obsidiannetwork.mobchamber.MobCellItem.type(dev.obsidiannetwork.mobchamber.MobCellItem.filled(type20))!=type20)
       throw new IllegalStateException("v20 mob type rejected");
      var loot20=dev.obsidiannetwork.mobchamber.MobChamberLoot.roll(w,p18,type20,true,true);
      if(loot20==null||loot20.xp()<0)throw new IllegalStateException("v20 mob loot failed");
     }
     if(dev.obsidiannetwork.mobchamber.MobCellItem.allowedType(net.minecraft.world.entity.EntityType.PLAYER)||dev.obsidiannetwork.mobchamber.MobChamberLoot.HEAD_CHANCE!=30)
      throw new IllegalStateException("v20 player guard or head chance");
     // Sample native loot tables, not a hardcoded fallback drop. Zero-drop
     // rolls are legal; repeated samples must produce magma cream.
     for(boolean looting24:new boolean[]{false,true}){
      int cream24=0;
      for(int i24=0;i24<64;i24++){
       var batch24=dev.obsidiannetwork.mobchamber.MobChamberLoot.roll(w,p18,net.minecraft.world.entity.EntityType.MAGMA_CUBE,looting24,false);
       for(var drop24:batch24.items())if(drop24.is(Items.MAGMA_CREAM))cream24+=drop24.getCount();
      }
      if(cream24==0)throw new IllegalStateException("Magma Cube native loot missing (Looting="+looting24+")");
     }
     System.out.println("V179_V24_MAGMA_CUBE_REAL_LOOT_PASS");
     for(boolean lootingBoss24:new boolean[]{false,true}){
      var warden24=dev.obsidiannetwork.mobchamber.MobChamberLoot.roll(w,p18,net.minecraft.world.entity.EntityType.WARDEN,lootingBoss24,false);
      var dragon24=dev.obsidiannetwork.mobchamber.MobChamberLoot.roll(w,p18,net.minecraft.world.entity.EntityType.ENDER_DRAGON,lootingBoss24,false);
      if(warden24.items().stream().noneMatch(stack->stack.is(Items.ECHO_SHARD))
        ||dragon24.items().stream().noneMatch(stack->stack.is(Items.DRAGON_BREATH))
        ||dragon24.items().stream().noneMatch(stack->stack.is(Items.DRAGON_EGG)))
       throw new IllegalStateException("v24 chamber boss drops missing");
     }
     System.out.println("V179_V24_CHAMBER_BOSS_DROPS_PASS");
     System.out.println("V179_V20_MOB_CAPTURE_LOOT_COPPER_LEATHER_PASS");
''')
p.write_text(s,"utf8")
print("V179_V20_NORMAL_METER_ARMOR_MOB_BEHEADING_SOURCE_PASS")
