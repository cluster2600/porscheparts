"""Re-use the private quarter glass and branch the reference carbon bridge to the GT cleaner."""
import hashlib
import numpy as np
import trimesh as tm
from pxr import Usd,UsdGeom as G,UsdShade
from build import HERE,attr,geometry,finish
from engine import E,raw

ORIGINAL=HERE.parent/'993-turbo-intake-20261230/Vehicle.usdc'
HASH='4f044fa70405f4b67510097ca12b75190159e3c8f9d42deff217e46417fd5f57'
ROOT='/Turbo/Intake'
TRUMPET=E+'Induction0/IntakeTrumpet'
COUNT=64

def reference():
    with ORIGINAL.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==HASH
    s=Usd.Stage.Open(str(ORIGINAL))
    assert G.GetStageMetersPerUnit(s)==.001
    refs={}
    for p in s.GetPrimAtPath(ROOT).GetChildren():
        assert np.array_equal(np.asarray(G.XformCache(0).GetLocalToWorldTransform(p)),np.eye(4))
        g=G.Mesh(p)
        m=tm.Trimesh(np.array(g.GetPointsAttr().Get()),np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3),process=False)
        rgb=''.join('%02x'%round(float(c)**(1/2.2)*255) for c in g.GetDisplayColorAttr().Get()[0])
        refs[p.GetName()]=(m,rgb)
    assert len(refs)==7
    return refs

def ring(center,half_width,half_span,elevation=0,power=2):
    a=np.arange(COUNT)*2*np.pi/COUNT
    def shape(x):return np.sign(x)*np.abs(x)**(2/power)
    direction=np.array([np.cos(elevation),0,-np.sin(elevation)])
    return center+np.outer(shape(np.cos(a))*half_width,direction)+np.outer(shape(np.sin(a))*half_span,[0,1,0])

def join(rings):
    i=np.arange((len(rings)-1)*COUNT)
    j=i//COUNT*COUNT+(i+1)%COUNT
    return tm.Trimesh(np.vstack(rings),np.vstack([np.c_[i,i+COUNT,j],np.c_[j,i+COUNT,j+COUNT]]),process=False)

def closed(m):
    # Temporarily cap each interface so the union cuts a real opening at the takeoff.
    edges=m.edges[tm.grouping.group_rows(m.edges_sorted,require_count=1)]
    faces=[m.faces]
    vertices=list(m.vertices)
    for path in tm.graph.connected_components(edges):
        ij=edges[np.isin(edges[:,0],path)]
        assert len(ij)==len(path)==COUNT
        faces.append(np.c_[ij[:,::-1],np.full(COUNT,len(vertices))])
        vertices.append(m.vertices[path].mean(0))
    out=tm.Trimesh(vertices,np.vstack(faces),process=False)
    if out.volume<0:out.invert()
    assert out.is_volume
    return out

def branch(bridge,origin):
    # Two quarter turns with a straight tangent in between. Terminate at the old trumpet flange.
    x,y,z=origin
    radius=72
    h=z+82
    rings=[ring([-2162,y,954],36,57)]
    for a in np.linspace(0,np.pi/2,29):
        rings.append(ring([-2162-radius+radius*np.cos(a),y,h+radius-radius*np.sin(a)],36,57,a))
    for a in np.linspace(np.pi/2,0,29):
        t=1-2*a/np.pi
        rings.append(ring([x+radius-radius*np.cos(a),y,h-radius+radius*np.sin(a)],36+9*t,57-27*t,a,2+3*t))
    rings.append(ring(origin,45,30,power=5))
    united=closed(bridge).union(closed(join(rings)))
    assert united.is_volume and united.body_count==1
    triangles=united.triangles
    caps=np.isclose(np.abs(triangles[:,:,1]),536,atol=.0001,rtol=0).all(1)|np.isclose(triangles[:,:,2],z,atol=.0001,rtol=0).all(1)
    assert caps.sum()==COUNT*3
    # Split at the straight tangent for inspection, retaining shared vertices.
    leg=(triangles[:,:,0].max(1)<-2233.99)&(triangles[:,:,1].max(1)<-240)&(triangles[:,:,2].max(1)<900)
    outlet=united.submesh([~caps&leg],append=True,repair=False)
    bridge=united.submesh([~caps&~leg],append=True,repair=False)
    assert outlet.body_count==bridge.body_count==1
    return bridge,outlet

