"""Compose the immutable 993 replay, a metric export and a separate inspection layer."""
from basis import here, study, rows, save
import json, math, os
import numpy as np
import trimesh
from pxr import Usd, UsdGeom as G, UsdShade, UsdPhysics as Ph, Sdf, Vt, Gf
os.chdir(here)
evidence=json.loads((here/'evidence.json').read_text())
pose=np.array(evidence['engine_study_translation_mm'])
vis=json.loads((here/'visual_parameters.json').read_text())
def setup(stage,root,scale):
    stage.SetDefaultPrim(G.Xform.Define(stage,root).GetPrim())
    G.SetStageMetersPerUnit(stage,scale)
    G.SetStageUpAxis(stage,G.Tokens.z)
    Ph.SetStageKilogramsPerUnit(stage,1.0)
    stage.GetRootLayer().documentation='993 Turbo packaging study. No verified vehicle fit or validated load path.'
def note(p,k,s):
    p.CreateAttribute('study:'+k,Sdf.ValueTypeNames.String,custom=True).Set(s)
def tag(p,tag):
    p.CreateAttribute('study:'+tag,Sdf.ValueTypeNames.Bool,custom=True).Set(False)
def target(p,k,paths):
    p.CreateRelationship('study:'+k,custom=True).SetTargets([Sdf.Path(a)for a in paths])
def make_material(stage,path,rgb,metal,rough):
    m=UsdShade.Material.Define(stage,path)
    sh=UsdShade.Shader.Define(stage,path+'/Surface')
    sh.CreateIdAttr('UsdPreviewSurface')
    for k,v in [('metallic',metal),('roughness',rough)]:
        sh.CreateInput(k,Sdf.ValueTypeNames.Float).Set(v)
    sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*rgb))
    m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
    return m
palette={'zinc':((.53,.35,.125),.65,.36),'steel':((.31,.32,.30),.6,.42),
         'cast':((.46,.48,.51),.65,.4),'rubber':((.028,.033,.038),0.,.7),
         'bright':((.60,.65,.70),.8,.26),'bolt':((.22,.235,.25),.7,.3)}
parts={'Carrier17':'99311502153','Bracket18':'99311510352','Mount21_L':'99337504905','Mount21_R':'99337504905'}
def cad_stage():
    s=Usd.Stage.CreateInMemory()
    base='/SupportStudy'
    setup(s,base,.001)
    mats={k:make_material(s,base+'/Looks/'+k,*v)for k,v in palette.items()}
    tag(s.GetDefaultPrim(),'verifiedFit')
    note(s.GetDefaultPrim(),'basis','Display reconstruction from PET identities, photo features and explicitly conjectural geometry.')
    buf=np.load('surfaces.npz')
    for item in rows(here/'solids.csv'):
        group,name,mat=item['group'],item['name'],item['material_code']
        key=group+'__'+name
        folder=G.Xform.Define(s,base+'/'+group).GetPrim()
        if group in parts:note(folder,'referenceNumber',parts[group])
        tag(folder,'measured')
        raw=trimesh.Trimesh(buf[key+'_p'],buf[key+'_t'],process=True)
        raw.remove_unreferenced_vertices()
        assert raw.is_volume and raw.is_winding_consistent, key
        m=G.Mesh.Define(s,base+'/'+group+'/'+name)
        p=m.GetPrim()
        m.CreateSubdivisionSchemeAttr('none')
        m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(np.asarray(raw.vertices,dtype='f')))
        m.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(raw.faces.astype('i').reshape(-1)))
        m.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(raw.faces),3,dtype='i')))
        # Preserve the analytic face boundaries whilst smoothing only shallow adjacent angles.
        corners=np.repeat(raw.face_normals[:,None,:],3,axis=1)
        vertex=raw.vertex_normals[raw.faces]
        smooth=(vertex*corners).sum(axis=-1)>math.cos(math.radians(24))
        corners[smooth]=vertex[smooth]
        m.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(corners.reshape(-1,3).astype('f')))
        m.SetNormalsInterpolation('faceVarying')
        m.CreateExtentAttr(Vt.Vec3fArray.FromNumpy(raw.bounds.astype('f')))
        m.CreateDisplayColorAttr([Gf.Vec3f(*palette[mat][0])])
        UsdShade.MaterialBindingAPI.Apply(p).Bind(mats[mat])
        if name.startswith('M8x40'):note(p,'referenceNumber','90037805509')
        if name.startswith('LowerNut'):note(p,'referenceNumber','99908421509')
        if name.startswith('M10x20'):note(p,'alternatives','90007504002 or 90007551701')
        if name.startswith('AccessoryPin'):note(p,'identity','Unassigned visible feature only')
    assert s.GetRootLayer().Export(str(here/'SupportStudy.usdc'))
