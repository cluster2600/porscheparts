"""Assemble a private, unregistered packaging study in the front-axle frame."""
from pathlib import Path
from hashlib import sha256
from itertools import islice,product
import base64,csv,json,math,subprocess,zipfile
import numpy as np
import trimesh as tm
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt
import engine,replay,calibration,finish,rims,cabin
import tail as rear_trim
import bay,intake,quarter
from systems import box,cyl,tube
from details import write

base=Path('../993-turbo-20261226')
body=base/'body'
travel=Path('../993-turbo-damper-20261229')
estimate=Path('../993-turbo-estimates-20261229')

def rows(path):
    with open(path) as f:return list(csv.DictReader(f))

def checked(path):
    digest=sha256(path.read_bytes()).hexdigest()
    assert digest+'  '+path.name in (path.parent/'SHA256SUMS').read_text().splitlines(),path
    return path

def asvec(a):return Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(a,dtype='f4'))

def mesh(path,m,colour=None):
    obj=UsdGeom.Mesh.Define(stage,path)
    obj.CreateSubdivisionSchemeAttr().Set('none')
    obj.CreatePointsAttr().Set(asvec(m.vertices))
    obj.CreateNormalsAttr().Set(asvec(m.vertex_normals))
    obj.SetNormalsInterpolation('vertex')
    obj.CreateFaceVertexCountsAttr().Set(Vt.IntArray.FromNumpy(np.full(len(m.faces),3,np.int32)))
    obj.CreateFaceVertexIndicesAttr().Set(Vt.IntArray.FromNumpy(np.ascontiguousarray(m.faces.flatten(),dtype=np.int32)))
    obj.CreateExtentAttr().Set(asvec(m.bounds))
    if colour:obj.CreateDisplayColorAttr([Gf.Vec3f(*[(i/255.)**2.2 for i in bytes.fromhex(colour)])])
    else:obj.CreateDisplayColorPrimvar('vertex').Set(asvec((m.visual.vertex_colors[:,:3]/255.)**2.2))
    return obj.GetPrim()

def proxy(kind,name,colour,parts,note):
    p=mesh('/Turbo/'+kind+'/'+name,tm.util.concatenate(parts),colour)
    if kind in ('Intake','Liner'):UsdGeom.Mesh(p).CreateDoubleSidedAttr(True)
    p.SetDocumentation('Unmeasured illustration. '+note)

def reference(name,path,offset=1):
    xf=UsdGeom.Xform.Define(stage,'/Turbo/'+name)
    assert xf.GetPrim().GetReferences().AddReference(str(path.resolve()),Sdf.LayerOffset(0,offset))
    return xf

def location_shift(group,delta):
    prim=stage.GetPrimAtPath('/Turbo/Engine/'+group)
    assert prim and not UsdGeom.Xformable(prim).TransformMightBeTimeVarying()
    UsdGeom.Xformable(prim).AddTranslateOp(opSuffix='display').Set(Gf.Vec3d(*delta))

stage=Usd.Stage.CreateInMemory()
stage.SetDefaultPrim(UsdGeom.Xform.Define(stage,'/Turbo').GetPrim())
stage.SetStartTimeCode(0)
stage.SetEndTimeCode(600)
stage.SetTimeCodesPerSecond(30)
stage.SetFramesPerSecond(30)
UsdGeom.SetStageMetersPerUnit(stage,.001)
UsdGeom.SetStageUpAxis(stage,'Z')
stage.GetDefaultPrim().SetDocumentation('Swiss 1PF316 reference. Joint visual study only. One M64 cycle against a travel sweep, no real-time coupling or fitted registration.')
credit=json.loads(checked(body/'observations.json').read_text())
for name in ['body','mirrors']:
    source=tm.load(checked(body/(name+'-mm.ply')),process=False)
    if name=='body':shell=source
    obj=mesh('/Turbo/Exterior/'+name,finish.paint(source,name=='mirrors'))
    obj.SetDocumentation(credit['credit']+' Provisional photo surface with a synthetic finish. No interior boundaries.')
    obj.CreateAttribute('study:attribution',Sdf.ValueTypeNames.StringArray).Set([r['page'] for r in credit['source']])
