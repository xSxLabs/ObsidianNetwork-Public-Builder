#!/usr/bin/env python3
import json,sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
 names=set(z.namelist());root="data/obsidiannetwork/"
 def read(p):return json.loads(z.read(root+p))
 structures=read("worldgen/structure_set/abandoned_reactor_facility.json")["structures"]
 assert len(structures)==114 and sum(s["weight"] for s in structures)==228
 for s in structures:
  assert root+"worldgen/structure/"+s["structure"].split(":")[1]+".json" in names
 for group in ("single","double","triple"):assert len(read("tags/worldgen/structure/"+group+".json")["values"])==38
 assert len(read("tags/worldgen/structure/reactor_facilities.json")["values"])==114
 for p in ("network_technician","network_engineer","network_nuclear_engineer"):
  for i in range(1,6):
   assert read("trade_set/"+p+"/level_"+str(i)+".json")["amount"]==2
  assert "assets/obsidiannetwork/textures/entity/villager/profession/"+p+".png" in names
 assert root+"structure/network_village_workshop.nbt" in names
 assert "dev/obsidiannetwork/village/V38Professions.class" in names
 assert "dev/obsidiannetwork/village/V38VillagePools.class" in names
 assert b"Scanner cooling down." not in z.read("dev/obsidiannetwork/building/V37LocatorNet.class")
print("V38_JAR_RESOURCE_CONTRACT_PASS")
