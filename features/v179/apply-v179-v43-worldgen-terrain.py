#!/usr/bin/env python3
"""Reject unsuitable natural terrain before accepting mod structure starts.
Only mod facilities and the leaf workshop piece are affected. No retrogen,
chunk loading, commands, tick listeners or changes to vanilla houses."""
import os,json
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
p=J/"mixin/V43StructureTerrainMixin.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.mixin;
import java.util.ArrayList;
import java.util.function.Predicate;
import net.minecraft.core.Holder;
import net.minecraft.core.RegistryAccess;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelHeightAccessor;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.BiomeSource;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.RandomState;
import net.minecraft.world.level.levelgen.structure.*;
import net.minecraft.world.level.levelgen.structure.pieces.PiecesContainer;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Structure.class)
public abstract class V43StructureTerrainMixin {
 @Inject(method="generate",at=@At("RETURN"),cancellable=true)
 private void xsx$filterTerrain(Holder<Structure> selected,ResourceKey<Level> dimension,
   RegistryAccess registry,ChunkGenerator generator,BiomeSource biomes,RandomState random,
   StructureTemplateManager templates,long seed,ChunkPos source,int refs,LevelHeightAccessor height,
   Predicate<Holder<Biome>> valid,CallbackInfoReturnable<StructureStart> cir){
  StructureStart start=cir.getReturnValue();
  if(start==null||!start.isValid())return;
  String id=selected.unwrapKey().map(k->k.identifier().toString()).orElse("");
  if(id.equals("obsidiannetwork:single")||id.equals("obsidiannetwork:double")||id.equals("obsidiannetwork:triple")){
   // One composite template per facility, including all wings.
   for(StructurePiece piece:start.getPieces()){
    if(!xsx$fits(piece.getBoundingBox(),generator,random,height,3,4)){
     cir.setReturnValue(StructureStart.INVALID_START);return;
    }
   }
  }else if(id.startsWith("minecraft:village_")){
   // Workshop has only its entrance connector and no dependent children.
   // Reject that one leaf only; never reject, replace or mutate a vanilla house.
   ArrayList<StructurePiece> keep=null;
   for(StructurePiece piece:start.getPieces()){
    if(piece instanceof PoolElementStructurePiece pool&&pool.getElement().toString().contains("obsidiannetwork:network_village_workshop")
      &&!xsx$fits(piece.getBoundingBox(),generator,random,height,4,2)){
     if(keep==null)keep=new ArrayList<>(start.getPieces());
     keep.remove(piece);
    }
   }
   if(keep!=null)cir.setReturnValue(new StructureStart(start.getStructure(),start.getChunkPos(),start.getReferences(),new PiecesContainer(keep)));
  }
 }
 @Unique private static boolean xsx$fits(BoundingBox b,ChunkGenerator g,RandomState r,LevelHeightAccessor h,int tolerance,int step){
  int floor=b.minY();
  // First reject cliffs or water at corners and center, then check a grid
  // across the footprint including its outermost edges. Worldgen noise only:
  // no server level, getChunk, block updates or recursive structure search.
  int cx=(b.minX()+b.maxX())>>1,cz=(b.minZ()+b.maxZ())>>1;
  for(int x:new int[]{b.minX(),cx,b.maxX()})
   for(int z:new int[]{b.minZ(),cz,b.maxZ()})
    if(!xsx$column(x,z,floor,g,r,h,tolerance))return false;
  for(int x=b.minX();;x=Math.min(b.maxX(),x+step)){
   for(int z=b.minZ();;z=Math.min(b.maxZ(),z+step)){
    if(!xsx$column(x,z,floor,g,r,h,tolerance))return false;
    if(z==b.maxZ())break;
   }
   if(x==b.maxX())break;
  }
  return true;
 }
 @Unique private static boolean xsx$column(int x,int z,int floor,ChunkGenerator g,RandomState r,LevelHeightAccessor h,int tolerance){
  int surface=g.getBaseHeight(x,z,Heightmap.Types.WORLD_SURFACE_WG,h,r);
  if(Math.abs(surface-(floor+1))>tolerance)return false;
  int solid=g.getBaseHeight(x,z,Heightmap.Types.OCEAN_FLOOR_WG,h,r);
  return solid==surface;
 }
}
''',"utf8")
p=R/"obsidiannetwork.mixins.json";v=json.loads(p.read_text("utf8"))
assert "V43StructureTerrainMixin" not in v["mixins"];v["mixins"].append("V43StructureTerrainMixin")
p.write_text(json.dumps(v,indent=2)+"\n","utf8")
print("V43_NATURAL_STRUCTURE_TERRAIN_PREFLIGHT_NO_CHUNK_LOAD_SOURCE_PASS")
