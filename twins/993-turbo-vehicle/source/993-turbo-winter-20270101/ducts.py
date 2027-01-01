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

PARTS={**revised()['GTS'],'Cassette':[385,-382,379,220,460,220],
       'QuadPass':[440,90,378,130,370,275],'Flash':[618,-150,375,85,85,180]}
def lamp():
    path=guide()[1]
    path[5]=[470,477,679]
    path[6]=[555,484,424]
    return path
# Each section is a ruled plane defined by two XZ points and the lateral interval.
# Removable panel concept. Lip sections face up, outside-coil faces normal to X.
INLET=[
 [700, 547, 783, 488.9, 47, 390],
 [681, 550, 753, 436, 52, 392],
 [648, 572, 711, 409, 67, 395],
 [617, 604, 662, 395, 79, 405],
 [594, 628, 614, 388, 99, 420],
 [570, 650, 570, 381, 115, 435]]
OUTLET=[
 [440, 628, 440, 403, 115, 435],
 [432, 636, 405, 432, 115, 433],
 [426, 644, 380, 481, 112, 425],
 [422, 652, 363, 539, 103, 410],
 [424, 661, 341, 596, 93, 391],
 [427, 665, 306, 644, 86, 372],
 [440, 680, 284, 711.2, 83, 356]]
def station_rings(spec,wall):
    u=np.linspace(0,len(spec)-1,4*(len(spec)-1)+1)
    params=PchipInterpolator(np.arange(len(spec)),spec,axis=0)(u)
    # Rounded rectangle, same ordering along both ducts. Wall is a local section inset.
    rings=[]
    for j0,(X,Z,A,B,l,h) in enumerate(params):
        inset=wall
        if spec is OUTLET and wall:
            inset=np.interp(u[j0],[0,1,2,3,4,5,6],[4,6,6,5,5,4,4])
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
    # Planar lips avoid twisting a flat end cap through the curved skin.
    ring=rings[0 if feed else -1]
    ring[:,2]=547+(700-ring[:,0])*.70 if feed else 680+(440-ring[:,0])*.20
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