finish.install(proxy,shell,body,checked)
reference('RunningGear',checked(travel/'993-Travel.usdc'))
rotating=rims.install(stage,mesh)
# Use a translation only. Do not scale the engine to close the discrepancy.
mounts=rows(checked(estimate/'estimated-mounts.csv'))
def pick(k):return np.array([[float(r[c+'_mm']) for c in 'xyz'] for r in mounts if r['point']==k])
p16=pick('P16')
core=np.array([[-370,361,82],[-370,-361,82]],float)
shift=np.mean(p16-core,axis=0)
assert np.allclose((core+shift-p16)[:,1],[-13,13])
reference('Engine',Path('M64.usdc'),2.5).AddTranslateOp().Set(Gf.Vec3d(*shift))
# The previous engine illustration folds remote devices into its local frame.
for key in ['DME0/DMEHarness','Cooling0/CoolingLines','Vents0/CaseToTank','Vents0/TankToIntake','Bypass0/BypassLines']:
    p=stage.GetPrimAtPath('/Turbo/Engine/'+key)
    assert p,key
    p.SetActive(False)
for key in ('Oil0/FrontCooler','Oil0/Radiator','Oil0/Fan'):
    location_shift(key,np.array([545,-580,349])-shift-[462,190,55])
for key in ('DME0/ControlUnit','DME0/ControlUnitLid','DME0/ControlUnitSocket'):
    location_shift(key,np.array([-1030,355,241])-shift-[386,414,219])
# Treat the rear tank, filters and pickups as local illustrations. No chassis
# connection is implied where a line stops at the edge of the engine view.
for key in ['Oil0/Tank','Oil0/Filters','Oil0/Pickup','Oil0/Thermostat','Oil0/OilHoseHolder','Return0/ReturnLines']:
    p=stage.GetPrimAtPath('/Turbo/Engine/'+key)
    assert p,key
    p.SetActive(False)
# Retain individual sender runs except the folded oil-level cable.
stage.GetPrimAtPath('/Turbo/Engine/Wiring0/Pickups').SetActive(False)
bundles=rows('bundles.csv')
stations=rows('bundle_stations.csv')
for b in bundles:
    if b['mesh']!='Pickups' or b['name']=='Oil level':continue
    line=[shift+[float(r[k+'_mm']) for k in 'xyz'] for r in stations if r['name']==b['name']]
    proxy('Electrics',b['name'].replace(' ',''),'52bbb3',tube(line,float(b['display_od_mm']),10),b['name'])
proxy('Fluid','Tank','879da1',[cyl((-1720,-682,236),(-1720,-682,516),143,32)],'Oil tank at rear right zone 12cK, conceptual volume only.')
oil_paths=[[(-1735,-677,244+i),(-1525,-720,212+i),(-517,-720,212+i),
         (-435,-553,222+i),(-330,-352,232+i),(313,-352,235+i),(450,-421,270+i),(522,-580,323+i)] for i in (0,22)]
proxy('Fluid','OilCoolerCorridor','bf894a',sum([tube(line,16) for line in oil_paths],[]),
      'Two schematic oil lines to right front zone 2dL. Neither union nor flexible transitions measured.')
# Preserve engine-side stations where the previous remote tank was folded in.
lines=rows('stations.csv')
def branch(name):
    return np.array([[float(r[k+'_mm']) for k in 'xyz'] for r in lines if r['name']==name])+shift
proxy('Fluid','Canister','566064',[cyl((-1832,693,308),(-1832,693,522),106,24)],
      'P0444 left rear wheel housing. Display size inspired by PET 201-20 clamp 106 x 25. Unknown body and port dimensions.')
