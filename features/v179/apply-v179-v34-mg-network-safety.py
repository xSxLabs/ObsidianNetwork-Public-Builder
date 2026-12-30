#!/usr/bin/env python3
"""Use a bounded native play payload rather than repeated chat commands."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
p=J/"powerarmor/V34MicroMgTrigger.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.powerarmor;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import com.mojang.logging.LogUtils;
import java.util.WeakHashMap;

/** A trigger request carries no client-supplied damage, FE or target. */
public record V34MicroMgTrigger() implements CustomPacketPayload{
 public static final V34MicroMgTrigger INSTANCE=new V34MicroMgTrigger();
 public static final Type<V34MicroMgTrigger> TYPE=new Type<>(Identifier.fromNamespaceAndPath("obsidiannetwork","micro_mg_trigger_v34"));
 public static final StreamCodec<RegistryFriendlyByteBuf,V34MicroMgTrigger> CODEC=StreamCodec.unit(INSTANCE);
 @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 private static final WeakHashMap<ServerPlayer,Integer> ATTEMPTS=new WeakHashMap<>();
 private static final WeakHashMap<ServerPlayer,Integer> WARNINGS=new WeakHashMap<>();
 @EventBusSubscriber(modid="obsidiannetwork")
 public static final class Handler{
  @SubscribeEvent public static void register(RegisterPayloadHandlersEvent e){
   e.registrar("1").playToServer(TYPE,CODEC,(payload,ctx)->{
    if(!(ctx.player() instanceof ServerPlayer player)||player.isRemoved()||!player.isAlive()||player.isSpectator())return;
    int tick=player.level().getServer().getTickCount();
    Integer prior=ATTEMPTS.put(player,tick);
    if(prior!=null&&prior==tick)return;
    try{
     // Existing server authority still validates mode, full armor, installed
     // module, FE, projectile spawn, and the original firing cooldown.
     V176MicroMgFire.fire(player);
    }catch(RuntimeException ex){
     Integer last=WARNINGS.get(player);
     if(last==null||tick-last>=200||tick<last){
      WARNINGS.put(player,tick);
      LogUtils.getLogger().warn("Micro MG trigger rejected for {}",player.getUUID(),ex);
     }
    }
   });
  }
 }
}
''',"utf8")
p=J/"client/V176MicroMgFireClient.java";s=p.read_text("utf8")
old='mc.player.connection.sendCommand("powerarmor fire")'
assert s.count(old)==1,("MG command anchor",s.count(old))
s=s.replace(old,'net.neoforged.neoforge.client.network.ClientPacketDistributor.sendToServer(dev.obsidiannetwork.powerarmor.V34MicroMgTrigger.INSTANCE)')
p.write_text(s,"utf8")
# Existing commands remain available for explicit user commands and tests;
# the held-fire path no longer enters vanilla chat/command spam accounting.
assert 'sendCommand("powerarmor fire")' not in s
print("V34_MICRO_MG_NATIVE_PAYLOAD_NO_CHAT_SPAM_SINGLE_ATTEMPT_PER_PLAYER_TICK_SOURCE_PASS")
