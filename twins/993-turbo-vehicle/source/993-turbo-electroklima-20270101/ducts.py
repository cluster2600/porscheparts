"""Packaging model in axle-frame mm. All positions and duct sections are trial values."""
import csv, sys, json, hashlib, os
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
import trimesh as tm
import fcl
OUT=Path(__file__).resolve().parent
BASE=OUT.parent/'993-turbo-hvac-20261230'
sys.path.insert(0,str(BASE))
from routes import guide,revised,stress,objects,box,Surface,closest,separation,scan,tyre_cases,susp,footprint
from pxr import Usd,UsdGeom as G
def table(name,data):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0].keys())
        w.writeheader()
        w.writerows(data)
def source_check():
    reference = Path(os.environ.get('TWIN_HVAC_REFERENCE',BASE)).expanduser()
    assert scan.sha(reference/'SHA256SUMS')=='6f142db4cd289221bdbc79e86aec48194503e01c3b19c3b4a4ce79067dc09b66'
    for line in (reference/'SHA256SUMS').read_text().splitlines():
        pin,name=line.split('  ',1)
        assert scan.sha(reference/name)==pin,name
        if name in {'routes.py','geometry.py','selection.py','Base.usdc','Vehicle.usda','audit.json'}:
            assert scan.sha(BASE/name)==pin,name
    assert json.loads((BASE/'audit.json').read_text())['registration_964_to_993'] is None

PARTS={**revised()['GTS'],'Cassette':[385,-382,365,220,460,220],
       'QuadPass':[430,90,365,130,370,275],'Flash':[625,-175,350,85,85,180]}
def lamp():
    path=guide()[1]
    path[5]=[470,477,679]
    path[6]=[555,484,424]
    return path
# Each section is a ruled plane defined by two XZ points and the lateral interval.
# Intake runs from behind the centre grille to the front face of the coil.
INLET=[
 [860, 272, 860, 209, -205, 235],
 [826, 340, 826, 208, -190, 253],
 [780, 403, 780, 226, -96, 286],
 [735, 465, 735, 268, 9, 326],
 [685, 515, 685, 303, 100, 350],
 [628, 562, 628, 324, 109, 369],
 [596, 591, 596, 340, 112, 373],
 [576, 615, 576, 357, 112, 399],
 [560, 637, 560, 368, 115, 435]]
# Far wall and short inner radius turn the flow down towards the undertray.
OUTLET=[
 [430, 615, 430, 390, 115, 435],
 [395, 608, 424, 379, 149, 457],
 [367, 580, 421, 365, 181, 474],
 [349, 525, 421, 351, 193, 448],
 [328, 462, 422, 342, 204, 432],
 [309, 405, 427, 322, 213, 423],
 [302, 350, 438, 300, 211, 420],
 [298, 300, 467, 265, 197, 420],
 [300, 230, 504, 221, 175, 417],
 [312, 168, 539, 168, 164, 415]]
def station_rings(spec,wall):
    u=np.linspace(0,len(spec)-1,4*(len(spec)-1)+1)
    params=PchipInterpolator(np.arange(len(spec)),spec,axis=0)(u)
    # Rounded rectangle, same ordering along both ducts. Wall is a local section inset.
    rings=[]
    for j0,(X,Z,A,B,l,h) in enumerate(params):
        inset=wall
        if spec is OUTLET and wall:
            inset=np.interp(u[j0],[0,1,2,3,4,5,6,8,9],[4,8,12,12,10,7,5,4,4])
        d=np.array([X-A,Z-B])
        length=np.linalg.norm(d)
        mid=np.array([(X+A)/2,(Z+B)/2])
        radius=min(20.,length*.24)
        pts=[]
        for j in range(4):
            t=np.linspace(j*np.pi/2,(j+1)*np.pi/2,7)
            q=np.stack([np.cos(t),np.sin(t)],axis=1)
            corner=np.sign(q[3])*np.array([(h-l)/2-radius,length/2-radius])
            y,z=(corner+(radius-inset)*q).T
            x,zz=(mid+z[:,None]*d/length).T
            pts.extend(zip(x,y+(l+h)/2,zz))
        rings.append(pts)
    return np.asarray(rings)
def mouths(rings,body,feed):
    # Raycast the uncut skin, keep a short, explicit stand-off for an unknown seal.
    axis=0 if feed else 2
    order=[1,2,0] if feed else [0,1,2]
    tri=body.v[body.f][:,:,order]
    tri=tri[(tri[:,:,2].max(1)>820) if feed else (tri[:,:,2].min(1)<215)]
    for v in rings[0 if feed else -1]:
        hit,z=scan.ray_tri(tri,*v[order[:2]])
        assert hit.any()
        v[axis]=max(z[hit])-14 if feed else min(z[hit])+6
    return rings
def loft(rings,loop):
    n,m,_=rings.shape
    faces=[]
    for i in range(n if loop else n-1):
        j=(i+1)%n
        for k in range(m):
            l=(k+1)%m
            a,b,c,d=i*m+k,i*m+l,j*m+l,j*m+k
            faces.extend([[a,b,c],[c,d,a]])
    if not loop:
        for k in range(1,m-1):
            faces.extend([[0,k+1,k],[(n-1)*m,(n-1)*m+k,(n-1)*m+k+1]])
    mesh=tm.Trimesh(rings.reshape(-1,3),np.array(faces),process=False)
    if mesh.volume<0:mesh.invert()
    assert mesh.is_volume and mesh.is_watertight and mesh.is_winding_consistent
    return mesh
def build(body):
    result={}
    for label,spec in [('Supply',INLET),('Discharge',OUTLET)]:
        outer,inner=[mouths(station_rings(spec,t),body,label=='Supply') for t in (0.,4.)]
        wall=loft(np.concatenate([outer,inner[::-1]]),True)
        full=loft(outer,False)
        air=loft(inner,False)
        assert wall.euler_number==0 and full.euler_number==air.euler_number==2
        result[label]=(wall,full,inner)
    return result
def body_checks(shapes,obs):
    out=[]
    obs.update(stress(obs))
    del obs['Loom/LeftLamps']
    for label,(_,mesh,_) in shapes.items():
        s=Surface(mesh.vertices,mesh.faces)
        d={n:separation(s.obj,o.obj) for n,o in obs.items() if o.hi[0]>=-100}
        d.update({k:separation(s.obj,box(np.array(b,float))) for k,b in PARTS.items()})
        d['NewLamps']=closest(lamp(),{'guide':s.obj})['guide']
        for n,gap in d.items():out.append(dict(duct=label,obstacle=n,gap_mm=round(gap,4),measured_mm=None))
        print(label,'nearest',sorted(d.items(),key=lambda q:q[1])[:9],flush=True)
    table('duct_pairs.csv',out)
if __name__=='__main__':
    source_check()
    obs=objects()
    shape=build(obs['Exterior/body'])
    body_checks(shape,obs)
