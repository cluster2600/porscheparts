"""Visual 103 x 80 comparison in the M64 display frame. No machining dimensions."""
import math
import numpy as np
import trimesh as tm
from pxr import Usd,UsdGeom as G,UsdShade as S,Sdf,Gf,Vt

def vec(a):
    return Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(a,dtype='f'))

def geometry(stage,path,m):
    assert len(m.faces)>0 and np.isfinite(m.vertices).all()
    g=G.Mesh.Define(stage,path)
    g.CreateSubdivisionSchemeAttr('none')
    g.CreatePointsAttr(vec(m.vertices*.001))
    g.CreateExtentAttr(vec(m.bounds*.001))
    g.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(m.faces),3,dtype='i')))
    g.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(np.asarray(m.faces.ravel(),dtype='i')))
    g.CreateNormalsAttr(vec(m.vertex_normals))
    g.SetNormalsInterpolation('vertex')
    return g.GetPrim()

def finish(stage,prim,name,hexcol,metal=.45,rough=.37):
    path='/Turbo/GT/Finishes/'+name
    mat=S.Material.Get(stage,path)
    rgb=Gf.Vec3f(*[(v/255)**2.2 for v in bytes.fromhex(hexcol)])
    if not mat:
        mat=S.Material.Define(stage,path)
        sh=S.Shader.Define(stage,path+'/Shader')
        sh.CreateIdAttr('UsdPreviewSurface')
        for k,v in [('metallic',metal),('roughness',rough)]:
            sh.CreateInput(k,Sdf.ValueTypeNames.Float).Set(v)
        sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(rgb)
        mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
    S.MaterialBindingAPI.Apply(prim).Bind(mat)
    if prim.IsA(G.Gprim):G.Gprim(prim).CreateDisplayColorAttr([rgb])
    prim.CreateAttribute('study:candidateFinish',Sdf.ValueTypeNames.String).Set(name)

def revolve(points):
    m=tm.creation.revolve(points,sections=80)
    return m.apply_transform(tm.transformations.rotation_matrix(math.pi/2,[0,1,0]))

