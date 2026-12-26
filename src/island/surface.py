"""Array-only zero isosurface extraction. Shared edge IDs, no mesh tables or native extras."""
import itertools
import numpy as np
corners=np.array(list(itertools.product([0,1],repeat=3)),dtype=np.int32)
edges=[(i,i|bit) for i in range(8) for bit in (1,2,4) if not (i&bit)]
def polygons(sign):
    # Join crossings on each oriented face, consistently separating negative corners at saddles.
    links={}
    for axis in (1,2,4):
        a,b=[s for s in (1,2,4) if s!=axis]
        for start in (0,axis):
            loop=[start,start|a,start|a|b,start|b]
            cut=[]
            for l,r in zip(loop,loop[1:]+loop[:1]):
                if sign[l]!=sign[r]:
                    cut.append(edges.index(tuple(sorted((l,r)))))
            if len(cut)==4 and sign[start]:cut=cut[1:]+cut[:1]
            for l,r in zip(cut[::2],cut[1::2]):
                links.setdefault(l,[]).append(r);links.setdefault(r,[]).append(l)
    while links:
        first=next(iter(links));poly=[first]
        while True:
            choices=links.pop(poly[-1])
            nxt=next((k for k in choices if k in links),None)
            if nxt is None:break
            poly.append(nxt)
        p=np.array([(corners[edges[k][0]]+corners[edges[k][1]])*.5 for k in poly])
        l,r=edges[first]
        direction=(corners[r]-corners[l])*(1 if sign[l] else -1)
        if np.dot(np.cross(p[1]-p[0],p[-1]-p[0]),direction)<0:poly=poly[::-1]
        yield poly

def marching_cubes(volume,level,spacing,**kwargs):
    v=np.asarray(volume,dtype='f')-level
    inside=v<0
    code=np.zeros(tuple(n-1 for n in v.shape),np.uint8)
    for i,(x,y,z) in enumerate(corners):
        code|=inside[x:x+code.shape[0],y:y+code.shape[1],z:z+code.shape[2]].astype(np.uint8)<<i
    idx=np.argwhere((code>0)&(code<255)).astype(np.int32)
    states=code[tuple(idx.T)]
    order=states.argsort(kind='stable');idx=idx[order]
    starts=np.searchsorted(states[order],np.arange(257))
    base=np.ravel_multi_index(tuple(idx.T),v.shape)
    rel=np.ravel_multi_index(tuple(corners.T),v.shape)
    triangles=[]
    for state in range(1,255):
        block=base[starts[state]:starts[state+1]]
        if not len(block):continue
        for poly in polygons([bool(state&(1<<i)) for i in range(8)]):
            labels=[(block+rel[edges[k][0]])*3+int(np.argmax(corners[edges[k][1]]-corners[edges[k][0]])) for k in poly]
            for n in range(1,len(labels)-1):
                triangles.append(np.stack([labels[0],labels[n],labels[n+1]],axis=1))
    ids,faces=np.unique(np.concatenate(triangles).ravel(),return_inverse=True)
    origin,axis=ids//3,ids%3
    off=np.array([v.shape[1]*v.shape[2],v.shape[2],1])[axis]
    left=v.ravel()[origin];right=v.ravel()[origin+off]
    xyz=np.stack(np.unravel_index(origin,v.shape),axis=1).astype('f')
    xyz[np.arange(len(ids)),axis]+=np.clip(left/(left-right),.0001,.9999)
    return xyz*spacing,faces.reshape(-1,3),None,None
