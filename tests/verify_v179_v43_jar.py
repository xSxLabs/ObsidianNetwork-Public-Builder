#!/usr/bin/env python3
import sys,zipfile,json,gzip
with zipfile.ZipFile(sys.argv[1]) as z:
 data=gzip.decompress(z.read("data/obsidiannetwork/structure/network_village_workshop.nbt"))
 for token in (b"minecraft:building_entrance",b"minecraft:dark_oak_door",b"left",b"right",b"lower",b"upper",b"minecraft:polished_andesite"):assert token in data,token
 assert b"minecraft:house" not in data
 mix=json.loads(z.read("obsidiannetwork.mixins.json"))
 assert "V43StructureTerrainMixin" in mix["mixins"]
 c=z.read("dev/obsidiannetwork/mixin/V43StructureTerrainMixin.class")
 for token in (b"INVALID_START",b"getBaseHeight",b"WORLD_SURFACE_WG",b"OCEAN_FLOOR_WG",b"V38VillagePools",b"obsidiannetwork:triple"):assert token in c,token
 assert b"getChunk" not in c.replace(b"getChunkPos",b"")
 assert b"xsx$roadside" in c and b"V44VillagePlacement" in c
 assert "dev/obsidiannetwork/village/V44VillagePlacement.class" in z.namelist()
 pool=z.read("dev/obsidiannetwork/village/V38VillagePools.class")
 assert b"ServerAboutToStartEvent" not in pool and b"xsx$maxSize" not in pool
 assert b"network_village_workshop" in pool and b"workshop" in pool
 assert b"xsx$templates" not in pool
 selector=z.read("dev/obsidiannetwork/village/V44VillagePlacement.class")
 assert b"selected" in selector
 print("V43_CORRECT_ENTRANCE_DOUBLE_DOORS_TERRAIN_GUARD_JAR_PASS")
