"""Section study of the GT crankcase and heads. No physical cut dimensions."""
import hashlib,json,math,subprocess
import os
from pathlib import Path
import numpy as np
import trimesh as tm
from pxr import Usd,UsdGeom as G,Sdf
from scipy.optimize import brentq
from mechanism import geometry

ENGINE='/Turbo/Engine/'
ROOT=Path(__file__).resolve().parent
HIST=ROOT.parent/'993-turbo-systems-20261229'
def sources():
    # No donor-to-M64 transform exists for either local engine scan.
    pet=Path(os.environ['TWIN_993_PET'])
    book=ROOT.parent/'993-turbo-estimates-20261229/review/booklet.pdf'
    register=json.loads((HIST/'sources.json').read_text())
    for path in [pet,book,Path(os.environ['TWIN_935_HEAD_SCAN']),
                 Path(os.environ['TWIN_917_CASE_SCAN'])]:
        with path.open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==register['hashes'][path.name]
    for path,page,targets in [(pet,35,['96410190510']),(pet,39,['96410190511']),
                              (pet,54,['99310403352','99310405352']),(book,27,['65.000..65.019'])]:
        txt=subprocess.check_output(['pdftotext','-layout','-f',str(page),'-l',str(page),str(path),'-'],text=True)
        assert all(t in ''.join(txt.split()) for t in targets)

def box(pos,dims):
    return tm.creation.box(dims).apply_translation(pos)
def panel(x,width,a,b):
    # Six millimetres in Z at each end of an inclined panel.
    return tm.convex.convex_hull(np.array([[x+dx,y,z+dz] for y,z in [a,b] for dx in [-width/2,width/2] for dz in [-3,3]]))
def case(side):
    # The lower crankcase stops at the chain box, inboard of the chain
    # planes. The outer main webs carry the journal above the intermediate.
    wall=[box((12,52,87),(362,104,6)),panel(20,378,(98,87),(118,65)),
          box((0,47,-141),(336,94,6)),panel(20,376,(88,-141),(115.5,-67)),
          box((0,5,93),(370,10,10)),box((0,5,-144),(336,10,8)),
          box((-157.5,94.5,0),(19,24,134)),box((209,109,0),(10,16,134))]
    for i in range(-3,4):
        floor=-39 if abs(i)==3 else -141
        web=box((59*i,22,(87+floor)/2),(12,44,87-floor))
        web=web.difference(tm.creation.cylinder(radius=32.5,segment=[[59*i-8,0,0],[59*i+8,0,0]],sections=128))
        if abs(i)<3:
            web=web.difference(tm.creation.cylinder(radius=16,segment=[[59*i-8,0,-103],[59*i+8,0,-103]],sections=64))
        wall.append(web)
    wall.append(box((-175,22,87),(18,44,6)))
    bank=tm.boolean.union(wall).apply_scale([side,side,1])
    if side>0:
        # Open the distributor axis through the sloping roof. No seal groove
        # or bearing dimensions are known for the actual case.
        centre=np.array([-171,84,88])
        axis=np.array([-43,106,61])
        seat=tm.creation.cylinder(radius=25.5,segment=[centre-.4*axis,centre+.32*axis],sections=72)
        bank=bank.difference(seat)
    return bank

