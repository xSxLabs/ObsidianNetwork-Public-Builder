#!/usr/bin/env python3
"""P0: malformed dropped filter data must never abort block placement."""
import os,re
from pathlib import Path
root=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
for kind in ("Importer","Exporter"):
    p=root/"blockentity"/(kind+"BlockEntity.java")
    s=p.read_text()
    pattern=r"(public void restoreDroppedFilterKeys\(byte\[\] encoded\)\s*\{)\s*java\.util\.Set<dev\.obsidiannetwork\.core\.ItemKey> decoded\s*=\s*dev\.obsidiannetwork\.core\.ItemKeyListCodec\.decode\(encoded\);"
    replacement=r"""\1
        // V179_FILTER_PLACEMENT_SAFE: malformed external data is ignored before mutation.
        if (encoded == null || encoded.length == 0) return;
        java.util.Set<dev.obsidiannetwork.core.ItemKey> decoded;
        try {
            decoded = dev.obsidiannetwork.core.ItemKeyListCodec.decode(encoded);
        } catch (IllegalArgumentException invalidFilter) {
            return;
        }"""
    s,n=re.subn(pattern,replacement,s)
    assert n==1,(p,n)
    p.write_text(s)
    p=root/"block"/(kind+"Block.java")
    s=p.read_text()
    pattern=r'if \(!filter\.contains\("filter_keys"\)\) return;\s*net\.minecraft\.nbt\.CompoundTag onlyFilter = new net\.minecraft\.nbt\.CompoundTag\(\);\s*onlyFilter\.put\("filter_keys", filter\.get\("filter_keys"\)\.copy\(\)\);\s*\(\(dev\.obsidiannetwork\.blockentity\.'+kind+r'BlockEntity\)be\)\.restoreDroppedFilterKeys\(onlyFilter\.getByteArray\("filter_keys"\)\.orElse\(new byte\[0\]\)\);\s*be\.setChanged\(\);'
    replacement='''// V179_FILTER_PLACEMENT_SAFE: only typed, nonempty bytes reach the restore boundary.
        filter.getByteArray("filter_keys").filter(bytes -> bytes.length > 0).ifPresent(bytes ->
            ((dev.obsidiannetwork.blockentity.'''+kind+'''BlockEntity)be).restoreDroppedFilterKeys(bytes));'''
    s,n=re.subn(pattern,lambda _:replacement,s)
    assert n==1,(p,n)
    p.write_text(s)
print("V179_IMPORT_EXPORT_FILTER_PLACEMENT_SAFE")
