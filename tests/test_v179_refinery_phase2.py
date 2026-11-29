#!/usr/bin/env python3
"""Fail-closed checks for the reconstructed refinement assets and tick guards."""
import json,os,unittest
from pathlib import Path
from PIL import Image
class Phase2(unittest.TestCase):
 def test_resources(self):
  r=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork"
  p=r/"models/block/ore_refinery.json";m=json.loads(p.read_text())
  self.assertEqual(len(m["elements"]),5)
  self.assertEqual(sum(len(e["faces"]) for e in m["elements"]),22)
  for e in m["elements"]:
   self.assertTrue(e["faces"])
   for f in e["faces"].values():
    self.assertIn(f["texture"][1:],m["textures"])
  for t in m["textures"].values():
   with Image.open(r/"textures"/(t.split(":")[1]+".png")) as im:
    self.assertEqual(im.size,(32,32));self.assertEqual(im.convert("RGBA").getchannel("A").getextrema(),(255,255))
  paths=sorted((r/"textures/item").glob("refined_*_dust.png"))
  self.assertEqual(len(paths),24)
  pixels=set()
  for p in paths:
   with Image.open(p) as im:
    self.assertEqual(im.size,(16,16));self.assertEqual(im.mode,"RGBA")
    self.assertEqual(im.getchannel("A").getextrema(),(0,255));pixels.add(im.tobytes())
   self.assertTrue((r/"items"/(p.stem+".json")).is_file())
  self.assertEqual(len(pixels),24)
 def test_idle_and_conservation(self):
  j=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/refinery/V179OreRefineryBE.java"
  s=j.read_text()
  for marker in ("inputMask==0","!be.inputDirty&&now<be.nextInputProbe","if(be.outputBlocked)return;",
   "inventoryChanged(index)","inventoryChanged(i)","rebuildInventoryHints();","if(!be.hasOutputRoom(resultStack))",
   "if(remaining!=0)return;","consume(raw,tx)!=1","energyJournal.updateSnapshots(tx);be.energy-=ENERGY_COST;","tx.commit();"):
   self.assertIn(marker,s)
  self.assertLess(s.index("if(be.inputMask==0)"),s.index("if(!be.enabled(world,p))"))
  self.assertLess(s.index("if(!be.hasOutputRoom(resultStack))"),s.index("try(Transaction tx=Transaction.openRoot())"))
if __name__=="__main__":unittest.main()