vent_routes={
    'EvapF':(14,[branch('107-15/41')[0],(-2140,366,646),(-1880,515,593),(-1832,693,522)],'F to canister region. P0444 and PET 201-20.'),
    'CaseVent':(20,[*branch('104-01 case vent')[:24],(-2303,16,576),(-2228,-65,574),(-2070,-295,538),(-1790,-525,561),(-1750,-658,516)],'Crankcase to tank region. PET 104-01.'),
    'TankVent':(18,[(-1690,-651,516),(-1714,-523,582),(-1933,-319,635),(-2105,-175,608),*branch('104-01 tank vent')[54:]],'Tank towards 107-20/34. Port and hose identity provisional.')}
for key,(d,path,note) in vent_routes.items():
    proxy('Fluid',key,'4eb9ac',tube(path,d,12),note)
write('body_vents.csv',[dict(guide=k,display_od_mm=d,display_path_mm=json.dumps(np.asarray(p).round(6).tolist()),basis=note,
     measured_ports=None,cut_length_mm=None) for k,(d,p,note) in vent_routes.items()])
proxy('Fluid','FuelReference','657e88',[tm.creation.icosphere(subdivisions=2).apply_scale([234,346,123]).apply_translation([53,18,504])],
      'Tank location based on the front fuel sender and pump regions, no capacity inferred.')
status=json.loads(checked(travel/'motion.json').read_text())
front,rear=(np.array(a['static']['inner']) for a in status['axles'])
nose,tail=np.array(status['centre_endpoints'])
proxy('Powertrain','FrontDrive','8b9fa7',[cyl([0,-front[1],front[2]],front,142,28),cyl(nose,[0,0,front[2]],105)],
      'Front final drive and viscous unit enveloped together at estimated output planes.')
bell=shift+[302,0,0]
proxy('Powertrain','Gearcase','a1b1b3',[
    cyl([rear[0],-rear[1],rear[2]],rear,185,32),cyl(bell,shift+[344,0,0],306,36),
    cyl(shift+[344,0,0],[rear[0],0,shift[2]],193,32),
    cyl([rear[0],0,shift[2]],[-1730,0,328],224,32),
    cyl([-1730,0,328],tail,126,28)],'G64.51 external envelope between the release bearing and prop shaft, no surveyed casing or gear profiles.')
proxy('Chassis','SupportReferences','c3ae68',[tm.creation.icosphere(subdivisions=1,radius=16).apply_translation(
    [float(r[k+'_mm']) for k in 'xyz']) for r in mounts],'26 drawing and donor-derived references. Marker radii have no physical meaning.')
cabin.install(proxy)
rear_trim.install(proxy,shell)
bay.install(proxy,shell,shift)
quarter.install(proxy,shell)
inlets=intake.install(proxy)

# Point symbols within the indexed zone. Keep coincident connector families
# readable. Offset is a display convention, not a cavity coordinate.
plugs=rows('plug_grid.csv')
locations={
 'X1/1':(-395,-476,568),'X1/2':(-395,-515,568),
 'X3':(-2880,372,576),'X60':(-2880,405,576),
 'X4/1':(-940,320,246),'X4/2':(-940,353,246),'X4/3':(-940,386,246),
 'X11/1':(-516,624,532),'X11/2':(-516,658,532),'X12/1':(-516,-624,532),'X12/2':(-516,-658,532),
 'X20':(-434,-317,581),'X24':(-2918,-562,556),'X25':(-2918,-595,556),'X29':(-2918,-628,556),
 'X28':(-581,314,573),'X31':(-2532,-263,736),'X33':(-473,611,704),'X34':(-473,-611,704),
 'X37':(-1051,424,261),'X38':(-1051,-424,261),'X39':(-519,-562,691),
 'X65':(-846,780,700),'X66':(-846,-780,700),'X69':(-396,-317,581)}
assert set(locations)=={p['name'] for p in plugs}
def point(x):return tuple(locations[x]) if isinstance(x,str) else x
guides=[]
def corridor(key,points,note):
    # Each guide joins a service area to a loom corridor. It never connects
    # pins by geometric proximity. Pin continuity lives in the circuit register.
    path=[point(x) for x in points]
    proxy('Loom',key,'e5a14a',tube(path,13,10),note)
    guides.append(dict(guide=key,interfaces=' '.join(x for x in points if isinstance(x,str)),
        display_path_mm=json.dumps(path,separators=(',',':')),basis=note,verified_route=None,cut_length_mm=None))
