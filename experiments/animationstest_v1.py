#!/usr/bin/env python3
"""Isolated v22 cinematic animation asset transformer. No Java or item changes.
Usage: python animationstest_v1.py BASELINE.jar OUTPUT.jar
"""
import copy,hashlib,json,math,sys,zipfile
from pathlib import Path

BASE='assets/obsidiannetwork/'
PREFIX='animation.power_armor.'
NANO=('nanotech_deploy','nanotech_retract','nanotech_park')
OPEN=('exit_open','entry_open')
CLOSE=('exit_close','entry_close')
def clamp(v):return max(0.,min(1.,v))
def ease(v):
    v=clamp(v);return v*v*(3-2*v)
def smooth(a,b,t):return ease((t-a)/(b-a))
def frame(v):return {'vector':[round(float(x),5) for x in v],'easing':'linear'}
def track(d,fn,n=60):return {str(round(d*i/n,5)):frame(fn(i/n)) for i in range(n+1)}
def sample(fr,t):
    pts=sorted((float(k),v['vector']) for k,v in fr.items())
    if t<=pts[0][0]:return pts[0][1]
    if t>=pts[-1][0]:return pts[-1][1]
    for (a,x),(b,y) in zip(pts,pts[1:]):
        if a<=t<=b:
            q=(t-a)/(b-a);return [x[i]+(y[i]-x[i])*q for i in range(3)]
    raise AssertionError(t)
def window(name,opening):
    if 'faceplate' in name:return (.015,.33) if opening else (.64,.97)
    if 'helmet_' in name:return (.18,.62) if opening else (.50,.79)
    if name.startswith('rear_'):return (.18,.76) if opening else (.24,.69)
    if 'forearm_back' in name:return (.34,.79) if opening else (.13,.55)
    if 'arm_back' in name:return (.27,.72) if opening else (.19,.61)
    if 'boot_back' in name:return (.40,.86) if opening else (.02,.42)
    if 'thigh_back' in name:return (.32,.80) if opening else (.10,.51)
    return (0.,1.)
def retime(c,opening):
    d=c['animation_length']
    for name,channels in c['bones'].items():
        lo,hi=window(name,opening)
        if (lo,hi)==(0.,1.):continue
        for channel,old in list(channels.items()):
            channels[channel]=track(d,lambda t,f=old:sample(f,d*clamp((t-lo)/(hi-lo))))
def split_cube(c):
    # Slice vertical surfaces, preserving the original outer UV rectangle.
    # Internal seam faces have zero separation at rest and do not overlap.
    h=c['size'][1];n=math.ceil(h/2.5) if h>3 and 'rotation' not in c else 1
    assert isinstance(c['uv'],dict) and c.get('inflate',0)==0
    for i in range(n):
        q=copy.deepcopy(c);lo=i/n;hi=(i+1)/n
        q['origin'][1]=round(c['origin'][1]+h*lo,6);q['size'][1]=round(h*(hi-lo),6)
        if n>1:
            for face in ('north','south','east','west'):
                if face not in q['uv']:continue
                uv=q['uv'][face];u,v=uv['uv'];w,z=uv['uv_size']
                uv['uv']=[u,round(v+z*(1-hi),6)];uv['uv_size']=[w,round(z*(hi-lo),6)]
        yield q

def arrival(name,p):
    x,y,z=p;right=.018 if x>0 else 0.
    if name.startswith('faceplate'):return .78+.12*clamp((y-25)/9)+right
    if 'helmet' in name:return .63+.15*clamp((y-25)/9)+right
    if 'shoulder' in name:return .18+right
    if 'forearm' in name:return .35+.18*clamp((19-y)/6)+right
    if 'arm' in name:return .16+.20*clamp((25-y)/6)+right
    if 'boot' in name:return .64+.15*clamp((4-y)/4)+right
    if 'leg' in name or 'thigh' in name:return .31+.29*clamp((13-y)/9)+right
    return .035+.22*clamp(math.sqrt(x*x+(y-19)**2+(z+3.5)**2)/10)+right

def nano_clip(parts,d,reverse=False,park=False):
    out={}
    for name,parent,p in parts:
        start=min(.86,arrival(parent,p));end=min(.985,start+.125)
        # The wave is rooted to the actual body surface. Each lamella grows
        # from its leading edge, not from a detached full-sized limb mesh.
        def state(t):
            u=1-t if reverse else min(1.,t*2) if park else t
            f=smooth(start,end,u);seed=smooth(start,start+.022,u)
            return f,seed
        def sc(t):
            f,seed=state(t);return [max(.001,seed*(.78+.22*f)),max(.001,f),max(.001,seed*(.88+.12*f))]
        direction=1 if p[1]>20 or 'helmet' in parent or 'faceplate' in parent else -1
        def pos(t):
            f,seed=state(t);return [0,direction*.33*(1-f)*seed,0]
        def rot(t):
            f,seed=state(t);return [0,0,(-1 if p[0]<0 else 1)*4*math.sin(math.pi*f)*seed]
        times=sorted(set([0.,1.]+[clamp(start+(end-start)*i/8) for i in range(9)]+[start+.022]))
        if reverse:times=sorted(1-u for u in times)
        if park:times=sorted(set([u/2 for u in times]+[1.]))
        out[name]={k:{str(round(d*t,5)):frame(fn(t)) for t in times} for k,fn in [('scale',sc),('position',pos),('rotation',rot)]}
        # Exact fully visible/hidden boundaries (avoid floating point residue).
        out[name]['scale'][str(round(d,5))]=frame([.001]*3 if reverse else [1]*3)
        out[name]['position'][str(round(d,5))]=frame([0,0,0]);out[name]['rotation'][str(round(d,5))]=frame([0,0,0])
    return {'animation_length':d,'loop':'hold_on_last_frame','bones':out}

