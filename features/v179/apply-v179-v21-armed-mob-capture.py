#!/usr/bin/env python3
"""v21: distinguish NeoForge's default equipment-only entity capability from cargo."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
p=J/"mobchamber/MobCellItem.java";s=p.read_text("utf8")
s=once(s,"player.getItemInHand(hand)!=empty||empty.isEmpty()","!ItemStack.matches(player.getItemInHand(hand),empty)||empty.isEmpty()")
s=once(s,"  // Check modded inventories too. Never silently destroy stored cargo.\n  try{","  // V179_V21_EQUIPMENT_NOT_CARGO: default NeoForge capability exposes hands\n  // and armor for all living entities. Ordinary equipment is not cargo.\n  // Preserve genuine cargo, including mod-provided additional inventories.\n  try{")
s=once(s,"   if(items!=null){\n    if(items.size()>256)return InteractionResult.FAIL;\n    for(int i=0;i<items.size();i++)if(items.getAmountAsLong(i)>0)return InteractionResult.FAIL;\n   }\n  }catch(RuntimeException ex){return InteractionResult.FAIL;}","""   if(items!=null&&!xsxEquipmentOnly(target,items)){
    if(items.size()>256)return reject(sp,"Mob inventory is too large to capture safely.");
    for(int i=0;i<items.size();i++)if(items.getAmountAsLong(i)>0)
     return reject(sp,"Empty the mob's cargo inventory before capturing.");
   }
  }catch(RuntimeException ex){return reject(sp,"Unable to check mob inventory safely.");}
  empty=player.getItemInHand(hand);""")
pos=s.index(" @Override public InteractionResult interactLivingEntity")
s=s[:pos]+r'''
 private static InteractionResult reject(ServerPlayer p,String message){
  p.sendOverlayMessage(Component.literal(message));return InteractionResult.FAIL;
 }
 private static boolean xsxEquipmentOnly(LivingEntity target,
   net.neoforged.neoforge.transfer.ResourceHandler<net.neoforged.neoforge.transfer.item.ItemResource> items){
  // Match the exact shape of NeoForge CapabilityHooks.registerFallbackVanillaProviders.
  // Do not exempt arbitrary mod handlers or AbstractHorse inventories.
  if(target instanceof net.minecraft.world.Container||items.getClass()!=net.neoforged.neoforge.transfer.CombinedResourceHandler.class)return false;
  var hands=net.neoforged.neoforge.transfer.item.LivingEntityEquipmentWrapper.of(target,EquipmentSlot.Type.HAND);
  var armor=net.neoforged.neoforge.transfer.item.LivingEntityEquipmentWrapper.of(target,EquipmentSlot.Type.HUMANOID_ARMOR);
  if(items.size()!=hands.size()+armor.size())return false;
  for(int i=0;i<items.size();i++){
   var wrapper=i<hands.size()?hands:armor;
   int slot=i<hands.size()?i:i-hands.size();
   if(items.getAmountAsLong(i)!=wrapper.getAmountAsLong(slot)||
      !java.util.Objects.equals(items.getResource(i),wrapper.getResource(slot)))return false;
  }
  return true;
 }
'''+s[pos:]
p.write_text(s,"utf8")

# Test the real interaction event, not just a freshly created unarmed entity.
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
anchor='System.out.println("V179_V20_MOB_CAPTURE_LOOT_COPPER_LEATHER_PASS");'
s=once(s,anchor,anchor+r'''
     {
      var armedTypes21=new net.minecraft.world.entity.EntityType<?>[]{
       net.minecraft.world.entity.EntityType.WITHER_SKELETON,
       net.minecraft.world.entity.EntityType.SKELETON,
       net.minecraft.world.entity.EntityType.ZOMBIE};
      var weapons21=new net.minecraft.world.item.Item[]{Items.STONE_SWORD,Items.BOW,Items.IRON_SWORD};
      for(int i21=0;i21<armedTypes21.length;i21++){
       var created21=armedTypes21[i21].create(w,net.minecraft.world.entity.EntitySpawnReason.COMMAND);
       if(!(created21 instanceof net.minecraft.world.entity.LivingEntity mob21))throw new IllegalStateException("v21 armed mob fixture");
       mob21.setPos(p18.getX()+.5,p18.getY()+.5,p18.getZ()+.5);
       mob21.setItemSlot(net.minecraft.world.entity.EquipmentSlot.MAINHAND,new ItemStack(weapons21[i21]));
       mob21.setItemSlot(net.minecraft.world.entity.EquipmentSlot.HEAD,new ItemStack(Items.IRON_HELMET));
       var cap21=mob21.getCapability(net.neoforged.neoforge.capabilities.Capabilities.Item.ENTITY);
       boolean equipped21=false;
       if(cap21!=null)for(int j21=0;j21<cap21.size();j21++)if(cap21.getAmountAsLong(j21)>0)equipped21=true;
       if(!equipped21)throw new IllegalStateException("v21 fixture did not expose equipped items");
       player18.setShiftKeyDown(true);
       player18.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND,new ItemStack(ObsidianNetwork.V179_MOB_CELL.get()));
       var event21=new net.neoforged.neoforge.event.entity.player.PlayerInteractEvent.EntityInteractSpecific(
        player18,net.minecraft.world.InteractionHand.MAIN_HAND,mob21,net.minecraft.world.phys.Vec3.ZERO);
       net.neoforged.neoforge.common.NeoForge.EVENT_BUS.post(event21);
       if(!event21.isCanceled()||event21.getCancellationResult()!=net.minecraft.world.InteractionResult.SUCCESS||
        !mob21.isRemoved()||dev.obsidiannetwork.mobchamber.MobCellItem.type(player18.getMainHandItem())!=armedTypes21[i21])
        throw new IllegalStateException("v21 equipped mob capture event failed "+armedTypes21[i21]);
      }
      player18.setItemInHand(net.minecraft.world.InteractionHand.MAIN_HAND,ItemStack.EMPTY);
      player18.setShiftKeyDown(false);
      System.out.println("V179_V21_ARMED_MOBS_REAL_INTERACTION_CAPTURE_PASS");
     }
''')
p.write_text(s,"utf8")
print("V179_V21_EQUIPMENT_NOT_CARGO_SOURCE_PASS")