frontbus=(-426,-372,543)
dash=(-537,38,514)
left=(-537,572,499)
right=(-537,-572,499)
bay=(-2870,392,544)
starboard=(-2870,-556,510)
corridor('Forward',[frontbus,(-280,-338,574),(104,-319,577),(492,-447,425),(653,-626,395)],'Forward electrical area and right lamp zone')
corridor('LeftLamps',[(-280,-338,574),(-292,282,582),(104,319,577),(492,447,425),(574,609,416)],'Front lighting and washer area')
corridor('Dash',[left,dash,frontbus,right],'Passenger compartment instrument panel corridor')
corridor('Footwell',[dash,(-591,107,345),(-777,240,258),(-940,280,245)],'Cabin to under-seat loom')
corridor('RearControls',[(-940,280,245),(-1390,240,246),(-1829,191,328),(-2180,244,536),(-2470,458,666),(-2720,485,615),bay],'Engine loom 173 path hypothesis between under-seat and engine bay areas')
corridor('RightSill',[right,(-623,-687,271),(-1500,-682,249),(-1812,-551,451),(-2321,-467,639),(-2498,-527,679),starboard],'Rear lighting and right engine compartment housing area')
corridor('StarterSupply',[(341,117,432),(-214,177,406),(-480,158,251),(-1432,130,240),(-1916,219,269),tuple(shift+[499,206,-132])],'Battery cable 22 to the starter feed boundary')
corridor('OilLevel',['X29',(-2536,-520,578),(-2020,-545,586),(-1720,-682,455)],'Tank sender region to rear right box')
corridor('RearLighting',['X25',(-3130,-617,464),(-3182,0,451),(-3130,617,464)],'Rear lighting service area')
corridor('Decklid',['X24',(-2770,-490,691),(-2720,-315,789)],'Lid service area')
corridor('EngineBoundary',[bay,(-2710,301,613),(-2440,237,693),(-2352,149,660),tuple(shift+[316,149,167])],'Combined body connector representation')
# Separate breakout legs at shared loom ends. These bends are schematic.
breakouts={'X1/2':(-358,-425,571),'X4/2':(-889,311,245),'X4/3':(-943,331,301),
           'X11/2':(-546,609,567),'X12/2':(-546,-609,567),
           'X25':(-2897,-602,530),'X29':(-2885,-591,479),'X39':(-557,-526,601)}
for plug in plugs:
    name=plug['name']
    endpoint=locations[name]
    proxy('Plugs',name.replace('/','_'),'64dbcc',[box(endpoint,(29,24,25))],name+' · '+plug['grid']+' · '+plug['system'])
    if name in ['X24','X25','X29']:anchor=starboard
    elif name in ['X3','X60']:anchor=bay
    elif name.startswith('X4/'):anchor=(-940,280,245)
    elif name in ['X11/1','X11/2','X33','X65']:anchor=left
    elif name in ['X12/1','X12/2','X34','X39','X66']:anchor=right
    elif name in ['X37','X38']:anchor=(-940,280,245) if name=='X37' else (-1061,-685,261)
    elif name=='X31':anchor=(-2321,-467,639)
    elif name=='X28':anchor=(-537,314,506.24719)
    else:anchor=frontbus
    corridor('Branch'+name.replace('/','_'),[name,breakouts[name],anchor] if name in breakouts else [name,anchor],plug['system']+' · '+plug['grid']+' · '+plug['reference'])
write('corridors.csv',guides)
write('connector_positions.csv',[dict(**r,**dict(zip(('display_x','display_y','display_z'),locations[r['name']])),measured_xyz=None) for r in plugs])

