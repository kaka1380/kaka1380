group('I   /   Lithosphere')



shell('drum',marble)
plate(.82,.1,1.25,.027,ink)
band(.778,.072,1.277,.121,silver)
band(.782,.017,1.30,.015,gold)
band(.74,.042,1.392,.024,ink)
shell('dial',marble)
band(.43,.059,1.28,.305,ink)
band(.444,.042,1.567,.023,gold)
band(.386,.03,1.456,.12,silver)
band(.23,.21,1.273,.23,ink)
band(.184,.122,1.498,.049,gold)
ring(.613,1.612,.0047,ink)
ring(.654,1.612,.0028,gold)
for i in range(20):
    a=i*tau/20
    rod(polar(.613,a,1.612),polar(.686 if i%5==0 else .643,a,1.612),.004 if i%5==0 else .0026,ink,'Minute')
# Fine metallic repairs across vulnerable edges.
for i in (.29,.39,.49):
    rod((.004,-.967,i+.58),(.065,-.967,i+.58),.005,gold)
for i in range(3):
    rod((.957,.688+i*.046,.235),(.957,.688+i*.046,.46-i*.04),.006,silver)
group('II   /   Split entablature')
shell('lantern',marble)
band(.693,.092,3.94,.036,silver)
band(.668,.035,3.979,.05,ink)
band(.572,.03,4.026,.353,ink)
band(.539,.012,4.291,.025,gold)
band(.559,.025,4.343,.04,silver)
for j,delta in enumerate(offsets):
    for r,w,mat in [(.638,.005,ink),(.674,.0038,gold)]:
        path('Incision',[polar(r,a,4.43)+delta for a in np.linspace(splits[j]+.035,splits[j+1]-.035,72)],w,mat)
for i in range(4):
    a=pi/4+i*pi/2
    p=polar(.87,a,4.431)+offsets[i]
    band(.044,.041,0,.014,ink,p,n=36)
    band(.028,.018,.014,.008,gold,p,n=36)
    rod(polar(.904,a,1.62),polar(.87,a,4.035)+offsets[i],.0052,silver)
    rod(polar(.904,a+.07,1.62),polar(.87,a-.038,4.035)+offsets[i],.0029,gold)
    for j in (0,.07):
        p=polar(.904,a+j,1.612)
        band(.028,.025,0,.028,gold,p,n=30)
        rod(p,p+Vector((0,0,.105)),.0112,ink,'Cable bush')
    rod(polar(.87,a,4.452)+offsets[i],polar(.674,a,4.848),.0048,gold)
# The shallow stone annulus is a separate, floating cut.
band(.765,.171,3.805,.074,lime)
band(.719,.039,3.783,.022,gold)
for j in range(12):
    a=j*pi/6
    rod(polar(.636,a,3.878),polar(.636,a,3.94),.011,silver)
for item in col.objects:item.location.z+=.236
group('III   /   Armillary')
O=Vector((0,0,2.847))
def q(a,b):return Quaternion((0,0,1),math.radians(a))@Quaternion((1,0,0),math.radians(b))
for i,(r,A,B,w,h,mat) in enumerate([(.964,26,84,.033,.05,silver),(.863,101,69,.027,.023,gold),(.756,-25,38,.024,.033,silver),(.578,12,126,.023,.02,gold),(.404,-7,65,.016,.02,silver)]):
    rot=q(A,B)
    band(r,w*1.82,-h*.9,h*1.8,mat,O,rot,'Meridian')
    if i in (0,2):
        ring(r+.007,0,.0058,ink,O,rot)
        ring(r-.057,0,.0048,gold,O,rot)
    if i==0:
        for j in range(16):
            a=j*tau/16
            rod(O+rot@polar(r-.031,a),O+rot@polar(r-(.096 if j%4==0 else .055),a),.0053,gold,'Index')
    for j in (0,1):
        p=O+rot@polar(r-.012,j*pi+.42)
        bead(p,.038 if i<3 else .021,gold if i%2==0 else silver)
rot=q(-13,-19)
for r,w,mat in [(1.335,.014,silver),(1.26,.021,gold)]:
    ring(r,0,w,mat,O,rot)
for j in range(12):
    a=j*tau/12
    rod(O+rot@polar(1.26,a),O+rot@polar(1.349,a),.0055,gold)
for a,rad,mat in [(.237,.068,gold),(2.71,.044,silver),(4.055,.052,silver),(5.102,.026,gold)]:
    bead(O+rot@polar(1.303,a),rad,mat,'Satellite')
for sign in (-1,1):
    for i,(r,start,end,m) in enumerate([(.011,0,1.281,silver),(.043,1.025,1.217,ink),(.065,1.133,1.163,gold),(.031,.875,1.06,gold),(.033,.12,.236,silver)]):
        rod(O+Vector((0,0,sign*start)), O+Vector((0,0,sign*end)),r,m,'Spindle')
bead(O,.183,gold,'Gnomon')
ring(.154,0,.0075,ink,O)
for j in (-1,1):
    ring(.146,.046*j,.004,silver,O)
ring(.238,0,.008,gold,O,q(64,108))
group('IV   /   Crown')
for r,w,z,h,m in [(.712,.079,4.822,.025,ink),(.75,.072,4.849,.066,gold),(.757,.012,4.879,.012,silver),(.663,.035,4.87,.029,gold),(.459,.016,4.881,.019,gold),(.332,.031,4.89,.018,ink),(.189,.123,4.87,.069,gold),(.139,.124,4.937,.083,ink),(.109,.097,5.015,.042,gold)]:
    band(r,w,z,h,m)
for j in range(40):
    a=j*tau/40
    rod(polar(.738,a,4.915),polar(.687 if j%5==0 else .712,a,4.915),.004 if j%5==0 else .0028,ink,'Intaglio')
for j in range(16):
    a=j*tau/16
    L=.813 if j%4==0 else .66 if j%2==0 else .446
    left=polar(.154,a-.182,4.904);right=polar(.154,a+.182,4.904)
    tip=polar(L,a,4.905);ridge=polar(.221,a,4.963 if j%2==0 else 4.933)
    mesh('Wind rose',[left,tip,right,ridge],[(0,1,3),(1,2,3),(2,0,3),(0,2,1)],gold,.001)
    if j%4==0:bead(polar(.718,a+.075,4.924),.018,silver)
def needle(z,r,h,mat):
    mesh('Finial',[polar(r,i*tau/12,z) for i in range(12)]+[(0,0,z+h)],[(i,(i+1)%12,12) for i in range(12)]+[list(range(11,-1,-1))],mat)
needle(5.052,.091,.632,gold)
bead((0,0,5.168),.051,silver)
rod((0,0,3.865),(0,0,4.9),.009,gold)
ring(.525,4.69,.006,silver)
for j in range(8):
    a=j*pi/4
    rod(polar(.525,a,4.69),polar(.632,a,4.867),.004,gold)


for item in col.objects:item.location.z+=.236

