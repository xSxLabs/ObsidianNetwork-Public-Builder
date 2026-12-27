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
    self.assertNotIn("Commands.hasPermission(",s)
    self.assertNotIn("performPrefixedCommand(",s)
    self.assertIn("!sp.isSpectator()",s)
    self.assertIn("world.mayInteract(sp,pos)",s)
    self.assertIn("applyWorldMode(world,mode)",s)
    self.assertIn("setWeatherParameters(" if cls=="V179WeatherControllerBlock" else "moveToTimeMarker(",s)
    self.assertIn("if(id<0||id>=COMMANDS.length)return false;",s)
    self.assertIn("setValue(REDSTONE,1).setValue(POWERED,world.hasNeighborSignal(pos))",s)
    self.assertIn("neighborChanged(",s)
    self.assertIn("if(signal==state.getValue(POWERED))return;",s)
    self.assertIn("new V179WorldControlMenu",s)
    self.assertIn("if(redstone!=0&&signal)",s)
    self.assertLess(s.index("world.setBlock(pos,state.setValue(POWERED,signal),2)"),s.index("applyWorldMode(world,mode)"))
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
   for token in ("MAX_HISTORY_PER_TOOL=5","new Change(c.pos(),c.replacement(),c.old(),c.face())","h.creative()!=p.isCreative()","j.done.add(c)","V176BackpackEquipped.worn(p)","live.persist(p,updated)","V176BackpackCells.extract(j.world,updated,descriptor,1)","if(removing&&(!j.undo||!exchange))"):
    self.assertIn(token,s)
   t=(j/"building/V179BuildingTool.java").read_text()
   self.assertIn("FACE_LIMIT=64,COPY_LIMIT=512",t)
   self.assertIn("Selection contains unsupported blocks.",t)
   self.assertIn("V177SchematicStore.serialize",t)
   for token in ("public boolean configure(","copyMode(tool)==0","state.mirror(","state.rotate(","changes.size()<limit","offset(tool)"):
    self.assertIn(token,t)
   keys=(j/"client/V179BuildingToolKeys.java").read_text()
   self.assertIn("GLFW.GLFW_KEY_H,V178KeybindCategory.XSXLABS",keys)
   self.assertIn("new V179OpenBuildingMenu(0)",keys)
   packet=(j/"building/V179OpenBuildingMenu.java").read_text()
   self.assertIn("p.getMainHandItem()",packet)
   self.assertIn("p.openMenu(",packet)
   menu=(j/"building/V179BuildingMenu.java").read_text()
   self.assertIn("tool.configure(held,id)",menu)
   self.assertIn("V179BuilderJobs.undo(sp,held)",menu)
   preview=(j/"client/V179BuildingPreviewClient.java").read_text()
   self.assertIn("item.preview(world,mc.player,held,hit,face)",preview)
   self.assertIn("Math.min(64,count)",preview)
   self.assertIn("now-last<5",preview)
   self.assertNotIn("sendToServer",preview)
   self.assertIn("facePlan(world,p,tool,hit,face,sample,replacement,loaded)",t)
   ui=(j/"client/V179BuildingToolScreen.java").read_text()
   for label in ("Surface","Row","Column","Single","Rotate","Mirror","Clear selection","Undo","Preview: On"):
    self.assertIn(label,ui)
   wand=json.loads((a/"models/item/network_building_wand.json").read_text())
   self.assertLessEqual(max(e["to"][0] for e in wand["elements"])-min(e["from"][0] for e in wand["elements"]),2.81)
   main=(j/"ObsidianNetwork.java").read_text()
   for name in ("network_building_wand","network_exchanger","network_copy_paster","network_weather_controller","network_time_controller"):
    field="V179_"+name.upper()+("_ITEM" if name.endswith("_controller") else "")
    self.assertIn("output.accept((ItemLike)"+field+".get())",main)
    self.assertTrue((d/"recipe"/(name+".json")).is_file())
   self.assertFalse((j/"compat/jei/V179WipItemsJeiPlugin.java").exists())
if __name__=="__main__":unittest.main()