# USD viewers can read the synthetic colours even without our studio shader.
for group,rough,metal in [('Exterior',.24,.18),('Trim',.31,.08),('Cabin',.68,0.),('Bay',.49,.15),('Liner',.8,0.),('Intake',.32,.13)]:
    path='/Turbo/Finishes/'+group
    mat=UsdShade.Material.Define(stage,path)
    reader=UsdShade.Shader.Define(stage,path+'/Color')
    reader.CreateIdAttr('UsdPrimvarReader_float3')
    reader.CreateInput('varname',Sdf.ValueTypeNames.String).Set('displayColor')
    output=reader.CreateOutput('result',Sdf.ValueTypeNames.Float3)
    shader=UsdShade.Shader.Define(stage,path+'/Surface')
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).ConnectToSource(output)
    shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal)
    shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    for prim in stage.GetPrimAtPath('/Turbo/'+group).GetChildren():
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat)
glass=UsdShade.Material.Define(stage,'/Turbo/Finishes/QuarterGlass')
shader=UsdShade.Shader.Define(stage,'/Turbo/Finishes/QuarterGlass/Surface')
shader.CreateIdAttr('UsdPreviewSurface')
shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.045,.12,.13))
shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.15)
shader.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(.42)
glass.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
UsdShade.MaterialBindingAPI.Apply(stage.GetPrimAtPath('/Turbo/Intake/QuarterGlass')).Bind(glass)
# Flatten only the new assembly. Standalone USDZ contains no path dependencies.
layer=stage.Flatten(addSourceFileComment=False)
assert layer.Export('Vehicle.usdc')
subprocess.run(['usdzip','Vehicle.usdz','Vehicle.usdc'],check=True)
with zipfile.ZipFile('Vehicle.usdz') as z:
    assert z.namelist()==['Vehicle.usdc'] and z.read('Vehicle.usdc')==Path('Vehicle.usdc').read_bytes()
figures=dict(custom_intake=inlets,frame='mm from front axle ground, X forward Y left Z up',engine_translation_estimate_mm=shift.tolist(),
    engine_measured_transform=None,measured_clearance=None,mount_lateral_residual_mm=(core+shift-p16)[:,1].tolist(),
    crank_vs_rear_CV_axis_height_difference_mm=float(shift[2]-rear[2]),applied_scale=1.,
    mounts='mounts.csv',travel='travel.csv',drive='road.csv',circuits='circuits.csv',corridors='corridors.csv',
    body_vents='body_vents.csv',oil_lines_display_mm=oil_paths,wheel_screen='wheel_guides.csv',cross_screen='vehicle_pairs.csv',
    plugs='connector_positions.csv',body='Photo reconstruction',vehicle_id='1PF316 reference only')
write('mounts.csv',mounts)
print('Assembly',len(guides),'loom guides,',len(plugs),'plugs. Crank translation',shift)

# Sample the actual composed USD transforms, including every brake and CV.
stage=Usd.Stage.Open('Vehicle.usdz')
assert stage and stage.GetEndTimeCode()==600
frames=list(range(0,601,5))
checks=[UsdGeom.XformCache(t) for t in frames]
poses=[]
frame_index={}
def pack(v,dt):
    return base64.b64encode(np.asarray(v,dtype=dt).tobytes()).decode()

def addFrame(prim):
    key=str(prim.GetPath())
    if key in frame_index:return frame_index[key]
    mats=np.asarray([cache.GetLocalToWorldTransform(prim) for cache in checks])
    if np.allclose(mats,mats[0]):mats=mats[:1]
    # Gf uses row vectors. Renderers receive column-major WebGL storage.
    frame_index[key]=len(poses)
    poses.append(pack(mats,'<f4'))
    return frame_index[key]

