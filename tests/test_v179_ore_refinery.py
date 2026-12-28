#!/usr/bin/env python3
"""Ore Refinery source, generated data and safety-contract regressions."""
import ast, json, os, runpy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"features/v179/apply-v179-ore-refinery.py"
WF=(ROOT/".github/workflows/networkstorage-v1.7-clean.yml").read_text("utf-8")
class OreRefinery(unittest.TestCase):
 def test_patch_generates_complete_assets(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);j=root/"java/dev/obsidiannetwork";r=root/"resources"
   (j/"registry").mkdir(parents=True)
   (j/"ObsidianNetwork.java").write_text(
     "   public static final DeferredBlock<dev.obsidiannetwork.power.V176PowerTerminalBlock> V176_POWER_TERMINAL =\n"
     "            output.accept((ItemLike)V176_POWER_TERMINAL_ITEM.get());\n","utf-8")
   (j/"registry/ModBlockEntities.java").write_text(
     "   // V174_REACTOR_CONTROLLER_BE: only the controller owns runtime fuel/FE.\n","utf-8")
   for locale in ("de_de","en_us"):
    p=r/f"assets/obsidiannetwork/lang/{locale}.json";p.parent.mkdir(parents=True,exist_ok=True);p.write_text("{}")
   p=r/"data/minecraft/tags/block/mineable/pickaxe.json";p.parent.mkdir(parents=True);p.write_text('{"values":[]}')
   with patch.dict(os.environ,{"V1_SOURCE_ROOT":str(root/"java"),"V1_RESOURCE_ROOT":str(r)}):
    ns=runpy.run_path(str(SCRIPT))
   self.assertEqual(len(ns["METALS"]),24)
   for m in ns["METALS"]:
    raw=json.loads((r/f"data/obsidiannetwork/tags/item/refinery/raw/{m}.json").read_text())
    self.assertIn({"id":"#c:raw_materials/"+m,"required":False},raw["values"])
    ing=json.loads((r/f"data/obsidiannetwork/tags/item/refinery/ingots/{m}.json").read_text())
    self.assertIn({"id":"#c:ingots/"+m,"required":False},ing["values"])
    ident="refined_"+m+"_dust"
    recipe=json.loads((r/f"data/obsidiannetwork/recipe/refinery/{ident}_smelting.json").read_text())
    self.assertEqual(recipe["ingredient"],"obsidiannetwork:"+ident)
    if m in ns["CORE"]:
     self.assertEqual(recipe["result"],ns["CORE"][m]);self.assertEqual(recipe["type"],"minecraft:smelting")
    else:
     self.assertEqual(recipe["result_tag"],"#obsidiannetwork:refinery/ingots/"+m)
     self.assertEqual(recipe["neoforge:conditions"][0]["value"]["tag"],"obsidiannetwork:refinery/ingots/"+m)
    self.assertTrue((r/f"assets/obsidiannetwork/textures/item/{ident}.png").is_file())
    self.assertIn("V179_DUST_"+m.upper(),(j/"ObsidianNetwork.java").read_text())
   self.assertTrue((j/"refinery/V179OreRefineryBE.java").is_file())
   self.assertTrue((r/"assets/obsidiannetwork/textures/block/ore_refinery_front.png").is_file())
 def test_atomic_and_compatibility_contracts(self):
  s=SCRIPT.read_text("utf-8");ast.parse(s)
  for t in ("ENERGY_COST=4000,ENERGY_CAPACITY=500_000,BASE_TICKS=80",
    "int remaining=2;","produce(dust,remaining,tx)","if(remaining!=0)return;",
    "consume(raw,tx)!=1","energyJournal.updateSnapshots(tx);be.energy-=ENERGY_COST;",
    "tx.commit();","hasSmeltingResult(world,be.activeMaterial)",
    "stack.is(INGOTS)||stack.is(DUSTS)","stack.is(m.dust().get())",
    "replacement.index=i;","index==18?16:64","V178Claims.mayModify",
    "new SmeltingRecipe(","SmeltingRecipe.STREAM_CODEC","neoforge:tag_empty"):
   self.assertIn(t,s,t)
  self.assertLess(s.index("if(remaining!=0)return;"),s.index("consume(raw,tx)!=1"))
  self.assertLess(s.index("consume(raw,tx)!=1"),s.index("be.energy-=ENERGY_COST;"))
  self.assertIn("index<9?super.insert",s)
  self.assertIn("index>=9?super.extract",s)
  self.assertIn("ConditionalOps.retrieveContext()",s)
  self.assertIn("s.context().getTag(TagKey.create(Registries.ITEM,id))",s)
  self.assertNotIn("s.resultTag().getValues()",s)
  self.assertIn("V179_PENDING_NONEMPTY_TAG_SMELTING_PASS",WF)
  self.assertIn("mv /tmp/v179-titanium-original.json",WF)
  self.assertNotIn("forceChunk(",s)
  self.assertNotIn("getChunk(",s)
 def test_workflow_isolation(self):
  self.assertIn("1.7.9",WF)
  self.assertIn('if [ "$GITHUB_REF_NAME" = "1.7.9" ]; then',WF)
  self.assertIn("python3 features/v179/apply-v179-ore-refinery.py",WF)
  self.assertIn("test_v179_ore_refinery.py",WF)
  self.assertLess(WF.index("python3 features/v178/apply-v178-v22-complete-minimap.py"),
                  WF.index("python3 features/v179/apply-v179-ore-refinery.py"))
  self.assertIn("xSxLabs-Network-Storage-1.7.9-v21.1.jar",WF)
  self.assertIn("python3 features/v179/apply-v179-v3-visuals.py",WF)
  self.assertIn("python3 features/v179/apply-v179-v4-filter-placement.py",WF)
  self.assertIn("python3 features/v179/apply-v179-v5-debris-dust.py",WF)
  self.assertIn("python3 features/v179/apply-v179-v6-baked-bread.py",WF)
  self.assertIn("python3 features/v179/apply-v179-recycling-food.py",WF)
  self.assertIn("python3 features/v179/apply-v179-standalone-monitor.py",WF)
  self.assertIn("contains(github.event.head_commit.message, '_EXPLICIT_BUILD_')",WF)
 def test_cave_map_source_contract(self):
  cave=(ROOT/"features/v179/apply-v179-cave-minimap.py").read_text("utf-8")
  ast.parse(cave)
  for marker in ("Level.NETHER.equals(world.dimension())","LAYERS.clear()",
    "LAYERS.computeIfAbsent(y,k->new Layer())","candidateTicks>=3",
    "if(!newWorld&&tick==lastSampleTick)return false",
    "Math.min(20,(V178MiniPreferences.requestedCropPixels()+31)/32+2)",
    "world.hasChunk(","BUDGET_NS=1_200_000L","V179MiniPlayerHeads.draw"):
   self.assertIn(marker,cave)
  self.assertNotIn("boolean changed=owner.get()!=world||slice!=y",cave)
  for marker in ('"cave_auto",true','case 0->"OFF";case 1->"ON";default->"AUTO"',
    'V178ClaimsClient::cycleCaveMode','OPTIONS.put("cave_auto",next==2)',
    'OPTIONS.put("cave_mode",next==1)','if(mode==0)return false',
    'if(mode==1)return true','Heightmap.Types.MOTION_BLOCKING',
    'Math.floor(player.getEyeY())','now-autoLastTick<4','autoSamples>=3',
    'BlockTags.LEAVES','BlockTags.LOGS','nearLeaves(world,x,y,z)',
    'roofCovered(world,at','y>=Math.max(eyeY,world.getMinY())',
    'if(!world.hasChunk(at.getX()>>4,at.getZ()>>4))return autoActive'):
   self.assertIn(marker,cave)
  self.assertEqual(cave.count("world.getHeight(Heightmap.Types.MOTION_BLOCKING"),1)
  self.assertLess(cave.index("if(mode==0)return false"),cave.index("if(Level.NETHER.equals(world.dimension()))"))

 def test_minimap_edge_player_contract(self):
  code=(ROOT/"features/v179/apply-v179-cave-minimap.py").read_text("utf-8")
  for marker in ("Math.hypot(dx,dz)","Math.max(Math.abs(dx),Math.abs(dz))",
    "radius/extent","getPlayerInfo(marker.id())","getPlayerByUUID(marker.id())",
    "other.isInvisibleTo(player)","other.isInvisibleTo(mc.player)",
    "MAX_PLAYERS=128","now-last<20","nextRequest=now+20","now-received<=60",
    "player.level().players()","message.dimension().equals",
    "markerWorld.get()==mc.level","0x440f1720"):
   self.assertIn(marker,code)
  self.assertNotIn("forceChunk(",code)
  self.assertNotIn("getChunk(",code)
 def test_cave_fixed_zoom_and_jump_hysteresis(self):
  code=(ROOT/"features/v179/apply-v179-cave-minimap.py").read_text("utf-8")
  for marker in ("crop=cave?requested:v22SafeCrop",
    "return v179Cave?requested:", "cave&&(tile==null||tile.length!=256)",
    "boolean grounded=player.onGround()", "grounded&&candidateTicks>=3",
    "!grounded&&candidateTicks>=12","Math.abs(y-slice)>=6",
    "stableGround||stableAir||largeTravel"):
   self.assertIn(marker,code)
 def test_reconstructed_java(self):
  root=os.environ.get("V1_SOURCE_ROOT")
  if not root:self.skipTest("CI reconstructed sources only")
  j=Path(root)/"dev/obsidiannetwork/refinery"
  for file in ("V179OreRefineryBlock","V179OreRefineryBE","V179OreRefineryMenu",
       "V179OreRefineryCapabilities","V179RefineryMaterials","V179TagSmelting"):
   self.assertTrue((j/(file+".java")).is_file())
if __name__=="__main__":unittest.main()
