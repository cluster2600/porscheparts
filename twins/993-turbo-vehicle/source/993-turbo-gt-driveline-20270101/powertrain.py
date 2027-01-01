"""GT-Sleeper visual induction study, local M64 frame in mm. No functional interfaces."""
from pathlib import Path
import csv, json, hashlib
import numpy as np
import trimesh as tm
from pxr import Usd, UsdGeom as G, UsdShade, Gf, Sdf, Vt

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'993-turbo-winter-20270101/Base.usdc'
ENGINE='/Turbo/Engine/'
ROOT=ENGINE+'SleeperInduction'
REPLACED={
 'Induction0':'Runners Manifold HarnessTabs PET894 Meter PET1124 PET1125 PET1126',
 'Inlet0':'Throttle PET1178',
 'Hoses0':'RunnerCouplers LowerCouplers UpperCouplers LowerCrossDuct',
 'Auxiliary0':'ThrottleSwitch IdleAdjuster IdleClamp IdleBypass PET1061 PET1064 PET1065 PET1070',
}
PALETTE={'Alloy':('9aa5aa',.73),'Carbon':('343c40',.18),'Butterfly':('c2954f',.82),
         'Steel':('737e86',.83),'Connector':('25292c',.07)}
SIDES=((1,'Left',[-88.5,29.5,147.5]),(-1,'Right',[-147.5,-29.5,88.5]))
Y=216.
Z=236.
FEED_X=62.

def rounded(origin,dims,r):
    ball=tm.creation.icosphere(subdivisions=2,radius=r).vertices
    corners=tm.creation.box(np.array(dims)-2*r).vertices
    pts=(ball[None,:,:]+corners[:,None,:]).reshape(-1,3)+origin
    return tm.convex.convex_hull(pts)

def cylinder(a,b,r):
    return tm.creation.cylinder(radius=r,segment=(a,b),sections=40)

def ring(a,b,inside,outside):
    return tm.creation.annulus(r_min=inside,r_max=outside,segment=(a,b),sections=40)