data=json.loads(Path('index.html').read_text().split('const data=',1)[1].split(';\n',1)[0])
# A recorded cavity may belong to an alternative build. Never combine variants into a net.
circuits=rows('circuits.csv')
assert len(circuits)==sum(map(len,data['circuits'].values()))
coverage=[]
for p in plugs:
    name=p['name']
    for pin in range(1,int(p['contacts'])+1):
        traces=[r for r in circuits if any((r[side],r[side+'_pin'])==(name,str(pin)) for side in ['source','target'])]
        variants={r['variant'] for r in traces}
        state='untraced' if not variants else 'comparison' if all(v.startswith('Comparison') for v in variants) else 'reference'
        coverage.append(dict(plug=name,contact=pin,status=state,rows=len(traces),variants=' | '.join(sorted(variants)),
            sources=' | '.join(sorted({r['reference'] for r in traces})),installed_continuity=None))
assert [r['contact'] for r in coverage if r['plug']=='X60' and r['status']=='untraced']==[11,21]
assert all(not row['rows'] for row in coverage if row['plug']=='X4/3')
write('terminals.csv',coverage)
print('Displayed cavities by evidence', {s:sum(r['status']==s for r in coverage) for s in ['reference','comparison','untraced']})
figures['plug_evidence']='terminals.csv'
figures['finish']=dict(reference='Valder137, Porsche Museum 1997 car',body_xyz_preserved=True,material='illustrative',
    lights_photometric=None,wheel_rotation='Web viewer uses common rolling circumference. No slip or AWD torque split.',verified_fit=None)
colours={r['name']:r['color'] for r in data['objects']}
objects=[]
for p in stage.Traverse():
    name=p.GetName()
    tags=str(p.GetPath()).split('/')
    if not (p.IsA(UsdGeom.Mesh) or p.IsA(UsdGeom.Cylinder) or p.IsA(UsdGeom.Sphere)):continue
    kind=tags[2]
    transform=p if UsdGeom.Xformable(p).GetOrderedXformOps() else p.GetParent()
    key=addFrame(transform)
    rgb=None
    paint=None
    if p.IsA(UsdGeom.Mesh):
        sh=UsdGeom.Mesh(p)
        assert np.all(np.asarray(sh.GetFaceVertexCountsAttr().Get())==3)
        v=np.asarray(sh.GetPointsAttr().Get())
        f=np.asarray(sh.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
        n=np.asarray(sh.GetNormalsAttr().Get())
        if kind=='Exterior':
            paint=pack(np.rint(255*np.clip(np.asarray(sh.GetDisplayColorAttr().Get()),0,1)**(1/2.2)),'u1')
        elif kind=='Engine':
            rgb=colours[name]
            if tags[3] in ('Wiring0','IgnitionGear0','DME0','Sensors0'):kind='Electrics'
            if name in ('FrontCooler','Radiator','Fan'):kind='Fluid'
        elif kind!='RunningGear':
            rgb=('%02x'*3)%tuple(np.rint(255*np.asarray(sh.GetDisplayColorAttr().Get()[0])**(1/2.2)).astype(int))
    else:
        if p.IsA(UsdGeom.Cylinder):
            sh=UsdGeom.Cylinder(p)
            geom=tm.creation.cylinder(sh.GetRadiusAttr().Get(),sh.GetHeightAttr().Get(),sections=18)
        else:geom=tm.creation.icosphere(subdivisions=2,radius=UsdGeom.Sphere(p).GetRadiusAttr().Get())
        v,n,f=geom.vertices,geom.vertex_normals,geom.faces
    if kind=='RunningGear':
        rgb=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0].GetPrim().GetName()[1:]
        if name.startswith(('Tyre','Rim')):kind='Wheels'
        elif name.startswith(('Brake','Bearing')):kind='Brakes'
        elif 'Lip' in name:kind='Lips'
        elif name.endswith(('CV','Shaft')) or name=='Centre':kind='Powertrain'
    assert v.shape==n.shape and np.isfinite(v).all() and f.min()>=0 and f.max()<len(v)
    objects.append(dict(name=name,kind=kind,frame=key,spin=rotating.get(str(p.GetPath())),rgb=rgb or 'FFFFFF',
                        p=pack(v,'<f4'),n=pack(np.rint(n*127),'i1'),f=pack(f,'<u4'),paint=paint))

