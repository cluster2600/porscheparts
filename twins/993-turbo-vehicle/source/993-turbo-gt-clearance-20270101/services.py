"""Repackage the GT service envelopes. All coordinates in estimated engine mm."""
from contextlib import chdir
import csv, sys
from pathlib import Path
import numpy as np
import trimesh as tm
from pxr import UsdGeom as G, Gf, Sdf
from mechanism import geometry
import engine_services,loom_trial

SRC=Path(__file__).resolve().parent.parent/'993-turbo-intake-20261230'
sys.path.insert(0,str(SRC))
with chdir(SRC):
    import intake_routes as hoses, intake_details as parts, controls, wiring
    from systems import tube
    list(controls.shapes())
    list(wiring.branches())
    ORIGINAL=hoses.paths.copy()
    CUTS={r['name']:r['nominal_mm'] for r in hoses.rows}
    WIRES=list(wiring.paths)

def install(s):
    hoses.paths.update(ORIGINAL)
    records=[]
    cache=G.XformCache(0)
    engine=np.array(cache.GetLocalToWorldTransform(s.GetPrimAtPath('/Turbo/Engine')))
    def replace(key,meshes):
        path='/Turbo/'+('' if key.startswith(('Loom/','Electrics/')) else 'Engine/')+key
        target=s.GetPrimAtPath(path)
        assert target and target.IsActive(),key
        mesh=tm.util.concatenate(meshes)
        assert np.isfinite(mesh.vertices).all()
        relative=engine@np.linalg.inv(np.array(cache.GetLocalToWorldTransform(target)))
        relative[3,:3]*=1000
        geometry(s,path,mesh.apply_transform(relative.T))
        target.SetDocumentation('GT trial service envelope. Verify ports, bends, support, slack, heat and exact installed fit.')
        target.CreateAttribute('study:verifiedRoute',Sdf.ValueTypeNames.Bool).Set(False)
    def trace(label,pts,basis,nominal=None):
        l=np.linalg.norm(np.diff(pts,axis=0),axis=1).sum()
        records.append(dict(label=label,basis=basis,old_cut_mm=nominal,trial_arc_mm=round(l,3),
                         difference_mm=round(l-nominal,3) if nominal else None,
                         from_xyz_mm=' '.join('%g'%x for x in pts[0]),to_xyz_mm=' '.join('%g'%x for x in pts[-1]),installed_mm=None))
    def route(key,pts,note,preserve=False):
        group,old,i,o=hoses.paths.pop(key)
        nominal=CUTS[key]
        hoses.route(group,key,nominal if preserve else None,i,o,'','','',*pts)
        if key in ('107-20/31 L','107-20/32 R','107-15/37'):
            # The last 15 mm of a hose follows the fitting axis. Rejoin
            # the free curve using Hermite interpolation with a fixed tangent.
            from scipy.interpolate import CubicHermiteSpline
            a=hoses.paths[key][1]
            unit=np.subtract(pts[-2],pts[-1]).astype(float)
            unit/=np.linalg.norm(unit)
            arc=np.cumsum(np.r_[0,np.linalg.norm(np.diff(a[::-1],axis=0),axis=1)])
            seg=15 if key!='107-15/37' else 10
            k=np.searchsorted(arc,seg*2+4)
            j=len(a)-1-k
            tangent=a[j]-a[j-1];tangent/=np.linalg.norm(tangent)
            h=arc[k]-seg
            start=a[-1]+unit*seg
            curve=CubicHermiteSpline([0,h],[a[j],start],[tangent,-unit])
            hoses.paths[key]=(group,np.vstack([a[:j],curve(np.linspace(0,h,21)),a[-1]]),i,o)
        trace(key,hoses.paths[key][1],note,nominal)
    # Common tee lowered. Both legs still end at the original actuator datums.
    tee=np.array([79,0,174])
    for side,bank in [(1,'L'),(-1,'R')]:
        route('107-15/38 '+bank,[(79,side*8,174),(90 if side>0 else 70,side*119,180),(91 if side>0 else 39,side*204,124),
                (86 if side>0 else 45,side*272,103),(83 if side>0 else 52,side*306,127),(90 if side>0 else 56,side*368,106),(74,side*439,67),(56,side*508,12),(23,side*513,-73)],'Tee 40 to existing actuator',True)
    route('107-15/31 boost',[(109,-75,236),(101,-139,217),(80,-144,169),(26,-85,170),(39,-19,166),(72,0,174)],'Valve to tee 40',True)
    route('107-15/37',[(138,-75,253),(130,-74,240),(124,-60,230),(124,-46,230)],'Trial charge tapping upstream of throttles')
    # Keep the independent capped purge line and pilot signal. No ECU or
    # pressure port calibration is inferred from these terminal positions.
    purge=np.array([28,101,171])
    route('107-15/31 purge',[(230,212,260),(209,211,270),(195,177,282),(99,131,289),(9,125,300),(-4,109,222),(-13,116,180),(-2,101,171),(22,101,171)],'Bleeder to capped tee',True)
    route('107-15/32',[(34,101,171),(94,101,171)],'Purge connection to new downstream takeoff, interface open',True)
    for bank,src,mid in [('L',(241,148,230),(212,109,264)),('R',(294,-148,209),(230,-130,178))]:
        side=1 if bank=='L' else -1
        run=[src,mid,(179,55,270),(159,35,270)] if side>0 else [src,(244,-157,190),(192,-149,208),(180,-100,253),(179,-55,270),(159,-35,270)]
        route('107-20/'+('31 L' if bank=='L' else '32 R'),run,'Return from new charge stub to existing bypass valve')
    route('107-20/30',[(35,301,236),(111,303,284),(130,264,293),(123,175,285),(162,135,187)],'Sender moved with seal, dedicated pressure reference open')
    route('107-05/2 reference',[(141,119,179),(180,129,184),(209,178,185),(205,256,170),(182,268,183)],'Dedicated regulator reference, downstream takeoff open')
    route('107-15/24',[(138,147,166),(21,147,164),(-15,90,233),(-66,33,265),(-17,-93,281),(124,-96,284)],'Post-blade pilot to existing fork, downstream takeoff open',True)
    route('107-15/22',[(24,-59,253),(18,-135,270),(-70,-140,271),(-91,-61,212),(-85,-21,216)],'Existing tee pair',True)
    route('107-15/23 b',[(-53,-32,217),(-40,23,223),(-92,99,204),(-145,159,177),(-125,194,202)],'Reservoir branch D, endpoint remains unknown',True)
    route('107-15/23 a',[(-85,-21,216),(-100,54,212),(-49,105,229),(6,52,206),(-53,-32,217)],'Reservoir tee',True)
    for _,name,_,meshes in parts.hosts():
        if name in ('BleedHoses','ControlHoses','WastegateHoseL','WastegateHoseR','WastegateClamps','BypassPilots','Recirculation'):
            replace('Routing0/'+name,meshes)
    replace('Routing0/WastegateTee',[parts.cyl(tee-[0,16,0],tee+[0,16,0],11),parts.cyl(tee-[14,0,0],tee,9)])
    replace('Auxiliary0/VacuumCheck',[parts.cyl((41,-59,185),(65,-59,185),17)])
    replace('Routing0/VacuumLines',hoses.routed('VacuumLines')+[
        *tube([(132,110,174),(116,44,165),(101,-68,150),(68,-68,159),(66,-59,185),(34,-59,185),(24,-59,253)],4),
        *tube([(-53,-32,217),(-53,-35,217)],4),
        *[parts.stud(c-7*parts.Y,parts.Y,7,14) for c in map(np.array,[(24,-59,253),(-85,-21,216),(-53,-32,217),(124,-96,284)])]])
    replace('Routing0/PET1073',[parts.ring(*hoses.at('107-15/'+k,d)[:2],4,8,18) for k,d in
         [('20',12),('21',14),('22',12),('23 a',12),('23 b',12),('24',12)]])
    pos,axis,_=hoses.at('107-15/22',-28)
    replace('Routing0/PET1110',[parts.ring(pos,axis,6,12,5)]+[parts.ring(pos+z*axis,axis,6,16.5,2) for z in (-3,3)])
    replace('Routing0/PET1088',[parts.clamp('107-15/'+k,d,7) for k,d in
         [('41',-9),('42',8),('42',-8),('31 purge',20),('31 purge',-10),('32',9),('32',-9)]])
    replace('Routing0/PET1090',[parts.tee(purge,8)])
    replace('Routing0/PET1091',[parts.ring(purge-12*parts.Z,parts.Z,8,13,14),parts.stud(purge-21*parts.Z,parts.Z,13,2)])
    replace('Routing0/PET1092',[parts.band(purge-10*parts.Z,parts.Z,13,9)])
    replace('Routing0/PET1131',[parts.clamp('107-20/'+k,d) for k in ('11 L','11 R','31 L','32 R') for d in (10,-10)])
    crossover=engine_services.crossover()
    trace('Rail crossover',crossover,'Existing rail ends. PET 107-05/1')
    replace('Injection0/FuelCrossover',tube(crossover,10))
    # Retain ignition lead ends and bundle spacing. The two obsolete electrical
    # branches are laid back to the harness for review, without a pin assignment.
    paths={'Actuation':[],'IgnitionLeads':[],'EngineLoom':[]}
    for row,p,old in WIRES:
        label=row['name']
        group=row['mesh']
        if group not in paths and label!='Charging warning':continue
        d=row['display_od_mm']
        pts=None
        if label in ('Plug 4','Plug 5','Plug 6'):
            j=int(label[-1])-4
            pts=engine_services.ignition(p,j)
        if label=='Charging warning':
            pts=engine_services.charging(p)
        if label=='Idle regulator':
            pts=[(-29.5,239,170),(-29.5,251,170),(-44,274,187),*p[-2:]]
            label='Left throttle drive corridor'
        if label=='Boost control valve':pts=loom_trial.boost(p)
        if label=='Vacuum changeover':
            pts=loom_trial.vacuum(p)
        if label=='Throttle position':
            pts=loom_trial.drive(p)
            label='Right throttle drive corridor'
        if label=='Charge temperature':pts=[*p[:3],(244,92,320),(240,91,232),(235,93,184),p[-1]]
        if label=='Boost sender':
            pts=[(12,324,236),(74,345,233),*p[-2:]]
        if label in ('Air mass meter','Compressor clutch'):
            pts=[p[-1]+[0,0,21],p[-1]+[2,0,10],p[-1]]
            label+=' reserve'
        if pts is not None:
            trace(label,pts,'Unverified electrical envelope')
            old=tube(pts,d,10)
        if group in paths:paths[group].extend(old)
        else:replace('Electrics/Chargingwarning',old)
    for group,meshes in paths.items():
        replace(('IgnitionGear0/' if group=='IgnitionLeads' else 'Wiring0/')+group,meshes)
    bay=np.array([-2870,392,544])-engine[3,:3]*1000
    boundary=loom_trial.boundary(bay)
    replace('Loom/EngineBoundary',tube(boundary,13,10))
    trace('Engine boundary',boundary,'Body corridor to retained multiway connector')
    with open('service-paths.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=records[0]);writer.writeheader();writer.writerows(records)
