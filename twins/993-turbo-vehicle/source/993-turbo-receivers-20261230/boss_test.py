"""Evaluate four explicitly unmeasured case-face hypotheses, independently of bracket placement."""
from meshdata import *
import trimesh, csv
pads=here/'pads'
pads.mkdir(exist_ok=True)
gauges={file.stem:trimesh.load(file) for file in (here/'gauges').glob('*.stl')}
assert len(gauges)==4 and all(g.is_volume for g in gauges.values())
rows=[]
case={key[-1]:trimesh.Trimesh(v,t) for key,v,t in meshes() if key.endswith(('ShellL','ShellR'))}
# Assumptions independent of the holes. Rough lateral and vertical zones on the
# display shell, never inferred from the bracket, photographs or a scaled PET.
for side,s in [('L',1),('R',-1)]:
    shell=case[side]
    halves=shell.split(only_watertight=False)
    for kind,y,z,projection in [('Outer',s*86,-84,95),('Lower',s*32,-126,36 if s>0 else 59)]:
        label=side+'_'+kind
        p=shell.ray.intersects_location([[-500,y,z]],[[1,0,0]],multiple_hits=False)[0]
        assert p.shape==(1,3)
        seat=p[0]-[15,0,0]
        raw=gauges['Seat'].copy().apply_translation(seat)
        # Trim the inner end to the closed crankcase mesh only, preserving other conflicts.
        pad=raw
        for h in halves:
            if np.all(h.bounds[1]>pad.bounds[0]) and np.all(h.bounds[0]<pad.bounds[1]):
                pad=pad.difference(h,engine='manifold')
        assert 0<pad.volume<raw.volume and pad.is_volume and pad.body_count==1
        stud=gauges['Stud'+str(projection)].copy().apply_translation(seat)
        assert abs(stud.extents[0]-projection)<.001
        for obj,key in [(pad,'Boss'),(stud,'Probe')]:
            obj.export(pads/(key+'_'+label+'.stl'))
        rows.append(dict(test=label,case_mesh_x=p[0,0],assumed_face_x=seat[0],assumed_y=y,assumed_z=z,
                         probe_mm=projection,tip_x=stud.bounds[0,0],verified=False))
# Compare only after placement. STEP bore locations come from the previous independent readback.
with open(old/'step_sites.csv') as stream:
    bores=[r for r in csv.DictReader(stream)if r['interface']=='bracket_to_engine']
for a in rows:
    y,z=a['assumed_y'],a['assumed_z']
    b,=[r for r in bores if float(r['local_y_mm'])*y>0 and (float(r['local_z_mm'])<-120)==(z<-100)]
    a['to_bore_axis_mm']=np.hypot(y-float(b['local_y_mm']),z-float(b['local_z_mm']))
    a['short_of_near_plane_mm']=a['tip_x']-float(b['axial_max_mm'])
    assert a['to_bore_axis_mm']>0.55 and a['short_of_near_plane_mm']>0
with open(here/'projected.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0])
    w.writeheader()
    w.writerows(rows)
