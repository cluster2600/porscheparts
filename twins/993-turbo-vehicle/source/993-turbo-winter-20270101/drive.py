"""Read the original two-belt display meshes. No 240 A geometry is implied."""
import csv, hashlib, json, math
from pathlib import Path
import os
from pxr import Usd, UsdGeom as G, Sdf, Gf

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/'993-turbo-hvac-20261230/Base.usdc'
ASSETS = Path(os.environ.get("TWIN_993_DOCUMENTS", HERE)).expanduser()

def add_overlay(stage):
    """Annotate two legacy reference planes and shaft axes on a metric vehicle layer."""
    record=json.loads((HERE/'drive.json').read_text())
    root='/Turbo/Drive240'
    assert G.GetStageMetersPerUnit(stage)==1 and G.GetStageUpAxis(stage)=='Z'
    scope=G.Xform.Define(stage,root)
    scope.CreatePurposeAttr('guide')
    prim=scope.GetPrim()
    prim.SetDocumentation('Diagnostic references on the existing dual V drive. Serpentine geometry and real alternator alignment are unresolved. No physical belt or tensioner is proposed.')
    for k,t,v in [('ratedA',Sdf.ValueTypeNames.Int,240),('verifiedAlignment',Sdf.ValueTypeNames.Bool,False),
                  ('referencePlaneSeparationMM',Sdf.ValueTypeNames.Double,record['plane_separation_mm']),
                  ('shaftSpacingMM',Sdf.ValueTypeNames.Double,record['shaft_spacing_mm']),
                  ('driveRequiredForStudy',Sdf.ValueTypeNames.String,'Tensioned serpentine. Clewett 9101-67 is a candidate only.'),
                  ('impellerCandidate',Sdf.ValueTypeNames.String,'96410601522, Porsche ORIGINALE 05 p83. Actual fan unidentified.'),
                  ('conditionalSpacer',Sdf.ValueTypeNames.String,'1001-68 on straight-blade Turbo fan. Recessed bearing seat requires independent verification.'),
                  ('measurementDatum',Sdf.ValueTypeNames.String,'Replacement crank outer face. Check upper face tilt, matched rib offsets and swept idler separately.'),
                  ('verifiedDriveScan',Sdf.ValueTypeNames.Bool,False),
                  ('measuredGrooveOffset',Sdf.ValueTypeNames.Bool,False),
                  ('measuredIdlerTracking',Sdf.ValueTypeNames.Bool,False),
                  ('donorUpperCandidateFaces',Sdf.ValueTypeNames.Int,record['donor_window']['upper_faces']),
                  ('comparisonOnlyMicroVAngleDeg',Sdf.ValueTypeNames.Double,record['reference_angle_deg'])]:
        prim.CreateAttribute('study:'+k,t).Set(v)
    def guide(name,points,rgb):
        curve=G.BasisCurves.Define(stage,root+'/'+name)
        curve.CreatePurposeAttr('guide')
        curve.CreateTypeAttr('linear')
        curve.CreateWrapAttr('nonperiodic')
        curve.CreatePointsAttr([Gf.Vec3f(*(float(t)/1000 for t in p)) for p in points])
        curve.CreateCurveVertexCountsAttr([len(points)])
        curve.CreateWidthsAttr([.0015])
        curve.SetWidthsInterpolation('constant')
        curve.CreateDisplayColorAttr([Gf.Vec3f(*rgb)])
    for name,col in [('Fan',(.06,.53,.90)),('Alternator',(.97,.68,.04))]:
        r=record['legacy'][name]
        x=r['belt_x_mm']
        a,b=record['crank_z_mm']-76,record['fan_z_mm']+45
        guide(name+'Plane',[(x,y,z) for y,z in [(-78,a),(78,a),(78,b),(-78,b),(-78,a)]],col)
    for name,z in [('Crank',record['crank_z_mm']),('FanAlternator',record['fan_z_mm'])]:
        guide(name+'Axis',[(x,0,z) for x in record['axis_display_range_mm']],(.38,.8,.42))
    return prim

def save_csv(name,rows):
    with (HERE/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)

