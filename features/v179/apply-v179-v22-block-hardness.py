#!/usr/bin/env python3
"""v22: fast hand breaking, without changing loot requirements or blast resistance."""
import os
from pathlib import Path

J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
p=J/"mixin/V179BlockHardnessMixin.java"
s=p.read_text("utf8")
old='  else if(!path.endsWith("_ore"))destroySpeed=Math.max(destroySpeed,5F);'
assert s.count(old)==1,"V22 hardness anchor"
s=s.replace(old,'''  else destroySpeed=xsxV22HandHardness(destroySpeed,state.requiresCorrectToolForDrops());
 }
 // Vanilla mining progress divides by 100 for an incorrect tool and by
 // 30 otherwise. With bare hands (speed 1), these caps target 30 ticks
 // at 20 TPS. Preserve blocks that already break faster than that.
 @Unique private static float xsxV22HandHardness(float original,boolean requiresTool){
  return Math.min(original,requiresTool?.3F:1F);''',1)
assert 'destroySpeed=.01F;' in s
assert 'destroySpeed<0||block instanceof LiquidBlock' in s
p.write_text(s,"utf8")
# The v19 loaded-world harvest fixture must now expect the deliberately
# changed ore hardness, but still enforce its original pickaxe drop rules.
t=J/"build103/V179RefineryGameTests.java"
test=t.read_text("utf8")
old_test="if(ore19.getDestroySpeed(w,p18)!=3.0F||deep19.getDestroySpeed(w,p18)!=4.5F)"
assert test.count(old_test)==1,"uranium harvest hardness fixture"
test=test.replace(old_test,"if(ore19.getDestroySpeed(w,p18)!=.3F||deep19.getDestroySpeed(w,p18)!=.3F)",1)
assert 'v19 uranium harvest tier' in test
t.write_text(test,"utf8")
print("V179_V22_HAND_BREAK_30_TICKS_CABLES_UNCHANGED_SOURCE_PASS")
# Exercise the actual generated hardness function with a standalone Java test.
import re,subprocess,tempfile
m=re.search(r'private static float xsxV22HandHardness\(float original,boolean requiresTool\)\{[^}]+\}',s)
assert m
with tempfile.TemporaryDirectory() as d:
 q=Path(d)/"HardnessTest.java"
 q.write_text("public class HardnessTest {"+m.group(0)+"""
 public static void main(String[] args){
  for(float h:new float[]{1F,3F,5F,6F,50F}) {
   for(boolean required:new boolean[]{true,false}){
    float changed=xsxV22HandHardness(h,required);
    if(changed>h||changed<=0)throw new AssertionError("hardness range");
    int ticks=(int)Math.ceil(1F/(1F/changed/(required?100F:30F)));
    if(ticks>31)throw new AssertionError("hand mining duration "+ticks);
   }
  }
  if(xsxV22HandHardness(.05F,true)!=.05F||xsxV22HandHardness(0F,false)!=0F)
   throw new AssertionError("already fast blocks");
  System.out.println("V179_V22_HAND_BREAK_30_TICKS_RULES_PASS");
 }
}
""","utf8")
 subprocess.run(["javac",str(q)],check=True)
 subprocess.run(["java","-cp",d,"HardnessTest"],check=True)
