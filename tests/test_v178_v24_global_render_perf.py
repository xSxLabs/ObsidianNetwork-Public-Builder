#!/usr/bin/env python3
"""Pixel equivalence and fail-closed source checks for v24."""
import ast,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"features/v178/apply-v178-v24-global-render-perf.py"
class RenderPerf(unittest.TestCase):
 def test_tint_lookup_exact(self):
  for tint in (0x79b4ff,0x6acaf2,0x7e94d5):
   for alpha in (78,175):
    r=[((c*(255-alpha)+((tint>>16)&255)*alpha)//255)<<16 for c in range(256)]
    g=[((c*(255-alpha)+((tint>>8)&255)*alpha)//255)<<8 for c in range(256)]
    b=[(c*(255-alpha)+(tint&255)*alpha)//255 for c in range(256)]
    for channel in range(256):
     for color in ((channel<<16)|0x005577,0x770000|(channel<<8)|0x55,0x775500|channel):
      expected=0xff000000
      for shift in (0,8,16):
       expected|=((((color>>shift)&255)*(255-alpha)+((tint>>shift)&255)*alpha)//255)<<shift
      self.assertEqual(expected,0xff000000|r[(color>>16)&255]|g[(color>>8)&255]|b[color&255])
 def test_contract(self):
  s=P.read_text();ast.parse(s)
  for token in ("v24Fresh=!valid","if(v24Changed)texture.upload()",
    "V24_PREVIOUS_PIXELS","V24_X_BORDER","V24_TINT","v24Pixels=null",
    "if(wantHostiles||playerMarkers)","v24ScanWorld.get()==p.level()",
    "v24CuriosFind.invoke(null,player)","V24_RENDER_DIRECTIONS",
    'prune("multitool",300)','prune("hammer",1)',"assert e[\"faces\"]"):
   self.assertIn(token,s)
  self.assertNotIn("forceChunk(",s)
if __name__=="__main__":unittest.main()
