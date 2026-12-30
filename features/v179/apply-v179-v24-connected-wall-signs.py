#!/usr/bin/env python3
"""Port xSxLabs Connected Wall Signs 1.0.0 to the 26.1.2 extraction/submit renderer.
Source feature belongs to xSxLabs. No second mod id, registry entries or dependency.
Keep vanilla sign NBT, bounded horizontal group resolution and server-side edit checks.
"""
import os,json
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
R=Path(os.environ["V1_RESOURCE_ROOT"])
def add(rel,s):
 p=J/rel;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),rel;p.write_text(s,"utf8")
add("signs/WallSignGroup.java",r'''package dev.obsidiannetwork.signs;
import java.util.*;
import net.minecraft.core.*;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.WallSignBlock;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.level.block.entity.SignText;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.network.chat.Component;
public final class WallSignGroup {
 // A very long row fails back to vanilla instead of flooding every renderer.
 // The cache is bounded and is invalidated on the next game tick.
 public static final int MAX_WIDTH=64,MAX_CACHE=4096;
 private static final Map<Level,TickCache> CACHES=new WeakHashMap<>();
 private static final class TickCache{
  long tick=Long.MIN_VALUE;
  final Map<BlockPos,WallSignGroup> groups=new HashMap<>();
 }
 private final List<BlockPos> members;
 private final Direction right;
 private SignText front,back;
 private WallSignGroup(List<BlockPos> members,Direction right){this.members=List.copyOf(members);this.right=right;}
 public List<BlockPos> members(){return members;}
 public BlockPos anchor(){return members.getFirst();}
 public Direction right(){return right;}
 public int width(){return members.size();}
 public boolean connected(){return width()>1;}
 public static boolean wall(BlockState s){return s.getBlock() instanceof WallSignBlock&&s.hasProperty(WallSignBlock.FACING);}
 private static boolean matching(Level level,BlockPos p,Direction facing){
  if(!level.hasChunkAt(p))return false;
  BlockState s=level.getBlockState(p);return wall(s)&&s.getValue(WallSignBlock.FACING)==facing;
 }
 public static WallSignGroup resolve(Level level,BlockPos start){
  if(level==null||!level.hasChunkAt(start))return new WallSignGroup(List.of(start.immutable()),Direction.EAST);
  BlockState state=level.getBlockState(start);
  if(!wall(state))return new WallSignGroup(List.of(start.immutable()),Direction.EAST);
  TickCache c;
  synchronized(CACHES){c=CACHES.computeIfAbsent(level,w->new TickCache());}
  synchronized(c){
   long now=level.getGameTime();
   if(c.tick!=now){c.tick=now;c.groups.clear();}
   WallSignGroup existing=c.groups.get(start);if(existing!=null)return existing;
   Direction facing=state.getValue(WallSignBlock.FACING),right=facing.getCounterClockWise();
   BlockPos first=start.immutable(),last=first;
   int count=1;
   while(count<=MAX_WIDTH&&matching(level,first.relative(right.getOpposite()),facing)){
    first=first.relative(right.getOpposite());count++;
   }
   while(count<=MAX_WIDTH&&matching(level,last.relative(right),facing)){
    last=last.relative(right);count++;
   }
   var positions=new ArrayList<BlockPos>(Math.min(count,MAX_WIDTH+1));
   for(BlockPos p=first;positions.size()<count;p=p.relative(right))positions.add(p);
   if(c.groups.size()+positions.size()>MAX_CACHE)c.groups.clear();
   if(count>MAX_WIDTH){
    for(BlockPos p:positions)c.groups.put(p,new WallSignGroup(List.of(p),right));
    return c.groups.getOrDefault(start,new WallSignGroup(List.of(start.immutable()),right));
   }
   WallSignGroup group=new WallSignGroup(positions,right);
   for(BlockPos p:positions)c.groups.put(p,group);
   return group;
  }
 }
 public static void invalidate(Level level){
  synchronized(CACHES){TickCache c=CACHES.get(level);if(c!=null)synchronized(c){c.groups.clear();}}
 }
 // Called only during client extraction/editing; server command execution
 // always uses that physical sign's actual text, never a neighbor's commands.
 public SignText displayText(Level level,boolean isFront,SignText fallback){
  SignText cached=isFront?front:back;if(cached!=null)return cached;
  for(BlockPos p:members)if(level.hasChunkAt(p)&&level.getBlockEntity(p) instanceof SignBlockEntity sign){
   SignText text=isFront?sign.getFrontText():sign.getBackText();
   for(Component line:text.getMessages(false))if(!line.getString().isBlank()){
    if(isFront)front=text;else back=text;return text;
   }
  }
  if(isFront)front=fallback;else back=fallback;return fallback;
 }
}
''')
add("mixin/V24ConnectedSignTextMixin.java",r'''package dev.obsidiannetwork.mixin;
import dev.obsidiannetwork.signs.WallSignGroup;
import dev.obsidiannetwork.claims.V178Claims;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.*;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
@Mixin(SignBlockEntity.class)
public abstract class V24ConnectedSignTextMixin {
 @Unique private static final ThreadLocal<Boolean> XSX_WRITING=ThreadLocal.withInitial(()->false);
 @Inject(method="getText(Z)Lnet/minecraft/world/level/block/entity/SignText;",at=@At("RETURN"),cancellable=true)
 private void xsxSharedText(boolean front,CallbackInfoReturnable<SignText> cir){
  SignBlockEntity self=(SignBlockEntity)(Object)this;Level level=self.getLevel();
  if(level==null||!level.isClientSide()||!WallSignGroup.wall(self.getBlockState()))return;
  var group=WallSignGroup.resolve(level,self.getBlockPos());
  if(group.connected())cir.setReturnValue(group.displayText(level,front,cir.getReturnValue()));
 }
 @Inject(method="getMaxTextLineWidth",at=@At("RETURN"),cancellable=true)
 private void xsxWidth(CallbackInfoReturnable<Integer> cir){
  SignBlockEntity self=(SignBlockEntity)(Object)this;
  if(!WallSignGroup.wall(self.getBlockState())||self.getLevel()==null)return;
  var group=WallSignGroup.resolve(self.getLevel(),self.getBlockPos());
  if(group.connected())cir.setReturnValue(cir.getReturnValue()*group.width());
 }
 @Inject(method="setText(Lnet/minecraft/world/level/block/entity/SignText;Z)Z",at=@At("RETURN"))
 private void xsxReplicate(SignText text,boolean front,CallbackInfoReturnable<Boolean> cir){
  if(XSX_WRITING.get()||!cir.getReturnValueZ())return;
  SignBlockEntity self=(SignBlockEntity)(Object)this;Level level=self.getLevel();
  if(level==null||!WallSignGroup.wall(self.getBlockState()))return;
  if(!(level instanceof ServerLevel world)){WallSignGroup.invalidate(level);return;}
  var editor=self.getPlayerWhoMayEdit();
  if(editor==null||self.isWaxed())return; // no actor: no cross-block write
  var group=WallSignGroup.resolve(world,self.getBlockPos());
  if(!group.connected())return;
  // Verify the whole row before editing anything beyond the clicked sign.
  // Never write into waxed signs, another editor's sign, or protected land.
  for(BlockPos p:group.members()){
   if(!world.hasChunkAt(p)||!V178Claims.mayModify(world,p,editor)
      ||!(world.getBlockEntity(p) instanceof SignBlockEntity sign)||sign.isWaxed()
      ||(sign.getPlayerWhoMayEdit()!=null&&!editor.equals(sign.getPlayerWhoMayEdit())))return;
  }
  // Vanilla already validated the actual text edit, including its filtering.
  // Preserve each sign's vanilla persistence and update packet path.
  XSX_WRITING.set(true);
  try{
   for(BlockPos p:group.members())if(!p.equals(self.getBlockPos())&&world.getBlockEntity(p) instanceof SignBlockEntity sign){
    if(sign.setText(text,front)){
     sign.setChanged();var state=world.getBlockState(p);world.sendBlockUpdated(p,state,state,3);
    }
   }
  }finally{XSX_WRITING.remove();WallSignGroup.invalidate(world);}
 }
}
''')
add("signs/WallSignCanvasState.java",r'''package dev.obsidiannetwork.signs;
import net.minecraft.core.Direction;
/** Only immutable scalars cross the render extraction/submit boundary. */
public interface WallSignCanvasState {
 record Canvas(int width,Direction right,boolean anchor){}
 Canvas xsxCanvas();
 void xsxCanvas(Canvas canvas);
}
''')
add("mixin/V24WallSignStateMixin.java",r'''package dev.obsidiannetwork.mixin;
import dev.obsidiannetwork.signs.WallSignCanvasState;
import net.minecraft.client.renderer.blockentity.state.StandingSignRenderState;
import org.spongepowered.asm.mixin.*;
@Mixin(StandingSignRenderState.class)
public abstract class V24WallSignStateMixin implements WallSignCanvasState {
 @Unique private Canvas xsxCanvas;
 @Override public Canvas xsxCanvas(){return xsxCanvas;}
 @Override public void xsxCanvas(Canvas value){xsxCanvas=value;}
}
''')
add("mixin/V24WallSignExtractMixin.java",r'''package dev.obsidiannetwork.mixin;
import dev.obsidiannetwork.signs.*;
import net.minecraft.client.renderer.blockentity.StandingSignRenderer;
import net.minecraft.client.renderer.blockentity.state.StandingSignRenderState;
import net.minecraft.client.renderer.feature.ModelFeatureRenderer;
import net.minecraft.world.level.block.entity.SignBlockEntity;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(StandingSignRenderer.class)
public abstract class V24WallSignExtractMixin {
 @Inject(method="extractRenderState(Lnet/minecraft/world/level/block/entity/SignBlockEntity;Lnet/minecraft/client/renderer/blockentity/state/StandingSignRenderState;FLnet/minecraft/world/phys/Vec3;Lnet/minecraft/client/renderer/feature/ModelFeatureRenderer$CrumblingOverlay;)V",at=@At("RETURN"))
 private void xsxExtract(SignBlockEntity sign,StandingSignRenderState state,float partial,Vec3 camera,ModelFeatureRenderer.CrumblingOverlay breaking,CallbackInfo ci){
  var data=(WallSignCanvasState)(Object)state;data.xsxCanvas(null);
  var level=sign.getLevel();
  if(level==null||!WallSignGroup.wall(sign.getBlockState()))return;
  var group=WallSignGroup.resolve(level,sign.getBlockPos());
  data.xsxCanvas(new WallSignCanvasState.Canvas(group.width(),group.right(),sign.getBlockPos().equals(group.anchor())));
  if(group.connected()){
   state.frontText=group.displayText(level,true,sign.getFrontText());
   state.backText=group.displayText(level,false,sign.getBackText());
  }
 }
}
''')
add("mixin/V24WallSignSubmitMixin.java",r'''package dev.obsidiannetwork.mixin;
import com.mojang.blaze3d.vertex.PoseStack;
import dev.obsidiannetwork.signs.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.Model;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.blockentity.AbstractSignRenderer;
import net.minecraft.client.renderer.blockentity.state.SignRenderState;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.client.renderer.feature.ModelFeatureRenderer;
import net.minecraft.world.level.block.state.properties.WoodType;
import net.minecraft.world.level.block.entity.*;
import net.minecraft.world.phys.AABB;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;
@Mixin(AbstractSignRenderer.class)
public abstract class V24WallSignSubmitMixin {
 @Unique private static final ThreadLocal<WallSignCanvasState.Canvas> XSX_CANVAS=new ThreadLocal<>();
 @Inject(method="submit(Lnet/minecraft/client/renderer/blockentity/state/SignRenderState;Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/SubmitNodeCollector;Lnet/minecraft/client/renderer/state/level/CameraRenderState;)V",at=@At("HEAD"),cancellable=true)
 private void xsxBegin(SignRenderState state,PoseStack pose,SubmitNodeCollector nodes,CameraRenderState camera,CallbackInfo ci){
  XSX_CANVAS.remove();
  if(!(state instanceof WallSignCanvasState data)||data.xsxCanvas()==null)return;
  var canvas=data.xsxCanvas();if(!canvas.anchor()){ci.cancel();return;}
  XSX_CANVAS.set(canvas);pose.pushPose();
  float center=(canvas.width()-1)*.5F;
  pose.translate(canvas.right().getStepX()*center,0,canvas.right().getStepZ()*center);
 }
 @Inject(method="submit(Lnet/minecraft/client/renderer/blockentity/state/SignRenderState;Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/SubmitNodeCollector;Lnet/minecraft/client/renderer/state/level/CameraRenderState;)V",at=@At("RETURN"))
 private void xsxEnd(SignRenderState state,PoseStack pose,SubmitNodeCollector nodes,CameraRenderState camera,CallbackInfo ci){
  if(XSX_CANVAS.get()!=null){XSX_CANVAS.remove();pose.popPose();}
 }
 @Inject(method="submitSign",at=@At("HEAD"))
 private void xsxBoard(PoseStack pose,int light,WoodType type,Model.Simple model,ModelFeatureRenderer.CrumblingOverlay breaking,SubmitNodeCollector nodes,CallbackInfo ci){
  var canvas=XSX_CANVAS.get();if(canvas!=null){pose.pushPose();pose.scale(canvas.width(),1,1);}
 }
 @Inject(method="submitSign",at=@At("RETURN"))
 private void xsxBoardEnd(PoseStack pose,int light,WoodType type,Model.Simple model,ModelFeatureRenderer.CrumblingOverlay breaking,SubmitNodeCollector nodes,CallbackInfo ci){
  if(XSX_CANVAS.get()!=null)pose.popPose();
 }
 @Inject(method="submitSignText",at=@At("HEAD"))
 private void xsxText(SignRenderState state,PoseStack pose,SubmitNodeCollector nodes,SignText text,CallbackInfo ci){
  var canvas=XSX_CANVAS.get();if(canvas==null)return;
  pose.pushPose();
  var font=Minecraft.getInstance().font;
  var lines=text.getMessages(state.isTextFilteringEnabled);
  int first=-1,last=-1,longest=0;
  for(int i=0;i<lines.length;i++)if(!lines[i].getString().isBlank()){
   if(first<0)first=i;last=i;longest=Math.max(longest,font.width(lines[i]));
  }
  if(first<0)return;
  int lineHeight=state.textLineHeight;
  float heightScale=45F/Math.max(1,font.lineHeight+(last-first)*lineHeight);
  float widthScale=state.maxTextLineWidth/(float)Math.max(1,longest);
  float scale=Math.max(.01F,Math.min(heightScale,widthScale));
  pose.scale(scale,scale,scale);
  pose.translate(0,(1.5-(first+last)*.5)*lineHeight+(canvas.width()>1?2F/scale:0),0);
 }
 @Inject(method="submitSignText",at=@At("RETURN"))
 private void xsxTextEnd(SignRenderState state,PoseStack pose,SubmitNodeCollector nodes,SignText text,CallbackInfo ci){
  if(XSX_CANVAS.get()!=null)pose.popPose();
 }
 @Inject(method="getRenderBoundingBox(Lnet/minecraft/world/level/block/entity/SignBlockEntity;)Lnet/minecraft/world/phys/AABB;",at=@At("RETURN"),cancellable=true)
 private void xsxBounds(SignBlockEntity sign,CallbackInfoReturnable<AABB> cir){
  var level=sign.getLevel();
  if(level==null||!WallSignGroup.wall(sign.getBlockState()))return;
  var group=WallSignGroup.resolve(level,sign.getBlockPos());
  if(group.connected()&&sign.getBlockPos().equals(group.anchor())){
   var p=group.anchor();var q=group.members().getLast();
   cir.setReturnValue(new AABB(Math.min(p.getX(),q.getX()),p.getY(),Math.min(p.getZ(),q.getZ()),Math.max(p.getX(),q.getX())+1,p.getY()+1,Math.max(p.getZ(),q.getZ())+1));
  }
 }
}
''')
p=R/"obsidiannetwork.mixins.json";v=json.loads(p.read_text("utf8"))
v["mixins"].append("V24ConnectedSignTextMixin")
v["client"].extend(["V24WallSignStateMixin","V24WallSignExtractMixin","V24WallSignSubmitMixin"])
p.write_text(json.dumps(v,indent=2)+"\n","utf8")
print("V179_V24_CONNECTED_WALL_SIGNS_EXTRACT_SUBMIT_SOURCE_PASS")
