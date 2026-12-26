"""Generate sculpted, closed stone meshes. Distances in model units, Z up."""
from pathlib import Path
import numpy as np
import os
from calendar_data import tmp as OUT
if os.getenv('SKY_EXACT_LOCAL')=='1':
    from skimage.measure import marching_cubes
else:
    from surface import marching_cubes
OUT.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(121)
M=np.maximum
m=np.minimum
def noise(n,h):
    v=rng.uniform(-1,1,tuple(int(s*h)+3 for s in n)).astype('f')
    for ax,d in enumerate(n):
        u=np.arange(d,dtype='f')*h
        i=u.astype('i')
        t=(u-i).astype('f').reshape([d if k==ax else 1 for k in range(3)])
        v=np.take(v,i,axis=ax)*(1-t)+np.take(v,i+1,axis=ax)*t
    return v

def slab(name,r,b,t,step):
    axes=[np.arange(-r-.103,r+.12,step,dtype='f')]*2+[np.arange(b-.114,t+.12,step,dtype='f')]
    x,y,z=np.meshgrid(*axes,indexing='ij',sparse=True)
    size=tuple(map(len,axes))
    relief=sum(noise(size,step/w)*a for w,a in [(.27,.15),(.102,.079),(.046,.042),(.024,.023),(.012,.013)])
    def fault(cx,cy,cz,sx,sy,sz,d):
        nonlocal dist
        u=(x-cx)/sx
        v=(y-cy)/sy
        w=(z-cz)/sz
        dist=M(dist,(1-np.sqrt(u*u+v*v+w*w))*d+relief)
    a,c=abs(x),abs(y)
    side=M(M(a,c)-r,(a+c-2*r+.064)*.7071)
    if name=='bed':
        side=M(side,(x*.48-y-1.52)+relief*1.12)
        side=M(side,x+y*.64-1.50+relief*1.32)
        side=M(side,-x-y*.67-1.57+relief)
        side=side+relief*.31+M(0,-.075-z)*.28
    if name=='drum':
        # Offset fluted planes and recessed expansion joints.
        for u,v,L,R,pitch in [(x,-y,-.80,-.075,.083),(y,x,.01,.52,.073)]:
            f=abs((u-L)%pitch-pitch*.5)
            groove=M((f-.024)*.92,r-v-.048)
            side=M(side,-M(groove,M(L-u,u-R)))
        for u,v,pos,w in [(x,-y,.034,.022),(x,-y,-.884,.014),(x,-y,.67,.014),(y,x,-.63,.022),(y,x,.62,.019),(y,x,-.106,.014)]:
            side=M(side,m(w-abs(u-pos),v-r+.142))
    vert=M(z-t,b-z)
    if name=='bed':
        vert=M(z-t-relief*.024,b-z+relief*.48)
    bevel=.015 if name=='drum' else .011
    dist=M(M(vert,side),.7071*(vert+side+bevel))
    if name=='drum':
        fault(.95,-.96,.56,.325,.34,.57,.344)
        fault(.80,-.94,.29,.26,.19,.265,.236)
        fault(-.945,-.96,1.279,.25,.23,.22,.20)
        fault(.96,.92,1.07,.141,.254,.31,.21)
        dist=M(dist,.43-np.hypot(x,y))
    elif name=='bed':
        fault(.98,-1.05,-.24,.48,.59,.30,.455)
        fault(-.85,-1.17,-.13,.38,.215,.33,.27)
        fault(1.11,.40,-.23,.22,.47,.34,.27)
        dist=M(dist,x-y-1.72+relief)
    else:
        rad=np.hypot(x,y)
        top=name=='lantern'
        hole=.555 if top else .438
        dist=M(dist,hole-rad+M(0,z-t+.044)*.95)
        for u,v,k,w in [(x,y,-.16,.014),(y,-x,.30,.018),(x,-y,.47,.013),(y,x,-.23,.012)]:
            dist=M(dist,m(v,w-abs(u-k*v)))
        if top:
            fault(-.89,-.85,4.25,.36,.275,.422,.34)
            fault(.86,-.94,4.08,.313,.45,.29,.29)
            fault(.91,.77,4.38,.21,.32,.18,.212)
            dist=M(dist,x-y-1.56+relief*.36)
            for i in range(10):
                dist=M(dist,m(.016-abs(y-.08-.055*i),x-r+.044))
        else:
            fault(.94,.86,1.57,.293,.217,.29,.27)
            fault(.55,-1.004,1.55,.202,.13,.18,.142)
    dist+=relief*.005
    vs,fs,_,_=marching_cubes(dist,0,spacing=(step,)*3,gradient_direction='descent',allow_degenerate=False)
    vs+=np.array([a[0] for a in axes])
    tri=vs[fs]
    if (tri[:,0]*np.cross(tri[:,1],tri[:,2])).sum()<0: fs=fs[:,::-1]
    np.savez(OUT/(name+'.npz'),v=vs.astype('f'),f=fs.astype('i'))
    print(name,len(vs),len(fs),flush=True)


from calendar_data import read
slab('drum',.958,.145,1.247,.021)
slab('dial',1.012,1.414,1.61,.019)
slab('lantern',.925,4.03,4.429,.018)
# One connected, undercut shelf. A varying ledge at each exposed side.
def coast():
    cells=[v for v in read()['days'] if v['n']]
    if not cells:return
    step=.046
    axes=[np.arange(lo,hi,step,dtype='f') for lo,hi in [(-1.8,7.9),(-1.9,12.9),(-4.5,.55)]]
    x,y,z=np.meshgrid(*axes,indexing='ij',sparse=True)
    shape=tuple(len(a) for a in axes)
    rock=sum(noise(shape,step/w)*a for w,a in [(.84,.46),(.36,.218),(.18,.123),(.09,.078),(.053,.046)])
    dist=np.full(shape,6,dtype='f')
    for c in cells:
        d,w,h=c['d'],c['w'],c['z']
        rx,ry=rng.uniform(.542,.836,2)
        xs,ys=[slice(*np.searchsorted(a,[p-1.48,p+1.48])) for p,a in zip([d,w],axes)]
        dx=abs(x[xs]-d);dy=abs(y[:,ys]-w)
        n=rock[xs,ys];t=z-h
        shield=m(1,M(0,(M(dx,dy)-.306)*3.25))
        side=M(M(dx-rx,dy-ry),.71*(dx+dy-rx-ry+.25))
        side=side+shield*n*1.23+.264*M(0,-t-.16)+.062*np.sin(31*t+7*n)+.045*np.sin(67*t+3*n)
        depth=rng.uniform(.59,1.14)
        low=-t-depth+M(0,side+.35)*.75+n*.86
        top=t+.033+n*(.012+.117*shield)
        cut=M(M(top,low),side)
        vals=dist[xs,ys]
        np.minimum(vals,cut,out=vals)
    vs,fs,_,_=marching_cubes(dist,0,spacing=(step,)*3,allow_degenerate=False)
    vs+=np.array([a[0] for a in axes])
    tri=vs[fs]
    if (tri[:,0]*np.cross(tri[:,1],tri[:,2])).sum()<0:fs=fs[:,::-1]
    np.savez(OUT/'shelf.npz',v=vs.astype('f'),f=fs.astype('i'))
    print('shelf',len(vs),len(fs))
coast()





