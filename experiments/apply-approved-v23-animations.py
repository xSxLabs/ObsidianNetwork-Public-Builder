#!/usr/bin/env python3
"""Restore the exact user-approved Build 2067 resources before packaging.
No Java, texture, or other resource modifications. The asset ZIP is stored
beside this script in Git; no expiring artifact or network dependency.
"""
import hashlib, json, os, sys, zipfile
from pathlib import Path

asset = Path(__file__).with_name("approved-v23-animation-assets.zip")
def digest(data):
    return hashlib.sha256(data).hexdigest()
def resources():
    with zipfile.ZipFile(asset) as z:
        assert set(z.namelist()) == {"animation.json","model-mk1.json","sha256.json"}
        animation = z.read("animation.json")
        model = z.read("model-mk1.json")
        manifest = json.loads(z.read("sha256.json"))
    assert digest(animation) == "cc2cb15ebd00f0c6d835d46b3701b29b4a4ad64e3d144000b4558521b55f30b3"
    assert digest(model) == "f7d6fd1460ec7d6bc73a50ab6555f6da1184d6fcb61a24fca98d45aa0da35326"
    anchor = b'"identifier":"geometry.power_armor_visual_mk1"'
    assert model.count(anchor) == 1
    result = {}
    prefix = "assets/obsidiannetwork/geckolib/"
    for mk in range(1,25):
        result[prefix+f"animations/entity/power_armor_visual_mk{mk}.animation.json"] = animation
        result[prefix+f"models/entity/power_armor_visual_mk{mk}.geo.json"] = model.replace(
            anchor, f'"identifier":"geometry.power_armor_visual_mk{mk}"'.encode())
    assert manifest == {name:digest(data) for name,data in result.items()}
    # v24 requested correction: Classic chest remains shut, including
    # the individually animated chest lamellae and reactor descendants.
    # The exact approved archive remains immutable; other sequences and
    # geometry remain semantically identical to the approved version.
    import copy
    original=json.loads(animation)
    changed=copy.deepcopy(original)
    bones=json.loads(model)["minecraft:geometry"][0]["bones"]
    locked={"chest_left","chest_right"}
    while True:
        children={b["name"] for b in bones if b.get("parent") in locked}
        if children<=locked: break
        locked.update(children)
    assert "reactor" in locked and "xsx_v2_lamella_000" in locked
    classic={"animation.power_armor."+name for name in
        ("open","close","equip","unequip","entry_open","entry_close","exit_open","exit_close")}
    assert classic<=changed["animations"].keys()
    for name,clip in changed["animations"].items():
        if name not in classic: continue
        tracks=clip["bones"]
        for bone in locked:
            if bone in tracks:
                for axis in ("position","rotation","scale"):
                    if axis in tracks[bone]:
                        tracks[bone][axis]=[1,1,1] if axis=="scale" else [0,0,0]
        assert tracks.get("helmet")==original["animations"][name]["bones"].get("helmet")
        assert tracks.get("faceplate")==original["animations"][name]["bones"].get("faceplate")
        assert tracks["rear_left"]==original["animations"][name]["bones"]["rear_left"]
        assert tracks["rear_right"]==original["animations"][name]["bones"]["rear_right"]
        assert all(tracks[b]==v for b,v in original["animations"][name]["bones"].items() if b not in locked)
    assert all(clip==original["animations"][name] for name,clip in changed["animations"].items() if name not in classic)
    closed=json.dumps(changed,ensure_ascii=False,separators=(",",":")).encode("utf8")
    for name in result:
        if "/animations/" in name: result[name]=closed
    return result

if __name__ == "__main__":
    expected = resources()
    if len(sys.argv)==3 and sys.argv[1]=="--verify-jar":
        with zipfile.ZipFile(sys.argv[2]) as z:
            for name,data in expected.items():
                assert z.read(name)==data, name
        print("APPROVED_V23_ANIMATION_48_EXACT_FINAL_JAR_PASS")
    elif len(sys.argv)==1:
        root=Path(os.environ["V1_RESOURCE_ROOT"])
        for name,data in expected.items():
            p=root/name
            assert p.is_file(),name
            p.write_bytes(data)
        print("APPROVED_V23_ANIMATION_48_EXACT_SOURCE_PASS")
    else:
        raise SystemExit("Usage: apply-approved-v23-animations.py [--verify-jar JAR]")
