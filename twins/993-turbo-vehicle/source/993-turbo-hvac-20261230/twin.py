"""Reversible layer over the immutable whole-car stage. No rigid bodies or joints."""
from routes import revised, guide, HERE, car, scan, np, tm, Usd, G
from pxr import UsdPhysics, UsdShade, Vt, Gf, Sdf
import json, shutil

COLOURS={'Cassette':'236691','Compressor':'236691','Mk3':'138179','Boreal':'138179',
         'Flash':'99561c','QuadPass':'c34d29','Cierzo360':'c34d29','Horizontal':'bb3448',
         'Vertical':'bb3448','Battery':'635888','Converter':'805587','LampGuide':'f6ba45'}
TITLE={'Cassette':'Compressor and battery','Mk3':'Scuttle blower','QuadPass':'Outside coil',
       'Flash':'Flash tank','Boreal':'BOREAL','Compressor':'Compressor','Horizontal':'E-DUO',
       'Vertical':'E-DUO upright','Converter':'14 to 48 V','Battery':'Battery','Cierzo360':'Cierzo 360'}
ROOT='/Turbo/FrunkStudy'
def assemblies():
    layouts=revised()
    for r in scan.read(HERE/'layout.csv'):
        if r['system'] in ('E_Duo','E_Duo_V'):
            layouts.setdefault(r['system'],{})[r['part']]=[float(r[n]) for n in ('x','y','z','dx','dy','dz')]
    return layouts

def addmesh(stage,key,shape):
    rgb=tuple((v/255)**2.2 for v in bytes.fromhex(COLOURS[key]))
    g=G.Mesh.Define(stage,ROOT+'/'+key)
    p=np.asarray(shape.vertices*.001,dtype='f')
    g.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(p))
    g.CreateExtentAttr([Gf.Vec3f(*map(float,v)) for v in (p.min(0),p.max(0))])
    g.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(shape.faces),3,dtype='i')))
    g.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(np.asarray(shape.faces,dtype='i').ravel()))
    g.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(np.asarray(shape.face_normals,dtype='f')))
    g.SetNormalsInterpolation('uniform')
    g.CreateSubdivisionSchemeAttr('none')
    g.CreateDisplayColorAttr([Gf.Vec3f(*rgb)])
    mat=UsdShade.Material.Define(stage,ROOT+'/Looks/'+key)
    sh=UsdShade.Shader.Define(stage,mat.GetPath().AppendChild('Preview'))
    sh.CreateIdAttr('UsdPreviewSurface')
    sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*rgb))
    sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.48)
    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
    UsdShade.MaterialBindingAPI.Apply(g.GetPrim()).Bind(mat)
    return g.GetPrim()

def draw(stage,mode,parts):
    prim=G.Xform.Define(stage,ROOT).GetPrim()
    prim.SetDocumentation('Envelope study in the donor comparison frame. No mounting datums or measured 993 frunk. Original heating and after-run cooling retained.')
    prim.CreateAttribute('study:verifiedFit',Sdf.ValueTypeNames.Bool).Set(False)
    prim.CreateAttribute('study:system',Sdf.ValueTypeNames.String).Set(mode)
    istrial=mode in ('GTS','Split')
    prim.CreateAttribute('study:decision',Sdf.ValueTypeNames.String).Set({'GTS':'preferred trial only','Split':'comparison only'}.get(mode,'rejected layout'))
    data=json.loads((HERE/'performance.json').read_text())['E_Duo' if mode=='E_Duo_V' else mode]
    for label,readings in data.items():
        for field,value in readings.items():
            prim.CreateAttribute('scenario:'+label+':'+field,Sdf.ValueTypeNames.Double).Set(float(value))
    prim.CreateAttribute('scenario:assumptions',Sdf.ValueTypeNames.String).Set('At 14 V with 35 A other loads. GTS pump peak plus assumed 20 A auxiliaries, COP 2.4. Siroco 90% DC conversion. Conditional model only.')
    for key,box in parts.items():
        b=np.asarray(box)
        p=addmesh(stage,key,tm.creation.box(b[3:]).apply_translation(b[:3]+b[3:]/2))
        method='drawing envelope' if key in ('Cierzo360','Boreal','Horizontal','Vertical') else ('earlier condenser analogy' if key=='QuadPass' else 'assumed space reservation')
        p.SetDocumentation(TITLE[key]+' / '+method+'. Placement estimated. No fit approval.')
        p.CreateAttribute('study:sizeMM',Sdf.ValueTypeNames.Double3).Set(Gf.Vec3d(*map(float,b[3:])))
    if istrial:
        # Local keep-outs, with no implied intake, exhaust or through-flow.
        for row in scan.read(HERE/'air_boxes.csv'):
            if row['system']!=mode or not row['part'].endswith('25_inset25'):continue
            b=np.array([float(row[k]) for k in ('x','y','z','dx','dy','dz')])
            p=G.Cube.Define(stage,ROOT+'/AirTrial/'+row['part'])
            p.CreateSizeAttr(1.)
            p.AddTranslateOp().Set(Gf.Vec3d(*((b[:3]+b[3:]/2)*.001)))
            p.AddScaleOp().Set(Gf.Vec3f(*map(float,b[3:]*.001)))
            p.CreatePurposeAttr('guide')
            p.CreateDisplayColorAttr([(.17,.55,.82)])
            p.CreateDisplayOpacityAttr([.33])
            p.GetPrim().SetDocumentation('25 mm air space trial, inset 25 mm on each edge. No port or verified flow.')
        # The earlier guide remains in the unmodified layer and factory variant.
        G.Imageable(stage.GetPrimAtPath('/Turbo/Loom/LeftLamps')).CreateVisibilityAttr().Set('invisible')
        path=guide()[1]
        segments=[tm.creation.cylinder(6.5,segment=[a,b],sections=16) for a,b in zip(path,path[1:])]
        segments.extend(tm.creation.icosphere(subdivisions=2,radius=6.5).apply_translation(pt) for pt in path)
        p=addmesh(stage,'LampGuide',tm.util.concatenate(segments))
        p.SetDocumentation('13 mm lighting and washer corridor, unchanged endpoints. No supplied harness length or bend specification.')
        p.CreateAttribute('study:pathMM',Sdf.ValueTypeNames.Double3Array).Set(Vt.Vec3dArray.FromNumpy(path))

