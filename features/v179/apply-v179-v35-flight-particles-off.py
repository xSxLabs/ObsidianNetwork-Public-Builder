#!/usr/bin/env python3
"""Flight particle preference is client-local and defaults OFF.
Keep actual 3D repulsor exhaust geometry visible independently."""
import os,json,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
p=J/"powerarmor/PowerArmorCreativeFlightJets.java"
s=p.read_text("utf8")
assert "sendParticles(" in s and "V176CreativeFlightParticlesServer.enabled(" in s
# Remove the duplicate broadcast emitter and its event subscription, not
# any flight physics or the client-side 3D repulsor rendering.
p.write_text('''package dev.obsidiannetwork.powerarmor;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
/** Legacy compatibility entry point. Flight particles are viewer-local. */
public final class PowerArmorCreativeFlightJets {
 private PowerArmorCreativeFlightJets(){}
 public static void onPlayerTick(PlayerTickEvent.Post event){}
}
''',"utf8")
p=J/"powerarmor/V176CreativeFlightParticlesServer.java"
assert "VISIBLE" in p.read_text("utf8")
p.write_text('''package dev.obsidiannetwork.powerarmor;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.network.chat.Component;
/** Legacy command cannot override another client's visual preference. */
public final class V176CreativeFlightParticlesServer {
 private V176CreativeFlightParticlesServer(){}
 public static boolean enabled(ServerPlayer player){return false;}
 public static int toggle(ServerPlayer player){
  player.sendOverlayMessage(Component.literal("Use the Creative Flight Particles keybind."));
  return 1;
 }
}
''',"utf8")
p=J/"client/V176CreativeFlightParticles.java"
s=p.read_text("utf8")
assert "private static boolean enabled=false;" in s
s,n=re.subn(r'   if\(mc\.player!=null && mc\.player\.connection!=null\)\s*\n\s*(?:dev\.obsidiannetwork\.client\.V35PlayerActionClient\.send|mc\.player\.connection\.sendCommand)\("powerarmor flightparticles"\);','',s)
assert n==1,("flight toggle packet anchor",n)
s=s.replace("  while(TOGGLE.consumeClick()){","  while(TOGGLE.consumeClick()){\n   if(Minecraft.getInstance().player==null)continue;")
assert "powerarmor flightparticles" not in s
p.write_text(s,"utf8")
# Existing client-only emissions obey the same OFF-by-default flag.
s=(J/"client/V29RepulsorEffects.java").read_text("utf8")
assert "if(!V176CreativeFlightParticles.enabled()||p.isInvisible())" in s
s=(J/"client/PowerArmorBuild98Client.java").read_text("utf8")
assert "if(!V176CreativeFlightParticles.enabled())continue;" in s
# Deliberately do not gate the 3D thruster model, animated exhaust or pose.
s=(J/"client/V28RepulsorLayer.java").read_text("utf8")
assert "if(mode==0)return;" in s and "V176CreativeFlightParticles.enabled()" not in s
for lang in ("en_us","de_de"):
 p=R/"assets/obsidiannetwork/lang"/(lang+".json");d=json.loads(p.read_text("utf8"))
 d["key.obsidiannetwork.creative_flight_particles"]="Creative Flight Particles"
 p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n","utf8")
print("V35_FLIGHT_PARTICLES_DEFAULT_OFF_NO_SERVER_BROADCAST_3D_THRUSTERS_UNCHANGED_PASS")