def compose():
    s=Usd.Stage.CreateInMemory()
    src=Sdf.Layer.FindOrOpen(str(study/'Vehicle.usdc'))
    s.GetRootLayer().subLayerPaths=[src.identifier]
    setup(s,'/Turbo',.001)
    s.SetStartTimeCode(0)
    s.SetEndTimeCode(600)
    s.SetTimeCodesPerSecond(30)
    s.SetFramesPerSecond(30)
    root=s.GetDefaultPrim()
    tag(root,'physicalAcceptance')
    note(root,'configuration','MY97 reference. Optional non-production window intake retained. Study only.')
    engine='/Turbo/Engine'
    assert s.GetPrimAtPath(engine+'/Carrier0').IsValid()
    s.OverridePrim(engine+'/Carrier0').SetActive(False)
    group=engine+'/SupportStudy'
    p=G.Xform.Define(s,group).GetPrim()
    p.GetReferences().AddReference(str(here/'SupportStudy.usdc'))
    assert s.GetPrimAtPath(group+'/Carrier17/FoldedCrossmember')
    assert np.allclose(G.Xformable(s.GetPrimAtPath(engine)).ComputeLocalToWorldTransform(0).ExtractTranslation(),pose)
    for code,rec in evidence['current_study_points'].items():
        ref=G.Xform.Define(s,'/Turbo/BodyDatums/'+code)
        xyz=Gf.Vec3d(*[float(rec[k+'_mm']) for k in 'xyz'])
        ref.AddTranslateOp().Set(xyz)
        note(ref.GetPrim(),'meaning','Estimated body reference. No measured bore axis or seat.')
        tag(ref.GetPrim(),'verified')
    pairs={'bracket_to_engine':([group+'/Bracket18'],[engine+'/CaseL0',engine+'/CaseR0']),
           'bracket_to_carrier':([group+'/Bracket18'],[group+'/Carrier17'])}
    for side,word in [('L','left'),('R','right')]:
        pairs['carrier_to_'+word+'_mount']=([group+'/Carrier17'],[group+'/Mount21_'+side+'/StudAndFoot'])
        pairs[word+'_mount_to_body']=([group+'/Mount21_'+side+'/CupFlange'],['/Turbo/BodyDatums/'+k+side for k in ('P16','P22')])
    for k,item in evidence['interfaces'].items():
        rec=s.DefinePrim('/Turbo/Interfaces/'+k,'Scope')
        tag(rec,'verifiedFit')
        note(rec,'evidence',item['reference'])
        note(rec,'sites',str(item['attachment_sites']) if item['attachment_sites'] is not None else 'unknown')
        for prop,paths in zip(['sideA','sideB'],pairs[k]):target(rec,prop,paths)
    # Use relative references in the editable mm scene. No input edits.
    content=s.GetRootLayer().ExportToString().replace(str(study/'Vehicle.usdc'),'../'+study.name+'/Vehicle.usdc').replace(str(here/'SupportStudy.usdc'),'./SupportStudy.usdc')
    (here/'Assembly.usda').write_text(content)
    saved=Usd.Stage.Open(str(here/'Assembly.usda'))
    assert saved.GetPrimAtPath(group+'/Carrier17/FoldedCrossmember')
    return saved
def metric(s):
    layer=s.Flatten(addSourceFileComment=False)
    m=Usd.Stage.Open(layer)
    G.SetStageMetersPerUnit(m,1.)
    for p in m.Traverse():
        for a in p.GetAttributes():
            n=a.GetName()
            if not a.HasAuthoredValueOpinion():continue
            if n not in ('points','extent','xformOp:transform','height','radius') and not n.startswith('xformOp:translate'):continue
            times=[Usd.TimeCode.Default()]+[Usd.TimeCode(t) for t in a.GetTimeSamples()]
            for t in times:
                value=a.Get(t)
                if value is None:continue
                if n=='xformOp:transform':value.SetTranslateOnly(value.ExtractTranslation()*.001)
                elif n in ('points','extent'):value=Vt.Vec3fArray.FromNumpy(np.array(value,dtype='f')*np.float32(.001))
                else:value=value*.001
                a.Set(value,t)
    assert layer.Export(str(here/'EngineInBody.usdc'))
    return m
