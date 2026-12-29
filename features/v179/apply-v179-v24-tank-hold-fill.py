#!/usr/bin/env python3
"""Repeat portable Network Tank source pickup while the normal use key is held.
No custom packets, no permanent player ticker, no multi-source scanning.
"""
import os,re
from pathlib import Path
p=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/item/NetworkTankBlockItem.java"
s=p.read_text("utf8")
assert "xsxStartFill" not in s
# Preserve the existing native BucketPickup and exact fluid/capacity handling.
# Both the air-use and block-use paths start a normal held-item use session.
s,n=re.subn(r'\breturn\s+(?:this\.)?pickupSource\s*\(', "return xsxStartFill(",s)
assert n==2,("tank pickup call sites",n)
# Enforce the same claim/loaded-chunk guard on first and repeated pickup.
m=re.search(r'private\s+(?:[\w.]+\.)?InteractionResult\s+pickupSource\s*\(\s*(?:[\w.]+\.)?Level\s+(\w+)\s*,\s*(?:[\w.]+\.)?Player\s+(\w+)\s*,\s*(?:[\w.]+\.)?InteractionHand\s+\w+\s*,\s*(?:[\w.]+\.)?ItemStack\s+\w+\s*,\s*(?:[\w.]+\.)?BlockPos\s+(\w+)\s*,\s*(?:[\w.]+\.)?Direction\s+\w+\s*\)\s*\{',s)
assert m,"tank pickup declaration"
w,player,pos=m.groups()
s=s[:m.end()]+f'''
      if ({w} instanceof net.minecraft.server.level.ServerLevel world
          && (!world.hasChunkAt({pos}) || !dev.obsidiannetwork.claims.V178Claims.mayModify(world,{pos},{player}.getUUID())))
         return net.minecraft.world.InteractionResult.FAIL;
'''+s[m.end():]
i=s.rfind("}")
assert i>=0
s=s[:i]+r'''
   private net.minecraft.world.InteractionResult xsxStartFill(
       net.minecraft.world.level.Level world,net.minecraft.world.entity.player.Player player,
       net.minecraft.world.InteractionHand hand,net.minecraft.world.item.ItemStack stack,
       net.minecraft.core.BlockPos pos,net.minecraft.core.Direction face) {
      var result=pickupSource(world,player,hand,stack,pos,face);
      // Keep the exact stack in use: its stored-fluid data changes in place.
      if(result==net.minecraft.world.InteractionResult.SUCCESS && !player.isShiftKeyDown())
         player.startUsingItem(hand);
      return result;
   }

   @Override public int getUseDuration(net.minecraft.world.item.ItemStack stack,
       net.minecraft.world.entity.LivingEntity user) {
      return bucketMode(stack)?72000:0;
   }

   @Override public void onUseTick(net.minecraft.world.level.Level world,
       net.minecraft.world.entity.LivingEntity user,net.minecraft.world.item.ItemStack stack,int remaining) {
      if(!(user instanceof net.minecraft.world.entity.player.Player player))return;
      var hand=player.getUsedItemHand();
      if(player.isShiftKeyDown()||!player.isAlive()||player.isSpectator()
          ||player.getItemInHand(hand)!=stack||!bucketMode(stack)){
         player.stopUsingItem();
         return;
      }
      if(world.isClientSide()||remaining%4!=0)return;
      // Native use-release packets stop this session. Raycast only once
      // every four ticks, so looking around or moving does not drain a stale
      // source. Temporarily missing source (water refilling) may recover.
      var hit=getPlayerPOVHitResult(world,player,net.minecraft.world.level.ClipContext.Fluid.SOURCE_ONLY);
      if(hit.getType()!=net.minecraft.world.phys.HitResult.Type.BLOCK)return;
      var result=pickupSource(world,player,hand,stack,hit.getBlockPos(),hit.getDirection());
      if(result==net.minecraft.world.InteractionResult.FAIL)player.stopUsingItem();
   }
'''+s[i:]
assert "remaining%4!=0" in s and "player.startUsingItem(hand)" in s
assert "world.hasChunkAt(" in s and "V178Claims.mayModify(" in s
p.write_text(s,"utf8")
print("V179_V24_TANK_NATIVE_HELD_SOURCE_PICKUP_PASS")
