"""Mount the private G3550-P02 mechanical assembly in the GT, without its donor engine."""
import hashlib
import csv
import math
import numpy as np
import trimesh as tm
from pxr import Usd, UsdGeom as G, Gf, Sdf
from build import HERE, ROOT, attr, finish

P02=HERE.parents[2]/'work/993-revision-20261221/v3-support/next'
SOURCE='48e396844954e67819561f52e6191e811c53a655b170a235f6cf179b0dcb1070'
BOM='2f64b07572f53b30056611aee79b25d1717e2655c89859551aa0aad7da5a100a'
BASE=ROOT+'/CoolingFan'
RIG=BASE+'/G3550_P02'
# Frame registration uses the GT crank centre and the prior belt plane.
OFFSET=np.array([-2717.,0.,458.91689218024645])
RATIO=46/52
def source():
    for key,h in [('993-P02.usdc',SOURCE),('final/BOM.csv',BOM)]:
        with (P02/key).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
    with (P02/'final/BOM.csv').open() as f:parts={r['part']:r['motion'] for r in csv.DictReader(f)}
    src=Usd.Stage.Open(str(P02/'993-P02.usdc'))
    root=src.GetDefaultPrim()
    assert len(parts)==114 and G.GetStageMetersPerUnit(src)==1 and G.GetStageUpAxis(src)=='Z'
    assert not root.GetCustomDataByKey('drive:manufacturingRelease')
    assert abs(root.GetCustomDataByKey('drive:ratio')-RATIO)<1e-10
    return src,parts

