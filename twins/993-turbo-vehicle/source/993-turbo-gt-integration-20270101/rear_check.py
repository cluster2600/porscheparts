"""GTFlatFan archive readback. Test seams and rigid model distances in world millimetres."""
import csv,json,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import trimesh as tm
from pxr import Usd,UsdGeom as G
from probe import Surface,fcl
import quarter_cut,grille_cut,igl
from cooling_bridge import GUIDES,FEEDS
from flat_fan import RIG
from rear_intake import ROOT,TRUMPET,HASH

if not __debug__:raise RuntimeError('Use assertions')
s=Usd.Stage.Open('GTFlatFan.usdz')
quarter_cut.verify(s,deck=True)
deck=grille_cut.verify(s)
combined=Usd.Stage.Open('Twins.usdz')
combined.SetEditTarget(combined.GetSessionLayer())
variants=combined.GetDefaultPrim().GetVariantSet('design')
assert variants.SetVariantSelection('GTFlatFan')
paths=[str(p.GetPath()) for p in s.GetPrimAtPath(ROOT).GetChildren()]
for path in paths+GUIDES+[FEEDS,grille_cut.BACK,TRUMPET,quarter_cut.SHELL,quarter_cut.STRIPE]:
    for key in ('points','faceVertexIndices','faceVertexCounts','normals'):
        assert s.GetPrimAtPath(path).GetAttribute(key).Get()==combined.GetPrimAtPath(path).GetAttribute(key).Get()
for selection in ('GTAlternative','GTSleeper','Standard'):
    assert variants.SetVariantSelection(selection) and not combined.GetPrimAtPath(ROOT)
    assert not combined.GetPrimAtPath(FEEDS) and combined.GetPrimAtPath(grille_cut.SEALS)
print('Archive comparison passed for intake, shell, backing and guide meshes. Three original selections have no intake override.')
assert s.GetPrimAtPath(ROOT).GetAttribute('study:referenceSHA256').Get()==HASH
cache=G.XformCache(0)
def mesh(path):
    g=G.Mesh.Get(s,path)
    T=np.array(cache.GetLocalToWorldTransform(g.GetPrim()))
    v=(np.array(g.GetPointsAttr().Get())@T[:3,:3]+T[3,:3])*1000
    return tm.Trimesh(v,np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3),process=False)
parts={p.GetName():mesh(str(p.GetPath())) for p in s.GetPrimAtPath(ROOT).GetChildren()}
parts['IntakeTrumpet']=mesh(TRUMPET)
assert len(parts)==9 and all(m.is_winding_consistent and m.area_faces.min()>0 for m in parts.values())
def boundary(m):
    return m.edges[tm.grouping.group_rows(m.edges_sorted,require_count=1)]
def seam(a,b,count):
    p,q=parts[a],parts[b]
    x,y=boundary(p),boundary(q)
    d,j=cKDTree(q.vertices[y].mean(1)).query(p.vertices[x].mean(1))
    ok=d<.001
    assert int(ok.sum())==len(set(j[ok]))==count,(a,b,ok.sum())
    # Opposite traversal must agree at BOTH ends of each edge.
    e=p.vertices[x[ok]]-q.vertices[y[j[ok],::-1]]
    worst=float(np.linalg.norm(e,axis=2).max())
    assert worst<.001,(a,b,worst)
    return dict(upstream=a,downstream=b,matched_edges=count,max_model_error_mm=worst)
