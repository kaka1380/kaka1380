"""Island. Run after carve.py, from Blender background mode."""
import bpy, os, sys, math, random, json, bmesh
import numpy as np
from math import sin,cos,pi,tau
from mathutils import Vector,Quaternion
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
W=ROOT/'work'/os.getenv('SKY_RUN','island')
LIB=Path(os.environ.get('SKYLINE_LIBRARY','D:/Antigravity-Assets/media-3d-lib'))
args=sys.argv[sys.argv.index('--')+1:]
res,spp=map(int,args[:2])
cinema='--cinema' in args
fallback='--cpu' in args or os.getenv('STUDY_CPU')=='1'
if '--procedural' in args: LIB=W/'absent-library'
modes=[s for s in args[2:] if s in ('dark','light')] or ['dark','light']
import time
from mathutils import Matrix
if cinema:(W/'cinema').mkdir(exist_ok=True)
rng=random.Random(121)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.render.film_transparent=True
sc.render.resolution_x=res;sc.render.resolution_y=res*9//16
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGBA'
sc.render.image_settings.color_depth='8'
sc.render.dither_intensity=.5
sc.render.use_file_extension=True
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
cy=sc.cycles
cy.samples=spp
cy.use_denoising=True
cy.denoiser='OPENIMAGEDENOISE'
cy.denoising_use_gpu=False
cy.denoising_input_passes='RGB_ALBEDO_NORMAL'
cy.use_adaptive_sampling=True
cy.adaptive_threshold=.009 if spp>=64 else .048
cy.adaptive_min_samples=min(spp,24)
cy.max_bounces=6
cy.diffuse_bounces=3
cy.glossy_bounces=4
cy.sample_clamp_indirect=4
cy.caustics_reflective=cy.caustics_refractive=False
devices=[]
try:
    if fallback:raise RuntimeError('Explicit CPU')
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX'
    p.get_devices_for_type('OPTIX')
    for d in p.devices:
        d.use=d.type=='OPTIX'
        if d.use: devices.append(d.name)
except Exception as e: print(e)
if fallback:devices=[]
if cinema and not devices:raise RuntimeError('Cinema requires OptiX')
sc.render.use_persistent_data=cinema
cy.seed=121;cy.use_animated_seed=False
cy.device='GPU' if devices else 'CPU'
print('DEVICE',devices,flush=True)
def group(s):
    global col
    col=bpy.data.collections.new(s)
    sc.collection.children.link(col)
def add(name,data,mat=None):
    o=bpy.data.objects.new(name,data)
    col.objects.link(o)
    if mat:data.materials.append(mat)
    return o
def mesh(name,v,f,mat,bevel=0,smooth=False):
    d=bpy.data.meshes.new(name)
    d.from_pydata(v,[],f)
    d.update()
    o=add(name,d,mat)
    if smooth: d.polygons.foreach_set('use_smooth',np.ones(len(d.polygons),dtype=bool))
    if bevel:
        mod=o.modifiers.new('Honed edges','BEVEL')
        mod.width=bevel
        mod.segments=3
        mod.harden_normals=True
        o.modifiers.new('Plane normals','WEIGHTED_NORMAL')
    return o
splits=(-math.atan(.23),pi/2+math.atan(.16),pi-math.atan(.30),1.5*pi+math.atan(.47),tau-math.atan(.23))
offsets=[Vector(p) for p in ((.068,.051,.095),(-.025,.045,.009),(-.104,-.078,-.046),(.158,-.043,.083))]
def shell(name,mat):
    a=np.load(W/(name+'.npz'))
    v,f=a['v'],a['f']
    if name=='lantern':
        theta=np.arctan2(v[:,1],v[:,0])
        theta[theta<splits[0]]+=tau
        idx=np.searchsorted(splits[1:-1],theta)
        assert not np.any(idx[f[:,0]]!=idx[f[:,1]]) and not np.any(idx[f[:,0]]!=idx[f[:,2]])
        v+=np.array(offsets,dtype='f')[idx]
    d=bpy.data.meshes.new(name)
    d.vertices.add(len(v));d.vertices.foreach_set('co',v.ravel())
    d.loops.add(f.size);d.loops.foreach_set('vertex_index',np.ascontiguousarray(f.ravel()))
    d.polygons.add(len(f));d.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
    d.update(calc_edges=True)
    d.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
    return add(name,d,mat)
