"""Keep the original replay and comparison variants, add a private GTS240 alternative."""
import shutil
from ducts import OUT,BASE,PARTS,build,objects,source_check,table,lamp,scan,tm,np,Usd,G,json
from pxr import Sdf,Gf,Vt
import drive, twin

def install(stage):
    op=json.loads((OUT/'operation.json').read_text())
    flow=op['flow']['VA15']['central']
    study=G.Xform.Define(stage,twin.ROOT).GetPrim()
    study.SetDocumentation('ElectroKlima GTS engineering trial. Inferred 993 body, uncut skin. Both ducts intersect the 964 comparison. Keep original heating and after-run cooling.')
    typ=Sdf.ValueTypeNames
    study.CreateAttribute('study:verifiedFit',typ.Bool).Set(False)
    study.CreateAttribute('study:system',typ.String).Set('GTS240')
    study.CreateAttribute('study:decision',typ.String).Set('Trial only. Hot idle, belt conversion, ports and defrost unverified.')
    study.CreateAttribute('scenario:assumptions',typ.String).Set('14 V. 100 A test point at idle. 24 A auxiliary including provisional VA15-39S, COP 2.4. Two surrogate fan curves and hypothetical open ports, 10 K winter drop. No battery assist.')
    for key,val in [('ratedPumpPeakA',80),('estimatedFlowM3h',flow['air_m3h']),('targetFlowM3h',op['summer_target_m3h']),('targetPressurePa',flow['total_at_target_Pa'])]:
        study.CreateAttribute('scenario:'+key,typ.Double).Set(val)
    for row in op['selected']:
        key='scenario:'+row['fan']+':output%d:other%d:%s:'%(row['output_A'],row['base_A'],row['mode'])
        for col in ('peak_total_A','bus_margin_at_peak_A','pump_ceiling_A','limited_capacity_W','thermal_margin_W'):
            study.CreateAttribute(key+col,typ.Double).Set(row[col])
    for r in scan.read(OUT/'coupled_defrost.csv'):
        if (r['loss'],r['drop_K'],r['reserve_A'])!=('central','10','0'):continue
        k='scenario:winter:'+r['fan']+':'+r['cycle']+':'+r['operation']+':minus'+r['outdoor_C'][1:]+'C:'
        study.CreateAttribute(k+'clearWithinHour',typ.Bool).Set(bool(r['both_s']))
        if r['both_s']:study.CreateAttribute(k+'clearSeconds',typ.Double).Set(float(r['both_s']))
        study.CreateAttribute(k+'remainingIceGm2',typ.Double).Set(float(r['ice_g_m2_60min']))
    eng='/Turbo/Engine/'
    stage.GetPrimAtPath(eng+'AC0').SetActive(False)
    for item in stage.GetPrimAtPath(eng+'Belts0').GetChildren():
        G.Imageable(item).CreatePurposeAttr('guide')
        item.SetDocumentation('Reference dual drive only, excluded from the retrofit hardware.')
    alt=stage.GetPrimAtPath(eng+'Generator0/AlternatorBody')
    alt.SetDocumentation('Classic Retrofit 240 A study using the original generator space claim. Envelope, fan hub, drive and fasteners require a survey.')
    alt.CreateAttribute('study:ratedA',typ.Int).Set(240)
    alt.CreateAttribute('study:verifiedHousing',typ.Bool).Set(False)
    alt.CreateRelationship('study:driveReference').SetTargets([drive.add_overlay(stage).GetPath()])
    study.CreateRelationship('study:supply').SetTargets([alt.GetPath()])
    layout=[]
    for key,coords in PARTS.items():
        b=np.array(coords,float)
        p=twin.addmesh(stage,key,tm.creation.box(b[3:]).apply_translation(b[:3]+b[3:]/2))
        p.SetDocumentation(twin.TITLE[key]+' estimated space reservation only.')
        p.CreateAttribute('study:sizeMM',typ.Double3).Set(Gf.Vec3d(*b[3:]))
        layout.append(dict(item=key,**dict(zip(('x','y','z','dx','dy','dz'),coords))))
    table('layout_mm.csv',layout)
    combined=stage.GetPrimAtPath(twin.ROOT+'/QuadPass')
    G.Imageable(combined).CreatePurposeAttr('guide')
    combined.SetDocumentation('Combined 130 mm fan and coil reservation. The bare core, shroud, hoses, brackets and seals require a survey.')
    twin.COLOURS.update(Supply='32b4eb',Discharge='f67b4d',Core='ce5022',VA15='475c6b')
    for name,x,ext,note in [('Core',430,[30,370,275],'Assumed outdoor core allowance.'),
                            ('VA15',463.6,[96.4,304.5,269.2],'VA15-AP70/LL-39S drawing envelope, ears across vehicle. No mounts, cable or measured compatibility.')]:
        dims=np.asarray(ext)
        low=np.array([x,275-dims[1]/2,502.5-dims[2]/2])
        assert np.all(low>=[430,90,365]) and np.all(low+dims<=[560,460,640])
        p=twin.addmesh(stage,name,tm.creation.box(dims).apply_translation(low+dims/2))
        p.SetDocumentation(note)
        p.CreateRelationship('study:reservation').SetTargets([combined.GetPath()])
    p.CreateAttribute('study:testFanA',typ.Double).Set(flow['fan_A'])
    p.CreateAttribute('study:verifiedFit',typ.Bool).Set(False)
    for fan in op['flow']:
        f=op['flow'][fan]['central']
        for key in ('air_m3h','fan_A','pressure_Pa'):
            study.CreateAttribute('scenario:'+fan+':'+key,typ.Double).Set(f[key])
    for key,(wall,_,_) in build(objects()['Exterior/body']).items():
        p=twin.addmesh(stage,key,wall)
        p.SetDocumentation('Concept wall in mm source geometry. Open at both ends, sealed wall mesh. No body openings or seals created.')
        p.CreateAttribute('study:donorConflict',typ.Bool).Set(True)
        p.CreateRelationship('study:coil').SetTargets([twin.ROOT+'/QuadPass'])
    G.Imageable(stage.GetPrimAtPath('/Turbo/Loom/LeftLamps')).CreateVisibilityAttr().Set('invisible')
    path=lamp()
    bits=[tm.creation.cylinder(6.5,segment=[a,b],sections=16) for a,b in zip(path,path[1:])]
    bits.extend(tm.creation.icosphere(subdivisions=2,radius=6.5).apply_translation(pt) for pt in path)
    p=twin.addmesh(stage,'LampGuide',tm.util.concatenate(bits))
    p.SetDocumentation('Left lighting and washer guide only. Original endpoints retained.')
    p.CreateAttribute('study:pathMM',typ.Double3Array).Set(Vt.Vec3dArray.FromNumpy(path))

