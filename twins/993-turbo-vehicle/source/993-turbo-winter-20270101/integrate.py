"""Keep the original replay and comparison variants, add a private GTS240Winter alternative."""
import shutil
from ducts import OUT,BASE,PARTS,build,objects,source_check,table,lamp,scan,tm,np,Usd,G,json
from pxr import Sdf,Gf,Vt
import drive, twin
from ports import aperture

def install(stage):
    op=json.loads((OUT/'operation.json').read_text())
    flow=op['flow']['VA15']['central']
    study=G.Xform.Define(stage,twin.ROOT).GetPrim()
    study.SetDocumentation('ElectroKlima GTS engineering trial. Reversible vented panel study above the unmodified donor surface. Keep original heating and after-run cooling.')
    typ=Sdf.ValueTypeNames
    study.CreateAttribute('study:verifiedFit',typ.Bool).Set(False)
    study.CreateAttribute('study:system',typ.String).Set('GTS240Winter')
    study.CreateAttribute('study:decision',typ.String).Set('Trial only. Hot idle, belt conversion, ports and defrost unverified.')
    study.CreateAttribute('scenario:assumptions',typ.String).Set('14 V. 100 A test point at idle. 24 A auxiliary including provisional VA15-39S, COP 2.4. Two surrogate fan curves and modelled upper ports, 10 K winter drop. No battery assist.')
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
    cold=json.loads((OUT/'winter.json').read_text())
    for load in ('normal','loaded'):
        for mode,result in cold[load].items():
            prefix='scenario:coldStart:'+load+':'+mode+':'
            for k,v in result.items():
                if v is None:continue
                study.CreateAttribute(prefix+k,typ.Bool if isinstance(v,bool) else typ.Double).Set(v)
    glass=json.loads((OUT/'glass.json').read_text())
    for k in ('glass_min_A','net_heat_W','normal_source_A','heavy_source_A'):
        study.CreateAttribute('scenario:heatedGlass:'+k,typ.Double).Set(glass[k])
    study.CreateAttribute('study:verifiedDefrost',typ.Bool).Set(False)
    study.CreateAttribute('study:assist',typ.String).Set('Cold start cases only. Assumed 3 kW from original heat exchangers at mixing point after ramp. Unverified.')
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
    for name,x,ext,note in [('Core',440,[30,370,275],'Assumed outdoor core allowance.'),
                            ('VA15',473.6,[96.4,304.5,269.2],'VA15-AP70/LL-39S drawing envelope, ears across vehicle. No mounts, cable or measured compatibility.')]:
        dims=np.asarray(ext)
        low=np.array([x,275-dims[1]/2,515.5-dims[2]/2])
        assert np.all(low>=[440,90,378]) and np.all(low+dims<=[570,460,653])
        p=twin.addmesh(stage,name,tm.creation.box(dims).apply_translation(low+dims/2))
        p.SetDocumentation(note)
        p.CreateRelationship('study:reservation').SetTargets([combined.GetPath()])
    p.CreateAttribute('study:testFanA',typ.Double).Set(flow['fan_A'])
    p.CreateAttribute('study:verifiedFit',typ.Bool).Set(False)
    for fan in op['flow']:
        f=op['flow'][fan]['central']
        for key in ('air_m3h','fan_A','pressure_Pa'):
            study.CreateAttribute('scenario:'+fan+':'+key,typ.Double).Set(f[key])
    shapes=build(objects()['Exterior/body'])
    links=aperture(stage,shapes)
    bounds={r['item']:r for r in scan.read(OUT/'offset_bounds.csv')}
    for key,link in links.items():
        twin.COLOURS[key]='28363e'
        p=twin.addmesh(stage,key,link)
        G.Mesh(p).CreateDoubleSidedAttr(True)
        p.SetDocumentation('Surface transition to a study-only panel aperture. No production seal or flange specified.')
    for key,(wall,_,_) in shapes.items():
        p=twin.addmesh(stage,key,wall)
        p.SetDocumentation('Hollow study duct. Projected aperture in alternate panel only. No physical fit evidenced.')
        p.CreateAttribute('study:donorConflict',typ.Bool).Set(False)
        p.CreateAttribute('study:donorSweepBoundMM',typ.Double).Set(float(bounds[key]['continuous_lower_mm']))
        p.CreateRelationship('study:port').SetTargets([twin.ROOT+'/'+key+'Seal'])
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
    prev=OUT.parent/'993-turbo-electroklima-20270101'
    assert scan.sha(prev/'Vehicle.usda')=='d54b1539b3297a46b82662862799a75cb75ddb28578fe9eb555de296e22bdab3'
    shutil.copyfile(BASE/'Base.usdc',OUT/'Base.usdc')
    shutil.copyfile(prev/'Vehicle.usda',OUT/'Vehicle.usda')
    stage=Usd.Stage.Open(str(OUT/'Vehicle.usda'))
    hvac=stage.GetDefaultPrim().GetVariantSet('frunkHVAC')
    assert hvac.AddVariant('GTS240Winter') and hvac.SetVariantSelection('GTS240Winter')
    with hvac.GetVariantEditContext():install(stage)
    stage.GetRootLayer().documentation='993 Turbo | ElectroKlima and 240 A | Conditional engineering study'
    stage.GetRootLayer().Export(str(OUT/'Vehicle.usdc'))
    (OUT/'Vehicle.usda').unlink()
    stage.SetEditTarget(stage.GetSessionLayer())
    stage.GetDefaultPrim().GetVariantSet('view').SetVariantSelection('Inspection')
    stage.Flatten(addSourceFileComment=False).Export(str(OUT/'Frunk.usdc'))
    for archive,files in [('Vehicle.usdz',['Vehicle.usdc','Base.usdc']),('Frunk.usdz',['Frunk.usdc'])]:
        with Sdf.ZipFileWriter.CreateNew(str(OUT/archive)) as z:
            for n in files:z.AddFile(str(OUT/n),n)
    print('GTS240Winter saved with unchanged base',scan.sha(OUT/'Base.usdc'))
if __name__=='__main__':run()