def head():
    # Trial spherical bowl. A related MAHLE 3.8 listing uses a 90 cm³
    # chamber convention. Nothing in that listing specifies the GT roof.
    radius=51.5
    h=brentq(lambda h:math.pi*h*(3*radius**2+h*h)/6-90000,1,50)
    R=(h*h+radius**2)/(2*h)
    profile=[(0,195),(radius,195)]+[(r,197+h-R+math.sqrt(R*R-r*r)) for r in np.linspace(radius,0,33)]+[(0,195)]
    bowl=tm.creation.revolve(profile,sections=96).apply_transform(tm.transformations.rotation_matrix(-math.pi/2,[1,0,0]))
    block=tm.util.concatenate([box((0,201,0),(100,8,97)),box((0,274,0),(108,8,115))]).convex_hull
    lip=tm.creation.cylinder(radius=53,segment=[[0,197,0],[0,203,0]],sections=96)
    casting=block.union(lip)
    # A fin projects from the casting. The old solid plates crossed its interior.
    fins=tm.util.concatenate([box((0,206+j*6.5,0),(115,2.1,126-abs(j-5)*2)) for j in range(11)]).difference(casting)
    cavity=casting.difference(bowl)
    assert abs((casting.volume-cavity.volume)/1000-90)<.2
    # Static seat-insert, throat, and guide envelopes on the inherited
    # inclined axes. No sweep or valve mesh is subtracted from the casting.
    cuts=[]
    bosses=[]
    for sign,diameter,tilt,port in [(1,49,25.5,22.5),(-1,42.5,-30.25,19)]:
        a=math.radians(tilt)
        u=np.array([0,math.cos(a),math.sin(a)])
        seat=np.array([0,210,sign*23.5])
        for r,start,end in [(diameter/2+1,-12,5),(.42*diameter,3,39),(6.75,30,90)]:
            cuts.append(tm.creation.cylinder(radius=r,segment=[seat+start*u,seat+end*u],sections=48))
        cuts.append(tm.creation.cylinder(radius=port,segment=[[0,241,sign*33],[0,241,sign*85]],sections=48))
        bosses.append(tm.creation.cylinder(radius=26,segment=[[0,241,sign*48],[0,241,sign*83]],sections=48))
    holes=tm.boolean.union(cuts)
    return cavity.difference(holes),fins.difference(holes),tm.util.concatenate(bosses).difference(holes)

def liner():
    # Both old half-sections must use the same bore and facet count.
    d=119.73
    # Trial face-seal land outside the spigot. Seal compression unknown.
    profile=[(51.5,82.5),(53.5,82.5),(53.5,d),(54.1,d),(54.1,d+2.3),(56.9,d+2.3),(56.9,d),(57.5,d),(57.5,d+4),
             (53.5,d+4),(53.5,197),(51.5,197),(51.5,82.5)]
    fins=[[(53,y),(58,y),(58,y+1.7),(53,y+1.7),(53,y)] for y in np.arange(d+7,195.3,5.5)]
    half=tm.util.concatenate([tm.creation.revolve(p,sections=64,angle=math.pi,cap=True) for p in [profile,*fins]])
    return half.apply_transform(tm.transformations.rotation_matrix(-math.pi/2,[1,0,0]))

def install(stage):
    sources()
    def assign(name,shape,scope):
        assert shape.is_volume,name
        assert G.Mesh.Get(stage,ENGINE+name)
        p=geometry(stage,ENGINE+name,shape)
        p.SetDocumentation(scope)
        p.CreateAttribute('study:verifiedInternalFit',Sdf.ValueTypeNames.Bool).Set(False)
    for side,bank in [(1,'L'),(-1,'R')]:
        assign('Case'+bank+'0/Shell'+bank,case(side),
               'Split wall, lower sump, seven bearing webs. Internal section assumptions only.')
        # Terminate the ten short return ribs on the revised end walls at
        # the cylinder foot plane. Retain all outer rib and stud positions.
        name='Case'+bank+'0/Ribs'+bank
        g=G.Mesh.Get(stage,ENGINE+name)
        v=np.asarray(g.GetPointsAttr().Get(),dtype=float)*1000
        m=np.isclose(v[:,1]*side,70.5,atol=.001)
        assert m.sum()==120
        v[m,1]=side*82.5
        # Return ribs fit between the cylinder foot and the bellhousing.
        # Move complete bosses as rigid bodies. No hole locations inferred.
        x=side*v[:,0]
        end=(x>201)&(abs(v[:,2])<60)&(abs(v[:,1])<112)
        v[end,0]=side*(201+.5*(x[end]-201))
        v[end,1]=side*(102+(abs(v[end,1])-82.5)*.45)
        shaft=(abs(v[:,1])<16)&(v[:,2]<-100)&(v[:,2]>-133)
        v[shaft,1]=side*17
        v[np.isclose(abs(v[:,1]),120,atol=.001),1]=side*119
        upper=(x>190)&(v[:,2]>=89)&(v[:,2]<104)&(abs(v[:,1])>8)&(abs(v[:,1])<30)
        lower=(x>190)&(v[:,2]<-137)&(abs(v[:,1])<30)
        assert upper.sum()==lower.sum() and len(np.unique(v[upper],axis=0))==14
        v[lower,0]-=side*36
        if side==1:
            v[upper,0]-=8
            v[(x>201)&(v[:,2]>=83)&(v[:,2]<94)&~upper,0]-=13.5
        else:
            v[(x>201)&(v[:,2]<-100)&(v[:,2]>-132)&(abs(v[:,1])<80),1]=-68
        assign(name,tm.Trimesh(v,np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)),
               'Short end ribs follow the hypothesised case wall instead of protruding into the cavity.')
    lower=liner()
    upper=lower.copy().apply_scale([1,1,-1])
    casting,fins,ports=head()
    stations=[]
    for i in range(1,7):
        item='liner%d'%i
        t=np.array(G.Xformable(stage.GetPrimAtPath(ENGINE+item)).GetLocalTransformation())
        t[3,:3]*=1000
        assert np.isclose(abs(t[3,0]),abs(([-1.5,.5,2.5,-2.5,-.5,1.5][i-1])*59))
        stations.append(t.T)
        assign(item+'/Cutaway',lower,'Lower 103 mm display liner. Register and skirt unmeasured.')
    # The old 102 x 2 proxy overlaps a 103 mm bore. Use a separate
    # uncompressed ring envelope on the proposed face, never a PET match.
    ring=tm.creation.torus(major_radius=55.5,minor_radius=1,major_sections=96,minor_sections=24)
    ring.apply_transform(tm.transformations.rotation_matrix(-math.pi/2,[1,0,0]))
    ring.apply_translation([0,120.73,0])
    assign('Seals0/CylinderBaseRings',tm.util.concatenate([ring.copy().apply_transform(t) for t in stations]),
           'Hypothetical larger base ring and groove envelope. Actual seal size and crush unknown.')
    for path,part in [('Heads0/Casting',casting),('Heads0/Fins',fins),('Heads0/PortFaces',ports),('Barrels0/CylinderFins',upper)]:
        assign(path,tm.util.concatenate([part.copy().apply_transform(t) for t in stations]),
               'Trial chamber and fin sections. Trial port and guide bores. Seats, sealing and compression unverified.')

