"""A closed period sampled on [0,24). Phase 24 is rendered separately for verification."""
import bpy,math
from mathutils import Matrix,Vector
def animate(scene,debris,foot,hc,at,project):
    bpy.context.view_layer.update()
    rigs=[]
    for o in scene.objects:
        family=o.users_collection[0].name.split(' ')[0]
        if family not in ['II','III','IV'] and o not in debris:continue
        matrix=o.matrix_world.copy()
        endpoints=None
        if family=='II' and o.type=='CURVE' and o.name.startswith('Tension'):
            pts=o.data.splines[0].points
            endpoints=[p.co.copy() for p in pts]
        rigs.append((o,family,matrix,endpoints))
    def drive(index):
        phase=math.tau*(index%24)/24
        cut=.067*math.sin(phase)
        cap=.108*math.sin(phase+.58)
        spin=.315*math.sin(phase-.24)
        T=Matrix.Translation
        turn=T(foot)@Matrix.Rotation(spin,4,'Z')@T(-foot)
        for i,(o,fam,m,ends) in enumerate(rigs):
            if fam=='II':
                if ends:
                    # Telescoping stays, matching both moving anchors to their old position.
                    z0=ends[0].z
                    for j,p in enumerate(o.data.splines[0].points):
                        dz=([0,cut] if z0<2 else [cut,cap] if z0>4.3 else [cut,cut])[j]
                        p.co=ends[j]+Vector((0,0,dz/hc,0))
                elif o.name.startswith('Cable bush') or (o.name.startswith('Lathe') and 1<m.translation.z-foot.z<1.27):
                    o.matrix_world=m
                else:o.matrix_world=T((0,0,cut))@m
            elif fam=='III':o.matrix_world=turn@m
            elif fam=='IV':o.matrix_world=T((0,0,cap))@m
            else:
                p=phase+2.397*i
                dist=.047+.043*(i%7)/6
                o.matrix_world=T(m.translation+Vector((.019*math.cos(p),.016*math.sin(p),dist*math.sin(p))))@Matrix.Rotation(.078*math.sin(p+.52),4,'Y')@T(-m.translation)@m
        bpy.context.view_layer.update()
        return dict(index=index,phase=phase,spin=spin,upper=cut,crown=cap,tip=project(at(5.92)+Vector((0,0,cap))),fragment=project(debris[0].location),rigs=len(rigs))
    return drive