# Match the selected USD poses to the archived linkage sweep, without
# re-interpreting the animation time as elapsed road time.
corners={(r['corner'],int(r['travel_mm']),int(r['rack_mm'])):r for r in rows(checked(travel/'corners.csv'))}
def attr(k,t):return int(round(stage.GetPrimAtPath('/Turbo/RunningGear').GetAttribute('proxy:'+k+'Mm').Get(t)))
motion=[]
records=[]
for t in frames:
    rack,left,right=(attr(k,t) for k in ['rack','left','right'])
    metrics=[]
    for end in ('front','rear'):
        for side,z in [('L',left),('R',right)]:
            pose=corners[end+'_'+side,z,0 if end=='rear' else rack]
            records.append(dict(frame=t,**pose))
            # Directly compare the USD-transformed wheel centre with CSV.
            wheel=stage.GetPrimAtPath('/Turbo/RunningGear/'+end.title()+side)
            mat=UsdGeom.Xformable(wheel).ComputeLocalToWorldTransform(t)
            def centre(r):return Gf.Vec3d(*(float(r['hub_'+k+'_mm']) for k in 'xyz'))
            err=(mat.Transform(centre(corners[end+'_'+side,0,0]))-centre(pose)).GetLength()
            assert err<.001,(end,side,t,err)
            metrics.append([round(float(pose[k]),3) if pose[k] else None for k in ['camber_deg','toe_in_deg','steer_heading_deg','outer_cv_deg','plunge_mm','lip_mm','rim_suspension_mm','arm_spring_mm','compression_mm']])
    motion.append(dict(frame=t,rack=rack,left=left,right=right,corners=metrics))
write('travel.csv',records)
inputs=base/'gpu993/inputs.json'
assert sha256(inputs.read_bytes()).hexdigest()=='74c69294978fe83d111c7dc3a3b2eea61bec016bdaea2a67ced1af874c36f29d'
params=json.loads(inputs.read_text())
case=dict(zip(params['grid'],next(islice(product(*params['grid'].values()),params['nominal_index'],None))))
drive=[]
for point in replay._drive(params,case,engine.torque):
    torque=engine.torque(point.rpm) if point.gear else None
    drive.append(dict(**point._asdict(),torque_Nm=torque,brake_kW=torque*point.rpm*math.pi/30000 if torque is not None else None))
# Only integrate time under supported load. No combustion or cooling model for shifts.
loaded=[r for r in drive if r['gear']]
n=np.array([r['rpm'] for r in loaded])
assert len(loaded)==400 and n.min()>=1100 and n.max()<=6250
clock=np.cumsum([0]+[b['time_s']-a['time_s'] if a['gear']==b['gear'] else 0 for a,b in zip(loaded,loaded[1:])])
assert abs(clock[-1]+5*params['shift_s']-drive[-1]['time_s'])<1e-8
road_fields={}
for scenario in calibration.params['cases']:
    sweep=calibration.run(n,scenario)
    oil=calibration.oil_history(clock,n,sweep['oil_kW'],sweep['oil_rise_K'])
    assert np.allclose(sweep['brake_kW'],[r['brake_kW'] for r in loaded])
    # Check temporal resolution against two half-steps in each loaded interval.
    half=lambda x:np.interp(np.arange(2*len(x)-1)*.5,np.arange(len(x)),x)
    fine=calibration.oil_history(half(clock),half(n),half(sweep['oil_kW']),half(sweep['oil_rise_K']))
    err=max(abs(fine['reservoir_C'][::2]-oil['reservoir_C']))
    assert err<.2
    print('Loaded road replay',scenario,'final reservoir / return C',round(oil['reservoir_C'][-1],3),round(oil['return_C'][-1],3),'half-step error K',round(err,4))
    road_fields['reservoir_'+scenario+'_C']=oil['reservoir_C']
    if scenario=='central':
        for k in ['charge_C','k16_proxy_rpm','assumed_supply_L_min','boost_proxy_bar','fuel_kW','oil_kW']:
            road_fields[k]=sweep[k]
        road_fields['return_C']=oil['return_C']
        road_fields['oil_rejected_kW']=oil['rejected_kW']