def install(stage):
    engine='/Turbo/Engine/'
    def modify(path,fn):
        g=G.Mesh.Get(stage,engine+path)
        pts=np.array(g.GetPointsAttr().Get(),float)*1000
        fn(pts)
        f=np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
        return geometry(stage,engine+path,tm.Trimesh(pts,f,process=False))
    # Keep the old notional 197 mm deck datum. The extra crank radius is
    # absorbed by a 1.8 mm shorter pin-to-crown distance on the trial piston.
    def piston(v):
        r=np.hypot(v[:,0],v[:,2])
        mask=r>43
        v[np.ix_(mask,[0,2])]*=(1+1.5/r[mask,None])
        v[:,1]-=1.8*np.clip((v[:,1]-9)/4,0,1)
    def sleeve(v):
        r=np.hypot(v[:,0],v[:,2])
        inside=np.isclose(r,50,atol=.001)
        assert inside.any()
        v[np.ix_(inside,[0,2])]*=1.03
    def crank(v,web):
        for i,(x,y,z) in enumerate(throws):
            ax=np.abs(v[:,0]-x)
            mask=(np.abs(ax-14.4)<4.71) if web else (ax<9.71)
            assert mask.any()
            # Retain the main journals. Move the big-end centres exactly.
            axis=np.array([y,z])/38.2
            u=v[mask,1:]@axis
            weight=np.clip(u/38.2,0.,1.) if web else np.ones_like(u)
            v[mask,1:]+=1.8*weight[:,None]*axis
    throws=[]
    for i in range(1,7):
        path=engine+'rod'+str(i)
        src=G.Xformable(stage.GetPrimAtPath(path))
        origin=np.array(src.GetLocalTransformation(0).ExtractTranslation())*1000
        assert abs(np.linalg.norm(origin[1:])-38.2)<.001
        throws.append(origin)
        x,y,z=origin
        arm=stage.GetPrimAtPath(path).GetAttribute('xformOp:transform')
        pin=stage.GetPrimAtPath(engine+'piston'+str(i)).GetAttribute('xformOp:transform')
        side=np.sign(pin.Get(0).ExtractTranslation()[1])
        pm=Gf.Matrix4d(pin.Get(0))
        for frame in range(241):
            theta=math.atan2(z,y)+math.radians(frame*3.)
            a,b=40*math.cos(theta),40*math.sin(theta)
            py=a+side*math.sqrt(127**2-b*b)
            m=Gf.Matrix4d(1).SetRotate(Gf.Rotation(Gf.Vec3d.XAxis(),math.degrees(math.atan2(-b,py-a))))
            m.SetTranslateOnly(Gf.Vec3d(x,a,b)*.001)
            pm.SetTranslateOnly(Gf.Vec3d(x,py,0.)*.001)
            for attr,t in ((arm,m),(pin,pm)):
                attr.Set(t,frame*2.5)
                if not frame:attr.Set(t)
        modify('piston%d/Crown'%i,piston)
        modify('piston%d/Rings'%i,piston)
        modify('liner%d/Cutaway'%i,sleeve)
        finish(stage,stage.GetPrimAtPath(path+'/Beam'),'TitaniumRod','b7b3ad')
    modify('crank0/Steel',lambda v:crank(v,False))
    modify('crank0/Web',lambda v:crank(v,True))
    # Reference shoulder, starter band and clutch face stay fixed. The web and
    # damper outlines only illustrate the proposed kinematic architecture.
    for name in ['Flywheel0/PrimaryMass','Flywheel0/SecondaryMass','Clutch0/ClutchHub']:
        stage.GetPrimAtPath(engine+name).SetActive(False)
    def part(path,m,col):
        p=geometry(stage,engine+path,m)
        p.SetDocumentation('Visual massing only. Attachment geometry, inertia, capacity and balance unverified.')
        finish(stage,p,path.split('/')[-1],col,.62)
    part('Flywheel0/SingleMass',revolve([(32,196),(56,196),(56,225),(121,225),(121,220),(148,220),(148,230),(135,235),(135,255),(78,255),(78,241),(51,234),(32,234),(32,196)]),'777e85')
    part('Clutch0/SprungHub',revolve([(14,242),(30,242),(30,255),(72,255),(72,263),(30,263),(30,279),(14,279),(14,242)]),'697784')
    coils=[]
    for j in range(6):
        a=j*math.pi/3
        t=np.linspace(0,10*math.pi,50)
        u=52+6*np.sin(t); w=np.linspace(-14,14,len(t))
        pts=np.stack([259+6*np.cos(t),u*math.cos(a)-w*math.sin(a),u*math.sin(a)+w*math.cos(a)],axis=1)
        coils.extend(tm.creation.cylinder(1.35,segment=[p,q],sections=7) for p,q in zip(pts,pts[1:]))
    part('Clutch0/DamperSpringStudy',tm.util.concatenate(coils),'b79154')

def check(stage,stroke):
    worst=0
    records=[]
    for i in range(1,7):
        def pose(name):return G.Xformable(stage.GetPrimAtPath('/Turbo/Engine/'+name+str(i)))
        rod=pose('rod'); pin=pose('piston')
        times=rod.GetTimeSamples()
        assert times==pin.GetTimeSamples()==list(np.arange(241)*2.5)
        pos=[]
        for t in times:
            wrist=pin.GetLocalTransformation(t).ExtractTranslation()
            big=rod.GetLocalTransformation(t)
            err=(big.Transform(Gf.Vec3d(0.,.127,0.))-wrist).GetLength()*1000
            worst=max(worst,err)
            pos.append(abs(wrist[1]*1000))
            assert abs(math.hypot(*list(big.ExtractTranslation())[1:])*2000-stroke)<.001
        assert abs(np.ptp(pos)-stroke)<.001
        records.append([i,min(pos),max(pos),np.ptp(pos),worst])
    assert worst<.001
    return records
if __name__=='__main__':
    s=Usd.Stage.Open('../993-turbo-winter-20270101/Base.usdc')
    s.GetSessionLayer().timeCodesPerSecond=30
    s.SetEditTarget(s.GetSessionLayer())
    print(check(s,76.4)[0])
    install(s)
    print(check(s,80)[0])