def path(name,coords,thick,mat,loop=False):
    d=bpy.data.curves.new(name,'CURVE')
    d.dimensions='3D'
    d.bevel_depth=thick
    d.bevel_resolution=1
    d.use_fill_caps=True
    s=d.splines.new('POLY');s.points.add(len(coords)-1)
    s.points.foreach_set('co',[k for p in coords for k in (*p,1)])
    s.use_cyclic_u=loop
    return add(name,d,mat)
def rod(a,b,r,mat,name='Tension'):
    return path(name,[a,b],r,mat)
def bead(p,r,mat,name='Pivot',stretch=(1,1,1)):
    d=bpy.data.meshes.new(name)
    bm=bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=r)
    bm.to_mesh(d);bm.free()
    for f in d.polygons:f.use_smooth=True
    o=add(name,d,mat);o.location=p;o.scale=stretch
    return o
def extrude(name,poly,z,h,mat,b=.006):
    n=len(poly)
    return mesh(name,[(x,y,t) for t in (z,z+h) for x,y in poly],[list(reversed(range(n))),list(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],mat,b)
def plate(r,cut,z,h,mat):
    a=r-cut
    return extrude('Ashlar',[(-a,-r),(a,-r),(r,-a),(r,a),(a,r),(-a,r),(-r,a),(-r,-a)],z,h,mat)
def polar(r,a,z=0): return Vector((r*cos(a),r*sin(a),z))
def band(r,w,z,h,mat,origin=(0,0,0),rot=None,name='Lathe',n=72):
    verts=[];f=[]
    for i in range(n):
        a=tau*i/n
        for rr,zz in [(r-w,z),(r,z),(r,z+h),(r-w,z+h)]:
            p=polar(rr,a,zz)
            if rot:p=rot@p
            verts.append(p+Vector(origin))
        for j in range(4):
            u=4*i+j;v=4*i+(j+1)%4
            f.append((u,(u+4)%(4*n),(v+4)%(4*n),v))
    return mesh(name,verts,f,mat,min(w*.28,h*.21,.004))
def ring(r,z,wire,mat,center=(0,0,0),rot=None,name='Orbit'):
    return path(name,[Vector(center)+(rot@p if rot else p) for p in (polar(r,tau*i/192,z) for i in range(192))],wire,mat,True)

# Triplanar stone cut from a continuous block. Fine pores are independent of the bedding.
maps={}
def material(name,lib,tint,scale,kind='stone',metal=0):
    m=bpy.data.materials.new(name)
    if not m.use_nodes:m.use_nodes=True
    tree=m.node_tree
    tree.nodes.clear()
    def node(t,x,y):
        n=tree.nodes.new('ShaderNode'+t);n.location=x,y
        return n
    def plug(v,n,i):
        if isinstance(v,bpy.types.NodeSocket):tree.links.new(v,n.inputs[i])
        else:n.inputs[i].default_value=v
    def mix(a,b,fac=1,typ='MULTIPLY',x=-90,y=0):
        n=node('MixRGB',x,y);n.blend_type=typ
        for i,k in enumerate((fac,a,b)):plug(k,n,i)
        return n.outputs[0]
    def ramp(s,colors,x=-380,y=0):
        n=node('ValToRGB',x,y);plug(s,n,0)
        for i,(p,c) in enumerate(colors):
            e=n.color_ramp.elements[i] if i<2 else n.color_ramp.elements.new(p)
            e.position=p;e.color=(*c,1)
        return n.outputs[0]
    out=node('OutputMaterial',1180,120)
    bs=node('BsdfPrincipled',880,120)
    plug(bs.outputs[0],out,0)
    tc=node('TexCoord',-1620,0)
    mp=node('Mapping',-1410,0);plug(tc.outputs['Object'],mp,0)
    mp.inputs['Scale'].default_value=scale
    mp.inputs['Location'].default_value=(.21,.34,.09)
    vec=mp.outputs[0]
    def grain(freq,detail,y):
        n=node('TexNoise',-1050,y);plug(vec,n,0)
        n.inputs['Scale'].default_value=freq
        n.inputs['Detail'].default_value=detail
        n.inputs['Roughness'].default_value=.66
        return n.outputs[0]
    key=lib.split('_')[-1]
    def tex(k,y):
        p=LIB/'pbr'/lib/(key+'_2K-JPG_'+k+'.jpg')
        if not p.exists():return None
        n=node('TexImage',-780,y)
        n.image=bpy.data.images.load(str(p),check_existing=True)
        n.image.colorspace_settings.name='sRGB' if k=='Color' else 'Non-Color'
        maps[p.name]=n.image.colorspace_settings.name
        n.projection='BOX';n.projection_blend=.22;plug(vec,n,0)
        return n.outputs[0]
    base=tex('Color',780);rough=tex('Roughness',430)
    disp=tex('Displacement',80);ng=tex('NormalGL',-280)
    ao=tex('AmbientOcclusion',-630);mt=tex('Metalness',-965)
    broad=grain(3.24,6,870);fine=grain(255,3,-510)
    vein=ramp(broad,[(.31,(.73,.76,.8)),(.476,(.945,.955,.975)),(.493,(.48,.49,.55)),(.504,(.8,.84,.87)),(.548,(1,1,1)),(.68,(.83,.81,.79))],-420,1060)
    if metal:
        color=mix((*tint,1),base if base is not None else broad,.23,y=760)
        plug(mix((.94,)*3+(1,),mt,.22,y=-730) if mt is not None else .94,bs,'Metallic')
        plug(.31,bs,'Anisotropic')
        plug(mix((.31,.31,.31,1),rough if rough is not None else fine,.24,'MIX',100,400),bs,'Roughness')
    else:
        if base is not None:
            bw=node('RGBToBW',-453,780);plug(base,bw,0)
            color=ramp(bw.outputs[0],[(.042,(.068,.069,.079)),(.25,(.272,.294,.329)),(.54,(.78,.78,.76)),(.94,(1,.99,.95))],-197,740)
        else:color=mix(vein,(.81,.81,.805,1),.90,x=-177,y=657)
        color=mix(color,(*tint,1),1,x=73,y=850)
        if kind=='stone':color=mix(color,vein,.54 if base is not None else .85,x=280,y=875)
        if ao is not None:color=mix(color,ao,.81,x=288,y=618)
        if kind=='tufa' and ao is None:
            color=mix(color,ramp(fine,[(.32,(.18,)*3),(.47,(1,)*3)],-80,-400),.84,x=295,y=662)
        occ=node('AmbientOcclusion',270,380);occ.inputs['Distance'].default_value=.195;occ.samples=3
        color=mix(color,occ.outputs['AO'],.55,x=580,y=550)
        if kind=='tufa':
            plug(mix((.89,.89,.89,1),rough if rough is not None else fine,.21,'MIX',90,347),bs,'Roughness')
            plug(.155,bs,'Specular IOR Level')
            # Diffuse, porous edge under the grazing northern strip.
            color=mix(color,(.87,.866,.855,1),1, x=633,y=842)
        else:plug(mix((.45,.45,.45,1),rough if rough is not None else fine,.42,'MIX',90,347),bs,'Roughness')
    plug(color,bs,'Base Color')
    # GL tangent perturbation on box projection, with the geometric normal as local pole.
    normal=None
    if ng is not None:
        def vm(mode,a,b,x,y):
            n=node('VectorMath',x,y);n.operation=mode;plug(a,n,0);plug(b,n,1);return n.outputs[0]
        gn=node('NewGeometry',-530,-1290).outputs['Normal']
        tang=vm('CROSS_PRODUCT',(0.382,.067,.922),gn,-300,-1000)
        bit=vm('CROSS_PRODUCT',gn,tang,-100,-1200)
        delta=vm('SUBTRACT',ng,(.5,.5,1),-455,-410)
        sep=node('SeparateXYZ',-249,-395);plug(delta,sep,0)
        tx=vm('MULTIPLY',tang,sep.outputs[0],85,-640)
        ty=vm('MULTIPLY',bit,sep.outputs[1],85,-990)
        dp=vm('ADD',tx,ty,277,-620)
        normal=vm('ADD',gn,vm('MULTIPLY',dp,(.26 if metal else .54,)*3,450,-630),642,-610)
    for i,(s,d,h) in enumerate([(disp if disp is not None else broad,.003 if metal else (.061 if kind=='tufa' else .018),.36),(fine,.00075 if metal else .0025,.21 if metal else .32)]):
        b=node('Bump',274+i*234,-43);plug(s,b,'Height')
        if normal is not None:plug(normal,b,'Normal')
        plug(h,b,'Strength');plug(d,b,'Distance')
        normal=b.outputs[0]
    plug(normal,bs,'Normal')
    return m
marble=material('01 | Carrara','marble-white_Marble012',(.94,.94,.94),(.66,.66,.68))
trav=material('02 | Travertine','travertine-stone_Travertine001',(.84,.835,.83),(.57,.57,.95),'tufa')
lime=material('03 | Gypsum','plaster-smooth_Plaster001',(.96,.96,.96),(.96,)*3,'lime')
gold=material('04 | Pale antique brass','brushed-metal_Metal038',(.621,.419,.202),(1.2,1.2,4.2),'alloy',1)
silver=material('05 | Rhodium','anodized-metal_Metal032',(.63,.75,.86),(1.2,)*3,'alloy',1)
ink=material('06 | Blued steel','anodized-metal_Metal032',(.064,.105,.162),(1.,)*3,'alloy',1)




def spall(p,d,mat,angles):
    bm=bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=3 if max(d)>.12 else 2,radius=1)
    for ver in bm.verts:
        v=ver.co
        v/=max(abs(i) for i in v)**.91
        v*=rng.uniform(.905,1.078)
        if v[2]>.6:v[2]=.89+v[0]*.095
        if v[0]>.61:v[0]=.85-v[1]*.146
        if v[1]<-.65:v[1]=-.876+v[0]*.038
        if v.x+v.y+v.z>1.08:v.z-=(v.x+v.y+v.z-1.08)*.91
        for i in range(3):v[i]*=d[i]
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    data=bpy.data.meshes.new('Spall')
    bm.to_mesh(data);bm.free()
    o=add('Spall',data,mat);o.location=p;o.rotation_euler=angles
    debris.append(o)
    if max(d)>.065:
        mod=o.modifiers.new('Abraded','BEVEL');mod.width=.004;mod.segments=2