def measure():
    import numpy as np
    import trimesh as tm
    import fcl, sys
    sys.path.insert(0,str(HERE.parent/'993-turbo-mounts-20261230'))
    from clash import Surface
    files={HERE/'drive-Porsche.pdf':'2d2f2e2b63aaa88b1a9dcddf643d946fd39e2c15b500b430720cacb59b21fb57',
           HERE/'drive-WOSP.pdf':'03f10340eade8360d5e8e66c63ba5ac7a1ad31ccc98c44388705cc4e8be65322',
           HERE/'drive-charging.pdf':'a1616c3c634f4c69801ab54f41258fb43639d2aaba293d4a54433e4c6e04e608',
           BASE:'59f7d8faa05eab86102bde9ae698250db3cc420c0363259404aea8b5ad692fc0',
           ASSETS/'clewett-964-993-serpentine.pdf':'79474794727e479f23bbc80a091d378519e5bb7a5966bd773b99ddfe00e5c2a7',
           ASSETS/'pet-993-en.pdf':'b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa',
           ASSETS/'P993-Manuel de Bord.pdf':'830c01f09918d82d3907d9a7a5c849a7bf014446fd70cfb1bf2328895103c032'}
    for path,h in files.items():
        with path.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
    s=Usd.Stage.Open(str(BASE))
    assert G.GetStageMetersPerUnit(s)==1 and G.GetStageUpAxis(s)=='Z'
    def vf(p):
        m=G.Mesh(p)
        xf=np.array(m.ComputeLocalToWorldTransform(0))
        v=(np.asarray(m.GetPointsAttr().Get(0))@xf[:3,:3]+xf[3,:3])*1000
        assert set(m.GetFaceVertexCountsAttr().Get())=={3}
        return v,np.asarray(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
    def pieces(key):
        p=s.GetPrimAtPath('/Turbo/Engine/'+key)
        assert not G.Mesh(p).GetPointsAttr().GetTimeSamples()
        while p:
            if p.IsA(G.Xformable):assert not G.Xformable(p).GetTimeSamples()
            p=p.GetParent()
        return list(tm.Trimesh(*vf(s.GetPrimAtPath('/Turbo/Engine/'+key))).split(only_watertight=False))
    loops=pieces('Belts0/AccessoryLoops')
    pulleys=pieces('Belts0/PulleyHalves')
    body=pieces('Generator0/AlternatorBody')
    assert len(loops)==2 and len(pulleys)==13 and len(body)==2
    def axis(mesh):
        # Centres of the two end rings; volume centroids would weight the mesh topology.
        v=mesh.vertices
        a,b=[v[np.abs(v[:,0]-x)<.0001].mean(0) for x in mesh.bounds[:,0]]
        n=(b-a)/np.linalg.norm(b-a)
        return mesh.bounds.mean(0),n
    crank=max(pulleys,key=lambda m:m.extents[0])
    housing=max(body,key=lambda m:m.extents[1])
    shaft=min(body,key=lambda m:m.extents[1])
    cp,cn=axis(crank)
    sp,sn=axis(shaft)
    hp,hn=axis(housing)
    c=np.linalg.norm((sp-cp)[1:])
    angular=np.degrees(np.arctan2(np.linalg.norm(np.cross(cn,sn)),cn@sn))
    assert np.linalg.norm((hp-sp)[1:])<.001 and np.allclose(hn,sn,atol=1.e-5)
    assert abs(c-229)<.001 and angular<.001
    record=dict(input_sha256={k.name:h for k,h in files.items()},frame='USD at frame zero, X forward, nominal mm',
                legacy={},crank_z_mm=round(cp[2],5),fan_z_mm=round(sp[2],5),shaft_spacing_mm=round(c,4),
                axis_angle_deg=round(angular,6),axis_display_range_mm=[round(crank.bounds[0,0],4),round(housing.bounds[1,0],4)],
                retrofit=dict(rated_A=240,installed_alignment_verified=False,actual_idle_A=None,
                              pulley_ratio=None,pulley_faces_mm=None,tensioner_axis_mm=None,
                              shaft_speed_limit_rpm=None,physically_verified_clearance_mm=None))
    for loop in loops:
        plane=loop.bounds.mean(0)[0]
        name='Fan' if plane>np.mean([p.bounds.mean(0)[0] for p in loops]) else 'Alternator'
        halves=[p for p in pulleys if abs(p.bounds.mean(0)[0]-plane)<8 and p.extents[0]<3]
        assert len(halves)==4
        faces=[]
        for ref in (cp,sp):
            pair=sorted([p for p in halves if abs(p.bounds.mean(0)[2]-ref[2])<1],key=lambda p:p.bounds[0,0])
            assert len(pair)==2
            for p in pair:
                tip,n=axis(p)
                assert np.linalg.norm((tip-ref)[1:])<.001 and np.allclose(n,cn,atol=1.e-4)
            faces.append((pair[0].bounds[0,0],(pair[0].bounds[1,0]+pair[1].bounds[0,0])/2))
        face,mid=np.subtract(faces[1],faces[0])
        belt=max(abs(t[1]-plane) for t in faces)
        assert max(abs(face),abs(mid),belt)<.001
        record['legacy'][name]=dict(belt_x_mm=round(plane,5),crank_outside_x_mm=round(faces[0][0],5),
            driven_outside_x_mm=round(faces[1][0],5),outer_face_difference_mm=round(face,6),
            centre_difference_mm=round(mid,6),belt_to_groove_plane_max_mm=round(belt,6))
    dist=abs(record['legacy']['Fan']['belt_x_mm']-record['legacy']['Alternator']['belt_x_mm'])
    assert abs(dist-18)<.001
    record['plane_separation_mm']=round(dist,3)
    belts=Surface(*vf(s.GetPrimAtPath('/Turbo/Engine/Belts0/AccessoryLoops')))
    pairs=[]
    for p in s.Traverse():
        key=str(p.GetPath())
        if not p.IsA(G.Mesh) or key.endswith(('/Belts0/AccessoryLoops','/Belts0/PulleyHalves')):continue
        v,f=vf(p)
        aabb=np.linalg.norm(np.maximum(0,np.maximum(v.min(0)-belts.hi,belts.lo-v.max(0))))
        if aabb>40:continue
        other=Surface(v,f)
        gap=fcl.distance(belts.obj,other.obj,fcl.DistanceRequest(),fcl.DistanceResult())
        assert gap>=aabb-.001
        pairs.append(dict(legacy_obstacle=key,box_bound_mm=round(aabb,4),display_mesh_gap_mm=round(gap,4),
                          verified_serpentine_gap_mm=None))
    pairs.sort(key=lambda r:r['display_mesh_gap_mm'])
    assert pairs[0]['legacy_obstacle'].endswith('/RecoveryPump') and 8<pairs[0]['display_mesh_gap_mm']<9
    save_csv('drive-clearances.csv',pairs)
    record['closest_legacy_pair']=pairs[0]
    return record

def scan_coverage(record):
    # The source is an underside scan, not a survey of this 993 installation.
    import scan_mounts
    import numpy as np
    summary=json.loads((HERE.parents[1]/'docs/research/935-horizontal-cooling/scan-summary.json').read_text())
    scans=[]
    scan_root = Path(os.environ["TWIN_935_SCANS"]).expanduser()
    assert len(summary['scans']) == 2
    for src in summary['scans']:
        obj = scan_root / src['filename']
        assert scan_mounts.sha(obj)==src['sha256'] and src['scale_verified'] is False
        with obj.open('rb') as f:
            data=f.read()
        assert data.startswith(b'v ') and data.count(b'\nv ')+1==src['vertices']
        assert data.count(b'\nf ')==src['triangles']
        scans.append({k:src[k] for k in ('filename','sha256','vertices','triangles','component_identity','scale_verified')})
        del data
    record['other_scans']=scans
    v,f,h=scan_mounts.get_mesh()
    record['donor_window']=window=dict(input_sha256=h,x_mm=[-3090,-2880],half_width_mm=90,
                                       registered_to_993=False)
    x=v[:,0][f]
    a=v[f[(x.min(1)<=-2880)&(x.max(1)>=-3090)]]
    for name,height in [('lower',record['crank_z_mm']),('upper',record['fan_z_mm'])]:
        lower=np.array([-90,height-90])
        upper=lower+180
        # Inclusive triangle AABB overlap is an upper bound on actual surface support.
        m=((a[:,:,1:].min(1)<=upper)&(a[:,:,1:].max(1)>=lower)).all(1)
        window[name+'_faces']=int(m.sum())
        window[name+'_max_z_mm']=round(float(a[m][:,:,2].max()),3) if m.any() else None
    assert window['upper_faces']==0 and window['lower_max_z_mm']<record['crank_z_mm']

def face_check(readings,radius,crank_inset,fan_inset,centres):
    """Upper-face X offsets relative to crank datum at +Y, -Y, +Z, -Z. All inputs in mm."""
    a,b,c,d=readings
    if min(radius,centres)<=0 or min(crank_inset,fan_inset)<0 or not all(map(math.isfinite,(a,b,c,d,radius,crank_inset,fan_inset,centres))):
        raise ValueError('Invalid measurement')
    tilt=math.atan(math.hypot(a-b,c-d)/(2*radius))
    offset=(a+b+c+d)/4+fan_inset-crank_inset
    # shortcut: first-order plane estimate. A loaded arc and repeated runout measurements are still needed.
    return dict(plane_step_mm=offset,opposite_mean_difference_mm=abs((a+b-c-d)/2),tilt_deg=math.degrees(tilt),
                conservative_angle_deg=math.degrees(tilt+math.atan(abs(offset)/centres)))

def alignment(record):
    scan_coverage(record)
    record['retrofit'].update(candidate_kit='Clewett 9101-67',candidate_impeller='96410601522',
        straight_blade_spacer='1001-68 if applicable',
        crank_face_to_rib_mm=None,fan_face_to_rib_mm=None,installed_angle_deg=None,idler_sweep_mm=None,
        actual_fan_part=None,applicable_alignment_limit_deg=None,spacer_thickness_mm=None)
    c=record['shaft_spacing_mm']
    record['reference_angle_deg']=.25
    cases=[]
    for tilt in (0,.05,.1,.15,.2,.25):
        limit=c*math.tan(math.radians(record['reference_angle_deg']-tilt))
        rise=50*math.tan(math.radians(tilt))
        test=face_check((limit+rise,limit-rise,limit,limit),50,0,0,c)
        assert abs(test['conservative_angle_deg']-.25)<1e-9
        cases.append(dict(synthetic_tilt_deg=tilt,offset_at_reference_angle_mm=round(limit,5),installed_limit_mm=None))
    assert face_check([0]*4,50,2,3,c)['plane_step_mm']==1
    assert face_check([1,1,0,0],50,2,2,c)['opposite_mean_difference_mm']==1
    save_csv('drive-budget.csv',cases)

def run():
    record=measure()
    alignment(record)
    (HERE/'drive.json').write_text(json.dumps(record,indent=2)+'\n')
    c=record['shaft_spacing_mm']
    offsets=[dict(axial_shift_mm=q,offset_angle_deg=round(math.degrees(math.atan(q/c)),4),
                  tilt_deg=t,relative_walk_over_centres_mm=round(c*math.tan(math.radians(t)),4))
             for q,t in [(0,0),(.5,.1),(1,.25),(2,.5)]]
    assert offsets[0]['offset_angle_deg']==0 and offsets[-1]['relative_walk_over_centres_mm']>1.99
    save_csv('drive-sensitivity.csv',offsets)
    speeds=[dict(engine_rpm=r,legacy_alternator_rpm=round(2.68*r,2),illustrative_shared_rpm=round(1.8*r,2),
                 verified_retrofit_rpm=None) for r in (760,800,840,860,880,900,1500,3000,5750,6720)]
    assert speeds[1]['legacy_alternator_rpm']==2144
    save_csv('drive-rpm.csv',speeds)
    tmp=Usd.Stage.CreateInMemory()
    G.SetStageMetersPerUnit(tmp,1.)
    G.SetStageUpAxis(tmp,'Z')
    tmp.SetDefaultPrim(G.Xform.Define(tmp,'/Turbo').GetPrim())
    add_overlay(tmp)
    tmp.GetRootLayer().Export(str(HERE/'drive.usda'))
    print(record)
if __name__=='__main__':run()
