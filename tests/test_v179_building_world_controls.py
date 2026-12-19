#!/usr/bin/env python3
"""Generate both feature overlays on minimal fixtures and verify their asset contracts."""
import json,os,runpy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
class V179BuildingWorldControls(unittest.TestCase):
 def test_generation(self):
  with tempfile.TemporaryDirectory() as tmp:
   base=Path(tmp);j=base/"java/dev/obsidiannetwork";r=base/"res";a=r/"assets/obsidiannetwork";d=r/"data/obsidiannetwork"
   (j/"schematic").mkdir(parents=True)
   (j/"registry").mkdir()
   (j/"registry/ModMenus.java").write_text("   public static final DeferredHolder<Example,Example> EXAMPLE = null;\n","utf8")
   (j/"ObsidianNetwork.java").write_text(
    "   public static final DeferredBlock<dev.obsidiannetwork.refinery.V179OreRefineryBlock> V179_ORE_REFINERY =\n"
    "   public static final DeferredItem<net.minecraft.world.item.Item> V179_BAKED_BREAD =\n"
    "            output.accept((ItemLike)V179_ORE_REFINERY_ITEM.get());\n"
    "            output.accept((ItemLike)V179_BAKED_BREAD.get());\n","utf8")
   (j/"schematic/V177SchematicStore.java").write_text("private static BlockState toState(String raw)","utf8")
   for loc in ("en_us","de_de"):
    p=a/"lang"/(loc+".json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text("{}")
   p=r/"data/minecraft/tags/block/mineable/pickaxe.json";p.parent.mkdir(parents=True);p.write_text('{"values":[]}')
   (a/"textures/block").mkdir(parents=True);(a/"textures/item").mkdir()
   Image.new("RGBA",(32,32),(20,20,25,255)).save(a/"textures/block/ore_refinery_front.png")
   with patch.dict(os.environ,{"V1_SOURCE_ROOT":str(base/"java"),"V1_RESOURCE_ROOT":str(r)}):
    for file in ("apply-v179-world-controllers.py","apply-v179-building-tools.py"):
     runpy.run_path(str(ROOT/"features/v179"/file))
   lang=json.loads((a/"lang/en_us.json").read_text())
   self.assertEqual(lang,json.loads((a/"lang/de_de.json").read_text()))
   for name,label,n in (("network_weather_controller","Network Weather Controller",3),("network_time_controller","Network Time Controller",4)):
    self.assertEqual(lang["block.obsidiannetwork."+name],label)
    self.assertEqual(len(json.loads((a/"blockstates"/(name+".json")).read_text())["variants"]),n*4)
    for k in range(n):
     self.assertTrue((a/"textures/block"/(name+"_"+str(k)+".png")).is_file())
    self.assertTrue((d/"loot_table/blocks"/(name+".json")).is_file())
    for face in ("side","back","top"):
     self.assertTrue((a/"textures/block"/(name+"_"+face+".png")).is_file())
   for name,label in (("network_building_wand","Network Building Wand"),("network_exchanger","Network Exchanger"),("network_copy_paster","Network Copy Paster")):
    self.assertEqual(lang["item.obsidiannetwork."+name],label)
    model=json.loads((a/"models/item"/(name+".json")).read_text())
    self.assertLessEqual(len(model["elements"]),24 if name=="network_building_wand" else 7)
    if name=="network_building_wand":self.assertGreaterEqual(len(model["elements"]),18)
    for texture in model["textures"].values():
     self.assertTrue((a/"textures"/(texture.split(":")[1]+".png")).is_file(),texture)
    self.assertEqual(json.loads((d/"recipe"/(name+".json")).read_text())["result"]["id"],"obsidiannetwork:"+name)
   for cls in ("V179WeatherControllerBlock","V179TimeControllerBlock"):
    s=(j/"worldcontrol"/(cls+".java")).read_text()
    self.assertIn("Commands.hasPermission(Commands.LEVEL_GAMEMASTERS)",s)
    self.assertEqual(s.count("performPrefixedCommand("),1)
    self.assertIn("if(id<0||id>=COMMANDS.length)return false;",s)
    self.assertIn("setValue(REDSTONE,1).setValue(POWERED,world.hasNeighborSignal(pos))",s)
    self.assertIn("neighborChanged(",s)
    self.assertIn("if(signal==state.getValue(POWERED))return;",s)
    self.assertIn("new V179WorldControlMenu",s)
    self.assertIn("if(redstone!=0&&signal)",s)
    self.assertLess(s.index("world.setBlock(pos,state.setValue(POWERED,signal),2)"),s.index("performPrefixedCommand("))
    self.assertIn("V178Claims.mayModify",s)
    self.assertNotIn("getTicker(",s)
    self.assertNotIn("withPermission(",s)
   menu=(j/"worldcontrol/V179WorldControlMenu.java").read_text()
   self.assertIn("clickMenuButton",menu)
   screen=(j/"client/V179WorldControlScreen.java").read_text()
   self.assertIn("Trigger: Redstone pulse",screen)
   self.assertIn("Signal: High - waiting for reset",screen)
   self.assertNotIn('button("Apply"',screen)
   self.assertNotIn("Falling Edge",screen)
   s=(j/"building/V179BuilderJobs.java").read_text()
   for contract in ("PER_TICK=16","if(JOBS.isEmpty())return;","V178Claims.mayModify","w.hasChunkAt(pos)","ItemAccess.forStack","EventHooks.onBlockPlace","restore(w,snapshots)","tx.commit()","j.missing.contains(required)"):
    self.assertIn(contract,s,contract)
   self.assertLess(s.index("if(!accepted){restore(w,snapshots);"),s.index("tx.commit()"))
   self.assertIn("if(!exchange&&!w.isUnobstructed",s)
   self.assertIn("ItemStack.matches(j.player.getMainHandItem(),j.tool)",s)
   t=(j/"building/V179BuildingTool.java").read_text()
   self.assertIn("FACE_LIMIT=64,COPY_LIMIT=512",t)
   self.assertIn("Selection contains unsupported blocks.",t)
   self.assertIn("V177SchematicStore.serialize",t)
   # Preserve underlying assets but make the shipped devices inert.
   with patch.dict(os.environ,{"V1_SOURCE_ROOT":str(base/"java"),"V1_RESOURCE_ROOT":str(r)}):
    runpy.run_path(str(ROOT/"features/v179/apply-v179-wip-hide-building-world.py"))
   main=(j/"ObsidianNetwork.java").read_text()
   plugin=(j/"compat/jei/V179WipItemsJeiPlugin.java").read_text()
   for name in ("network_building_wand","network_exchanger","network_copy_paster","network_weather_controller","network_time_controller"):
    field="V179_"+name.upper()+("_ITEM" if name.endswith("_controller") else "")
    self.assertIn(field,main)
    self.assertNotIn("output.accept((ItemLike)"+field+".get())",main)
    self.assertIn("ObsidianNetwork."+field+".get()",plugin)
    self.assertFalse((d/"recipe"/(name+".json")).exists())
   self.assertIn("removeIngredientsAtRuntime",plugin)
   self.assertIn("return false;",(j/"worldcontrol/V179WipGate.java").read_text())
   for cls in ("V179WeatherControllerBlock","V179TimeControllerBlock"):
    code=(j/"worldcontrol"/(cls+".java")).read_text()
    self.assertEqual(code.count("!V179WipGate.enabled()"),3)
   for cls in ("V179BuildingTool","V179BuilderJobs"):
    self.assertIn("!dev.obsidiannetwork.worldcontrol.V179WipGate.enabled()",(j/"building"/(cls+".java")).read_text())
   self.assertIn("output.accept((ItemLike)V179_BAKED_BREAD.get())",main)
if __name__=="__main__":unittest.main()
