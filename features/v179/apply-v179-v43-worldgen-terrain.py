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
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.levelgen.structure.pools.StructurePoolElement;
import net.minecraft.world.level.levelgen.structure.templatesystem.LiquidSettings;
import dev.obsidiannetwork.village.V38VillagePools;
import dev.obsidiannetwork.village.V44VillagePlacement;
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
   // Exactly one candidate workshop in the selected half of village starts.
   // Vanilla house pools, house selection and street layout remain untouched.
   if(!V44VillagePlacement.selected(seed,source.getMinBlockX(),source.getMinBlockZ()))return;
   StructurePoolElement entry=V38VillagePools.workshop(registry);
   if(entry==null)return;
   var pieces=new ArrayList<StructurePiece>(start.getPieces());
   var workshop=xsx$roadside(pieces,entry,templates,generator,random,height,source);
   if(workshop!=null){
    pieces.add(workshop);
    cir.setReturnValue(new StructureStart(start.getStructure(),start.getChunkPos(),start.getReferences(),new PiecesContainer(pieces)));
   }
  }
 }
 @Unique private static PoolElementStructurePiece xsx$roadside(ArrayList<StructurePiece> pieces,StructurePoolElement entry,
   StructureTemplateManager templates,ChunkGenerator generator,RandomState random,LevelHeightAccessor height,ChunkPos source){
  // Deterministic bounded search along both sides and ends of village roads.
  // Collision first; then terrain noise. No world/chunk loading or retries
  // after the generation pass. The front door faces the road in every rotation.
  int budget=192;
  for(StructurePiece piece:pieces){
   if(!(piece instanceof PoolElementStructurePiece road))continue;
   String key=road.getElement().toString();
   if(!key.contains("/streets/")&&!key.contains("/town_centers/"))continue;
   BoundingBox b=road.getBoundingBox();
   for(boolean alongX:new boolean[]{true,false}){
    int from=alongX?b.minX():b.minZ(),to=alongX?b.maxX():b.maxZ();
    if(to-from<4)continue;
    for(int a=from+2;a<=to-2;a+=3){
     for(int side:new int[]{1,-1}){
      if(--budget<0)return null;
      Rotation rot=alongX?(side>0?Rotation.NONE:Rotation.CLOCKWISE_180)
       :(side>0?Rotation.COUNTERCLOCKWISE_90:Rotation.CLOCKWISE_90);
      BoundingBox local=entry.getBoundingBox(templates,BlockPos.ZERO,rot);
      int w=local.maxX()-local.minX()+1,d=local.maxZ()-local.minZ()+1;
      int minX=alongX?a-w/2:(side>0?b.maxX()+1:b.minX()-w);
      int minZ=alongX?(side>0?b.maxZ()+1:b.minZ()-d):a-d/2;
      int maxX=minX+w-1,maxZ=minZ+d-1;
      if(Math.abs(minX-source.getMinBlockX())>96||Math.abs(maxX-source.getMinBlockX())>96||
         Math.abs(minZ-source.getMinBlockZ())>96||Math.abs(maxZ-source.getMinBlockZ())>96)continue;
      boolean collision=false;
      for(StructurePiece other:pieces){
       BoundingBox ob=other.getBoundingBox();
       if(minX<=ob.maxX()&&maxX>=ob.minX()&&minZ<=ob.maxZ()&&maxZ>=ob.minZ()){collision=true;break;}
      }
      if(collision)continue;
      int roadX=alongX?a:(side>0?b.maxX():b.minX());
      int roadZ=alongX?(side>0?b.maxZ():b.minZ()):a;
      int surface=generator.getBaseHeight(roadX,roadZ,Heightmap.Types.WORLD_SURFACE_WG,height,random);
      // Place the foundation at the road's natural ground level.
      int floor=surface-1;
      BlockPos pos=new BlockPos(minX-local.minX(),floor-local.minY(),minZ-local.minZ());
      BoundingBox box=entry.getBoundingBox(templates,pos,rot);
      if(!xsx$fits(box,generator,random,height,2,2))continue;
      return new PoolElementStructurePiece(templates,entry,pos,entry.getGroundLevelDelta(),rot,box,LiquidSettings.IGNORE_WATERLOGGING);
     }
    }
   }
  }
  return null;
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
p=J/"village/V44VillagePlacement.java"
assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.village;
/** Stable, seed-dependent 50% selection independent of chunk order. */
public final class V44VillagePlacement{
 private V44VillagePlacement(){}
 public static boolean selected(long seed,int x,int z){
  long k=seed^((long)x*0x9E3779B97F4A7C15L)^((long)z*0xC2B2AE3D27D4EB4FL);
  k=(k^(k>>>30))*0xBF58476D1CE4E5B9L;
  k=(k^(k>>>27))*0x94D049BB133111EBL;
  return ((k^(k>>>31))&1L)==0;
 }
}
''',"utf8")
p=R/"obsidiannetwork.mixins.json";v=json.loads(p.read_text("utf8"))
assert "V43StructureTerrainMixin" not in v["mixins"];v["mixins"].append("V43StructureTerrainMixin")
p.write_text(json.dumps(v,indent=2)+"\n","utf8")
print("V43_NATURAL_STRUCTURE_TERRAIN_PREFLIGHT_NO_CHUNK_LOAD_SOURCE_PASS")
