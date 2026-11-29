#!/usr/bin/env python3
"""1.7.8: remove artificial Mining Builder area caps; retain bounded tick work."""
import os,re,subprocess,tempfile
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"

def edit(rel,old,new):
    p=J/rel;s=p.read_text("utf8")
    assert s.count(old)==1,("UNLIMITED_BUILDER_SOURCE_DRIFT",rel,old,s.count(old))
    p.write_text(s.replace(old,new,1),"utf8")

card="mining/V178MiningShapeCard.java"
p=J/card;s=p.read_text("utf8")
s,n=re.subn(r"(?m)^[ \t]*public static final (?:int MAX_SIDE=512|long MAX_VOLUME=8_388_608L);[ \t]*\n","",s)
assert n==2
a=s.index("public static boolean valid(Bounds b){")
b=s.index("@Override public InteractionResult useOn",a)
s=s[:a]+'''public static boolean valid(Bounds b){
  if(b==null||b.dimension()==null||b.dimension().isBlank()
    ||b.minX()>b.maxX()||b.minY()>b.maxY()||b.minZ()>b.maxZ()
    ||Math.abs((long)b.minX())>30_000_000L||Math.abs((long)b.maxX())>30_000_000L
    ||Math.abs((long)b.minZ())>30_000_000L||Math.abs((long)b.maxZ())>30_000_000L
    ||b.minY() < -2048||b.maxY()>2047)return false;
  long layer=(long)b.width()*b.depth();
  return layer>0&&b.height()>0&&layer<=Long.MAX_VALUE/b.height();
 }
 public static boolean validInWorld(Bounds b,net.minecraft.world.level.Level world){
  return valid(b)&&world!=null&&b.dimension().equals(world.dimension().identifier().toString())
    &&b.minY()>=world.getMinY()
    &&(long)b.maxY()<(long)world.getMinY()+world.getHeight();
 }
 '''+s[b:]
s=s.replace("Fails closed on absurd volumes and cross-dimension copying.","World-sized selections; dimension-bound and overflow-safe.")
p.write_text(s,"utf8")
edit(card,"if(!valid(b)){","if(!validInWorld(b,world)){")
edit(card,"Mining Card: area too large (max 512 each axis, 8M blocks)",
          "Mining Card: invalid world coordinates or volume overflow")
packet="mining/V178MiningAreaSelection.java"
p=J/packet;s=p.read_text("utf8")
a=s.index("if(!V178MiningShapeCard.valid(b))return;")
b=s.index('NetworkBlueprintItem.write(card,"xsxlabs_mining_bounds",',a)
assert "4096L" in s[a:b]
s=s[:a]+"if(!V178MiningShapeCard.validInWorld(b,p.level()))return;\n     "+s[b:]
p.write_text(s,"utf8")
be="mining/V178MiningBuilderBE.java"
edit(be,'if(b==null||!b.dimension().equals(player.level().dimension().identifier().toString()))return false;',
        'if(!V178MiningShapeCard.validInWorld(b,player.level()))return false;')
edit(be,'if(!machine.bounds.dimension().equals(world.dimension().identifier().toString()))return;',
        'if(!V178MiningShapeCard.validInWorld(machine.bounds,world))return;')
s=(J/be).read_text("utf8")
assert "V178Claims.mayMachineMine(world,target,machine.owner)" in s and "world.hasChunkAt(target)" in s
screen="client/V178MiningAreaScreen.java"
edit(screen,'selected?"Invalid area: max 512 each axis and 8M blocks":',
            'selected?"Invalid world coordinates or volume":')
edit(screen,'if(b==null||mc.player==null||!V178MiningShapeCard.valid(b))return;',
            'if(b==null||mc.player==null||!V178MiningShapeCard.validInWorld(b,mc.level))return;')
edit(screen,'boolean valid=V178MiningShapeCard.valid(b);',
            'boolean valid=V178MiningShapeCard.validInWorld(b,mc.level);')
edit(screen,'private void lower(int step){minY=Math.max(-64,Math.min(maxY,minY+step));}',
'''private int lowLimit(){var w=Minecraft.getInstance().level;return w==null?-64:w.getMinY();}
 private int highLimit(){var w=Minecraft.getInstance().level;return w==null?319:w.getMinY()+w.getHeight()-1;}
 private void lower(int step){minY=Math.max(lowLimit(),Math.min(maxY,minY+step));}''')
