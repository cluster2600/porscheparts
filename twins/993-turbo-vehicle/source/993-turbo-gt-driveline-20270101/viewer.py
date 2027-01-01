"""Export both actual USD compositions and sample their shared timeline."""
import base64,csv,json,hashlib
from pathlib import Path
import numpy as np
from pxr import Usd,UsdGeom as G,UsdShade
import trimesh as tm

def encode(a,d):
    return base64.b64encode(np.ascontiguousarray(a,dtype=d).tobytes()).decode()

poses={}
objects={}
for mask,design in enumerate(('Standard','GTSleeper'),1):
    s=Usd.Stage.Open(design+'.usdc')
    assert G.GetStageMetersPerUnit(s)==1.0
    caches=[G.XformCache(t) for t in range(0,601,5)]
    frame={}
    for p in s.Traverse():
        if not (p.IsA(G.Mesh) or p.IsA(G.Cylinder) or p.IsA(G.Sphere)):continue
        g=G.Gprim(p)
        if g.ComputeVisibility()=='invisible' or g.ComputePurpose()=='guide':continue
        path=str(p.GetPath())
        parent=p if G.Xformable(p).GetOrderedXformOps() else p.GetParent()
        if parent not in frame:
            mats=np.array([c.GetLocalToWorldTransform(parent) for c in caches])
            mats[:,3,:3]*=1000
            if np.array_equal(mats,np.broadcast_to(mats[0],mats.shape)):mats=mats[:1]
            assert np.isfinite(mats).all()
            key=encode(mats,'<f4')
            frame[parent]=poses.setdefault(key,len(poses))
        if p.IsA(G.Mesh):
            sh=G.Mesh(p)
            assert np.all(np.asarray(sh.GetFaceVertexCountsAttr().Get())==3)
            v=np.asarray(sh.GetPointsAttr().Get())
            f=np.asarray(sh.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
            n=np.asarray(sh.GetNormalsAttr().Get())
            if n.shape!=v.shape:n=tm.Trimesh(v,f,process=False).vertex_normals
        else:
            if p.IsA(G.Cylinder):
                sh=G.Cylinder(p)
                geom=tm.creation.cylinder(sh.GetRadiusAttr().Get(),sh.GetHeightAttr().Get(),sections=18)
                axis='XYZ'.index(sh.GetAxisAttr().Get())
                if axis!=2:geom.apply_transform(tm.geometry.align_vectors([0,0,1],np.eye(3)[axis]))
            else:geom=tm.creation.icosphere(subdivisions=2,radius=G.Sphere(p).GetRadiusAttr().Get())
            v,n,f=geom.vertices,geom.vertex_normals,geom.faces
        assert v.shape==n.shape and np.isfinite(v).all() and np.isfinite(n).all() and f.min()>=0 and f.max()<len(v),path
        dc=g.GetDisplayColorAttr().Get()
        if dc:col=dc[0]
        else:
            mat=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]
            col=next((q.GetAttribute('inputs:diffuseColor').Get() for q in mat.GetPrim().GetChildren() if q.GetAttribute('inputs:diffuseColor')),None) if mat else None
            assert col is not None,path
        rgb=bytes(np.rint(255*np.clip(col,0,1)**(1/2.2)).astype('u1')).hex()
        item=dict(name=p.GetName(),path=path,frame=frame[parent],kind=path.split('/')[2],rgb=rgb,
                  p=encode(v*1000,'<f4'),n=encode(np.rint(np.clip(n,-1,1)*127),'i1'),f=encode(f,'<u4'))
        key=hashlib.sha256(json.dumps(item).encode()).digest()
        if key in objects:objects[key]['mask']|=mask
        else:objects[key]=dict(mask=mask,**item)
    print(design,len(frame),len(objects),len(poses))
assert {k['mask'] for k in objects.values()}=={1,2,3}
def rows(name):
    with open(name) as f:return list(csv.DictReader(f))
def load(name):return json.loads(Path(name+'.json').read_text())
# Use the subset face indices of the composed GT car. Only the interactive
# study view colours shared edge vertices. Neither USD exterior is repainted.
body=next(o for o in objects.values() if o['path']=='/Turbo/Exterior/body')
assert body['mask']==3
g=G.Mesh.Get(s,body['path'])
idx=np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
colors=np.tile([166,175,185],(len(g.GetPointsAttr().Get()),1))
for key,tint in dict(SlickRoof='227c80',RearQuarters='307587',FrontWings='427d92',Bonnet='c5804f',StockSpoiler='223f54').items():
    subset=G.Subset.Get(s,body['path']+'/'+key)
    indices=np.array(subset.GetIndicesAttr().Get())
    assert len(indices)>20 and indices.min()>=0 and indices.max()<len(idx)
    colors[idx[indices]]=list(bytes.fromhex(tint))
