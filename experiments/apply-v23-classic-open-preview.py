#!/usr/bin/env python3
"""Fix the real v23 Classic double shell: the visible item-owning stand is
intentionally retained by the walk-in safety path. Hide its render only while
its exact synced cosmetic opening preview is alive. No persisted visibility
changes, no item mutations, no global tick work."""
import os
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def edit(rel,a,b):
 p=J/rel;s=p.read_text("utf8")
 assert s.count(a)==1,(rel,a,s.count(a))
 p.write_text(s.replace(a,b,1),"utf8")
visual="powerarmor/PowerArmorVisualEntity.java"
edit(visual," public void beginPhase(int next){",r''' // Exact ID of the persistent stand represented by this temporary shell.
 private static final EntityDataAccessor<Integer> XSX_CLASSIC_PREVIEW_STAND=
     SynchedEntityData.defineId(PowerArmorVisualEntity.class,EntityDataSerializers.INT);
 public void xsxSetClassicPreviewStand(int id){
  entityData.set(XSX_CLASSIC_PREVIEW_STAND,id);
 }
 public boolean xsxReplacesClassicStand(int id){
  return id>=0 && entityData.get(V175_PHASE)==8 && !xsxNanotech()
      && entityData.get(XSX_CLASSIC_PREVIEW_STAND)==id;
 }
 public void beginPhase(int next){''')
edit(visual,"  builder.define(V175_PHASE,0);","  builder.define(V175_PHASE,0);\n  builder.define(XSX_CLASSIC_PREVIEW_STAND,-1);")
entry="powerarmor/PowerArmorEntrySequence655.java"
edit(entry,"  view.begin(true);view.beginPhase(8);",
     "  view.begin(true);view.beginPhase(8);\n  view.xsxSetClassicPreviewStand(stand.getId());")
p=J/"powerarmor/V23ClassicPreview.java";assert not p.exists()
p.write_text(r'''package dev.obsidiannetwork.powerarmor;

import net.minecraft.world.entity.decoration.ArmorStand;

/** The original stand always owns its real equipment. A preview only
 * substitutes its visible shell. No state remains after a preview disappears. */
public final class V23ClassicPreview {
 private V23ClassicPreview(){}
 public static boolean replaces(ArmorStand stand){
  if(stand instanceof PowerArmorVisualEntity||stand.isRemoved()||!PowerArmorSuitWorld.full(stand))return false;
  return !stand.level().getEntitiesOfClass(PowerArmorVisualEntity.class,
    stand.getBoundingBox().inflate(.5D),
    v->!v.isRemoved()&&v.xsxReplacesClassicStand(stand.getId())).isEmpty();
 }
}
''',"utf8")
renderer="client/V5HiddenStandRender.java"
edit(renderer,"import dev.obsidiannetwork.powerarmor.PowerArmorSuitWorld;",
"""import dev.obsidiannetwork.powerarmor.PowerArmorSuitWorld;
import dev.obsidiannetwork.powerarmor.V23ClassicPreview;
import net.minecraft.resources.Identifier;
import net.minecraft.util.context.ContextKey;
import net.neoforged.neoforge.client.event.RenderLivingEvent;""")
edit(renderer,"public final class V5HiddenStandRender {",r'''public final class V5HiddenStandRender {
 private static final ContextKey<Boolean> XSX_PREVIEW_ONLY=new ContextKey<>(
   Identifier.fromNamespaceAndPath("obsidiannetwork","classic_open_preview_only"));
 @SubscribeEvent public static void hideOriginal(RenderLivingEvent.Pre<?,?,?> e){
  if(e.getRenderState() instanceof ArmorStandRenderState state
      &&state.getRenderDataOrDefault(XSX_PREVIEW_ONLY,false))e.setCanceled(true);
 }''')
edit(renderer,"   if(!stand.isInvisible()||!PowerArmorSuitWorld.full(stand))return;",
"""   boolean preview=V23ClassicPreview.replaces(stand);
   // Render states can be recycled: clear the flag on EVERY extraction.
   state.setRenderData(XSX_PREVIEW_ONLY,preview);
   if(!preview&&(!stand.isInvisible()||!PowerArmorSuitWorld.full(stand)))return;""")
edit("powerarmor/PowerArmorStand.java",
     '   if(isInvisible())return state.setAndContinue(RawAnimation.begin().thenPlay("animation.power_armor.hidden_stand"));',
     '   if(isInvisible()||(level().isClientSide()&&V23ClassicPreview.replaces(this)))return state.setAndContinue(RawAnimation.begin().thenPlay("animation.power_armor.hidden_stand"));')
# The existing loaded-world walk-in fixture already spawns the original
# stand and temporary opening visual before crossing its physical threshold.
# Assert that the render substitution applies while the real stand is intact.
p=J/"build103/Build103GameTests.java";s=p.read_text("utf8")
a='check(!player.isInvisible(),"B662 player hidden before physical entry");'
assert s.count(a)==1,("classic real opening fixture",s.count(a))
s=s.replace(a,a+r'''
                  check(dev.obsidiannetwork.powerarmor.PowerArmorSuitWorld.full(stand),
                    "Classic preview must not take real armor from stand");
                  check(dev.obsidiannetwork.powerarmor.V23ClassicPreview.replaces(stand),
                    "Classic original closed stand must be replaced by open preview");
                  System.out.println("V179_V23_CLASSIC_EXACT_OPEN_PREVIEW_PASS");
''',1)
p.write_text(s,"utf8")
print("V179_V23_CLASSIC_EXACT_OPEN_PREVIEW_SOURCE_PASS")
