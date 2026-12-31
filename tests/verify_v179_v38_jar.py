#!/usr/bin/env python3
import json,sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
 names=set(z.namelist());root="data/obsidiannetwork/"
 def read(p):return json.loads(z.read(root+p))
 structures=read("worldgen/structure_set/abandoned_reactor_facility.json")["structures"]
 assert structures==[{"structure":"obsidiannetwork:"+g,"weight":w} for g,w in (("single",3),("double",2),("triple",1))]
 assert {p for p in names if p.startswith(root+"worldgen/structure/") and p.endswith(".json")}=={root+"worldgen/structure/"+g+".json" for g in ("single","double","triple")}
 for group in ("single","double","triple"):
  assert len(read("worldgen/template_pool/reactor_facility/"+group+".json")["elements"])==38
 assert root+"tags/worldgen/structure/reactor_facilities.json" not in names
 assert "dev/obsidiannetwork/village/V38WorkshopLocate.class" not in names
 for p in ("network_technician","network_engineer","network_nuclear_engineer"):
  for i in range(1,6):
   assert read("trade_set/"+p+"/level_"+str(i)+".json")["amount"]==2
  assert "assets/obsidiannetwork/textures/entity/villager/profession/"+p+".png" in names
 assert root+"structure/network_village_workshop.nbt" in names
 assert "dev/obsidiannetwork/village/V38Professions.class" in names
 assert "dev/obsidiannetwork/village/V38VillagePools.class" in names
 assert b"Scanner cooling down." not in z.read("dev/obsidiannetwork/building/V37LocatorNet.class")
print("V38_JAR_RESOURCE_CONTRACT_PASS")
