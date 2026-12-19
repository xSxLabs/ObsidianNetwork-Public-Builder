#!/usr/bin/env python3
"""Keep per-backpack sort across rejoin, including empty menus.

Existing B1302 already saves the boolean in the actual owned ItemStack.
Replace the client dependency on visible item previews with one authoritative
menu-scoped sync on open and after a sort request. No periodic packets,
new inventory slots, sort comparator changes or storage cell changes.
"""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
mp=J/"backpack/V176BackpackMenu.java";sp=J/"client/V176BackpackScreen.java"
m=mp.read_text("utf8");s=sp.read_text("utf8")
def once(src,old,new):
 assert src.count(old)==1,(old[:130],src.count(old))
 return src.replace(old,new,1)
# Load from the original backpack's saved component even with zero entries.
m=once(m,"  if(action==2)return sort(server);",'''  if(action==32962)return xsxSyncSort(server);
  if(action==2)return sort(server);''')
assert m.count("32962")==1
old=''' public boolean sort(ServerPlayer player){
  if(player.containerMenu!=this)return false;
  boolean result=storage.sort();
  if(result)broadcastChanges();
  return result;
 }'''
new=''' public boolean sort(ServerPlayer player){
  if(player.containerMenu!=this)return false;
  boolean result=storage.sort();
  if(result){
   player.getInventory().setChanged();
   broadcastChanges();
  }
  xsxSyncSort(player);
  return result;
 }
 private boolean xsxSyncSort(ServerPlayer player){
  if(player.containerMenu!=this||!storage.source.valid())return false;
  storage.xsxLoadSortOnce();
  net.neoforged.neoforge.network.PacketDistributor.sendToPlayer(player,
      new V179BackpackSortSync(containerId,storage.countSort));
  return true;
 }'''
m=once(m,old,new)
# Re-read when the real immutable CUSTOM_DATA component changes, not on each
# list entry or every tick. Existing cache keys include countSort.
m=once(m,'''   private boolean xsxSortLoaded=false;
   private void xsxLoadSortOnce(){
    if(xsxSortLoaded||!source.valid())return;
    var data=source.current().getOrDefault(
        net.minecraft.core.component.DataComponents.CUSTOM_DATA,
        net.minecraft.world.item.component.CustomData.EMPTY).copyTag();
    countSort=data.getBooleanOr("xsx_v176_backpack_sort_count",false);
    xsxSortLoaded=true;
   }''','''   private net.minecraft.world.item.component.CustomData xsxSortSnapshot=null;
   private void xsxLoadSortOnce(){
    if(!source.valid())return;
    var component=source.current().getOrDefault(
        net.minecraft.core.component.DataComponents.CUSTOM_DATA,
        net.minecraft.world.item.component.CustomData.EMPTY);
    if(component==xsxSortSnapshot)return;
    countSort=component.copyTag().getBooleanOr("xsx_v176_backpack_sort_count",false);
    xsxSortSnapshot=component;
   }''')
assert 'tag.putBoolean("xsx_v176_backpack_sort_count",requested)' in m
assert "if(!source.save(updated))return false;" in m
# Remove the client-side optimistic toggle and the dependency on preview slot 4.
old=''' private void xsxReadSortMode(){
  if(filterEditor)return;
  var preview=menu.getSlot(4).getItem();
  if(preview.isEmpty())return;
  var tag=preview.getOrDefault(
      net.minecraft.core.component.DataComponents.CUSTOM_DATA,
      net.minecraft.world.item.component.CustomData.EMPTY).copyTag();
  if(!tag.contains("xsx_v176_backpack_sort_count"))return;
  boolean actual=tag.getBooleanOr("xsx_v176_backpack_sort_count",false);
  if(actual!=countSort){countSort=actual;xsxUpdateSortLabel();}
 }'''
