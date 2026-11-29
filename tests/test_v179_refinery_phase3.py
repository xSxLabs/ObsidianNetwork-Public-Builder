#!/usr/bin/env python3
import json,os,unittest
from pathlib import Path
class Phase3(unittest.TestCase):
 def test_sources(self):
  j=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
  menu=(j/"refinery/V179OreRefineryMenu.java").read_text()
  self.assertIn("addDataSlots(synced)",menu)
  self.assertIn("machine.stillValid(p)",menu)
  self.assertIn("index==18?16:64",menu)
  creator=(j/"menu/TemplateCreatorMenu.java").read_text()
  self.assertIn("if(type==4)",creator)
  self.assertIn("Math.floorMod(value, 5)",creator)
  self.assertIn("codec.describe(raw),1",creator)
  self.assertIn("codec.describe(dust),2",creator)
  svc=(j/"platform/MinecraftAutocraftingService.java").read_text()
  self.assertIn("t.outputCount()!=2",svc)
  self.assertIn("!ItemStack.isSameItemSameComponents(wanted,new ItemStack(material.dust().get()))",svc)
  self.assertIn("instanceof dev.obsidiannetwork.refinery.V179OreRefineryBE",svc)
  self.assertIn("this.startGenericBatch(",svc)
  jei=(j/"compat/jei/V179RefineryJeiPlugin.java").read_text()
  for x in ("@JeiPlugin","r.addRecipes(TYPE,rows)","registerRecipeCatalysts","setStandardSlotBackground","row.output()"):
   self.assertIn(x,jei)
  self.assertNotIn("registerTick",jei)
 def test_english(self):
  r=Path(os.environ["V1_RESOURCE_ROOT"])/"assets/obsidiannetwork/lang"
  en=json.loads((r/"en_us.json").read_text());de=json.loads((r/"de_de.json").read_text())
  keys=[k for k in en if k.startswith("item.obsidiannetwork.refined_") or k=="block.obsidiannetwork.ore_refinery" or k.startswith("gui.obsidiannetwork.refinery.")]
  self.assertEqual(len(keys),31)
  for k in keys:self.assertEqual(en[k],de[k])
if __name__=="__main__":unittest.main()