body['paint']=encode(colors,'u1')
brief=load('brief')
links=[]
for r in brief:
    q=s.GetPrimAtPath('/Turbo/Programme/'+r['id'])
    rep=q.GetAttribute('study:representation').Get()
    if rep:
        r['representation']=rep
        links.append(dict(id=r['id'],title=r['title'],representation=rep,
                          inspection_context=str(q.GetRelationship('study:inspect').GetTargets()[0]),check=r['check']))
assert len(links)==50
with open('coverage.csv','w',newline='') as out:
    table=csv.DictWriter(out,fieldnames=links[0].keys())
    table.writeheader()
    table.writerows(links)
assert hashlib.sha256(Path('GTSleeper.usdc').read_bytes()).hexdigest()==load('powertrain-combined')['source_sha256']
sweep=rows('sweep.csv')
assert len(sweep)==40 and all(r['physical_mm']=='' for r in sweep)
before=rows('../993-turbo-gt-sleeper-20270101/powertrain-combined-checks.csv')
flagged={r['against'] for r in before if r['status']=='unresolved'}
now=rows('powertrain-combined-checks.csv')
review=[dict(r,prior=r['against'] in flagged) for r in now if r['against'] in flagged or r['status']=='seat']
assert len(flagged)==20 and sum(r['prior'] for r in review)==20
assert all(r['status'] in ('separated','seat') for r in review) and len(review)==21
assert load('powertrain-combined')['unresolved_contacts']==0
assert not load('induction-sweep')['contacts']
extra=rows('internal.csv')
assert len(extra)==74 and not any(int(r['revised_contact_samples']) for r in extra)
assert not any(int(r['gt_contact_samples']) for r in sweep)
assert [(r['changed'],r['against']) for r in rows('secondary.csv') if r['contact']=='new']==[('Wiring0/EngineLoom','Sensors0/BoostSender')]
assert load('awd')['capacity_verified'] is False and load('awd')['verified_capacity_Nm'] is None
with open('routing-review.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=review[0].keys());w.writeheader();w.writerows(review)
data=dict(review=review,loads=rows('awd_comparison.csv'),options=rows('upgrades.csv'),awd=load('awd'),sweep=sweep,poses=list(poses),objects=list(objects.values()),brief=brief,spec=load('performance'),ai=load('learning'),
          rank=rows('learning_importance.csv'))

original=Path('../993-turbo-intake-20261230/vehicle.in').read_bytes()
assert hashlib.sha256(original).hexdigest()=='228ba7a09768c89baebf96a2d65ae1f176cde6986ba9909daff9fc0bdd685f3a'
src=original.decode().splitlines()
def lines(a,b):return '\n'.join(src[a-1:b])
renderer=lines(86,292).replace('objects.push({material:', 'objects.push({mask:o.mask,path:o.path,material:')
renderer=renderer.replace('uniform vec3 lacquer;', 'uniform vec3 lacquer;uniform bool zones;').replace('pow(lacquer,','pow(zones&&finish==1?colour:lacquer,').replace("'lacquer','pivot'", "'lacquer','zones','pivot'")
# A removable section in the renderer leaves the USD meshes intact.
plane=float(np.array(G.XformCache(0).GetLocalToWorldTransform(s.GetPrimAtPath('/Turbo/Engine/liner1')))[3,0]*1000)
renderer=renderer.replace('if(section&&finish==1',f'if(section&&(P.x>{plane:.4f}||P.x<{plane-54:.4f}||P.y< -68.))discard; if(section&&finish==1')
draw=lines(294,300).replace('1.5,Math.min','1,Math.min')
depth=lines(324,344).replace('&&!ghost','')
glass=lines(361,364).replace('objects.find','visible.find')
out=Path('page.in').read_text()
for k,v in [('RENDER',renderer),('DRAW',draw),('DEPTH',depth),('GLASS',glass),('PAYLOAD',json.dumps(data,separators=(',',':')).replace('</',r'<\/'))]:
    assert out.count('@@'+k+'@@')==1
    out=out.replace('@@'+k+'@@',v)
Path('index.html').write_text(out)
print(len(out),'characters')
