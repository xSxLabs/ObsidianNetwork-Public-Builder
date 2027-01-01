#!/usr/bin/env python3
"""V46: native tool mining, block-distance text and compact 20-block scanner."""
import os,json
from pathlib import Path
from PIL import Image,ImageDraw
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"]);A=R/"assets/obsidiannetwork"
p=R/"data/minecraft/tags/block/mineable/pickaxe.json"
d=json.loads(p.read_text("utf8"))
if "obsidiannetwork:luminous_block" not in d["values"]:d["values"].append("obsidiannetwork:luminous_block")
p.write_text(json.dumps(d,indent=2)+"\n","utf8")
# Native tag-driven mining respects vanilla material and Efficiency without
# overriding hardness or correct-tool-for-drops.
p=J/"building/V37MeasuringTool.java";s=p.read_text("utf8")
assert s.count("Distance: %.2f m | Volume:")==1
s=s.replace("Distance: %.2f m | Volume:","Distance: %.2f blocks | Volume:")
p.write_text(s,"utf8")
# Use exactly the original square upgrade chassis, not the tall locator shell.
p=A/"textures/item/power_card_target_scanner.png"
im=Image.open(A/"textures/item/power_card_haste.png").convert("RGBA")
assert im.size==(32,32)
d=ImageDraw.Draw(im)
d.rectangle((8,8,23,23),fill=im.getpixel((8,8)))
# Match the card frame; draw a compact cyan target reticle in its center.
d.ellipse((11,11,20,20),outline="#73dce9")
d.line((15,9,15,13),fill="#9cecf5");d.line((15,18,15,22),fill="#9cecf5")
d.line((9,15,13,15),fill="#9cecf5");d.line((18,15,22,15),fill="#9cecf5")
d.point((15,15),fill="#ff5656")
im.save(p)
p=J/"client/V37TargetScanner.java";s=p.read_text("utf8")
a=s.index(" private static boolean on;");b=s.index(" public static boolean available()",a)
s=s[:a]+r''' private static boolean on;private static java.util.UUID owner;
 private static final double RADIUS=20D;
 private static final java.util.List<LivingEntity> targets=new java.util.ArrayList<>();
 private static final int[] labelX=new int[64],labelY=new int[64],labelW=new int[64];
'''+s[b:]
s=s.replace("target=null;","targets.clear();")
a=s.index("  Vec3 start=p.getEyePosition()")
s=s[:a]+r'''  targets.clear();
  for(var mob:mc.level.getEntitiesOfClass(net.minecraft.world.entity.Mob.class,p.getBoundingBox().inflate(RADIUS),
       q->q.isAlive()&&!q.isInvisible()&&p.distanceToSqr(q)<=RADIUS*RADIUS))targets.add(mob);
  targets.sort(java.util.Comparator.comparingDouble(p::distanceToSqr));
  if(targets.size()>64)targets.subList(64,targets.size()).clear();
 }
 @SubscribeEvent public static void hud(RenderGuiEvent.Post e){
  var mc=Minecraft.getInstance();
  if(!on||targets.isEmpty()||mc.level==null||mc.player==null||mc.screen!=null)return;
  var g=e.getGuiGraphics();int w=mc.getWindow().getGuiScaledWidth(),h=mc.getWindow().getGuiScaledHeight();
  int labels=0;
  for(var mob:targets){
   if(!mob.isAlive()||mob.level()!=mc.level||mc.player.distanceToSqr(mob)>RADIUS*RADIUS)continue;
   Vec3 pos=mob.position().add(0,mob.getBbHeight()+.12D,0);
   Vec3 v=mc.gameRenderer.projectPointToScreen(pos);
   if(!Double.isFinite(v.x)||!Double.isFinite(v.y)||!Double.isFinite(v.z)||Math.abs(v.x)>1||Math.abs(v.y)>1||v.z>1||v.z< -1)continue;
   int x=(int)((v.x+1)*w*.5),y=(int)((1-v.y)*h*.5);
   if(x<3||x>w-3||y<12||y>h-3)continue;
   g.fill(x-1,y-1,x+2,y+2,0xffff3333);
   String n=mob.getDisplayName().getString();
   if(n.length()>28)n=n.substring(0,25)+"...";
   int tw=mc.font.width(n),tx=Math.max(2,Math.min(x-tw/2,w-tw-2)),ty=y-11;
   boolean overlaps=false;
   for(int i=0;i<labels;i++)if(tx<labelX[i]+labelW[i]+3&&tx+tw+3>labelX[i]&&Math.abs(ty-labelY[i])<10){overlaps=true;break;}
   if(overlaps||labels>=labelX.length)continue;
   g.text(mc.font,n,tx,ty,0xffff7777);
   labelX[labels]=tx;labelY[labels]=ty;labelW[labels++]=tw;
  }
 }
}
'''
p.write_text(s,"utf8")
print("V46_LUMINOUS_NATIVE_PICKAXE_MEASUREMENT_BLOCKS_SCANNER_20_COMPACT_SOURCE_PASS")
