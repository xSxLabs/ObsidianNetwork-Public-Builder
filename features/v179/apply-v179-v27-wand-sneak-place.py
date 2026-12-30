#!/usr/bin/env python3
"""Wand sneak-use places blocks instead of cycling mode; keep the GUI controls."""
import os,re
from pathlib import Path
J=Path(os.environ["V1_SOURCE_ROOT"])/"dev/obsidiannetwork"
def edit(rel,fn):
 p=J/rel;s=p.read_text("utf8");p.write_text(fn(s),"utf8")
def once(s,a,b):
 assert s.count(a)==1,(a[:160],s.count(a))
 return s.replace(a,b,1)
def tool(s):
 pattern=r'(?m)^[ \t]*if\(kind==Kind\.WAND&&p\.isShiftKeyDown\(\)\)\{\s*int mode=\(mode\(tool\)\+1\)%4;write\(tool,"mode",Integer\.toString\(mode\)\);\s*tell\(p,"Building Wand: "\+new String\[\]\{"Surface","Row","Column","Single"\}\[mode\]\);return InteractionResult\.SUCCESS;\s*\}\n'
 s,n=re.subn(pattern,"",s)
 assert n==1,("wand sneak mode branch",n)
 s=once(s,'if(setting(tool,"preview",1,1)==0||p.isShiftKeyDown())return List.of();',
 'if(setting(tool,"preview",1,1)==0||(kind!=Kind.WAND&&p.isShiftKeyDown()))return List.of();')
 # The server now executes a funded wand operation on click. Do not overwrite
 # its completion result with an obsolete queued notification.
 s=once(s,'  tell(p,"Queued "+changes.size()+" blocks.");return InteractionResult.SUCCESS;',
 '  if(((V179BuildingTool)tool.getItem()).kind()!=Kind.WAND)tell(p,"Queued "+changes.size()+" blocks.");return InteractionResult.SUCCESS;')
 assert "if(kind==Kind.EXCHANGER&&p.isShiftKeyDown())" in s
 assert "if(p.isShiftKeyDown()||copyMode(tool)==0)" in s
 return s
edit("building/V179BuildingTool.java",tool)
def preview(s):
 s=once(s,"||mc.player.isSpectator()||mc.player.isShiftKeyDown()||",
 "||mc.player.isSpectator()||")
 s=once(s,"!(mc.player.getMainHandItem().getItem() instanceof V179BuildingTool item)||",
 "!(mc.player.getMainHandItem().getItem() instanceof V179BuildingTool item)||(mc.player.isShiftKeyDown()&&item.kind()!=V179BuildingTool.Kind.WAND)||")
 return s
edit("client/V179BuildingPreviewClient.java",preview)
edit("client/V179BuildingToolScreen.java",lambda s:once(s,"Right-click to extend; sneak to cycle","Sneak-use on interactive blocks"))
print("V179_V27_WAND_SNEAK_PLACE_KEEP_GUI_MODE_SOURCE_PASS")