def run():
    source_check()
    for n in ('Base.usdc','Vehicle.usda'):shutil.copyfile(BASE/n,OUT/n)
    stage=Usd.Stage.Open(str(OUT/'Vehicle.usda'))
    hvac=stage.GetDefaultPrim().GetVariantSet('frunkHVAC')
    assert hvac.AddVariant('GTS240') and hvac.SetVariantSelection('GTS240')
    with hvac.GetVariantEditContext():install(stage)
    stage.GetRootLayer().documentation='993 Turbo | ElectroKlima and 240 A | Conditional engineering study'
    stage.GetRootLayer().Save()
    stage.SetEditTarget(stage.GetSessionLayer())
    stage.GetDefaultPrim().GetVariantSet('view').SetVariantSelection('Inspection')
    stage.Flatten(addSourceFileComment=False).Export(str(OUT/'Frunk.usdc'))
    for archive,files in [('Vehicle.usdz',['Vehicle.usda','Base.usdc']),('Frunk.usdz',['Frunk.usdc'])]:
        with Sdf.ZipFileWriter.CreateNew(str(OUT/archive)) as z:
            for n in files:z.AddFile(str(OUT/n),n)
    print('GTS240 saved with unchanged base',scan.sha(OUT/'Base.usdc'))
if __name__=='__main__':run()
