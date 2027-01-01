"""Parametric display reconstruction. Every geometric dimension here is a study assumption.
The body span and fastener designations are checked separately in basis.py.
"""
import math
import numpy as np
from build123d import Solid, Plane, Wire, Face, Vector, Axis, Compound, export_step
from basis import here, save, table
import json

basis=json.loads((here/'evidence.json').read_text())
assert not basis['certified_fit']
# Engine-local mm. Neither a drilling schedule nor measured installations.
half=374.0
xseat=-370.0
zseat=82.0
stud_base=16.0
face=-370.0
pattern=[(y,z)for z,spacing in [(31,69),(-27,61)]for y in (-spacing,spacing)]
ports=[(-27,16),(27,16)]
zdir=(0,0,1)
xdir=(1,0,0)
steps=here/'CAD'
steps.mkdir(exist_ok=True)
ordered={}
meshes={}
materials={}
report=[]

def cyl(r,h,p,axis=zdir):
    return Solid.make_cylinder(r,h,plane=Plane(origin=p,z_dir=axis))

def loop(verts):
    return Wire.make_polygon(verts,close=True)

def prism(pts,vec):
    return Solid.extrude(Face(loop(pts)),vec)

def round_edges(s,r,axis):
    return s.fillet(r,list(s.edges().filter_by(axis)))

def tube(x,y,z,r,inner,h):
    return cyl(r,h,(x,y,z))-cyl(inner,h+2,(x,y,z-1))

def turn(x,y,prof):
    return Solid.revolve(Face(loop([(x+a,y,z)for a,z in prof])),360,Axis((x,y,0),zdir))

def hexhead(x,y,z,h,flat,axial=False):
    rr=flat/math.sqrt(3)
    p=[]
    for a in range(0,360,60):
        c=math.cos(math.radians(a))*rr
        s=math.sin(math.radians(a))*rr
        p.append((x,y+c,z+s)if axial else (x+c,y+s,z))
    head=prism(p,(h,0,0)if axial else (0,0,h))
    return head.chamfer(.55,None,[edge for edge in head.edges() if edge.length>h+.1])

def add(group,name,shape,material):
    solids=list(shape.solids())
    assert solids and all(s.is_valid and s.volume>0 for s in solids),(name,'BRep check')
    label=group+'__'+name
    assert label not in meshes and len(solids)==1,(label,len(solids))
    shape.label=name
    ordered.setdefault(group,[]).append(shape)
    vertices,faces=shape.tessellate(.07,.15)
    meshes[label]=(np.array([tuple(v)for v in vertices],dtype=np.float64),np.asarray(faces,dtype=np.int32))
    materials[label]=material
    report.append(dict(group=group,name=name,material_code=material,solids=len(solids),
                     cad_faces=len(shape.faces()),triangles=len(faces),study_volume_mm3=round(shape.volume,3)))
    print(label,len(faces),flush=True)

# A loft of folded sections. The boss and the closing gusset at each end
# are fused into the web before cutting the stepped apertures.
def section(y):
    t=max(0,(abs(y)-132)/240)
    x=face-15.5*t*t
    ztop=50-38*t
    low=-48+24*t
    depth=19-8*t
    return loop([(a,y,b) for a,b in [(x,low),(x,ztop),(x-depth,ztop),
         (x-depth,ztop-4),(x-4,ztop-4),(x-4,low+4),(x-depth,low+4),(x-depth,low)]])