from bpy_extras.object_utils import world_to_camera_view
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from calendar_data import read
data=read()
days=data['days']
live=sorted((v for v in days if v['n']),key=lambda x:x['rank'])
hero=live[0] if live else dict(days[38])
def point(c,dz=0):return Vector((c['d'],c['w'],c['z']+dz))
def cell(c):return c['d'],c['w']
def loc(obj,xyz):obj.location=xyz;return obj
def disp(c):return (c['d']-c['w'])*.5-c['z']
# Highest projected point wins, even over the rear shoulder.
zoom=56.9
ox,oy=128,337
projected=min((disp(c)-c['h']-.34 for c in live[1:]),default=0)
hc=.589
hero['h']=max(4.1,disp(hero)-min(projected-1.08,(51-oy)/(.81649658*zoom)))
rise=hero['h']-5.92*hc
ground=point(hero)
foot=ground+Vector((0,0,rise))
def at(z):return foot+Vector((0,0,z*hc))
debris=[]
group('01   /   Excavation')
if live:shell('shelf',trav)
# Shared low-poly plans. Every offset is inside one calendar parcel.
plans=[]
for k in range(7):
    plan=[]
    for j in range(4):
        a=j*pi/2
        c,s=round(cos(a)),round(sin(a))
        cut=[.052,.08,.218,.052,.042,.094,.136][(j*2+k)%7]
        p=[(-.5+cut,-.5)]
        if (k==0 and j==1) or (k==6 and j==0):
            p.extend([(-.224,-.5),(-.211,-.47),(-.176,-.493),(-.139,-.456),(-.116,-.481),(-.081,-.482),(-.057,-.5)])
        if (k in (1,4) and j in [0,1]) or (k==3 and j==3):
            for t in [-.19,-.085,.02,.125]:
                p.extend([(t,-.5),(t,-.452),(t+.048,-.452),(t+.048,-.5)])
        elif k==2 and j==0 or k==5 and j in [0,3]:
            p+= [(-.13,-.5),(-.13,-.386),(.079,-.386),(.079,-.5)]
        elif k==6 and j==1:
            p+=[(.025,-.5),(.025,-.47),(.058,-.47),(.058,-.5)]
        p.append((.5-[.052,.08,.218,.052,.042,.094,.136][((j+1)*2+k)%7],-.5))
        plan.extend((s*-y+c*x,c*y+s*x) for x,y in p)
    plans.append(plan)