def install(b):
    import cooling_bridge as cooling
    s=b.stage
    root=s.GetPrimAtPath(ROOT)
    assert root.SetActive(True)
    for k,v in dict(referenceSHA256=HASH,style='Singer DLS inspired rear quarter windows',
        route='Two separate cooling bores to the fan. Remaining socket area feeds the common bridge, right takeoff and air cleaner.',
        attachmentVerified=False,airflowVerified=False,physicalFitVerified=False).items():attr(root,k,v)
    t=s.GetPrimAtPath(TRUMPET)
    mat=np.array(G.XformCache(0).GetLocalToWorldTransform(t))
    assert np.allclose(mat[:3,:3],np.eye(3))
    shift=mat[3,:3]*1000
    old=raw(s,'Induction0/IntakeTrumpet')
    hi=old.bounds[1]
    mouth=old.vertices[abs(old.vertices[:,2]-hi[2])<.001]
    port=(mouth.min(0)+mouth.max(0))/2
    assert np.allclose(port,[238,-321,387.5])
    refs=reference()
    bridge,branch_end=branch(cooling.relieved(refs.pop('CarbonBridge')[0]),port+shift)
    bridge=cooling.pierce(bridge,cooling.install(b))
    for name,(mesh,rgb) in refs.items():
        q=root.GetChild(name)
        g=G.Mesh(q)
        assert np.allclose(np.array(g.GetPointsAttr().Get())*1000,mesh.vertices,rtol=0,atol=.001)
        b.link('Quarters',q.GetPath())
        attr(q,'component','Quarters')
        attr(q,'physicalFitVerified',False)
        g.CreateDoubleSidedAttr(True)
        if name=='RevealLip':geometry(s,str(q.GetPath()),cooling.relieved(mesh))
        if name=='CarbonSocket':
            # The legacy socket surface wound inward. Orient its two seams against the bridge.
            mesh.invert()
            geometry(s,str(q.GetPath()),mesh)
        if name=='QuarterGlass':
            finish(s,q,'RearIntakeGlass',rgb,.06,.15)
            material=UsdShade.MaterialBindingAPI(q).ComputeBoundMaterial()[0]
            shader=UsdShade.Shader(material.GetPrim().GetChild('Shader'))
            shader.CreateInput('opacity',shader.GetInput('roughness').GetTypeName()).Set(.42)
    q=geometry(s,ROOT+'/CarbonBridge',bridge)
    attr(q,'component','Quarters')
    attr(q,'physicalFitVerified',False)
    q.SetDocumentation('Relieved bridge, two pass-through ports for independent cooling ducts and an open right cleaner neck.')
    b.link('Quarters',q.GetPath())
    drop=b.mesh('Quarters','CarbonDrop',branch_end,'2b3035',ROOT)
    G.Mesh(drop).CreateDoubleSidedAttr(True)
    # Replace the filled trumpet placeholder with an open transition down to the filter envelope.
    aperture=ring(port,45,30,power=5)
    throat=join([aperture,ring([238,-321,379.5],45,30,power=5),
                 ring([245,-318,332],38,31,power=5)])
    geometry(s,TRUMPET,throat)
    attr(t,'component','Quarters')
    attr(t,'physicalFitVerified',False)
    b.link('Quarters',TRUMPET)
    b.link('Quarters',E+'Induction0/CleanerBody')
    attr(root,'outletNote','Inferred from modeled intake trumpet. Ends inside the cleaner envelope. No filter or sealed CFD volume.')
    root.CreateRelationship('study:coolingFeeds').SetTargets([cooling.FEEDS])
    root.CreateRelationship('study:outlet').SetTargets([TRUMPET])
    p=s.GetPrimAtPath('/Turbo/Programme/Glass')
    p.GetRelationship('study:inspect').SetTargets([ROOT])
    attr(p,'brief','Recessed left and right rear quarter glazing and air inlets. Flat-fan option only.')
    attr(p,'status','Design deviation')
    attr(p,'gate','Confirm glazing, cabin sealing, rain separation, mounting and engine movement.')
    b.records['Quarters'].update(description='Recessed quarter windows and a shorter carbon bridge to the air cleaner with two separate fan passages.',
        material='Quarter panels, conceptual safety glazing, elastomer seals and carbon duct shells',
        interfaces='Two window surrounds, paired sockets, bridge outlet and upstream cleaner neck',
        behavior='Static mesh seams, lid, fan, cooler and cabin checks. No measured flow.',
        unknown='Glass and mounts, cabin separation, drains, filtration, engine movement and pressure loss.')