def install(b):
    s=b.stage
    src,parts=source()
    for path in ['Engine/'+n for n in ['Fan0','Duct0','Belts0','Heating0/HotAirSpout','Heating0/AirSocket']]+[
        'Bay/FanHousing','Bay/HeaterBoots','Bay/HeaterCollars']:
        b.hide('/Turbo/'+path)
    b.links['CoolingFan'].clear()
    del b.records['CoolingFan']
    b.info('CoolingFan','G3550-P02 horizontal fan. Seven-blade 300 mm rotor, right-angle drive, six pads and four ties.',
           'P02 aluminium rotor and relieved pulley blanks. Steel shafts. Trial duct.',
           'Crank nose, 46/52 pulleys, right-angle drive, two carriers, six pads and two underbeams',
           'Two crank revolutions drive 1.769 fan revolutions. Prescribed motion only.',
           'Keep unpowered. Support ties cross the pistons. Case seats, ducts, hot gaps, rotation sign and resonance remain open.')
    b.records['Heater'].update(description='Heater bypass retained for packaging. Upright fan takeoffs removed.',
                              unknown='Supply disconnected. New duct takeoffs, sealing, heat and defrost unverified.')
    G.Scope.Define(s,BASE)
    xf=G.Xform.Define(s,RIG)
    xf.AddTranslateOp().Set(Gf.Vec3d(*(OFFSET/1000)))
    xf.AddRotateZOp().Set(-90.)
    for k,v in dict(sourceSHA256=SOURCE,sourceBOM=BOM,driverTeeth=46.,drivenTeeth=52.,ratio=RATIO,
        registration='GT crank centre and original accessory belt centre plane. Axial datum assumed.',
        caseMountMeasured=False,rotationSignVerified=False,airflowVerified=False,engineeringRelease=False).items():
        attr(xf.GetPrim(),k,v)
    dest=s.GetEditTarget().GetLayer()
    for name,motion in {**parts,'Spinner':'output','stator':'fixed','Diffuser':'fixed'}.items():
        old=src.GetPrimAtPath('/Study/'+name)
        path=RIG+'/'+name
        assert old.IsA(G.Mesh)
        assert Sdf.CopySpec(src.GetRootLayer(),old.GetPath(),dest,Sdf.Path(path))
        q=s.GetPrimAtPath(path)
        if name in parts:assert q.GetCustomDataByKey('drive:motion')==motion
        # Retain original vertex arrays and pivots. Only two of the 26 source turns are replayed.
        for a in q.GetAttributes():
            if not a.GetTimeSamples():continue
            assert a.GetName() in ('xformOp:rotateY','xformOp:rotateZ','drive:travelMetres')
            assert a.GetTimeSamples()==[0,624] and a.Get(0)==0
            v=a.Get(624)
            a.ClearAtTime(624)
            a.Set(v/13,600)
        color=('c3b493' if name in ('Driven','Driver') else 'b9c3c7' if name=='RotorAssembly' else
               '574e48' if name=='Spinner' else '323937' if name in ('stator','Diffuser') else
               '252627' if name=='Belt' else '878c91' if motion=='fixed' else 'a29e97')
        finish(s,q,'FlatFan_'+color,color,.52,.35)
        attr(q,'component','CoolingFan')
        attr(q,'physicalFitVerified',False)
        attr(q,'motion',motion)
        b.link('CoolingFan',path)
        b.new[path]='CoolingFan'
    # Replacement inlet profile from the P02 throat. The 216 mm bell crosses the closed lid.
    z=np.linspace(294,367,46)
    r=152+9*((z-294)/73)**2
    profile=np.column_stack([np.r_[r,r[::-1]+4,r[0]],np.r_[z,z[::-1],z[0]]])
    lip=tm.creation.revolve(profile[::-1],sections=160)
    assert lip.is_volume
    b.mesh('CoolingFan','LowBell',lip,'394240',RIG)
    # The tall spinner intersects the leading rail. Keep the 86.3–89.3 seat.
    u=np.linspace(0,np.pi/2,49)
    outer=np.c_[89.3*np.cos(u),290.05+78*np.sin(u)]
    inner=np.c_[86.3*np.cos(u[::-1]),290.05+75*np.sin(u[::-1])]
    cap=tm.creation.revolve(np.vstack((outer,inner,outer[:1])),sections=144)
    assert cap.is_volume
    from build import geometry
    q=geometry(s,RIG+'/Spinner',cap)
    q.ClearCustomData()
    attr(q,'motion','output')
    attr(q,'component','CoolingFan')
    attr(q,'physicalFitVerified',False)
    attr(q,'substitution','Short spinner section. Original 145 mm spinner reaches leading sill.')
    finish(s,q,'FlatFan_Graphite','43494d',.44,.31)
    # Guide the annular exit towards the banks. Stop inboard at the plenums.
    # shortcut: open lower discharge, replace with fitted baffling after the head/ITB survey.
    angles=np.arange(128)*(2*np.pi/128)
    profiles=[(156,156,174),(158,158,157),(161,164,137),(164,176,119),(168,181,101),(171,182,91)]
    vertices=[]
    for x,y,h in profiles+[(x-3,y-3,h) for x,y,h in profiles[::-1]]:
        vertices.extend(np.c_[x*np.cos(angles),y*np.sin(angles),np.full(len(angles),h)])
    a=np.arange(len(vertices))
    c=(a+128)%len(a)
    d=a//128*128+(a+1)%128
    e=(d+128)%len(a)
    shroud=tm.Trimesh(vertices,np.vstack([np.c_[a,c,d],np.c_[d,c,e]]))
    if shroud.volume<0:shroud.invert()
    assert shroud.is_volume
    b.mesh('CoolingFan','OutletGuide',shroud,'464f53',RIG)
    # Replace just the two upper runs from the old central charge sensor.
    from engine import raw,replace,join
    from electrical import route,cyl
    trunk=raw(s,'Wiring0/EngineLoom')
    trunk.merge_vertices()
    kept=[]
    for m in trunk.split(only_watertight=False):
        lo,hi=m.bounds
        if lo[2]>385 and lo[0]>96 and hi[0]<188 and lo[1]>-2 and hi[1]<67:continue
        kept.append(m)
    assert len(trunk.faces)-sum(len(m.faces) for m in kept)==160
    splice=route([[186,64,401],[153,126,395],[68,196,395],[68,196,389]],3)
    replace(b,'CustomLoom','Wiring0/EngineLoom',join(kept+[splice]))
    b.mesh('CustomLoom','ChargeProbe',join([cyl([68,196,373],[68,196,378],10),cyl([68,196,378],[68,196,389],6)]),
           '81775c','/Turbo/Engine/Wiring0')
    b.records['CustomLoom'].update(unknown='Left tank sensor position and altered B+ route are trials. Loom seats, pinout, protection and hot clearance are open.')