def bent(a,b,c,d,r):
    t=np.linspace(0,1,16)[:,None]
    p=(1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
    n=3*((1-t)**2*(b-a)+2*(1-t)*t*(c-b)+t*t*(d-c))
    n/=np.linalg.norm(n,axis=1)[:,None]
    u=np.cross(n, np.array([1,0,0]))
    u/=np.linalg.norm(u,axis=1)[:,None]
    v=np.cross(n,u)
    angles=np.arange(40)*np.pi/20
    vectors=u[:,None,:]*np.cos(angles)[None,:,None]+v[:,None,:]*np.sin(angles)[None,:,None]
    outer=p[:,None,:]+r*vectors
    inner=p[:,None,:]+(r-2.5)*vectors
    xyz=np.concatenate([outer,inner[::-1]])
    i=np.arange(xyz.shape[0]*40)
    j=i//40*40+(i+1)%40
    k=(i+40)%len(i);l=(j+40)%len(i)
    mesh=tm.Trimesh(xyz.reshape(-1,3),np.vstack([np.c_[i,j,k],np.c_[j,l,k]]),process=False)
    if mesh.volume<0:mesh.invert()
    return mesh

def geometry():
    # Meter replacement in the original intake run. Temperature and pressure signal studies only.
    yield 'MeterBypass','Carbon',ring((253,-184,258),(253,-61,258),39,42)
    # The existing cooler underside is +306. A single charge connection feeds two banks.
    def distributor(inner):
        r=25-inner
        a=cylinder((124,0,230),(124,0,306+inner),32-inner)
        b=cylinder((FEED_X,-60-inner,230),(FEED_X,60+inner,230),r)
        c=rounded([(124+FEED_X)/2,0,230],[124-FEED_X+48-2*inner,62-2*inner,58-2*inner],22-inner)
        # Paired recirculation connections and separate pressure takeoff.
        branches=[]
        for side in (1,-1):
            axis=np.array([35.,side*35,0.])
            start=np.array([124.,0.,270.])
            branches.append(cylinder(start+.20*axis,start+axis*(1.04 if inner else 1),12.5 if inner else 17.5))
        branches.append(cylinder((124,-15,230),(124,-46-inner,230),3.75 if inner else 6.75))
        return tm.boolean.union([a,b,c,*branches],engine='manifold')
    yield 'Distributor','Alloy',tm.boolean.difference([distributor(0),distributor(3)],engine='manifold').process(validate=True)
    for side,bank,xs in SIDES:
        y=side*Y
        origin=[xs[1],y,Z]
        dims=np.array([302,80,70])
        shell=rounded(origin,dims,7)
        cavity=rounded(origin,dims-6,4)
        throat=[cylinder((x,y,190),(x,y,220),22.5) for x in xs]
        port=cylinder((FEED_X,y-55*side,230),(FEED_X,y,230),22)
        yield bank+'/Plenum','Carbon',tm.boolean.difference([shell,cavity,*throat,port],engine='manifold')
        yield bank+'/Feed','Alloy',ring((FEED_X,60*side,230),(FEED_X,y-40*side,230),22,25)
        yield bank+'/Bands','Steel',tm.util.concatenate([ring((FEED_X,side*i,230),(FEED_X,side*(i+6),230),25,27) for i in (67,162)])
        yield bank+'/Drive','Connector',rounded((xs[1]-59,y,170),(45,46,38),7)
        for i,x in enumerate(xs):
            name=bank+'/ITB'+str(i+1+(3 if side<0 else 0))+'/'
            # Derived from the six display ports in systems.py, with 45 mm blade class.
            start=np.array([x,241*side,83.])
            end=np.array([x,y,145.])
            # A six-place envelope for the inherited injectors. The real seal and
            # spray angles need the replacement injector and head dimensions.
            runner=bent(start,start+[0,0,23],end-[0,0,23],end,25.)
            unit=np.array([0,side*21.,51.])
            unit/=np.linalg.norm(unit)
            tip=np.array([x,side*247,101.])
            hole=tm.creation.cylinder(segment=(tip-unit*6,tip+unit*50),radius=10.25,sections=37)
            pocket=tm.creation.cylinder(segment=(tip+unit*9.65,tip+unit*51),radius=13.35,sections=35)
            boss=tm.creation.cylinder(segment=(tip+unit*8.7,tip+unit*18.5),radius=16.25,sections=41)
            socket=tm.boolean.union([runner,boss],engine='manifold')
            yield name+'Runner','Alloy',tm.boolean.difference([socket,hole,pocket],engine='manifold')
            bush=cylinder((x-33,y,170),(x+33,y,170),3.4)
            yield name+'Barrel','Alloy',tm.boolean.difference([ring(end,(x,y,201),22.5,27),bush],engine='manifold')
            yield name+'Flanges','Steel',tm.util.concatenate([ring((x,y,h),(x,y,h+5),27,30) for h in (145,196)])
            blade=cylinder((0,0,-.7),(0,0,.7),22.25).apply_transform(
                tm.transformations.rotation_matrix(np.radians(28),[1,0,0])).apply_translation((x,y,170))
            yield name+'Butterfly','Butterfly',tm.boolean.union([blade,cylinder((x-31,y,170),(x+31,y,170),3.2)],engine='manifold')
        yield bank+'/Link','Steel',tm.util.concatenate([cylinder((xs[0]+31,y,170),(xs[1]-81.5,y,170),3.2),
            cylinder((xs[1]-36.5,y,170),(xs[1]-31,y,170),3.2),
            cylinder((xs[1]+31,y,170),(xs[2]-31,y,170),3.2)])

def install(stage):
    assert G.GetStageMetersPerUnit(stage)==1 and G.GetStageUpAxis(stage)=='Z'
    root=G.Xform.Define(stage,ROOT).GetPrim()
    root.SetDocumentation('Visual eITB and plenum packaging trial. Existing M64 reference locations. No fit, flow, or actuation approval.')
    root.CreateAttribute('study:verifiedFit',Sdf.ValueTypeNames.Bool).Set(False)
    root.CreateAttribute('study:throttleCount',Sdf.ValueTypeNames.Int).Set(6)
    root.CreateAttribute('study:bladeClassMM',Sdf.ValueTypeNames.Double).Set(45.)
    for group,names in REPLACED.items():
        for name in names.split():
            obj=stage.GetPrimAtPath(ENGINE+group+'/'+name)
            assert obj,group+'/'+name
            obj.SetActive(False)
    # Keep the labelled sensor and its seal as a separate relocation hypothesis.
    for name in ('BoostSender','PET1135'):
        obj=stage.GetPrimAtPath(ENGINE+'Sensors0/'+name)
        G.Xformable(obj).AddTranslateOp(opSuffix='studyTap').Set(Gf.Vec3d(-.10,.09,.051))
        obj.SetDocumentation('Unverified sender position on the outboard plenum. The loom now terminates here. The pressure reference and seal remain provisional.')
    materials={}
    for key,(colour,metal) in PALETTE.items():
        rgb=Gf.Vec3f(*[(v/255.)**2.2 for v in bytes.fromhex(colour)])
        mat=UsdShade.Material.Define(stage,ROOT+'/Looks/'+key)
        shader=UsdShade.Shader.Define(stage,mat.GetPath().AppendChild('Preview'))
        shader.CreateIdAttr('UsdPreviewSurface')
        shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(rgb)
        shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal)
        shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.38)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
        materials[key]=(mat,rgb)
    for name,key,m in geometry():
        assert m.is_volume and m.is_watertight and m.is_winding_consistent and m.area_faces.min()>0,name
        g=G.Mesh.Define(stage,ROOT+'/'+name)
        points=np.array(m.vertices*.001,'f')
        g.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(points))
        g.CreateExtentAttr([Gf.Vec3f(*map(float,v)) for v in (points.min(0),points.max(0))])
        g.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(m.faces),3,dtype='i')))
        g.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(np.asarray(m.faces,dtype='i').ravel()))
        g.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(np.asarray(m.face_normals,dtype='f')))
        g.SetNormalsInterpolation('uniform')
        g.CreateSubdivisionSchemeAttr('none')
        mat,rgb=materials[key]
        g.CreateDisplayColorAttr([rgb])
        UsdShade.MaterialBindingAPI.Apply(g.GetPrim()).Bind(mat)

    import services
    services.install(stage)

