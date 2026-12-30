#!/usr/bin/env python3
import sys,json,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
 j="dev/obsidiannetwork/"
 config=json.loads(z.read("obsidiannetwork.mixins.json"))
 assert "V24ConnectedSignTextMixin" in config["mixins"]
 for n in ("V24WallSignStateMixin","V24WallSignExtractMixin","V24WallSignSubmitMixin"):assert n in config["client"]
 for cls,tokens in (
 ("signs/WallSignGroup",(b"MAX_WIDTH",b"MAX_CACHE",b"hasChunkAt",b"displayText",b"getCounterClockWise")),
 ("mixin/V24ConnectedSignTextMixin",(b"mayModify",b"isWaxed",b"getPlayerWhoMayEdit",b"sendBlockUpdated")),
 ("mixin/V24WallSignExtractMixin",(b"extractRenderState",b"StandingSignRenderState",b"xsxCanvas")),
 ("mixin/V24WallSignSubmitMixin",(b"submitSignText",b"submitSign",b"getRenderBoundingBox",b"pushPose",b"popPose",b"scale")),
 ):
  data=z.read(j+cls+".class")
  assert all(t in data for t in tokens),(cls,tokens)
 assert "connected_wall_signs" not in z.read("META-INF/neoforge.mods.toml").decode()
 print("V179_V24_CONNECTED_WALL_SIGNS_FINAL_JAR_PASS")
