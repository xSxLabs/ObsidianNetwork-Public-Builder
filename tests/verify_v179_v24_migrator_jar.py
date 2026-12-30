import sys,zipfile,json
from pathlib import Path
p=Path(sys.argv[1])
with zipfile.ZipFile(p) as z:
    root="dev/obsidiannetwork/"
    checks={
        "blockentity/SystemMigratorBlockEntity.class": [b"migrateController",b"ae2:controller",b"refinedstorage:controller",b"SystemMigratorAeBridge",b"mayModify"],
        "compat/ae2/SystemMigratorAeBridge.class":[b"AEItemKey",b"AEFluidKey",b"getCachedInventory",b"previewInsertExact",b"MODULATE",b"SIMULATE",b"refund",b"FluidCellNetwork"],
        "compat/refinedstorage/SystemMigratorRsBridge.class":[b"migrateFluidBatch",b"FluidCellNetwork",b"migrateOneBatch"],
        "compat/SystemMigratorTooltip.class":[b"tooltip.obsidiannetwork.system_migrator.controller"]
    }
    for name,need in checks.items():
        data=z.read(root+name)
        for token in need: assert token in data,(name,token)
    for lang in ("en_us","de_de"):
        d=json.loads(z.read("assets/obsidiannetwork/lang/"+lang+".json"))
        assert d["tooltip.obsidiannetwork.system_migrator"]=="Migrates Refined Storage or Applied Energistics 2 complete to Network Storage"
        assert "Controller" in d["tooltip.obsidiannetwork.system_migrator.controller"]
    assert not any(n.startswith("appeng/") for n in z.namelist()),"AE2 must remain optional"
print("V179_V24_AE2_RS_CONTROLLER_MIGRATOR_JAR_PASS")
