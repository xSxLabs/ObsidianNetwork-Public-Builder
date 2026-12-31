#!/usr/bin/env python3
"""Route internal UI/key actions through bounded play payloads, not chat.
Original command source and command event, no OP elevation or spam bypass for chat."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def add(rel,source):
 p=J/rel;assert not p.exists();p.parent.mkdir(parents=True,exist_ok=True);p.write_text(source,"utf8")
add("network/V35PlayerAction.java",r'''package dev.obsidiannetwork.network;

import java.util.Map;
import java.util.Set;
import java.util.WeakHashMap;
import com.mojang.logging.LogUtils;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

/** Strictly limited to existing player-owned mod actions. Never executes
 * arbitrary vanilla commands or grants command source permissions. */
public record V35PlayerAction(String action) implements CustomPacketPayload{
 public static final int MAX_LENGTH=512;
 public static final Type<V35PlayerAction> TYPE=new Type<>(Identifier.fromNamespaceAndPath("obsidiannetwork","player_action_v35"));
 public static final StreamCodec<RegistryFriendlyByteBuf,V35PlayerAction> CODEC=StreamCodec.of(
    (b,p)->b.writeUtf(p.action(),MAX_LENGTH),b->new V35PlayerAction(b.readUtf(MAX_LENGTH)));
 @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 private static final Set<String> ARMOR=Set.of("upgrades","reactor open","reactor toggle","animation modular","animation classic","animation nanotech","attack","follow","turret","sleep","flightparticles","flymodule","repulsor","nightvision");
 private static final Set<String> BACKPACK=Set.of("open","search","previous","next","magnet","magnettoggle","sort","scroll","page","filter","take");
 private static final Set<String> CLAIMS=Set.of("claim","unclaim","load","unload","trust","untrust","trusted","team");
 private static final Set<String> TEAM=Set.of("list","invite","accept","leave","kick","disband","name","decline","create");
 private static final Set<String> WIRELESS=Set.of("create","rename","delete");
 public static boolean allowed(String action){
  if(action==null||action.isEmpty()||action.length()>MAX_LENGTH||!action.equals(action.strip()))return false;
  for(int i=0;i<action.length();i++)if(Character.isISOControl(action.charAt(i)))return false;
  int sep=action.indexOf(' ');if(sep<1)return false;
  String root=action.substring(0,sep),rest=action.substring(sep+1);
  if(rest.isEmpty())return false;
  int next=rest.indexOf(' ');String verb=next<0?rest:rest.substring(0,next);
  return switch(root){
   case "powerarmor"->ARMOR.contains(rest);
   case "networkbackpack"->BACKPACK.contains(verb);
   case "powerterminal"->verb.equals("toggle");
   case "wirelessnet"->WIRELESS.contains(verb);
   case "xsxchunks"->CLAIMS.contains(verb)&&(!verb.equals("team")||
      (next>=0&&TEAM.contains(rest.substring(next+1).split(" ",2)[0])));
   default->false;
  };
 }
 private static final class Budget{
  int tick=Integer.MIN_VALUE,used,window=Integer.MIN_VALUE,count,warning=Integer.MIN_VALUE;
  boolean take(int now){
   if(now!=tick){tick=now;used=0;}
   if(window==Integer.MIN_VALUE||now<window||(long)now-window>=20){window=now;count=0;}
   if(used>=8||count>=40)return false;
   used++;count++;return true;
  }
 }
 // Access on the server game thread; no per-tick map sweep or player retention.
 private static final Map<ServerPlayer,Budget> BUDGET=new WeakHashMap<>();
 @EventBusSubscriber(modid="obsidiannetwork")
 public static final class Handler{
  @SubscribeEvent public static void register(RegisterPayloadHandlersEvent event){
   event.registrar("1").playToServer(TYPE,CODEC,(packet,context)->{
    if(!(context.player() instanceof ServerPlayer p)||p.isRemoved()||!p.isAlive()||p.isSpectator())return;
    if(!allowed(packet.action()))return;
    var server=p.level().getServer();
    int tick=server.getTickCount();
    Budget budget=BUDGET.computeIfAbsent(p,key->new Budget());
    if(!budget.take(tick))return;
    try{
     // The regular player source retains the original permission level,
     // claim/ownership checks, command parsing and NeoForge CommandEvent.
     // Do not call withPermission, console, or an elevated fake player.
     var commands=server.getCommands();
     var parsed=commands.getDispatcher().parse(packet.action(),p.createCommandSourceStack());
     commands.performCommand(parsed,packet.action());
    }catch(RuntimeException ex){
     if(budget.warning==Integer.MIN_VALUE||tick<budget.warning||(long)tick-budget.warning>=200){
      budget.warning=tick;
      LogUtils.getLogger().warn("Rejected internal player action for {}",p.getUUID(),ex);
     }
    }
   });
  }
 }
 public static void regression(){
  for(String s:new String[]{"powerarmor attack","networkbackpack search diamond","powerterminal toggle 0 1 2 3 4 5","xsxchunks team list","xsxchunks claim 1 2","wirelessnet rename abc New name"})
   if(!allowed(s))throw new IllegalStateException("Valid mod action rejected: "+s);
  for(String s:new String[]{"op Player","execute as Player run op Player","powerarmor compat","powerarmor fire","xsxchunks team admin","networkbackpack admin","wirelessnet admin","powerarmor attack\nop Player","/powerarmor attack","powerarmor attack "+"x".repeat(512)})
   if(allowed(s))throw new IllegalStateException("Unexpected mod action allowed");
  Budget b=new Budget();
  for(int t=0;t<5;t++)for(int i=0;i<8;i++)if(!b.take(t))throw new IllegalStateException("Action budget too small");
  if(b.take(5)||!b.take(20))throw new IllegalStateException("Action budget failed to limit/recover");
  System.out.println("V35_PLAYER_ACTION_ALLOWLIST_BUDGET_REGRESSION_PASS");
 }
}
''')
add("client/V35PlayerActionClient.java",r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.network.V35PlayerAction;
import net.minecraft.client.Minecraft;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
public final class V35PlayerActionClient{
 private V35PlayerActionClient(){}
 public static void send(String action){
  var mc=Minecraft.getInstance();
  if(mc.player==null||mc.getConnection()==null||!V35PlayerAction.allowed(action))return;
  ClientPacketDistributor.sendToServer(new V35PlayerAction(action));
 }
}
''')
# Replace only the mod's own compiled client command call sites. No changes to
# Minecraft's packet listener, player chat or other mods.
expected={"NetworkActionWheelClient","V176AttackModeClient","V176BackpackKeyClient","V176BackpackScreen","V176CompanionClient","V176CreativeFlightParticles","V176PowerMonitorScreen","V176PowerSleepClient","V177JarvisSettingsScreen","V178ClaimTeamScreen","V178ClaimsClient","V178ClaimsTeamScreen","V178FlyModuleClient","V179BackpackMagnetWheelClient","V27RepulsorClient","WirelessNetworkScreen","PowerArmorExitKeyClient"}
pattern=r"\b(?:[A-Za-z_$][\w$]*\.)*(?:connection|getConnection\(\))\.sendCommand\s*\("
found=set()
for p in J.rglob("*.java"):
 s=p.read_text("utf8")
 if not re.search(r"\.sendCommand\s*\(",s):continue
 assert p.stem in expected,("unexpected client command",str(p))
 s,n=re.subn(pattern,"dev.obsidiannetwork.client.V35PlayerActionClient.send(",s)
 assert n>0 and not re.search(r"\.sendCommand\s*\(",s),("unconverted command",str(p))
 p.write_text(s,"utf8");found.add(p.stem)
 print("V35_MIGRATED_ACTIONS",p.stem,n)
assert found==expected,("action audit drift",expected-found,found-expected)
# Existing test invokes its dedicated-server regression in the same branch.
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
a="dev.obsidiannetwork.core.V32EnergyMiningContinuity.regression();"
assert s.count(a)==1
p.write_text(s.replace(a,a+"\n     dev.obsidiannetwork.network.V35PlayerAction.regression();"),"utf8")
print("V35_ALL_INTERNAL_CLIENT_COMMAND_PACKETS_REMOVED_NON_OP_SOURCE_GUARDED_PASS")

# Isolate recoverable failures on the entire existing serverbound payload surface.
# Do not weaken protocol/codec checks, permission checks or explicit denials.
add("network/V35PayloadSafety.java",r'''package dev.obsidiannetwork.network;
import com.mojang.logging.LogUtils;
import java.util.WeakHashMap;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.handling.IPayloadHandler;

/** All registered gameplay request handlers already run on the main thread.
 * Bound actual handler work, and contain recoverable handler exceptions. */
public final class V35PayloadSafety{
 private V35PayloadSafety(){}
 private static final int MAX_PER_TICK=128;
 private static final class State{
  int tick=Integer.MIN_VALUE,count,warning=Integer.MIN_VALUE;
  boolean accept(int now){
   if(now!=tick){tick=now;count=0;}
   if(count>=MAX_PER_TICK)return false;
   count++;return true;
  }
 }
 private static final WeakHashMap<ServerPlayer,State> STATES=new WeakHashMap<>();
 public static <T extends CustomPacketPayload> IPayloadHandler<T> guard(IPayloadHandler<T> handler){
  return (packet,context)->{
   if(!(context.player() instanceof ServerPlayer p)||p.isRemoved())return;
   State state=STATES.computeIfAbsent(p,key->new State());
   int tick=p.level().getServer().getTickCount();
   if(!state.accept(tick))return;
   try{handler.handle(packet,context);}
   catch(RuntimeException ex){
    if(state.warning==Integer.MIN_VALUE||tick<state.warning||(long)tick-state.warning>=200){
     state.warning=tick;
     LogUtils.getLogger().warn("Rejected gameplay request {} from {}",packet.type().id(),p.getUUID(),ex);
    }
   }
  };
 }
 public static void regression(){
  State s=new State();
  for(int i=0;i<MAX_PER_TICK;i++)if(!s.accept(100))throw new IllegalStateException("Normal request burst rejected");
  if(s.accept(100)||!s.accept(101))throw new IllegalStateException("Payload work budget failed");
 }
}
''')
# Match top-level Java arguments without splitting lambda bodies or quoted text.
# Insert around the third (serverbound handler) only, preserving registration
# generics, codecs, method references and the client side of bidirectional types.
token=re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[(),{}\[\]]',re.S)
call=re.compile(r'\.(playToServer|playBidirectional)\s*\(')
wrapped=0
for p in J.rglob("*.java"):
 s=p.read_text("utf8")
 edits=[]
 for m in call.finditer(s):
  depth=0;starts=[m.end()];ends=[]
  for t in token.finditer(s,m.end()):
   k=t.group()
   if k in ("(","{","["):depth+=1
   elif k in (")","}","]"):
    if depth==0:
     assert k==")",(p,m.start())
     ends.append(t.start());break
    depth-=1
   elif k=="," and depth==0:
    ends.append(t.start());starts.append(t.end())
  assert len(ends) in (3,4) and len(starts)==len(ends),(p,m.start(),len(ends))
  a,b=starts[2],ends[2]
  assert s[a:b].strip() and s[a:b].strip()!="null",(p,m.start())
  edits.append((a,b))
 for a,b in reversed(edits):
  s=s[:a]+"dev.obsidiannetwork.network.V35PayloadSafety.guard("+s[a:b]+")"+s[b:]
 if edits:
  p.write_text(s,"utf8")
  wrapped+=len(edits)
  print("V35_GUARDED_SERVERBOUND",p.relative_to(J),len(edits))
assert wrapped==30,("serverbound registration audit drift",wrapped)
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
a="dev.obsidiannetwork.network.V35PlayerAction.regression();"
assert s.count(a)==1
p.write_text(s.replace(a,a+"\n     dev.obsidiannetwork.network.V35PayloadSafety.regression();"),"utf8")
print("V35_GAMEPLAY_HANDLER_EXCEPTION_AND_REQUEST_BUDGET_SOURCE_PASS")