templates={}
def block(p,w,d,h,k=0,turn=0,mat=marble):
    key=(k,mat.name)
    if key not in templates:
        o=extrude('Cut %02d'%k,plans[k],0,1,mat,.023)
        templates[key]=o
    else:
        o=templates[key].copy()
        col.objects.link(o)
    o.location=p
    o.scale=(w,d,h)
    o.rotation_euler.z=turn*pi/2
    return o
group('02   /   Courtyards')
R=rng.uniform
for c in live:
    d,w=cell(c);n=c['n'];i=c['rank'];p=point(c);h=c['h']
    k=(w*2+d*5+n)%7
    j=(d+3*w)%4
    # Irregular, stepped plinths join the carved bed.
    block(p+Vector((0,0,-.25)),R(.906,.98),R(.92,.982),.26,(k%2)*6,j,trav if i%4==0 else marble)
    if i==1:
        block(p+Vector((0,0,-.135)),.965,.963,rise*.69+.135,1,0)
        block(point(c,rise*.69),.865,.855,rise*.259,6,1)
        block(point(c,rise*.949),.694,.71,rise*.051+.06,0,0,ink)
        block(p+Vector((0,0,rise+.055)),.79,.79,.064,0,0,trav)
        for z in [rise*.47]:
            block(point(c,z),.976,.976,.022,6,j,ink if z>rise*.6 else trav)
        continue
    a,b=R(.712,.91),R(.705,.92)
    if i<4:
        height=h-(.41 if i==2 else .206)
        block(p,.886,.897,height*.68,4,0)
        block(point(c,height*.66),.793,.803,height*.34,6,0)
        block(point(c,height),.843,.852,.044,0,j,ink)
        block(point(c,height+.047),.872,.882,.088,6,j)
        z=height+.136
        if i==2:
            band(.31,.061,0,.068,gold,point(c,z+.043),name='Transit')
            rod(point(c,z),point(c,h),.018,gold)
            for t in range(4):
                a0=pi/4+t*pi/2
                rod(point(c,z)+polar(.29,a0),point(c,z+.072)+polar(.26,a0),.009,silver)
        else:
            block(point(c,z)+Vector((-.056,-.053,0)),.521,.521,.063,6,0,gold)
            block(point(c,z+.063)+Vector((-.056,-.053,0)),.255,.255,.01,6,0,ink)
    elif c['tier']=='leaf':
        block(p,a,b,h,6 if k%2 else 0,j)
    elif n>=34 and k in [1,2,4,5,6]:
        block(p,a,b,h*.71,k,j)
        block(point(c,h*.697),a*.88,b*.876,h*.303,0,j)
        if n>41: block(point(c,h-.027),a*.891,b*.89,.029,6,j,trav)
    elif k in [0,3] and n>=23:
        block(p,a,b,h*.83,k,j)
        block(point(c,.827*h),a*.873,b*.875,.032*h,6,j,trav)
        block(point(c,.855*h),a*.987,b*.989,.145*h,0,j)
    else:
        block(p,a,b,h,k,j)
    if n>=19 and i>3 and (k==1 or (n%5==0)):
        # One thin sunken joint and a raised ridge on a few stone roofs.
        block(point(c,h-.018),a*.704,b*.63,.035,0,0,trav)
        block(point(c,h+.014),a*.634,b*.56,.026,0,0)
    c['plan']=[a,b]
