#!/usr/bin/env python3
import sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
 names=set(z.namelist());base="dev/obsidiannetwork/"
 assert base+"village/V38WorkshopLocate.class" not in names
 assert base+"village/V38Professions.class" in names
 assert base+"village/V38VillagePools.class" in names
 for cls in ("building/V39PoweredDevice","building/V37LocatorItem","building/V37MeasuringTool","building/V37LocatorNet","building/V37LocatorNet$Suggestions","building/V37LocatorNet$SuggestionsRequest","client/V37LocatorClient$Select"):
  assert base+cls+".class" in names,cls
 for cls in ("building/V37LocatorItem","building/V37MeasuringTool","core/EnergyTool","core/EnergyToolEvents","building/V37LocatorNet"):
  assert b"V39PoweredDevice" in z.read(base+cls+".class"),cls
 assert b"listElementIds" in z.read(base+"building/V37LocatorNet.class")
 assert b"setResponder" in z.read(base+"client/V37LocatorClient$Select.class")
 assert b"Scanner cooling down." not in z.read(base+"building/V37LocatorNet.class")
 print("V39_POWERED_TOOLS_REGISTRY_SUGGESTIONS_VILLAGE_LOCATE_REMOVED_JAR_PASS")
