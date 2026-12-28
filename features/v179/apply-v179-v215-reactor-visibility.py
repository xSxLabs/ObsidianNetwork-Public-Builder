#!/usr/bin/env python3
"""v21.1: persistent, server-synced player reactor overlay preference."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b,1)
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def settings(s):
 a=" public static boolean reactor(Player p){"
 return once(s,a,r''' // Bit 16 is opt-out: old saved flags and new players default to visible.
 private static final int REACTOR_HIDDEN=16;
 public static boolean reactorVisible(Player p){return (flags(p)&REACTOR_HIDDEN)==0;}
 public static int setReactorVisible(ServerPlayer p,boolean visible){
  int old=flags(p),next=visible?(old&~REACTOR_HIDDEN):(old|REACTOR_HIDDEN);
  if(next!=old)p.setData(STATE,next);
  p.sendOverlayMessage(Component.literal("Arc Reactor: "+(visible?"ON":"OFF")));
  return 1;
 }
 public static int toggleReactorVisibility(ServerPlayer p){return setReactorVisible(p,!reactorVisible(p));}
'''+a)
edit("powerarmor/V179NanotechSettings.java",settings)
def commands(s):
 a='e.getDispatcher().register(Commands.literal("powerarmor")'
 return once(s,a,a+r'''
    .then(Commands.literal("reactor")
      .then(Commands.literal("toggle").executes(c->V179NanotechSettings.toggleReactorVisibility(c.getSource().getPlayerOrException())))
      .then(Commands.literal("on").executes(c->V179NanotechSettings.setReactorVisible(c.getSource().getPlayerOrException(),true)))
      .then(Commands.literal("off").executes(c->V179NanotechSettings.setReactorVisible(c.getSource().getPlayerOrException(),false))))''')
edit("powerarmor/PowerArmorCommands.java",commands)
def screen(s):
 a='   button(x,y+46,238,"Nanotech Animation (Experimental)",()->xsxSelect(true));'
 s=once(s,a,a+'\n   button(x,y+94,238,"Toggle Arc Reactor",()->xsxToggleReactor());')
 a=' private void xsxSelect(boolean nano){'
 s=once(s,a,r''' private void xsxToggleReactor(){
  var mc=net.minecraft.client.Minecraft.getInstance();
  if(mc.player!=null&&mc.player.connection!=null)
   mc.player.connection.sendCommand("powerarmor reactor toggle");
 }
'''+a)
 return once(s,'graphics.text(font,"Arc Reactor: Always Visible",this.width/2-116,y+76,0xff75d9ea);',
 'graphics.text(font,"Arc Reactor: "+(p==null||dev.obsidiannetwork.powerarmor.V179NanotechSettings.reactorVisible(p)?"ON":"OFF"),this.width/2-116,y+76,0xff75d9ea);')
edit("client/V177JarvisSettingsScreen.java",screen)
def render(s):
 s=once(s,'||!V179NanotechSettings.reactor(p))return;','||!V179NanotechSettings.reactorVisible(p)||!V179NanotechSettings.reactor(p))return;')
 # Reduce the remaining visible separation, retaining the native torso
 # transform and distinct depth for armor vs skin. No extra render passes.
 return once(s,"(armored?-3.55F:-2.34F)/16F","(armored?-3.35F:-2.12F)/16F")
edit("client/V179ArcReactorClient.java",render)
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
a='System.out.println("V179_V213_NANO_TRANSITION_STATE_PASS");'
s=once(s,a,r'''
       {
        boolean originalVisible215=dev.obsidiannetwork.powerarmor.V179NanotechSettings.reactorVisible(player18);
        boolean mode215=dev.obsidiannetwork.powerarmor.V179NanotechSettings.nanotech(player18);
        boolean stored215=dev.obsidiannetwork.powerarmor.V179NanotechSettings.storedVisual(player18);
        boolean presence215=dev.obsidiannetwork.powerarmor.V179NanotechSettings.reactor(player18);
        dev.obsidiannetwork.powerarmor.V179NanotechSettings.setReactorVisible(player18,false);
        dev.obsidiannetwork.powerarmor.V179NanotechSettings.markTransition(player18,true);
        dev.obsidiannetwork.powerarmor.V179NanotechSettings.markTransition(player18,false);
        dev.obsidiannetwork.powerarmor.V179NanotechSettings.markStored(player18,stored215);
        if(dev.obsidiannetwork.powerarmor.V179NanotechSettings.reactorVisible(player18)
           ||dev.obsidiannetwork.powerarmor.V179NanotechSettings.nanotech(player18)!=mode215
           ||dev.obsidiannetwork.powerarmor.V179NanotechSettings.storedVisual(player18)!=stored215
           ||dev.obsidiannetwork.powerarmor.V179NanotechSettings.reactor(player18)!=presence215)
         throw new IllegalStateException("Reactor visibility interferes with armor state");
        dev.obsidiannetwork.powerarmor.V179NanotechSettings.toggleReactorVisibility(player18);
        if(!dev.obsidiannetwork.powerarmor.V179NanotechSettings.reactorVisible(player18))
         throw new IllegalStateException("Reactor visibility toggle failed");
        dev.obsidiannetwork.powerarmor.V179NanotechSettings.setReactorVisible(player18,originalVisible215);
        System.out.println("V179_V215_REACTOR_VISIBILITY_INDEPENDENT_FLAGS_PASS");
       }
       '''+a)
p.write_text(s,"utf8")
print("V179_V215_JARVIS_REACTOR_VISIBILITY_AND_CHEST_OFFSET_SOURCE_PASS")