def auxiliary(stage):
    """Check adjacent surfaces outside the original forty pairs at all authored poses."""
    from collections import Counter
    import fcl,sys
    sys.path.insert(0,str(ROOT.parent/'993-turbo-mounts-20261230'))
    from clash import Surface
    pairs=[]
    for i in range(1,7):
        for moving,other in [('Crown','Barrels0/CylinderFins'),('Rings','Barrels0/CylinderFins'),
                             ('Crown','Heads0/Fins'),('Rings','liner%d/Cutaway'%i)]:
            pairs.append((f'piston{i}/'+moving,other))
        for side in 'LR':
            pairs.append((f'rod{i}/Beam',f'Case{side}0/Ribs{side}'))
        for k in 'IE':
            for region in ['Casting','Fins','PortFaces']:
                pairs.append((f'Valve{k}{i}0/ValveHead{k}{i}','Heads0/'+region))
    for side in 'LR':
        pairs.append(('crank0/Web',f'Case{side}0/Ribs{side}'))
    shapes={}
    for name in sorted({k for p in pairs for k in p}):
        g=G.Mesh.Get(stage,ENGINE+name)
        shapes[name]=(g.GetPrim(),Surface(np.array(g.GetPointsAttr().Get())*1000,
                       np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)))
    hits=Counter()
    for j in range(241):
        cache=G.XformCache(j*2.5)
        for prim,surf in shapes.values():
            m=np.asarray(cache.GetLocalToWorldTransform(prim))
            surf.obj.setTransform(fcl.Transform(m[:3,:3].T,m[3,:3]*1000))
        for pair in pairs:
            a,b=pair
            if fcl.collide(shapes[a][1].obj,shapes[b][1].obj,fcl.CollisionRequest(),fcl.CollisionResult()):
                hits[pair]+=1
    return {k:hits[k] for k in pairs}

if __name__=='__main__':
    import csv
    old=ROOT.parent/'993-turbo-gt-sleeper-20270101'/'GTSleeper.usdc'
    before,after=(auxiliary(Usd.Stage.Open(str(p))) for p in [old,Path('GTSleeper.usdc').resolve()])
    assert before.keys()==after.keys() and len(after)==74
    with open('internal.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['moving','against','old_contact_samples','revised_contact_samples','physical_gap_mm'])
        for p in before:w.writerow([*p,before[p],after[p],None])
    print('Additional pairs with mesh crossings',sum(bool(v) for v in before.values()),'->',sum(bool(v) for v in after.values()))
