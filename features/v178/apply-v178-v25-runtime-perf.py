#!/usr/bin/env python3
"""v25: exact shield geometry reuse, immutable arm textures and map hotpath."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork/client"
def edit(path,old,new):
 p=J/path;s=p.read_text("utf8")
 if s.count(old)==1:s=s.replace(old,new,1)
 else:
  pat=re.compile(r"\s+".join(re.escape(part) for part in re.split(r"\s+",old.strip())))
  matches=list(pat.finditer(s))
  assert len(matches)==1,("V25_SOURCE_DRIFT",path,old[:100],len(matches))
  m=matches[0];s=s[:m.start()]+new+s[m.end():]
 p.write_text(s,"utf8")
# Same angle/exponent expressions, same IEEE double intermediates and float
# casts, same number/order of vertices, colors, UVs and animation phases.
shield="PowerArmorShieldClient.java"
edit(shield,"for(int j=0;j<RINGS;j++){",
 """// V25: precompute signed powers for each unique latitude/longitude.
  // 56 pow calls per piece instead of 2560; no vertex or effect removed.
  double[] v25LatCos=new double[RINGS+1],v25LatSin=new double[RINGS+1];
  double[] v25LonCos=new double[SIDES+1],v25LonSin=new double[SIDES+1];
  for(int j=0;j<=RINGS;j++){
   double lat=-Math.PI/2+Math.PI*j/RINGS;
   v25LatCos[j]=square(Math.cos(lat),roundness);
   v25LatSin[j]=square(Math.sin(lat),roundness);
  }
  for(int i=0;i<=SIDES;i++){
   double lon=2*Math.PI*i/SIDES;
   v25LonCos[i]=square(Math.cos(lon),roundness);
   v25LonSin[i]=square(Math.sin(lon),roundness);
  }
  for(int j=0;j<RINGS;j++){""")
edit(shield,"double latA=-Math.PI/2+Math.PI*j/RINGS;\n   double latB=-Math.PI/2+Math.PI*(j+1)/RINGS;","")
edit(shield,"double lonA=2*Math.PI*i/SIDES;\n    double lonB=2*Math.PI*(i+1)/SIDES;","")
for a,b,j,i in (("latA","lonA","j","i"),("latB","lonA","j+1","i"),("latB","lonB","j+1","i+1"),("latA","lonB","j","i+1")):
 edit(shield,"roundness,"+a+","+b+",",
      "v25LatCos["+j+"],v25LatSin["+j+"],v25LonCos["+i+"],v25LonSin["+i+"],")
edit(shield,"float cx,float cy,float cz,float rx,float ry,float rz,float exponent,\n      double latitude,double longitude,float u,float v,int alpha){",
 """float cx,float cy,float cz,float rx,float ry,float rz,
      double flat,double vertical,double horizontalX,double horizontalZ,float u,float v,int alpha){""")
edit(shield,"double flat=square(Math.cos(latitude),exponent);\n  float vx=(float)(flat*square(Math.cos(longitude),exponent));\n  float vy=(float)square(Math.sin(latitude),exponent);\n  float vz=(float)(flat*square(Math.sin(longitude),exponent));",
 """float vx=(float)(flat*horizontalX);
  float vy=(float)vertical;
  float vz=(float)(flat*horizontalZ);""")
# Resolve immutable identifiers once, not textures or actual baked render
# types: live resource reloads continue to use Minecraft's resolver.
arms=J/"PowerArmorFirstPersonArms.java";s=arms.read_text("utf8")
pat=re.compile(r'(?:net\.minecraft\.resources\.)?Identifier\.fromNamespaceAndPath\(\s*"obsidiannetwork"\s*,\s*"textures/entity/power_armor_firstperson_mk"\s*\+\s*(\w+)\s*\+\s*"\.png"\s*\)')
matches=list(pat.finditer(s));assert len(matches)==1,("V25_ARM_ID",len(matches))
m=matches[0];tier=m.group(1);s=s[:m.start()]+"V25_ARM_TEXTURES["+tier+"]"+s[m.end():]
cls=re.search(r"\bclass\s+PowerArmorFirstPersonArms\b[^{]*\{",s);assert cls
s=s[:cls.end()]+"""
 private static final net.minecraft.resources.Identifier[] V25_ARM_TEXTURES=v25ArmTextures();
 private static net.minecraft.resources.Identifier[] v25ArmTextures(){
  var ids=new net.minecraft.resources.Identifier[25];
  for(int i=1;i<=24;i++)ids[i]=net.minecraft.resources.Identifier.fromNamespaceAndPath(
      "obsidiannetwork","textures/entity/power_armor_firstperson_mk"+i+".png");
  return ids;
 }
"""+s[cls.end():]
arms.write_text(s,"utf8")

# Map ring offsets are constant. Preserve exact order, sample budgets and
# loaded-only policy. Dimension strings are immutable per registry key.
terrain=J/"V178TerrainMap.java";s=terrain.read_text("utf8")
anchor="private static long v22Offset(int index){"
assert s.count(anchor)==1
s=s.replace(anchor,"""private static final long[] V25_RING_OFFSETS=v25BuildOffsets();
 private static long[] v25BuildOffsets(){
  int side=2*V22_MAX_RADIUS+1;
  long[] offsets=new long[side*side];
  for(int i=0;i<offsets.length;i++)offsets[i]=v25ComputeOffset(i);
  return offsets;
 }
 private static long v22Offset(int index){
  return index>=0&&index<V25_RING_OFFSETS.length?V25_RING_OFFSETS[index]:v25ComputeOffset(index);
 }
 private static long v25ComputeOffset(int index){""",1)
# Only registry-key identity, no strong level references or shared world cache.
needle="world.dimension().identifier().toString()"
n=s.count(needle);assert n>=5,("V25_DIMENSION_LOOKUPS",n)
s=s.replace(needle,"v25Dimension(world)")
cls=re.search(r"\bclass\s+V178TerrainMap\b[^{]*\{",s);assert cls
s=s[:cls.end()]+"""
 private static net.minecraft.resources.ResourceKey<net.minecraft.world.level.Level> v25DimensionKey;
 private static String v25DimensionText;
 static String v25Dimension(ClientLevel world){
  var key=world.dimension();
  if(v25DimensionKey!=key){
   v25DimensionKey=key;v25DimensionText=key.identifier().toString();
  }
  return v25DimensionText;
 }
"""+s[cls.end():]
terrain.write_text(s,"utf8")
# Claim lookups and raster are on the same client thread. Do not change
# packet-receive/world identity logic, which can run on a different thread.
claims=J/"V178ClaimsClient.java";s=claims.read_text("utf8")
start=s.index("public static byte claimStatus(");end=s.index("}",start)
region=s[start:end];assert region.count(needle)==1,region
s=s[:start]+region.replace(needle,"V178TerrainMap.v25Dimension(world)")+s[end:]
claims.write_text(s,"utf8")
edit("V178MiniRaster.java","String dim=world.dimension().identifier().toString();",
     "String dim=V178TerrainMap.v25Dimension(world);")
print("V25_SHIELD_EXACT_56_POW_ARM_IDS_MAP_RING_DIMENSION_PASS")