group('03   /   Lighthouse')
before=set(sc.objects)
if live:exec(Path(__file__).with_name('beacon.py').read_text(encoding='utf-8-sig'))
for o in set(sc.objects)-before:
    o.location=foot+o.location*hc
    o.scale*=hc
    if o.type=='CURVE':o.data.bevel_depth*=1.52
group('04   /   Talus')
def shards(center,rx,ry,sz,count,depth=.34):
    for k in range(count):
        r=sz*([1,.56,.41,.3][k] if k<4 else R(.045,.245))
        x,y,z=center
        p=(x+R(-rx,rx),y+R(-ry,ry),z+R(-depth,depth))
        spall(p,(r*R(.63,1.27),r*R(.55,1.28),r*R(.46,1.11)),trav if k%4==0 else marble,(R(-.54,.54),R(-.5,.5),R(-1,1)))
# Perimeter only, with two much smaller chips beside the top cut.
filled=set(cell(c) for c in live)
for c in live:
    d,w=cell(c)
    for dx,dy in [(0,-1),(1,0),(0,1),(-1,0)]:
        if (d+dx,w+dy) in filled:continue
        if (d*17+w*3+dx)%5==0:continue
        wide=R(.87,1.63)
        shards(point(c,-R(.09,.89))+Vector((wide*dx,wide*dy,0)),.448,.462,R(.110,.249),rng.randint(4,9))