new=''' private boolean xsxSortRequested=false,xsxSortReceived=false;
 private void xsxReadSortMode(){
  if(xsxSortRequested)return;
  var mc=net.minecraft.client.Minecraft.getInstance();
  if(mc.player==null||mc.gameMode==null||mc.player.containerMenu!=menu)return;
  xsxSortRequested=true;
  button(32962);
 }
 public void xsxApplySortMode(int containerId,boolean actual){
  var mc=net.minecraft.client.Minecraft.getInstance();
  if(mc.screen!=this||mc.player==null||mc.player.containerMenu!=menu||menu.containerId!=containerId)return;
  countSort=actual;xsxSortReceived=true;xsxUpdateSortLabel();
 }'''
s=once(s,old,new)
s=once(s,'''countSort=!countSort;
         xsxUpdateSortLabel();
        button(2);''','''if(xsxSortReceived)button(2);''') if '''countSort=!countSort;
         xsxUpdateSortLabel();
        button(2);''' in s else re.sub(r"countSort=!countSort;\s*xsxUpdateSortLabel\(\);\s*button\(2\);","if(xsxSortReceived)button(2);",s,count=1)
assert "countSort=!countSort;" not in s and "if(xsxSortReceived)button(2);" in s
s=once(s,'Component.literal("A-Z"),b->{','Component.literal(xsxSortReceived?(countSort?"M ↓":"A-Z"):"..."),b->{')
# Vanilla menu IDs scope the response; no extra item data is sent.
payload=J/"backpack/V179BackpackSortSync.java"
assert not payload.exists()
payload.write_text(r'''package dev.obsidiannetwork.backpack;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
public record V179BackpackSortSync(int menuId,boolean countSort) implements CustomPacketPayload{
 public static final Type<V179BackpackSortSync> TYPE=new Type<>(Identifier.fromNamespaceAndPath("obsidiannetwork","backpack_sort_sync"));
 public static final StreamCodec<RegistryFriendlyByteBuf,V179BackpackSortSync> CODEC=StreamCodec.of(
  (buf,p)->{buf.writeVarInt(p.menuId());buf.writeBoolean(p.countSort());},
  buf->new V179BackpackSortSync(buf.readVarInt(),buf.readBoolean()));
 @Override public Type<? extends CustomPacketPayload> type(){return TYPE;}
 @EventBusSubscriber(modid="obsidiannetwork")
 public static final class Handler{
  @SubscribeEvent public static void register(RegisterPayloadHandlersEvent e){
   e.registrar("1").playToClient(TYPE,CODEC);
  }
 }
}
''',"utf8")
client=J/"client/V179BackpackSortSyncClient.java"
assert not client.exists()
client.write_text(r'''package dev.obsidiannetwork.client;
import dev.obsidiannetwork.backpack.V179BackpackSortSync;
import net.minecraft.client.Minecraft;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;
@EventBusSubscriber(modid="obsidiannetwork",value=Dist.CLIENT)
public final class V179BackpackSortSyncClient{
 private V179BackpackSortSyncClient(){}
 @SubscribeEvent public static void register(RegisterClientPayloadHandlersEvent event){
  event.register(V179BackpackSortSync.TYPE,(payload,context)->accept(payload));
 }
 public static void accept(V179BackpackSortSync payload){
  if(Minecraft.getInstance().screen instanceof V176BackpackScreen screen)
   screen.xsxApplySortMode(payload.menuId(),payload.countSort());
 }
}
''',"utf8")
assert "xsxReadSortMode();" in s
assert "xsxSortRequested=true;" in s
assert "menu.containerId!=containerId" in s
assert "xsxSyncSort(player)" in m
assert "if(xsxShiftLayoutFrozen)return xsxShiftEntries;" in m
mp.write_text(m,"utf8");sp.write_text(s,"utf8")
print("V179_BACKPACK_SORT_REJOIN_EMPTY_GUI_AUTHORITATIVE_SYNC_PASS")
