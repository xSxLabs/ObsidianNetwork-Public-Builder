# V49: hand-authored reference-matched pixel art, four texels per vanilla UV unit.
# No runtime shading, animation or extra render pass. All surfaces have baked relief.
S=4
# shell, dark alloy, contrasting armor plates, bright trim, visor, chest pattern
LOOKS=[
('465235','161c17','718059','39e8fa','tactical','vest'),
('9b9077','282722','cfc2a6','bcb49c','goggles','vest'),
('a91420','3b0a12','dd2932','ffce3e','flash','bolt'),
('e2b51a','211c1a','ffda4c','d3212d','reverse','bolt'),
('30343a','12151b','858b93','e83540','ant','ant'),
('70777d','17191e','e2e5e6','e73541','ant','ant'),
('26282d','0e1014','454950','c6a44b','bat','bat'),
('1b2028','0b0e14','303a4b','2286ed','night','bird'),
('21478b','142345','b11e2a','ffcb38','human','super'),
('25272c','0c0e12','50565d','cbd2d8','human_dark','super'),
('d8dce0','65727c','b7a16b','36e4fa','visor','shield'),
('223665','0f1932','485c93','f23848','red','shield'),
('bfcbd1','293945','edf1f4','39dbea','elite','core'),
('233d7b','121c34','3978d0','6bcaff','blue','core'),
('312743','100d1b','584276','a65cf3','hood','rune'),
('bfc4c4','333539','ece6d7','ffae36','gold','core'),
('4b4e4d','1a1d20','797d78','e6b838','mecha','hazard'),
('13232a','080f14','26404a','1be5e7','cyber','circuit'),
('422454','180d26','764595','e478ff','alien','rune'),
('242f2a','0c1511','404b40','91df43','xeno','rib'),
('77664e','2a2720','c7b18a','d0b783','pred','net'),
('322044','100c1d','60417c','d963ff','eldritch','core'),
('d9dde0','596978','f7f2d9','ffd979','celestial','shield'),
('271a3d','100b1d','56337b','ba43ff','void','rune'),
]
def art(tier,style,legging=False):
 shell,dark,plate,accent,helmet,mark=LOOKS[tier-25]
 B,D,P,L=map(rgb,(shell,dark,plate,accent)); W=(241,247,255)
 out=Image.new('RGBA',(64*S,32*S)); dr=ImageDraw.Draw(out)
 def col(c,f=1):return shade(c,f)
 def box(x,y,w,h,c,f=1):
  if w>0 and h>0:dr.rectangle((round(x*S),round(y*S),round((x+w)*S)-1,round((y+h)*S)-1),fill=col(c,f))
 def poly(points,c,f=1):dr.polygon([(round(x*S),round(y*S)) for x,y in points],fill=col(c,f))
 def line(points,c,f=1,width=.25):dr.line([(round(x*S),round(y*S)) for x,y in points],fill=col(c,f),width=max(1,round(width*S)))
 def platebox(x,y,w,h,c=P,cut=.5):
  if w<=0 or h<=0:return
  k=min(cut,w/3,h/3)
  poly([(x+k,y),(x+w-k,y),(x+w,y+k),(x+w,y+h-k),(x+w-k,y+h),(x+k,y+h),(x,y+h-k),(x,y+k)],D,.6)
  poly([(x+k,y+.25),(x+w-k,y+.25),(x+w-.25,y+k),(x+w-.25,y+h-k),(x+w-k,y+h-.25),(x+k,y+h-.25),(x+.25,y+h-k),(x+.25,y+k)],c,.96)
  # Baked directional metal relief: use the exact interior mask, not random
  # noise. Broad plate gradients retain a readable bevel at gameplay distance.
  x0,y0=round((x+.25)*S),round((y+.25)*S)
  x1,y1=round((x+w-.25)*S),round((y+h-.25)*S)
  interior=col(c,.96)
  for yy in range(y0,y1):
   t=(yy-y0)/max(1,y1-y0-1)
   for xx in range(x0,x1):
    if 0<=xx<out.width and 0<=yy<out.height and out.getpixel((xx,yy))==interior:
     u=(xx-x0)/max(1,x1-x0-1)
     f=1.22-.46*t+.13*(1-u)
     if yy-y0==1:f+=.10
     if y1-yy==2:f-=.08
     out.putpixel((xx,yy),col(c,f))
  line([(x+.25,y+k),(x+k,y+.25),(x+w-k,y+.25)],c,1.34)
  line([(x+w-.25,y+k),(x+w-.25,y+h-k),(x+w-k,y+h-.25),(x+k,y+h-.25)],c,.58)
  if w>=2 and h>=2:
   box(x+.5,y+.75,.25,.25,c,1.55);box(x+w-.75,y+h-.75,.25,.25,D,.7)
 def beam(points,c=L,width=.5):
  line(points,D,.45,width+.5);line(points,c,.90,width);line(points,c,1.3,.25)
 def backdrop(x,y,w,h,c=B):
  box(x,y,w,h,D,.8);box(x+.25,y+.25,w-.5,h-.5,c,.82)
  for j in range(round((h-.5)*S)):
   yy=y+.25+j/S
   if j%4==0:box(x+.25,yy,w-.5,.25,c,1.05 if j%8==0 else .76)
 def uv(u,v,w,h,dep,kind):
  faces=[(u+dep,v,w,dep,4),(u+dep+w,v,w,dep,5),(u,v+dep,dep,h,0),(u+dep,v+dep,w,h,1),(u+dep+w,v+dep,dep,h,2),(u+2*dep+w,v+dep,w,h,3)]
  for x,y,ww,hh,f in faces:
   backdrop(x,y,ww,hh)
   if f>=4:
    platebox(x+.25,y+.25,ww-.5,hh-.5,B);continue
   if kind=='head':
    platebox(x+.25,y+.25,ww-.5,hh-.5,B)
    if f!=1:
     platebox(x+.75,y+1.25,ww-1.5,2.5,P)
     platebox(x+.75,y+4.25,ww-1.5,2.75,B)
     if helmet not in ('tactical','goggles','bat','night','human','human_dark','pred'):
      beam([(x+1,y+2),(x+1,y+4),(x+2,y+5)])
   elif kind=='body':
    platebox(x+.25,y+.25,ww-.5,3.25,P)
    for j in range(3):platebox(x+.5,y+3.75+j*2.1,ww-1,1.8,B if j%2==0 else P)
    platebox(x+.25,y+10,ww-.5,1.75,D)
    if f in (0,2):beam([(x+1,y+3.5),(x+1,y+8.5)]) if mark in ('circuit','rune','core') else None
   else:
    # Layered shoulder/thigh, flexible joint, raised gauntlet/shin and cuff.
    platebox(x+.25,y+.25,ww-.5,3.25,P)
    box(x+.25,y+3.5,ww-.5,2,D,.75)
    for j in range(3):box(x+.5,y+3.75+j*.5,ww-1,.25,B,.68+j*.13)
    platebox(x+.25,y+5.5,ww-.5,3.75,B)
    platebox(x+.25,y+9.5,ww-.5,2.25,P)
    if mark in ('bolt','core','shield','circuit','rune','rib'):
     beam([(x+.75,y+1),(x+.75,y+2.5),(x+1.25,y+3)],L)
     beam([(x+ww-1,y+6.25),(x+ww-1,y+8.5)],L)
     box(x+1,y+10.25,ww-2,.5,L,.9)
    elif mark in ('vest','net','hazard'):
     for j in range(3):box(x+.5+j*.85,y+6.25,.5,1.5,P,1.12)
     if mark=='hazard':
      for j in range(3):poly([(x+.5+j,y+9.75),(x+1+j,y+9.75),(x+.5+j,y+11.25),(x+.25+j,y+11.25)],L)
 uv(0,0,8,8,8,'head');uv(16,16,8,12,4,'body');uv(40,16,4,12,4,'limb');uv(0,16,4,12,4,'limb')
 # Front helmet: all 24 reference-specific face designs, no random noise.
 x,y=8,8
 def b(a,c,w,h,k,f=1):box(x+a,y+c,w,h,k,f)
 def p(pts,k,f=1):poly([(x+a,y+c) for a,c in pts],k,f)
 def g(pts,k=L,w=.5):beam([(x+a,y+c) for a,c in pts],k,w)
 def q(a,c,w,h,k=P):platebox(x+a,y+c,w,h,k)
 q(.25,.25,7.5,7.5,B);q(.5,.5,7,1.75,P)
 if helmet in ('human','human_dark'):
  skin=(188,139,99) if helmet=='human' else (123,117,110)
  b(1.25,2,5.5,5.5,skin);b(1.25,2,5.5,.75,D);b(1.5,4,1.5,.75,W);b(5,4,1.5,.75,W);b(2.5,4,.5,.75,D);b(5,4,.5,.75,D);b(3,6.5,2,.25,D);q(.25,1.5,1,5,B);q(6.75,1.5,1,5,B)
 elif helmet in ('tactical','goggles','mecha','xeno','pred'):
  b(.5,2.25,7,2,D,.35)
  if helmet=='tactical':b(1.25,2.75,2.25,1,L,1.1);b(4.5,2.75,2.25,1,L,1.1)
  elif helmet=='xeno':
   for j in range(4):b(4.5+j*.5,2.75,.25,1,L,1.2)
  elif helmet=='mecha':b(2.5,2.75,1,.75,L,.8);b(4.5,2.75,1,.75,L,.8)
  else:b(1.25,3,2,.5,P,.65);b(4.75,3,2,.5,P,.65)
  q(1,4.5,6,2.75,D);q(.75,4.25,1.5,2.5,P);q(5.75,4.25,1.5,2.5,P)
  for j in range(3):b(3+j*.75,5.25,.25,1.5,P,.85)
 elif helmet in ('bat','night','hood','void'):
  p([(1,2),(7,2),(6.5,5),(5.5,6.5),(2.5,6.5),(1.5,5)],D,.55)
  eye=W if helmet=='bat' else ((69,130,210) if helmet=='night' else L)
  p([(1.25,3),(3.25,3.25),(3.25,4),(1.5,3.75)],eye,1.25);p([(4.75,3.25),(6.75,3),(6.5,3.75),(4.75,4)],eye,1.25)
  if helmet in ('bat','night'):b(2.5,5.25,3,1.75,(105,83,70),.9)
  else:q(2.5,5.25,3,1.75,B)
  if helmet in ('hood','void'):g([(2,1),(3,1),(4,1.75),(5,1),(6,1)])
 elif helmet in ('ant','flash','reverse','red','alien','eldritch'):
  p([(.75,2),(3,2),(4,2.75),(5,2),(7.25,2),(6.5,4.5),(5,5),(3,5),(1.5,4.5)],D,.48)
  e=(255,52,54) if helmet=='ant' else ((246,247,255) if helmet in ('flash','reverse') else L)
  p([(1.25,2.75),(3.25,3.25),(3,4.25),(1.5,4)],e,1.16);p([(4.75,3.25),(6.75,2.75),(6.5,4),(5,4.25)],e,1.16)
  q(2.5,5,3,2,P if helmet=='ant' else B);q(3.5,.5,1,2,P)
  if helmet in ('flash','reverse','red','alien','eldritch'):g([(1,1),(1.75,2),(1.75,2.5)]);g([(7,1),(6.25,2),(6.25,2.5)])
 else:
  p([(.75,2),(7.25,2),(7.25,4),(6,4.75),(2,4.75),(.75,4)],D,.45)
  g([(1.25,3),(2.5,3.5),(3,3.5)],L,.7);g([(5,3.5),(5.5,3.5),(6.75,3)],L,.7)
  q(2.25,5,3.5,2,P);q(3.5,.5,1,1.5,L)
 # Front torso: individual iconography and beveled plate segmentation.
 x,y=20,20
 q(.25,.25,3.5,3.75,P);q(4.25,.25,3.5,3.75,P)
 for j in range(3):q(1,4.25+j*1.5,6,1.25,B)
 q(.25,9,7.5,2.5,D);q(3,9.25,2,1.75,P)
 if mark=='vest':
  for a in (.5,4.25):q(a,.5,3.25,4.75,D);q(a,5.5,3.25,2.5,B);q(a,8.25,3.25,2.5,P)
  for a in (.75,5.75):b(a,.75,1.5,8,P,.72)
 elif mark=='ant':
  p([(.5,.5),(3.5,1.5),(4,3),(4.5,1.5),(7.5,.5),(7,3.5),(4.5,5),(4.5,9),(3.5,9),(3.5,5),(1,3.5)],(175,29,38),1.1)
  g([(1,1),(3,2),(4,4),(5,2),(7,1)],(225,47,54))
 elif mark=='bolt':
  dr.ellipse(((x+2)*S,(y+.75)*S,(x+6)*S,(y+4.75)*S),fill=col(L if tier==27 else D,.9),outline=col(P,1.3),width=1)
  p([(4.5,1),(3,2.9),(4.2,2.9),(3.4,4.5),(5.25,2.4),(4,2.4)],W if tier==27 else L,1.1)
  g([(1,5),(1,8.5),(2.5,9.5)]);g([(7,5),(7,8.5),(5.5,9.5)])
 elif mark in ('super','shield'):
  p([(1,.75),(7,.75),(7.5,2.25),(4,5.5),(.5,2.25)],L,1.15)
  p([(1.7,1.25),(6.3,1.25),(6.75,2.25),(4,4.8),(1.25,2.25)],(160,18,27) if tier==33 else D,.95)
  if mark=='super':g([(5.75,1.85),(3,1.85),(2.5,2.6),(5.25,3),(4.25,4),(3.25,3.8)],L,.6)
  else:p([(2.25,1.75),(5.75,1.75),(6,2.5),(4,4.4),(2,2.5)],L,.9);g([(2.5,2),(5.5,2)],W)
 elif mark in ('bat','bird'):
  c=D if mark=='bat' else L
  p([(.25,1.5),(2.5,2.25),(3.4,1.75),(3.7,2.5),(4.3,2.5),(4.6,1.75),(5.5,2.25),(7.75,1.5),(6.5,4),(4.8,3.6),(4,5),(3.2,3.6),(1.5,4)],c,1.2)
  if mark=='bat':q(.5,9,7,1.75,L)
 elif mark=='hazard':
  b(.5,1,7,2.75,D,.8)
  for a in range(6):p([(a+.5,1),(a+1,1),(a+.5,3.75),(a,3.75)],L,1.05)
 elif mark=='net':
  for a in range(-4,8):g([(max(0,a),max(0,-a)),(min(8,a+7),min(7,8-a))],P,.25)
  q(2.5,2,3,3,D)
 elif mark=='rib':
  for j in range(3):g([(1,1.5+j*2),(3,2.5+j*2),(4,2.5+j*2),(5,2.5+j*2),(7,1.5+j*2)],L,.4)
  g([(4,1),(4,9)])
 else:
  g([(1,.75),(1.75,2.75),(3,3.5),(3,6),(2,7),(2,9)]);g([(7,.75),(6.25,2.75),(5,3.5),(5,6),(6,7),(6,9)])
  if mark=='circuit':g([(4,4),(4,9)],L,.7)
  else:
   dr.ellipse(((x+2.5)*S,(y+1.5)*S,(x+5.5)*S,(y+4.5)*S),fill=col(D,.65),outline=col(L,.8),width=2)
   dr.ellipse(((x+3)*S,(y+2)*S,(x+5)*S,(y+4)*S),fill=col(L,1.05));b(3.5,2.25,.75,.75,W,.98)
 # Reference-specific finishing, preserving the common UV layout but not a common design.
 if tier==26:
  # Desert camouflage plates; hard edges are seams, not random speckle.
  for u in (0,40):
   for f in range(4):
    xx=u+f*4
    for j in range(3):
     box(xx+.5+(j%2)*1.25,21+j*3.5,1.25,.75,D,.9)
     box(xx+1+(j%2)*.75,22+j*3.5,.75,.5,P,1.1)
  for a in (.75,4.75):b(a,2.25,1.5,.75,B,1.1)
 if tier==30:
  q(.25,.25,2.25,3.5,P);q(5.5,.25,2.25,3.5,P)
  g([(2.5,1),(3.5,2.5),(4,4.5),(4.5,2.5),(5.5,1)],(232,48,57),.65)
 if tier==39:
  # Hooded void ranger, subdued violet triangle rather than a reactor.
  q(.5,.5,3.25,3.75,D);q(4.25,.5,3.25,3.75,D)
  for j in range(3):q(1,4.5+j*1.5,6,1.25,B)
  p([(2.5,2),(5.5,2),(4,4.25)],L,.95)
 if tier==43:
  for a in (1,7):g([(a,1),(4+(a-4)*.6,3),(4,4),(4+(a-4)*.5,6),(a,8)],L,.65)
  p([(4,2.1),(5,4.1),(4,6),(3,4.1)],W,1.05)
 if tier==46:
  for a in (1,7):g([(a,1),(4,3.5),(a,6.5)],L,.65)
  dr.ellipse(((x+2.75)*S,(y+2.25)*S,(x+5.25)*S,(y+4.75)*S),fill=col(L,1.25),outline=col(W,1.02),width=2)
 if tier==48:
  q(.25,.25,7.5,4.75,D)
  g([(.75,1),(2,2.5),(3,2.75),(4,4.5),(5,2.75),(6,2.5),(7.25,1)],L,.75)
  for a in (1,7):g([(a,5),(4+(a-4)*.6,6),(a,8.5)],L,.55)
 # Extra geometry material tile. Cape, horns, wings, shoulder and helmet parts
 # read the same existing UV area; no emissive pass or animated textures.
 for j in range(4):
  for i in range(8):
   c=(P if j==0 else B) if helmet not in ('celestial','void') else (P if j%2==0 else L)
   if tier in (33,34):c=(139,19,29) if tier==33 else D
   platebox(32+i*4,j*4,4,4,c, .35)
 # The leggings layer only draws the same leg UV at runtime; keep continuity.
 return out