for p,rx,ry,r,n in [((6.88,5.37,-1.34),.54,.49,.26,12),((7.63,9.31,-1.58),.54,.43,.207,11),((6.1,12.01,-1.86),.39,.53,.156,12),((3.25,4.86,-1.88),.34,.38,.114,6)]:
    if any(abs(c['d']-p[0])<2 and abs(c['w']-p[1])<2 for c in live):shards(p,rx,ry,r,n)
for sign in ([-1,1] if live else []):
    shards(at(4.43)+Vector((sign*.829,sign*.813,.0)),.184,.13,.089,6,.134)
# Orthogonal projection, exactly isometric.
group('05   /   Studio')
cam=add('Monolith   /   ORTHO',bpy.data.cameras.new('Parallel'))
# Expand only when a future rolling calendar approaches the frame.
if live:
    samples=[(128+56.9*(v.x+v.y)/math.sqrt(2),337+56.9*(v.x-v.y-2*v.z)/math.sqrt(6)) for v in (o.location for o in debris)]
    hx=128+56.9*sum(cell(hero))/math.sqrt(2)
    hy=337+56.9*math.sqrt(2/3)*(disp(hero)-hero['h'])
    samples.extend([(hx-100,hy),(hx+135,hy)])
    for c in live:
        sx=128+56.9*sum(cell(c))/math.sqrt(2)
        sy=337+56.9*math.sqrt(2/3)*disp(c)
        samples.extend([(sx-46,sy+90),(sx+46,sy+90)])
    factor=max([1.0]+[max(abs(x-480)/434,(y-270)/225,(270-y)/234) for x,y in samples])
    if hx<292:factor=max(factor,(480-hx)/185)
    zoom/=factor;ox=480+(ox-480)/factor;oy=270+(oy-270)/factor
cam.data.type='ORTHO';cam.data.ortho_scale=960/zoom
target=Vector((1,1,0)).normalized()*((480-ox)/zoom)+Vector((-1,1,2)).normalized()*((oy-270)/zoom)
cam.location=target+Vector((17,-17,17))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
sc.camera=cam
bpy.context.view_layer.update()
def project(p):
    r=world_to_camera_view(sc,cam,Vector(p))
    return [r.x*960,(1-r.y)*540]