def export():
    base=HERE/'Base.usdc'
    if not base.exists():shutil.copyfile(car,base)
    assert scan.sha(base)==scan.sha(car)
    s=Usd.Stage.CreateInMemory()
    root=G.Xform.Define(s,'/Turbo').GetPrim()
    root.GetReferences().AddReference(str(base),'/Turbo')
    s.SetDefaultPrim(root)
    G.SetStageMetersPerUnit(s,1.)
    G.SetStageUpAxis(s,G.Tokens.z)
    UsdPhysics.SetStageKilogramsPerUnit(s,1.)
    s.SetStartTimeCode(0)
    s.SetEndTimeCode(600)
    s.SetTimeCodesPerSecond(30)
    s.SetFramesPerSecond(30)
    s.GetRootLayer().documentation='993 Turbo • estimated HVAC package study • original heater retained'
    hvac=root.GetVariantSets().AddVariantSet('frunkHVAC')
    hvac.AddVariant('Factory')
    for mode,parts in assemblies().items():
        hvac.AddVariant(mode)
        hvac.SetVariantSelection(mode)
        with hvac.GetVariantEditContext():draw(s,mode,parts)
    hvac.SetVariantSelection('GTS')
    view=root.GetVariantSets().AddVariantSet('view')
    view.AddVariant('WholeCar')
    view.AddVariant('Inspection')
    view.SetVariantSelection('Inspection')
    with view.GetVariantEditContext():
        for name in ('Exterior','Trim','Liner'):
            # These legacy groups are untyped. Author on the imageable leaves.
            for child in Usd.PrimRange(s.GetPrimAtPath('/Turbo/'+name)):
                if child.IsA(G.Mesh):G.Imageable(child).CreateVisibilityAttr().Set('invisible')
    # A focus camera for stage viewers. Its space is independent of the replay.
    c=G.Camera.Define(s,'/Turbo/FrunkCamera')
    c.MakeMatrixXform().Set(Gf.Matrix4d().SetLookAt(Gf.Vec3d(1.35,-.7,2.25),Gf.Vec3d(.10,0,.435),Gf.Vec3d(-1,0,0)).GetInverse())
    c.CreateClippingRangeAttr(Gf.Vec2f(.01,12))
    c.CreateFocalLengthAttr(29.)
    view.SetVariantSelection('WholeCar')
    text=s.GetRootLayer().ExportToString().replace(str(base),'./Base.usdc')
    (HERE/'Vehicle.usda').write_text(text)
    stage=Usd.Stage.Open(str(HERE/'Vehicle.usda'))
    assert stage.GetPrimAtPath('/Turbo/Engine/Heating0')
    with Sdf.ZipFileWriter.CreateNew(str(HERE/'Vehicle.usdz')) as z:
        for name in ('Vehicle.usda','Base.usdc'):z.AddFile(str(HERE/name),name)
    stage.GetDefaultPrim().GetVariantSet('view').SetVariantSelection('Inspection')
    stage.Flatten(addSourceFileComment=False).Export(str(HERE/'Frunk.usdc'))
    with Sdf.ZipFileWriter.CreateNew(str(HERE/'Frunk.usdz')) as z:
        z.AddFile(str(HERE/'Frunk.usdc'),'Frunk.usdc')
    print('Archive and inspection view written')
if __name__=='__main__': export()
