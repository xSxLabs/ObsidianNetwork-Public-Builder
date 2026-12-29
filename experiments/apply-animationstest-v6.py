#!/usr/bin/env python3
"""v6 follow-up to modular engine. Hide the real Gecko suit while preview owns its visuals."""
import os,json
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
A=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
p=J/"powerarmor/PowerArmorStand.java"
s=p.read_text("utf8")
a='   int transition=entityData.get(TRANSITION);'
assert s.count(a)==1
s=s.replace(a,a+'''
   // Invisible item-owning stand remains alive; its Gecko model must not
   // render as a second closed suit inside the open cosmetic preview.
   if(isInvisible())return state.setAndContinue(RawAnimation.begin().thenPlay("animation.power_armor.hidden_stand"));
''',1)
# Explicit closed pose resets root scale after a cancelled preview, even
# when Gecko retains the last animation transform in the controller.
a="   if(transition==0)return PlayState.STOP;"
assert s.count(a)==1
s=s.replace(a,'   if(transition==0)return state.setAndContinue(RawAnimation.begin().thenPlay("animation.power_armor.visible_stand"));',1)
p.write_text(s,"utf8")
# Do not let legacy orphan recovery restore a stand while a modular job
# legitimately owns its temporary visual state.
p=J/"powerarmor/PowerArmorEntrySequence655.java";s=p.read_text("utf8")
import re
# No classic entry or orphan restoration can run while this exact owner
# has an active modular job. The original tick routine remains unchanged
# for all other players, including its recovery path after logout/reload.
m=re.search(r'public static void tick\(PlayerTickEvent\.Post\s+(\w+)\)\s*\{\s*if\s*\(!\(\1\.getEntity\(\)\s+instanceof\s+ServerPlayer\s+(\w+)\)\)\s*return\s*;',s)
assert m,"classic entry tick guard anchor"
s=s[:m.end()]+"\n  if(V5ModularSequence.busy("+m.group(2)+"))return;"+s[m.end():]
p.write_text(s,"utf8")
# Keep vanilla invisibility status on exit untouched, and the cosmetic
# visual-only armor suppression provided by the v5 client guard.
for mk in range(1,25):
 p=A/"geckolib/animations/entity"/f"power_armor_visual_mk{mk}.animation.json"
 doc=json.loads(p.read_text("utf8"));a=doc["animations"]
 for mode,scale in (("hidden_stand",0),("visible_stand",1)):
  a["animation.power_armor."+mode]={"animation_length":1.0,"loop":True,"bones":{"root":{"scale":{"0.0":{"vector":[scale]*3,"easing":"linear"},"1.0":{"vector":[scale]*3,"easing":"linear"}}}}}
 p.write_text(json.dumps(doc,separators=(",",":"))+"\n","utf8")
# Additional fixture: both directions launch lower modules before helmets.
p=J/"build103/V179RefineryGameTests.java";s=p.read_text("utf8")
a='System.out.println("ANIMATIONSTEST_V5_MODULAR_FLIGHT_RULES_PASS");'
assert s.count(a)==1
s=s.replace(a,r'''
        for(boolean deploy6:new boolean[]{true,false}){
         if(dev.obsidiannetwork.powerarmor.V5ModularSequence.progress(10,0,deploy6)<=0
            ||dev.obsidiannetwork.powerarmor.V5ModularSequence.progress(10,11,deploy6)!=0)
          throw new IllegalStateException("Modular boots-first order");
        }
        System.out.println("ANIMATIONSTEST_V6_BOOTS_FIRST_BOTH_DIRECTIONS_PASS");
'''+a,1)
p.write_text(s,"utf8")
print("ANIMATIONSTEST_V6_GECKO_STAND_HIDE_AND_BOOT_FIRST_SOURCE_PASS")