i=0
for r in drive:
    v=r['speed_kmh']/3.6
    r['wheel_rpm']=v*60/case['circ_m']
    r['loaded_s']=clock[i if r['gear'] else i-1]
    for k,series in road_fields.items():
        r[k]=float(series[i]) if r['gear'] and np.isfinite(series[i]) else None
    weight=case['mass_kg']*params['gravity']
    traction=0.
    if r['gear']:
        ratio=params['gear_ratios_including_final'][r['gear']-1]
        assert np.isclose(r['wheel_rpm']*ratio,r['rpm'])
        force=r['torque_Nm']*math.tau*ratio*case['efficiency']/case['circ_m']
        assert np.isclose(force*v/1000,r['brake_kW']*case['efficiency'])
        traction=min(force,weight*case['mu'])
        i+=1
    r['wheel_thrust_N']=traction
    r['acceleration_m_s2']=(traction-weight*case['Crr']-.5*params['air_density_kg_m3']*case['CdA_m2']*v*v)/(case['mass_kg']*(1+case['rot_fraction']))
assert i==400 and all((r['acceleration_m_s2']>0)==bool(r['gear']) for r in drive)
write('road.csv',drive)
figures.update(road_inputs=case,gear_ratios=params['gear_ratios_including_final'],loaded_seconds=clock[-1],shift_duration_s=params['shift_s'],
               road_thermal='Conditional, integrated over supported loaded intervals only. No heat balance during shifts.')
figures.update(systems=json.loads(checked(body/'systems.json').read_text()),mass_kg=case['mass_kg'],
    source_credit=credit['credit'],pose_count=len(frames),mesh_count=len(objects),circuit_records=sum(len(x) for x in data['circuits'].values()))
register={r['id']:r for r in figures['systems']}
for key,work in {
    'body':'Exterior and mirrors reconstructed from museum photographs.',
    'suspension':'10,044 corner states evaluated. The front rim, rear arm and arch checks still show conflicts.',
    'steering':'A ±60 mm rack sweep is modelled. The two rack hoses remain in their local frame.',
    'brakes':'The running gear includes illustrative brakes. ABS connector variants remain separate.',
    'engine':'The bay includes a twin-core air guide and a DLS-style intake concept. The custom bridge has no verified M64/60 connection. One animated 720° cycle and three rpm studies are available in the engine viewer.',
    'mounts':'P16 midpoints place the engine. The displayed tabs differ by 13 mm per side.',
    'transmission':'The six-speed replay uses the estimated powertrain. The external gearcase is schematic.',
    'awd':'Wheel and CV motion use the estimated shaft centres. Permissible plunge remains unverified.',
    'oil':'The two cooler lines and two tank ventilation paths are provisional. The engine viewer retains a separate circuit illustration.',
    'fuel':'F reaches the estimated left rear canister region. Neither port nor vent line revision is verified.',
    'electrical':f"{figures['circuit_records']:,} records across the reference variants, {len(plugs)} plug markers and {len(guides)} estimated loom paths.",
    'interior':'Seating and dashboard volumes give context only.',
    'performance':f"{len(drive)} road samples in an independent nominal acceleration replay."
}.items():
    register[key]['known']+=' '+work
    register[key]['source']+=' · Integration details in README.md'
Path('vehicle.json').write_text(json.dumps(figures,indent=2,ensure_ascii=False)+'\n')
print('Browser',len(objects),'meshes,',len(poses),'transform sets,',len(motion),'poses,',len(drive),'road samples.')
packet=dict(objects=objects,terminals=coverage,poses=poses,motion=motion,drive=drive,info=figures,plugs=rows('connector_positions.csv'))
template=Path('vehicle.in').read_text()
assert template.count('=DATA;')==1
Path('Vehicle.html').write_text(template.replace('=DATA;','='+json.dumps(packet,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')+';'))
