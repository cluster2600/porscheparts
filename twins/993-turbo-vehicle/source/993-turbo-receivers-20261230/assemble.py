"""Keep rejected case trials outside the assembled body, including all replay layers."""
from meshdata import *
from check_mesh import additions
from pxr import Sdf, Vt, Gf, UsdShade, UsdPhysics
import shutil
import trimesh

def geometry(g,m):
    points=np.asarray(m.vertices*.001,dtype='f')
    g.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(points))
    g.CreateExtentAttr(Vt.Vec3fArray.FromNumpy(np.asarray([points.min(0),points.max(0)],dtype='f')))
    g.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(np.asarray(m.faces,dtype='i').ravel()))
    g.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(m.faces),3,dtype='i')))
    g.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(np.asarray(m.face_normals,dtype='f')))
    g.SetNormalsInterpolation('uniform')
    g.CreateSubdivisionSchemeAttr('none')

def section(s):
    # Remove only the bottom of the decorative shadow screen behind the deck rim.
    g=G.Mesh.Get(s,'/Turbo/Liner/SectionLip')
    split=trimesh.Trimesh(np.array(g.GetPointsAttr().Get(),float)*1000,
        np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)).split(only_watertight=False)
    seal,screen=sorted(split,key=lambda x:-len(x.faces))
    plane=origin+[0,0,156]
    assert seal.bounds[0,2]>plane[2] and screen.bounds[0,2]<plane[2]
    strip=screen.slice_plane(plane,[0,0,1])
    assert len(strip.faces)>0 and strip.area<screen.area
    m=trimesh.util.concatenate([seal,strip])
    geometry(g,m)
    g.GetNormalsAttr().Set(Vt.Vec3fArray.FromNumpy(np.asarray(m.vertex_normals,dtype='f')))
    g.SetNormalsInterpolation('vertex')

def set_group(s,path,title):
    g=G.Xform.Define(s,path)
    p=g.GetPrim()
    p.CreateAttribute('study:verifiedFit',Sdf.ValueTypeNames.Bool).Set(False)
    p.CreateAttribute('study:basis',Sdf.ValueTypeNames.String).Set(title)
    return g

def material(s,name,color):
    mat=UsdShade.Material.Define(s,name)
    sh=UsdShade.Shader.Define(s,name+'/Shader')
    sh.CreateIdAttr('UsdPreviewSurface')
    sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.36)
    sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(.46)
    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
    return mat

def populate(s,path,data):
    for key,m in data.items():
        rgb=(.83,.145,.049) if key.startswith('Probe') else ((.77,.44,.115) if key.startswith('Boss') else (.085,.31,.37))
        g=G.Mesh.Define(s,path+'/'+key)
        geometry(g,m)
        g.CreateDisplayColorAttr([Gf.Vec3f(*rgb)])
        UsdShade.MaterialBindingAPI.Apply(g.GetPrim()).Bind(material(s,path+'/Looks/'+key,rgb))

if __name__=='__main__':
    model=additions()
    shelf={n:m for n,m in model.items() if n.startswith(('Rear','Corner','Side'))}
    tests={n:m for n,m in model.items() if n not in shelf}
    assert len(shelf)==5 and len(tests)==8
    job=here/(here/'active.txt').read_text().strip()
    r=json.loads((job/'receipt.json').read_text())
    assert r['sha256']['shelves.py']==digest(here/'shelves.py')
    assert r['sha256']['model.step']==digest(job/'model.step')
    shutil.copyfile(job/'model.step',here/'RearStructure.step')
    shutil.copyfile(job/'receipt.json',here/'NOCA.json')
    stage=Usd.Stage.Open(source.as_posix())
    s=Usd.Stage.Open(stage.Flatten(addSourceFileComment=False))
    section(s)
    root='/Turbo/RearStructure'
    g=set_group(s,root,'993 family rear crossmember 99350107901 study. Assumed body pose. Dimensions remain unmeasured.')
    # Bind to the body origin. Do not inherit the kinematic engine transform.
    g.AddTranslateOp().Set(Gf.Vec3d(*(origin*.001)))
    populate(s,root,shelf)
    for label,word in [('L','left'),('R','right')]:
        p=s.GetPrimAtPath('/Turbo/Interfaces/'+word+'_mount_to_body')
        p.CreateRelationship('study:illustrativeSeat').SetTargets([root+'/CornerShelf_'+label])
        assert p.GetAttribute('study:verifiedFit').Get() is False
    assert s.GetRootLayer().Export(str(here/'EngineInBody.usdc'))
    with Sdf.ZipFileWriter.CreateNew(str(here/'EngineInBody.usdz')) as z:
        z.AddFile(str(here/'EngineInBody.usdc'),'EngineInBody.usdc')
    for f in ['Cutaway.usda','IsaacInspection.usda','isaac_smoke.py','isaac_notes.md']:
        shutil.copyfile(old/f,here/f)
    trial=Usd.Stage.CreateInMemory()
    trial.GetRootLayer().subLayerPaths=[str(here/'EngineInBody.usdc')]
    trial.SetDefaultPrim(trial.GetPrimAtPath('/Turbo'))
    G.SetStageMetersPerUnit(trial,1.)
    G.SetStageUpAxis(trial,G.Tokens.z)
    UsdPhysics.SetStageKilogramsPerUnit(trial,1.)
    trial.SetStartTimeCode(0)
    trial.SetEndTimeCode(0)
    path='/Turbo/Engine/RejectedCaseTrial'
    set_group(trial,path,'Rejected projection gauges. Case faces assumed. Intersections and shortfall under study. No load transfer.')
    populate(trial,path,tests)
    # Isolate the shell, gauges and bracket to inspect the missing reach.
    for p in trial.Traverse():
        if p.IsA(G.Gprim) and not str(p.GetPath()).startswith((path,'/Turbo/Engine/CaseL0/','/Turbo/Engine/CaseR0/',support+'Bracket18/')):
            G.Imageable(p).CreateVisibilityAttr('invisible')
    trial.GetRootLayer().subLayerPaths=['./EngineInBody.usdc']
    assert trial.GetRootLayer().Export(str(here/'RejectedCaseTrial.usdc'))

    view=Usd.Stage.CreateInMemory()
    view.GetRootLayer().subLayerPaths=[str(here/'EngineInBody.usdc')]
    view.SetDefaultPrim(view.GetPrimAtPath('/Turbo'))
    G.SetStageMetersPerUnit(view,1.)
    G.SetStageUpAxis(view,G.Tokens.z)
    UsdPhysics.SetStageKilogramsPerUnit(view,1.)
    for p in view.Traverse():
        if p.IsA(G.Gprim) and not str(p.GetPath()).startswith((root+'/',support)):
            G.Imageable(p).CreateVisibilityAttr('invisible')
    view.GetRootLayer().subLayerPaths=['./EngineInBody.usdc']
    assert view.GetRootLayer().Export(str(here/'Mounts.usda'))