edit(screen,'private void upper(int step){maxY=Math.min(319,Math.max(minY,maxY+step));}',
            'private void upper(int step){maxY=Math.min(highLimit(),Math.max(minY,maxY+step));}')
edit(screen,'minY=Math.max(-64,y-16);maxY=Math.min(319,y+16);',
            'minY=Math.max(lowLimit(),y-16);maxY=Math.min(highLimit(),y+16);')
edit(screen,'if(e.button()!=0||!inside(e.x(),e.y()))return false;',
'''if(e.button()==1&&selected&&inside(e.x(),e.y())){
    lastX=chunkX(e.x());lastZ=chunkZ(e.y());dragging=false;return true;
   }
   if(e.button()!=0||!inside(e.x(),e.y()))return false;''')
edit(screen,'int k=e.key();',
'''int k=e.key();
   if(k==GLFW.GLFW_KEY_C){
    Minecraft.getInstance().setScreen(new V178MiningCoordinatesScreen(this,offhand,area()));
    return true;
   }''')
edit(screen,'Arrow keys: pan  Wheel: zoom  Y controls: vertical bounds',
            'C: coordinates | Right-click: extend | Arrows: pan')
p=J/screen;s=p.read_text("utf8")
s,n=re.subn(r"(else return super\.keyPressed\(e\);\s*)(return true;)",r"\1cx=Math.max(-1875000,Math.min(1875000,cx));\n   cz=Math.max(-1875000,Math.min(1875000,cz));\n   \2",s)
assert n==1;p.write_text(s,"utf8")
editor=J/"client/V178MiningCoordinatesScreen.java"
assert not editor.exists()
editor.write_text(r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.mining.V178MiningShapeCard;
import dev.obsidiannetwork.mining.V178MiningAreaSelection;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;

public final class V178MiningCoordinatesScreen extends Screen {
 private final Screen previous;
 private final boolean offhand;
 private final String[] values=new String[6];
 private String error="";
 private static final String[] LABELS={"X1","Y1","Z1","X2","Y2","Z2"};
 public V178MiningCoordinatesScreen(Screen previous,boolean offhand,V178MiningShapeCard.Bounds b){
  super(Component.literal("xSxLabs | Mining Coordinates"));
  this.previous=previous;this.offhand=offhand;
  var p=Minecraft.getInstance().player;
  int x=p==null?0:p.blockPosition().getX(),y=p==null?0:p.blockPosition().getY(),z=p==null?0:p.blockPosition().getZ();
  int[] initial=b==null?new int[]{x,y,z,x,y,z}:new int[]{b.minX(),b.minY(),b.minZ(),b.maxX(),b.maxY(),b.maxZ()};
  for(int i=0;i<6;i++)values[i]=Integer.toString(initial[i]);
 }
 private int left(){return width/2-116;}
 private int top(){return Math.max(22,height/2-80);}
 @Override protected void init(){
  for(int i=0;i<6;i++){
   final int index=i;
   int x=left()+(i/3)*122,y=top()+19+(i%3)*26;
   var field=new EditBox(font,x+17,y,91,20,Component.literal(LABELS[i]));
   field.setMaxLength(11);field.setValue(values[i]);field.setResponder(v->values[index]=v);
   addRenderableWidget(field);
  }
  addRenderableWidget(Button.builder(Component.literal("Save Area"),b->save()).bounds(left(),top()+103,112,20).build());
  addRenderableWidget(Button.builder(Component.literal("Back"),b->onClose()).bounds(left()+122,top()+103,110,20).build());
 }
 private void save(){
  var mc=Minecraft.getInstance();
  if(mc.level==null||mc.player==null)return;
  try{
   int x1=Integer.parseInt(values[0].trim()),y1=Integer.parseInt(values[1].trim()),z1=Integer.parseInt(values[2].trim());
   int x2=Integer.parseInt(values[3].trim()),y2=Integer.parseInt(values[4].trim()),z2=Integer.parseInt(values[5].trim());
   var b=new V178MiningShapeCard.Bounds(mc.level.dimension().identifier().toString(),
     Math.min(x1,x2),Math.min(y1,y2),Math.min(z1,z2),Math.max(x1,x2),Math.max(y1,y2),Math.max(z1,z2));
   if(!V178MiningShapeCard.validInWorld(b,mc.level)){error="Invalid world coordinates or volume";return;}
   ClientPacketDistributor.sendToServer(new V178MiningAreaSelection(b.minX(),b.minY(),b.minZ(),b.maxX(),b.maxY(),b.maxZ(),offhand));
   mc.setScreen(null);
  }catch(NumberFormatException invalid){error="Enter six integer coordinates";}
 }
 @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float delta){
  super.extractBackground(g,mx,my,delta);
  V178UiTheme.panel(g,left()-9,top()-12,250,161);
  g.text(font,"MINING AREA | EXACT COORDINATES",left(),top(),0xffa6edff);
  for(int i=0;i<6;i++)g.text(font,LABELS[i],left()+(i/3)*122,top()+25+(i%3)*26,0xffc1d4e2);
  g.text(font,error.isEmpty()?"No artificial area size limit":error,left(),top()+131,error.isEmpty()?0xff95efac:0xffff9977);
 }
 @Override public void onClose(){Minecraft.getInstance().setScreen(previous);}
 @Override public boolean isPauseScreen(){return false;}
}
''',"utf8")

# Progress arithmetic must remain safe for world-sized volumes.
for rel,cursor in [("client/V178MiningBuilderOperationsScreen.java","done"),("client/V178MiningBuilderScreen.java","progress")]:
    p=J/rel
    if not p.exists():continue
    s=p.read_text("utf8")
    s,n=re.subn(r"\(int\)\((?:100\*"+cursor+"|"+cursor+r"\*100)/total\)",
        "(int)Math.min("+cursor+"==total?100:99,100.0D*"+cursor+"/total)",s)
    assert n==1,("PROGRESS_PERCENT",rel,n)
    s,n=re.subn(r"\(int\)\(232L?\*"+cursor+r"/total\)",
        "(int)Math.min("+cursor+"==total?232:231,232.0D*"+cursor+"/total)",s)
    assert n==1,("PROGRESS_BAR",rel,n)
    p.write_text(s,"utf8")

# Compile and run the actual generated Bounds/validation methods independently.
s=(J/card).read_text("utf8")
record=s[s.index("public record Bounds"):s.index("public V178MiningShapeCard(Properties")]
valid=s[s.index("public static boolean valid(Bounds"):s.index("public static boolean validInWorld")]
assert "MAX_SIDE" not in s and "MAX_VOLUME" not in s
harness='''public class MiningBoundsCheck {
 record BlockPos(int x,int y,int z){}
 '''+record+valid+'''
 static void check(boolean value){if(!value)throw new AssertionError();}
 public static void main(String[] args){
  var b=new Bounds("minecraft:overworld",-30000000,-64,-30000000,30000000,319,30000000);
  check(valid(b));check(b.volume()==60000001L*60000001L*384L);
  check(b.at(0).equals(new BlockPos(-30000000,319,-30000000)));
  check(b.at(b.volume()-1).equals(new BlockPos(30000000,-64,30000000)));
  long layer=(long)b.width()*b.depth();
  check(b.at(layer).equals(new BlockPos(-30000000,318,-30000000)));
  var old=new Bounds("minecraft:overworld",10,20,30,11,21,31);
  check(valid(old)&&old.volume()==8);
  check(old.at(3).equals(new BlockPos(11,21,31)));
  check(old.at(4).equals(new BlockPos(10,20,30)));
  check(!valid(new Bounds("minecraft:overworld",Integer.MIN_VALUE,0,0,1,1,1)));
  check(!valid(new Bounds("minecraft:overworld",-30000000,-2048,-30000000,30000000,2047,30000000)));
 }
}
'''
with tempfile.TemporaryDirectory() as temp:
    path=Path(temp)/"MiningBoundsCheck.java";path.write_text(harness,"utf8")
    subprocess.run(["java",str(path)],check=True)
print("V178_UNLIMITED_WORLD_SIZED_BUILDER_BOUNDS_CURSOR_PASS")