def carrier():
    bar=Solid.make_loft([section(y)for y in (-372,-340,-280,-220,-160,-132,132,160,220,280,340,372)],ruled=True)
    for side in [-1,1]:
        y=side*half
        boss=cyl(18.5,44,(xseat,y,-28))
        rib=prism([(x,side*d,-18)for x,d in [(-380,290),(-376,290),(-352,370),(-356,371)]],(0,0,25))
        bar=bar.fuse(boss,rib)
        top=cyl(9.2,12,(xseat,y,5))
        flat=Solid.make_box(14.4,24,14,Plane(origin=(xseat-7.2,y-12,4)))
        bar=bar.cut(cyl(9.3,35,(xseat,y,-29)),top.intersect(flat)[0])
    for y,z in pattern+ports:
        bar=bar.cut(cyl(5.55 if (y,z) in pattern else 14.0,36,(face-24,y,z),xdir))
    add('Carrier17','FoldedCrossmember',bar,'zinc')

def bracket():
    # Shoulder bores and folded lower foot are hypotheses on the bracket only.
    # No crankcase fasteners, threaded seats or surveyed axes are supplied.
    half_profile=[(86,49),(86,-8),(137,-66),(137,-106),(104,-139)]
    profile=half_profile+[(-y,z)for y,z in reversed(half_profile)]
    plate=prism([(face,y,z)for y,z in profile],(6,0,0))
    plate=round_edges(plate,7,Axis.X)
    for y,z in pattern+ports+[(-119,-88),(119,-88)]:
        plate=plate.cut(cyl(14 if (y,z)in ports else 5.55,10,(face-1,y,z),xdir))
    for sign in (-1,1):
        rib=Solid.make_box(10,22,54,Plane(origin=(face+4,sign*33-11,-61)))
        rib=round_edges(rib,7,Axis.X)
        plate=plate.fuse(rib)
        # Impressed web on the visible face, approximate draft only.
        groove=Solid.make_loft([loop([(x,sign*33+u,-34+v) for u,v in
                            [(-w,-h),(w,-h),(w,h),(-w,h)]])
                            for x,w,h in [(face-1,10,25),(face+7,5,18)]],ruled=True)
        plate=plate.cut(groove)
        # Small edge returns and the two unassigned holes visible below the beads.
        fold=Solid.make_box(13,4,49,Plane(origin=(face+3,sign*84-2,-6)))
        plate=plate.fuse(fold)
        plate=plate.cut(cyl(2.55,12,(face-2,sign*56,-63),xdir))
    # Tapered toe returns below the lower pulley, with two open witness ports.
    toe=Solid.make_loft([loop([(x,-w,z),(x,w,z),(x,w,z-6),(x,-w,z-6)]) for x,w,z in
                        [(face,95,-133.5),(face+15,87,-140),(-313,45,-156),(-302,45,-156)]],ruled=True)
    lip=prism([(-308,y,z) for y,z in [(-45,-156),(45,-156),(37,-181),(-37,-181)]],(6,0,0))
    plate=plate.fuse(toe,lip)
    for sign in [-1,1]:
        plate=plate.cut(cyl(5.55,12,(-311,sign*27,-170),xdir))
    add('Bracket18','SteppedPlate',plate,'steel')
    for j,(y,z)in enumerate([(-39,-89),(39,-89),(25,-112),(-25,-112)]):
        add('Bracket18','AccessoryPin'+str(j+1),cyl(3.8,17,(face-17,y,z),xdir),'steel')

def fasteners():
    for i,(y,z) in enumerate(pattern,1):
        washer=cyl(10,2,(face-6,y,z),xdir).cut(cyl(5.3,3,(face-6.5,y,z),xdir))
        add('Hardware19',f'Washer{i}',washer,'bright')
        shank=cyl(5,20,(face-6,y,z),xdir)
        bolt=hexhead(face-12.5,y,z,6.5,17,True).fuse(shank)
        add('Hardware19',f'M10x20_{i}',bolt,'bolt')