def package(name):
    with Sdf.ZipFileWriter.CreateNew(str(here/(name+'.usdz'))) as z:
        z.AddFile(str(here/(name+'.usdc')),name+'.usdc')

def inspection(source):
    s=Usd.Stage.CreateInMemory()
    s.GetRootLayer().subLayerPaths=[str(here/'EngineInBody.usdc')]
    setup(s,'/Turbo',1.)
    s.SetStartTimeCode(0)
    s.SetEndTimeCode(240)
    s.SetTimeCodesPerSecond(60)
    s.SetFramesPerSecond(60)
    # Freeze authored replay transforms at the initial frame in this view only.
    for p in source.Traverse():
        for a in p.GetAttributes():
            if a.GetNumTimeSamples():
                assert a.GetName().startswith(('xformOp:','proxy:')),a.GetPath()
                s.GetAttributeAtPath(a.GetPath()).Set(a.Get(0))
    scene=Ph.Scene.Define(s,'/Turbo/PhysicsScene')
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0,0,-1))
    scene.CreateGravityMagnitudeAttr(9.81)
    engine=s.GetPrimAtPath('/Turbo/Engine')
    rb=Ph.RigidBodyAPI.Apply(engine)
    rb.CreateRigidBodyEnabledAttr(True)
    rb.CreateKinematicEnabledAttr(True)
    note(engine,'mode','Kinematic inspection of assembled reference pose only. No mount forces, motion law or certified collisions.')
    for label,center,size in [
         ('Case',(0,0,-28),(326,216,224)),
         ('LeftBank',(15,255,-10),(346,260,176)),
         ('RightBank',(-15,-255,-10),(346,260,176))]:
        c=G.Cube.Define(s,'/Turbo/Engine/InspectionVolumes/'+label)
        c.CreatePurposeAttr(G.Tokens.guide)
        c.CreateVisibilityAttr(G.Tokens.invisible)
        c.CreateSizeAttr(1.)
        c.CreateExtentAttr([Gf.Vec3f(-.5),Gf.Vec3f(.5)])
        c.AddTranslateOp().Set(Gf.Vec3d(*[v*.001 for v in center]))
        c.AddScaleOp().Set(Gf.Vec3f(*[v*.001 for v in size]))
        Ph.CollisionAPI.Apply(c.GetPrim()).CreateCollisionEnabledAttr(True)
        note(c.GetPrim(),'scope','Simplified interior volume for kinematic queries only. Not the engine envelope.')
    for name in ['bracket_to_carrier','bracket_to_engine']:
        assert s.GetPrimAtPath('/Turbo/Interfaces/'+name)
    # Inspection visibility is authored in a separate layer. No articulation or
    # dynamic joint can be inferred from an unmeasured set of support seats.
    text=s.GetRootLayer().ExportToString().replace(str(here/'EngineInBody.usdc'),'./EngineInBody.usdc')
    (here/'IsaacInspection.usda').write_text(text)

def cutaway():
    stage=Usd.Stage.CreateInMemory()
    stage.GetRootLayer().subLayerPaths=[str(here/'EngineInBody.usdc')]
    setup(stage,'/Turbo',1.)
    stage.SetStartTimeCode(0);stage.SetEndTimeCode(600);stage.SetTimeCodesPerSecond(30)
    stage.SetFramesPerSecond(30)
    for g in ['Exterior','Trim','Liner','Intake','Chassis','Cabin','Engine/Tin0/EndPanels']:
        p=stage.GetPrimAtPath('/Turbo/'+g)
        assert p
        # Typeless folders otherwise pass straight through ComputeVisibility.
        if not p.GetTypeName():
            G.Scope.Define(stage,p.GetPath())
        assert p.IsA(G.Imageable)
        G.Imageable(p).CreateVisibilityAttr('invisible')
    (here/'Cutaway.usda').write_text(stage.GetRootLayer().ExportToString().replace(str(here/'EngineInBody.usdc'),'./EngineInBody.usdc'))
if __name__=='__main__':
    cad_stage()
    package('SupportStudy')
    src=compose()
    si=metric(src)
    package('EngineInBody')
    inspection(si)
    cutaway()
    print('SupportStudy, Assembly, EngineInBody, Cutaway and IsaacInspection written')