def report(combined=False):
    import fcl, sys
    sys.path.insert(0,str(HERE.parent/'993-turbo-mounts-20261230'))
    from clash import Surface
    source=HERE/'GTSleeper.usdc' if combined else BASE
    tag='powertrain-combined' if combined else 'powertrain'
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    stage=Usd.Stage.Open(str(source))
    if combined:
        assert stage.GetDefaultPrim().GetAttribute('study:configuration').Get()=='GT Sleeper'
        assert G.GetStageMetersPerUnit(stage)==1 and G.GetStageUpAxis(stage)=='Z'
        assert stage.GetPrimAtPath(ENGINE+'Flywheel0/PrimaryMass').IsActive()
        for name in ('AC0','Induction0/Runners','Inlet0/Throttle'):
            old=stage.GetPrimAtPath(ENGINE+name)
            assert not old or not old.IsActive()
    else:
        assert digest=='59f7d8faa05eab86102bde9ae698250db3cc420c0363259404aea8b5ad692fc0'
        stage.SetEditTarget(stage.GetSessionLayer())
        install(stage)
    candidates={}
    others={}
    cache=G.XformCache(0)
    for p in stage.Traverse():
        if not p.IsA(G.Mesh):continue
        path=str(p.GetPath())
        if not combined and path.startswith(ENGINE+'AC0/'):continue
        m=G.Mesh(p)
        T=np.array(cache.GetLocalToWorldTransform(p))
        xyz=(np.array(m.GetPointsAttr().Get(0))@T[:3,:3]+T[3,:3])*1000
        lo,hi=xyz.min(0),xyz.max(0)
        if not combined and (hi[0]<-3100 or lo[0]>-2180 or hi[1]<-555 or lo[1]>555 or hi[2]<300):continue
        assert set(m.GetFaceVertexCountsAttr().Get())=={3}
        surf=Surface(xyz,np.array(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))
        if path.startswith(ROOT+'/'):candidates[path[len(ROOT)+1:]]=surf
        else:others[path]=surf
    assert sum(name.endswith('/Barrel') for name in candidates)==6
    def gap(a,b):return max(0.,fcl.distance(a.obj,b.obj,fcl.DistanceRequest(),fcl.DistanceResult()))
    import check_seats
    faces=list(check_seats.inspect(stage))
    assert len(faces)==5
    contacts={('MeterBypass','Induction0/CleanerBody'),('MeterBypass','Induction0/MeterBend'),
              ('Distributor','Cooler0/Centre'),('Left/Plenum','Sensors0/BoostSender')}
    contacts.update((k,'Heads0/PortFaces') for k in candidates if k.endswith('/Runner'))
    seats=set(check_seats.SEATS)
    seen=set()
    rows=[]
    for path,b in others.items():
        ranked=sorted((np.linalg.norm(np.maximum(0,np.maximum(a.lo-b.hi,b.lo-a.hi))),name) for name,a in candidates.items())
        if not combined and ranked[0][0]>10 and not path.startswith(('/Turbo/Exterior/body','/Turbo/Trim/RearMetalGrille',ENGINE+'Cooler0/',ENGINE+'Charge0/','/Turbo/Bay/')):continue
        best=float('inf')
        flags=set()
        for lower,name in ranked:
            if lower>max(best+1e-4,.0005):break
            val=gap(candidates[name],b)
            assert val+.001>=lower
            if val<best:best=val;near=name
            if val<.0005:
                key=(name,path.removeprefix(ENGINE))
                seen.add(key)
                flags.add('interface' if key in contacts else ('seat' if key in seats else 'unresolved'))
        flag=next((v for v in ('unresolved','seat','interface') if v in flags),'separated')
        rows.append(dict(against=path,nearest=near,gap_mm=round(best,4),status=flag,verified_mm=None))
    assert contacts|seats <= seen,(contacts|seats)-seen
    rows.sort(key=lambda q:q['gap_mm'])
    # Verify all six displayed centre positions directly from the inherited head faces.
    H=others[ENGINE+'Heads0/PortFaces']
    M=np.array(cache.GetLocalToWorldTransform(stage.GetPrimAtPath('/Turbo/Engine')))
    assert np.allclose(M[:3,:3],np.eye(3))
    xyz=H.v-1000*M[3,:3]
    for side,bank,xs in SIDES:
        for i,x in enumerate(xs):
            port=xyz[(np.abs(xyz[:,2]-83)<.001)&(side*xyz[:,1]>0)&(np.abs(xyz[:,0]-x)<30)]
            assert np.allclose((port.min(0)+port.max(0))/2,[x,241*side,83],atol=.001)
            runner=candidates[bank+'/ITB'+str(i+1+(3 if side<0 else 0))+'/Runner']
            assert gap(runner,H)<.001
    result={r['against'][7:]:r['gap_mm'] for r in rows}
    assert result['Exterior/body']>0 and result['Trim/RearMetalGrille']>0 and result['Engine/Cooler0/Matrix']>0
    assert result['Engine/Cooler0/Centre']==0
    summary=dict(meshes=len(candidates),triangles=sum(len(m.f) for m in candidates.values()),
                 head_centres=6,service_seat_faces=len(faces),service_seat_groups=len(seats),plenum_count=2,blade_class_mm=45,observed_engine_fit=None,
                 unresolved_contacts=sum(r['status']=='unresolved' for r in rows),interfaces=sum(r['status']=='interface' for r in rows),
                 skin_mm=result['Exterior/body'],rear_grille_mm=result['Trim/RearMetalGrille'],
                 intercooler_matrix_mm=result['Engine/Cooler0/Matrix'],source_sha256=digest)
    if combined:
        assert digest==hashlib.sha256(source.read_bytes()).hexdigest()
        summary.update(source=source.name,frame=0,compared_meshes=len(rows))
    with open(HERE/(tag+'-checks.csv'),'w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    (HERE/(tag+'.json')).write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--combined',action='store_true',help='Screen the assembled GTSleeper.usdc against all other meshes at frame zero')
    report(parser.parse_args().combined)
