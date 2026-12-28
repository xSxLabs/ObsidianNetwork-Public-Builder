#!/usr/bin/env python3
"""Prefer dedicated Enchanting Cells on the exact descriptor storage path."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
p=J/"core/StorageNetwork.java";s=p.read_text("utf8")
# Both previewInsertExact and insertExactChecked use the same list. Put
# dedicated cells before ordinary equipment cells at attachment time.
# No per-insert sorting/allocation, no tick work, no changes to old payloads.
a=s.index("void addEquipmentCell(")
b=s.index("boolean removeEquipmentCell(",a)
part=s[a:b]
pat=r'(?m)^([ \t]*)(this\.)?equipmentCells\.add\((\w+)\);'
m=re.search(pat,part);assert m,"equipment attachment insertion anchor"
indent=m.group(1);field=(m.group(2) or "")+"equipmentCells";cell=m.group(3)
replacement=indent+"// Dedicated book storage takes precedence regardless of physical slot order.\n"+indent+f"if ({cell}.xsxEnchanting()) {field}.add(0,{cell});\n"+indent+f"else {field}.add({cell});"
part,n=re.subn(pat,lambda _:replacement,part);assert n==1
s=s[:a]+part+s[b:]
p.write_text(s,"utf8")
# The existing 50-drive test runs against real connected drives with normal
# cells. Use two slots on the same drive, preserving the original contents.
# Exercise both attachment orders and exact live network preview/commit.
p=J/"build103/Build103GameTests.java";s=p.read_text("utf8")
a='System.out.println("V179_V20_EQUIPMENT_METER_EXCLUSION_PASS");'
assert s.count(a)==1
s=s.replace(a,a+r'''
                    {
                      var mixed22=(dev.obsidiannetwork.blockentity.StorageDriveBlockEntity)
                        level.getBlockEntity(h.absolutePos(new BlockPos(2,2,1)));
                      var storage22=rt.storage();
                      var normal0=mixed22.removeCellAt(0);
                      var normal1=mixed22.removeCellAt(1);
                      if(normal0.isEmpty()||normal1.isEmpty())throw new IllegalStateException("Mixed Drive fixture missing normal cells");
                      var equipItem22=ObsidianNetwork.EQUIPMENT_CELL_64K.get();
                      var enchantItem22=ObsidianNetwork.ENCHANTING_CELL.get();
                      var namedBook22=new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.ENCHANTED_BOOK);
                      namedBook22.enchant(level.registryAccess().lookupOrThrow(net.minecraft.core.registries.Registries.ENCHANTMENT)
                        .getOrThrow(net.minecraft.world.item.enchantment.Enchantments.MENDING),1);
                      namedBook22.set(net.minecraft.core.component.DataComponents.CUSTOM_NAME,net.minecraft.network.chat.Component.literal("Mixed Drive regression"));
                      var desc22=new dev.obsidiannetwork.platform.MinecraftItemStackCodec(level.registryAccess()).describe(namedBook22);
                      var book22=desc22.key();
                      byte[] payload22=desc22.canonicalPayload();
                      rt.descriptors().registerKnown(book22,payload22);
                      for(int order22=0;order22<2;order22++){
                        int equipSlot22=order22,enchantSlot22=1-order22;
                        // In the first pass the ordinary equipment cell is
                        // attached before the dedicated Enchanting Cell.
                        var shell0=new net.minecraft.world.item.ItemStack(order22==0?equipItem22:enchantItem22);
                        var shell1=new net.minecraft.world.item.ItemStack(order22==0?enchantItem22:equipItem22);
                        if(!mixed22.insertCellAt(0,shell0)||!mixed22.insertCellAt(1,shell1))
                          throw new IllegalStateException("Mixed Drive cell insertion order "+order22);
                        if(storage22.previewInsertExact(book22,payload22,2L)!=2L||
                           storage22.insertExact(book22,payload22,1L)!=1L||
                           storage22.insertExactFollowingPreview(book22,payload22,1L)!=1L)
                          throw new IllegalStateException("Mixed Drive book preview/insert");
                        if(enchantItem22.readStore(mixed22.cellStack(enchantSlot22)).amount(book22)!=2L||
                           equipItem22.readStore(mixed22.cellStack(equipSlot22)).amount(book22)!=0L||
                           storage22.cells().stream().anyMatch(c->c.amount(book22)>0L))
                          throw new IllegalStateException("Enchanting Cell priority lost in mixed Drive order "+order22);
                        if(storage22.extract(book22,1L)!=1L||
                           enchantItem22.readStore(mixed22.cellStack(enchantSlot22)).amount(book22)!=1L)
                          throw new IllegalStateException("Mixed Drive exact extraction");
                        var savedEnchant22=mixed22.removeCellAt(enchantSlot22);
                        if(enchantItem22.readStore(savedEnchant22).amount(book22)!=1L||
                           !mixed22.insertCellAt(enchantSlot22,savedEnchant22)||
                           storage22.extract(book22,1L)!=1L)
                          throw new IllegalStateException("Mixed Drive detach/reinsert conservation");
                        if(!storage22.index().snapshot().isEmpty()&&storage22.index().amount(book22)!=0L)
                          throw new IllegalStateException("Mixed Drive ghost book index");
                        if(mixed22.removeCellAt(equipSlot22).isEmpty()||mixed22.removeCellAt(enchantSlot22).isEmpty())
                          throw new IllegalStateException("Mixed Drive cleanup");
                      }
                      if(!mixed22.insertCellAt(0,normal0)||!mixed22.insertCellAt(1,normal1))
                        throw new IllegalStateException("Mixed Drive original cells restore");
                      System.out.println("V179_V22_ENCHANTING_MIXED_REAL_DRIVE_PRIORITY_PASS");
                    }
'''.replace("!storage22.index().snapshot().isEmpty()&&",""),1)
p.write_text(s,"utf8")
print("V179_V22_ENCHANTING_CELL_ATTACHMENT_PRIORITY_SOURCE_PASS")