def mounting(sign):
    group='Mount21_'+('L' if sign==1 else 'R')
    x=xseat
    y=sign*half
    center=(x,y,0)
    # Turning sections are visible approximations. Inside is intentionally empty.
    shell=turn(x,y,[(37,39),(40,41),(42,52),(41.5,60),(41.5,78),(42,82),(42,89),
                    (41.5,91),(41.5,101),(40,104),(38,104),(38,89),(39,85),(38,60),(34,44),(34,39)])
    axis_z=Axis(center,zdir)
    az=-sign*24.0
    for hand in [-1,1]:
        flange=prism([(x+a,y+sign*hand*b,zseat)for a,b in
                     [(-29,33),(-12,68),(-8,71),(8,71),(12,68),(29,33)]],(0,0,7))
        flange=round_edges(flange,5,Axis.Z).rotate(axis_z,az)
        cx=x+hand*60*math.sin(math.radians(24))
        cy=y+sign*hand*60*math.cos(math.radians(24))
        shell=shell.fuse(flange).cut(cyl(4.55,11,(cx,cy,zseat-2)))
        bolt=cyl(4,40,(cx,cy,49)).fuse(cyl(8,1.5,(cx,cy,89)),hexhead(cx,cy,90.5,5.3,13))
        add(group,'M8x40_'+('In' if hand==-1 else 'Out'),bolt,'bolt')
    add(group,'CupFlange',shell,'cast')
    add(group,'BeadSeal',tube(x,y,104,40,35,1.8),'rubber')
    cap=turn(x,y,[(0,118),(21,118),(29,115),(33,109),(39,109),(41,107),(41,105.8),
                  (34,105.8),(31,106),(28,112),(20,115),(0,115)])
    for d in (-1,1):cap=cap.cut(cyl(2.6,6,(x+d*12,y,114)))
    add(group,'Dome',cap,'cast')
    add(group,'Crimp',tube(x,y,99,42.2,41.5,2.0),'bright')
    add(group,'IsolatorEnvelope',turn(x,y,[(12,25),(24,25),(32,29),(36,39),(33,39),(33,50),(26,62),(16,72),(12,72)]),'rubber')
    pad=turn(x,y,[(0,16),(16,16),(16,20),(21,22),(24,22),(24,25),(12,25),(12,65),(0,65)])
    key=cyl(8.8,8,(x,y,8)).intersect(Solid.make_box(13.8,20,8,Plane(origin=(x-6.9,y-10,8))))[0]
    stud=pad.fuse(key,cyl(6,53,(x,y,-45)))
    add(group,'StudAndFoot',stud,'bright')
    nut=hexhead(x,y,-40,10,19).fuse(cyl(12,2,(x,y,-30))).cut(cyl(6.05,15,(x,y,-41)))
    add(group,'LowerNut10',nut,'bolt')

def build():
    carrier()
    bracket()
    fasteners()
    for sign in [1,-1]:mounting(sign)
    buffers={}
    parts=[]
    for group,shapes in ordered.items():
        g=Compound(children=shapes,label=group)
        export_step(g,steps/(group+'_study.step'))
        parts.append(g)
    export_step(Compound(children=parts,label="993Turbo_STUDY_ONLY"),steps/'SupportGroup_study.step')
    for label,(vertices,indices)in meshes.items():
        buffers[label+'_p']=vertices
        buffers[label+'_t']=indices
    np.savez_compressed(here/'surfaces.npz',**buffers)
    table('solids.csv',report)
    save('visual_parameters.json',dict(status='Illustrative geometry only. No manufactured parts, measured interfaces or material properties.',
        reference_frame='crank, X forward Y left Z up, mm',carrier_face_x=face,
        carrier_span=2*half,stud_xyz=[[xseat,sign*half,stud_base]for sign in [1,-1]],
        seat_z=zseat,torque=None,pattern_yz=pattern,port_yz=ports,
        flange_radius=60,flange_rotation_deg=24,rotation_verified=False,blade_bow=-15.5,
        bracket_candidate_sites_only=[[face,-119,-88],[face,119,-88],[-308,-27,-170],[-308,27,-170]],
        case_counterparts=None,attachment_count_verified=None,
        mounting_body_thread_centres=None,installed_compression=None))
if __name__=='__main__':build()