def transform(g,a):
    bones=g['minecraft:geometry'][0]['bones'];clips=a['animations'];parts=[];extra=[]
    before=len(bones)
    for b in list(bones):
        parent=b['name'];cubes=b.get('cubes',[])
        if not cubes or parent=='reactor':continue
        # Keep all original parent pivots/hierarchy for classic hinges.
        b['cubes']=[]
        for c in cubes:
            for q in split_cube(c):
                p=[round(q['origin'][i]+q['size'][i]/2,6) for i in range(3)]
                name=f'xsx_cinematic_plate_{len(parts):03d}'
                extra.append({'name':name,'parent':parent,'pivot':p,'cubes':[q]});parts.append((name,parent,p))
    assert len(parts)>60 and len(parts)<260,(before,len(parts))
    bones.extend(extra)
    for mode in OPEN+CLOSE:
        c=clips[PREFIX+mode];retime(c,mode in OPEN)
    # Recall flies and brakes exactly as before. Make the docking closure
    # stagger from torso and boots to arms, then helmet/faceplate.
    dock=clips[PREFIX+'recall_dock'];d=dock['animation_length']
    for name,ch in dock['bones'].items():
        if name=='root':continue
        if name=='faceplate':lo,hi=.60,.97
        elif 'helmet' in name:lo,hi=.43,.81
        elif 'forearm' in name or 'shoulder' in name:lo,hi=.18,.70
        elif 'arm' in name:lo,hi=.12,.65
        else:lo,hi=.0,.59
        for k,old in list(ch.items()):ch[k]=track(d,lambda t,f=old:sample(f,d*clamp((t-lo)/(hi-lo))))
    # Micro-servo sliding/latching on the existing plate segments, with
    # all endpoints exactly at the original parent pose. No seam snap.
    for mode in OPEN+CLOSE+('recall_dock','equip','unequip'):
        c=clips[PREFIX+mode];d=c['animation_length'];opening=mode in OPEN
        for name,parent,p in parts:
            if not (parent.startswith('rear_') or '_back_shell' in parent or parent.startswith('chest_')):continue
            lo,hi=window(parent,opening)
            lag=.025*clamp((25-p[1])/25);lo=min(.8,lo+lag);hi=min(.98,hi+lag)
            def slide(t):
                f=smooth(lo,lo+.13,t)*(1-smooth(hi-.12,hi,t))
                if mode in ('equip','unequip'):f*=math.sin(math.pi*t)**2
                return [0,0,(.26 if p[2]>0 else -.20)*f]
            c['bones'][name]={'position':track(d,slide,32)}
    for mode,d,reverse,park in [('nanotech_deploy',2.,False,False),('nanotech_retract',3.2,True,False),('nanotech_park',4.,False,True)]:
        clips[PREFIX+mode]=nano_clip(parts,d,reverse,park)
    # Check the visual handoff at both physical opening/closing boundaries.
    for start,end in zip(OPEN,CLOSE):
        left,right=clips[PREFIX+start],clips[PREFIX+end]
        for bn,channels in left['bones'].items():
            if bn not in right['bones']:continue
            for k,fr in channels.items():
                if k not in right['bones'][bn]:continue
                assert sample(fr,left['animation_length'])==sample(right['bones'][bn][k],0.),(bn,k,start,end)
    for bn,_,_ in parts:
        for mode,d,first,last in [('nanotech_deploy',2.,.001,1),('nanotech_retract',3.2,1,.001)]:
            tr=clips[PREFIX+mode]['bones'][bn]['scale'];assert sample(tr,0)==[first]*3 and sample(tr,d)==[last]*3
    return len(parts)

def main(src,dst):
    assert Path(src).resolve()!=Path(dst).resolve();changed={};counts=[]
    with zipfile.ZipFile(src) as z:
        for mk in range(1,25):
            stem=f'power_armor_visual_mk{mk}'
            gp=BASE+'geckolib/models/entity/'+stem+'.geo.json';ap=BASE+'geckolib/animations/entity/'+stem+'.animation.json'
            g=json.loads(z.read(gp));a=json.loads(z.read(ap));counts.append(transform(g,a))
            for p,v in [(gp,g),(ap,a)]:changed[p]=json.dumps(v,separators=(',',':'),ensure_ascii=False).encode()
        assert len(changed)==48
        with zipfile.ZipFile(dst,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as out:
            for info in z.infolist():
                out.writestr(info,changed.get(info.filename,z.read(info.filename)))
    with zipfile.ZipFile(src) as a,zipfile.ZipFile(dst) as b:
        assert a.namelist()==b.namelist();assert b.testzip() is None
        diffs=[n for n in a.namelist() if hashlib.sha256(a.read(n)).digest()!=hashlib.sha256(b.read(n)).digest()]
        assert set(diffs)==set(changed),diffs
        print('ANIMATIONSTEST_V1_ASSETS_PASS tiers=24 changed=48 plates_per_tier='+str(counts)+' all_other_entries_identical')
    print('SHA256',hashlib.sha256(Path(dst).read_bytes()).hexdigest())
if __name__=='__main__':main(*sys.argv[1:])
