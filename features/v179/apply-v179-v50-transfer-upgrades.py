#!/usr/bin/env python3
"""v50: only the four network transfer ports, not conduits.
Keep legacy <=16 transfer budgets and add 50% per upgrade family at 32.
"""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def sub(s,pattern,replacement,count=1):
 s,n=re.subn(pattern,replacement,s)
 assert n==count,(pattern,n,count)
 return s
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");v=fn(s);assert v!=s,rel;p.write_text(v,"utf8")
def caps(s):
 # Setters and direct installation, never touch filters or tick intervals.
 s=sub(s,r'((?:this\.)?(?:speedUpgrades|stackUpgrades)\s*=\s*Math\.max\(\s*0\s*,\s*Math\.min\(\s*)(?:4|16)(\s*,)',r'\g<1>32\2',2)
 s=re.sub(r'((?:this\.)?(?:speedUpgrades|stackUpgrades)\s*<\s*)(?:4|16)\b',r'\g<1>32',s)
 s=re.sub(r'((?:this\.)?(?:speedUpgrades|stackUpgrades)\s*>=\s*)(?:4|16)\b',r'\g<1>32',s)
 return s
# Integer fixed-point factors: 32/32 at <=16, 48/32 at 32.
# Scale both the byte/item budget and the number of inspected keys/slots.
for name in ("Importer","Exporter"):
 def item(s):
  s=caps(s)
  s=sub(s,r'int\s+itemBudget\s*=\s*64\s*\*\s*Math\.max\(\s*1\s*,\s*Math\.min\(\s*16\s*,\s*be\.stackUpgrades\s*\)\s*\)\s*;', 
   'int v50SpeedFactor=32+Math.max(0,Math.min(32,be.speedUpgrades)-16);\n         int v50StackFactor=32+Math.max(0,Math.min(32,be.stackUpgrades)-16);\n         int itemBudget=64*Math.max(1,Math.min(16,be.stackUpgrades))*v50StackFactor*v50SpeedFactor/1024;\n         int v50SlotBudget=(16*v50StackFactor*v50SpeedFactor+1023)/1024;')
  s=sub(s,r'(be\.runtime\.runCycle\(new MinecraftExternalItemPort\(handler,\s*new MinecraftItemStackCodec\(server\.registryAccess\(\)\)\),\s*)16(\s*,\s*itemBudget\);)',r'\g<1>v50SlotBudget\2')
  return s
 edit("blockentity/"+name+"BlockEntity.java",item)
def fluid(s):
 s=caps(s)
 # Old cadence reaches one operation per tick; extend the amount, not tick frequency.
 s=sub(s,r'(private\s+int\s+configuredAmount\s*\(\s*\)\s*\{\s*)return\s+[^;]+;', 
 r'\g<1>int speedFactor=32+Math.max(0,Math.min(32,speedUpgrades)-16);int stackFactor=32+Math.max(0,Math.min(32,stackUpgrades)-16);return Math.min(64000,250*(1+Math.min(16,stackUpgrades)*4)*speedFactor*stackFactor/1024);')
 return s
edit("blockentity/FluidPortBlockEntity.java",fluid)
for name in ("TransferNodeMenu","FluidPortMenu"):
 def menu(s):
  s=sub(s,r'(public\s+int\s+getMaxStackSize\s*\(\s*\)\s*\{\s*return\s+)(?:4|16)(\s*;)',r'\g<1>32\2',2)
  s=sub(s,r'Math\.min\(\s*(?:4|16)\s*,\s*([A-Za-z_]\w*\.getCount\(\))\s*\)',r'Math.min(32,\1)',2)
  s=sub(s,r'(return\s+(?:this\.)?removeItem\(\s*[A-Za-z_]\w*\s*,\s*)(?:[A-Za-z_]\w*\s*==\s*1\s*\?\s*16\s*:\s*4|4|16)(\s*\);)',r'\g<1>32\2')
  return s
 edit("menu/"+name+".java",menu)
# Source contracts and integer budget verification.
def factor(n):return 32+max(0,min(32,n)-16)
assert factor(16)==32 and factor(32)==48
assert 64*16*factor(32)*factor(16)//1024==1536
assert 64*16*factor(32)*factor(32)//1024==2304
assert 250*(1+16*4)*factor(32)*factor(32)//1024==36562
print("V50_TRANSFER_PORTS_32_SPEED_AND_STACK_150_PERCENT_BUDGET_PASS")