def mark(p):return dict(world=list(p),xy=project(p))
def export():
    for c in days:
        c['corners']=[mark((c['d']+x,c['w']+y,c['z'] if c['w']>=6 and not c['n'] and c['d']>=2 else 0)) for x,y in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
        if c['n']:
            c['base']=mark(point(c));c['top']=mark(point(c,c['h']))
    data['hero']={'date':hero['date'],'n':hero['n'],'cuts':[mark(at(z)) for z in (0,1.247,1.61,4.03+.236,4.43+.236,4.915+.236,5.92)],'core':mark(at(2.847)),'r':hc*zoom,'cables':[]}
    for k in range(4):
        a=pi/4+k*pi/2
        data['hero']['cables'].append([mark(foot+polar( .904,a,1.62)*hc),mark(foot+(polar(.87,a,4.271)+offsets[k])*hc)])
    data['fragments']=[mark(o.location) for o in debris]
    data['camera']=dict(type=cam.data.type,matrix=[list(r) for r in cam.matrix_world],scale=cam.data.ortho_scale,width=960,height=540)
    data['shared_plans']=len(plans)
    # Circular silver filament in camera space. The near half is towards the lens.
    rot=cam.matrix_world.to_3x3()
    u=rot@Vector((.93969262,.34202014,0))
    v=rot@Vector((.34202014*.217,-.93969262*.217,math.sqrt(1-.217**2)))
    focus=at(2.847)-rot@Vector((0,.09*hc,0))
    data['orbit']=[project(focus+(u*cos(t*tau/180)+v*sin(t*tau/180))*2.92*hc) for t in range(181)]
    (W/'projection.json').write_text(json.dumps(data,indent=1))
export()
if '--layout-only' in args:
    print('Layout only',len(live),zoom,flush=True)
    modes=[]
world=sc.world=bpy.data.worlds.new('Cyclorama')
if not world.use_nodes:world.use_nodes=True
wn=world.node_tree
wn.nodes.clear()
bg=wn.nodes.new('ShaderNodeBackground')
wn.links.new(bg.outputs[0],wn.nodes.new('ShaderNodeOutputWorld').inputs[0])
env=wn.nodes.new('ShaderNodeTexEnvironment')
lights=[]
def soft(name,location,power,colr,size,sy,focus=(4,8,.19)):
    d=bpy.data.lights.new(name,'AREA')
    d.shape='RECTANGLE';d.size=size*1.65;d.size_y=sy*1.8;d.energy=power*3.64;d.color=colr
    o=add(name,d);o.location=Vector(focus)+(Vector(location)-Vector((0,0,2.3)))*1.93
    o.rotation_euler=(Vector(focus)-o.location).to_track_quat('-Z','Y').to_euler()
    lights.append(o)
if cinema:
    if not live:raise ValueError('Nothing to animate in an empty calendar')
    from motion3d import animate
    drive=animate(sc,debris,foot,hc,at,project)
for mode in modes:
    dark=mode=='dark'
    for obj in lights:bpy.data.objects.remove(obj,do_unlink=True)
    lights=[]
    hdr=LIB/'hdri'/('studio_small_08_2k.hdr' if dark else 'studio_small_09_2k.hdr')
    if hdr.is_file():
        env.image=bpy.data.images.load(str(hdr),check_existing=True)
        wn.links.new(env.outputs[0],bg.inputs[0])
    else:bg.inputs[0].default_value=(.67,.77,1,1)
    bg.inputs[1].default_value=(.064 if dark else .27) if hdr.is_file() else (.078 if dark else .25)
    if dark:

        soft('Cut',(-3.15,-5.75,6.24),604,(1,.95,.85),.78,1.24)
        soft('Glacier',(-.2,4.8,6.2),593,(.415,.666,1),1.04,3.8)
        soft('Blue bounce',(5.7,-1.4,2.14),56,(.14,.385,.92),3.1,4.8)
        if hdr.is_file():soft('Catch',(-4,1,3),140,(.81,.897,1),.53,4.4)
    else:

        soft('Skylight',(-2.14,-4.4,8.8),1295,(1,.97,.93),2.6,2.8)
        soft('Window',(.6,3.6,6.1),270,(.62,.78,1),3.2,4.5)
        soft('Reflector',(5.7,-2,.8),119,(.51,.709,1),3.9,5.8)
    assert all(v=='Non-Color' for k,v in maps.items() if not k.endswith('_Color.jpg'))
    sc.render.filepath=str(W/(mode+str(res)+'.png'))
    info=dict(size=res,samples=spp,device=devices,backend='OPTIX' if devices else 'CPU',blender=bpy.app.version_string,denoiser=cy.denoiser,theme=mode,hdri=hdr.name if hdr.exists() else None,maps=maps,objects=len(sc.objects),camera=cam.data.type)
    print('Render',mode,info["objects"],hero["h"],flush=True)
    started=time.perf_counter()
    if '--procedural' in args:
        assert not maps and not hdr.exists() and not devices
        assert not [image for image in bpy.data.images if image.filepath]
    info.update(procedural=not maps,threads=sc.render.threads,engine=sc.render.engine)
    if cinema:
        frames=[]
        for f in range(25):
            frame=drive(f)
            target=W/'cinema'/f'{mode}-{f:02}.png'
            sc.render.filepath=str(target)
            bpy.ops.render.render(write_still=True)
            frames.append(frame)
            print(mode,f,round(time.perf_counter()-started,2),flush=True)
        info.update(frames=frames)
        (W/'cinema'/f'{mode}.json').write_text(json.dumps(info,indent=1))
        drive(0)
        continue
    bpy.ops.render.render(write_still=True);export()
    info.update(seconds=time.perf_counter()-started)
    (W/(mode+str(res)+'.json')).write_text(json.dumps(info,indent=2))















