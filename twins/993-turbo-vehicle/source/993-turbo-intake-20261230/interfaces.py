"""Check the displayed meshes only. No scan or hardware fits inferred here."""
import csv
import numpy as np
from scipy.spatial import cKDTree
import manifold3d as md
from details import write


def solid(mesh):
    obj=md.Manifold(md.Mesh(np.asarray(mesh.vertices,dtype='float32'),np.asarray(mesh.faces,dtype='uint32')))
    assert obj.status()==md.Error.NoError and not obj.is_empty()
    return obj


def mounts(base,extras,audit):
    parts={name:pieces for _,name,_,pieces in base+extras}
    report=[]
    for row in csv.DictReader(open('assembly24.csv')):
        key=row['group']
        item=parts[key][int(row['piece'].split('-')[1])-1]
        part=solid(item)
        links=audit[row['pet_rows'].split()[0]]
        targets=({row['host']}|set(links['related'].split()))-{key}
        gap=10.
        partner=''
        overlaps=[]
        for name in sorted(targets):
            for m in parts[name]:
                a,b=m.bounds
                low,high=item.bounds
                if np.any((a-high>gap)|(low-b>gap)):continue
                mate=solid(m)
                dist=part.min_gap(mate,10.)
                if dist<gap:
                    gap,partner=dist,name
                if dist<.001:
                    common=part^mate
                    assert common.status()==md.Error.NoError
                    if common.volume()>.01:overlaps.append((name,common.volume()))
        state='overlap' if overlaps else 'gap' if gap>.05 else 'near'
        report.append(dict(piece=row['piece'],frame=row['frame'],checked_meshes=' '.join(sorted(targets)),
            closest_mesh=partner,display_gap_mm=round(gap,5) if partner else None,
            max_pair_intersection_mm3=round(max((v for _,v in overlaps),default=0),4),
            intersecting_meshes=' '.join(sorted({k for k,v in overlaps})),screen=state,
            measured_mount_mm=None,verified_fit=None))
    assert len(report)==24
    write('mount_screen.csv',report)


def samples(points):
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
    assert np.all(np.diff(arc)>0)
    t=np.linspace(0,arc[-1],int(arc[-1])+2)
    return cKDTree(np.stack([np.interp(t,arc,a) for a in points.T],axis=1)),t


def clearances(wires,routes,base):
    points={}
    for file in ('stations.csv','bundle_stations.csv'):
        for row in csv.DictReader(open(file)):
            points.setdefault(row['name'],[]).append([float(row[k+'_mm']) for k in 'xyz'])
    trees={k:samples(np.array(v)) for k,v in points.items()}
    # Every rotating submesh fits inside its full-X solid cylinder at all angles.
    bands=[]
    for group,name,_,parts in base:
        if group not in ('Flywheel','Clutch'):continue
        for m in parts:
            radius=np.linalg.norm(m.vertices[:,1:],axis=1).max()
            bands.append((name,*m.bounds[:,0],radius))
    swept=[]
    for run in routes+wires:
        if run.get('frame')=='rack-local':continue
        tree,t=trees[run['name']]
        x,y,z=tree.data.T
        radii=np.hypot(y,z)
        ds=np.stack([np.hypot(np.maximum(0,np.maximum(lo-x,x-hi)),np.maximum(0,radii-rad))
                     for _,lo,hi,rad in bands])
        j,i=np.unravel_index(ds.argmin(),ds.shape)
        gap=ds[j,i]-run['display_od_mm']/2
        swept.append(dict(path=run['name'],limiting_display_mesh=bands[j][0],arc_mm=round(t[i],2),
             sampled_mm=round(gap,4),lower_bound_display_mm=round(gap-(t[1]-t[0])/2,4),verified_clearance_mm=None))
    write('rotating_screen.csv',sorted(swept,key=lambda r:r['sampled_mm']))
    def compare(h,wire,left):
        a,t=trees[h['name']]
        b,u=trees[wire['name']]
        d,i=a.query(b.data)
        j=d.argmin()
        gap=d[j]-(h['display_od_mm']+wire['display_od_mm'])/2
        return {left:h['name'],'bundle':wire['name'],left+'_arc_mm':round(t[i[j]],2),
                'bundle_arc_mm':round(u[j],2),'display_gap_mm':round(gap,3),
                'lower_bound_display_mm':round(gap-(t[1]+u[1])/2,3),
                'screen':'overlap' if gap<0 else 'review' if gap<5 else 'separated',
                'measured_clearance_mm':None}
    hose_pairs=[compare(h,w,'hose') for h in routes if h['frame']=='engine study' for w in wires]
    write('hose_wiring.csv',sorted(hose_pairs,key=lambda r:r['display_gap_mm']))
    cable_pairs=[]
    for i,a in enumerate(wires):
        for b in wires[i+1:]:
            r=compare(a,b,'first_bundle')
            # Coincident stations flag possible joins, never electrical connectivity.
            pa,pb=(set(map(tuple,points[k['name']])) for k in (a,b))
            r['shared_stations']=len(pa & pb)
            cable_pairs.append(r)
    write('wiring_pairs.csv',sorted(cable_pairs,key=lambda r:r['display_gap_mm']))