seams=[seam('CarbonSocket','CarbonBridge',128),seam('CarbonBridge','CarbonDrop',64),seam('CarbonDrop','IntakeTrumpet',64)]
chain=tm.util.concatenate([parts[n] for n in ['CarbonSocket','CarbonBridge','CarbonDrop','IntakeTrumpet']])
# Index only coincident rim pairs, leaving nearby interior tessellation unchanged.
edge=np.unique(boundary(chain))
ij=cKDTree(chain.vertices[edge]).query_pairs(.001,output_type='ndarray')
assert len(ij)==256 and len(np.unique(ij))==512
remap=np.arange(len(chain.vertices))
remap[edge[ij[:,1]]]=edge[ij[:,0]]
chain.faces=remap[chain.faces]
chain.remove_unreferenced_vertices()
assert chain.is_winding_consistent and chain.body_count==1 and chain.euler_number==-7
rim=boundary(chain)
loops=tm.graph.connected_components(rim)
assert len(loops)==5 and sum(len(p)==64 for p in loops)==3
feeds=mesh(FEEDS)
assert feeds.is_volume and feeds.body_count==2 and feeds.euler_number==0
# The two additional rims seat on the outer walls of the through tubes.
ports=np.concatenate([p for p in loops if len(p)!=64])
edge=rim[np.isin(rim[:,0],ports)]
assert len(ports)==len(edge)
samples=np.vstack([chain.vertices[ports],chain.vertices[edge].mean(1)])
seat_error=float(np.sqrt(igl.point_mesh_squared_distance(samples,feeds.vertices,feeds.faces)[0].max()))
assert seat_error<.001,seat_error
print('Tube seating error, mm',seat_error)
def dist(a,b):
    return max(0.,fcl.distance(a.obj,b.obj,fcl.DistanceRequest(),fcl.DistanceResult()))
def surface(m):return Surface(m.vertices,m.faces)
bridges=[surface(parts[k]) for k in ['CarbonBridge','CarbonDrop']]
checks={}
feed_gaps={}
for group,paths in {
    'fan_inlet':[RIG+'/LowBell'],'spinner':[RIG+'/Spinner'],
    'lid_rail':['/Turbo/GT/Components/Decklid/LeadingSill'],
    'exterior':['/Turbo/Exterior/body'],'rear_seat_shelf':['/Turbo/Cabin/SeatsParcel'],
    'left_charge_core':['/Turbo/Engine/Charge0/Left'+a for a in ['Hot','Cold','Plates','Fins','Cheeks','Adapter']],
    'right_charge_core':['/Turbo/Engine/Charge0/Right'+a for a in ['Hot','Cold','Plates','Fins','Cheeks','Adapter']],
}.items():
    probes=[surface(mesh(path)) for path in paths]
    checks[group]=round(min(dist(a,b) for a in bridges for b in probes),5)
    feed_gaps[group]=round(min(dist(surface(feeds),b) for b in probes),5)
    assert min(checks[group],feed_gaps[group])>0
assert checks['fan_inlet']>50 and feed_gaps['fan_inlet']>20
guide_gaps={}
for path,targets in zip(GUIDES,[[RIG+'/LowBell',RIG+'/Spinner'],['/Turbo/Engine/Charge0/LeftCheeks'],['/Turbo/Engine/Charge0/RightCheeks','/Turbo/Loom/Decklid']]):
    g=mesh(path)
    assert g.is_winding_consistent and g.body_count==1 and g.euler_number==0
    assert len(tm.graph.connected_components(boundary(g)))==2
    for target in targets+[grille_cut.BACK,grille_cut.SHELL,'/Turbo/GT/Components/Decklid/LeadingSill']:
        gap=dist(surface(g),surface(mesh(target)))
        assert gap>0
        guide_gaps[path.split('/')[-1]+' to '+target]=round(gap,5)
with open('contacts.csv') as f:
    contacts=[x for x in csv.DictReader(f) if x['design']=='GTFlatFan' and
              any(x[k].startswith(ROOT+'/') or x[k] in [TRUMPET,FEEDS,*GUIDES] for k in ['mesh','against'])]
assert {(x['mesh'],x['against']) for x in contacts if x['relation']=='review'}=={
    (FEEDS,ROOT+'/CarbonBridge'),(ROOT+'/QuarterRubber','/Turbo/Exterior/body'),(TRUMPET,'/Turbo/Engine/Induction0/CleanerBody')}
report=dict(archive_sha256=hashlib.sha256(Path('GTFlatFan.usdz').read_bytes()).hexdigest(),seams=seams,
            open_rings=['left inlet','right inlet','filter envelope'],static_surface_mm=checks,
            cooling_port_seat_error_mm=seat_error,feed_surface_mm=feed_gaps,guide_surface_mm=guide_gaps,deck_net_mm2=deck,
            touching_pairs=contacts,verified_clearance_mm=None,flow_kg_s=None,pressure_drop_Pa=None,power_change_kW=None)
Path('rear_intake.json').write_text(json.dumps(report,indent=2)+'\n')
print(seams)
print('Bridge and branch surface distances in mm',checks)
