"""Check candidate unmeasured high-current service paths against assembly meshes."""
from audit import *
from electrical import route
import csv,itertools
from probe import read
m=read(Usd.Stage.Open('GTSleeper.usdc'))
old=np.array(json.loads(next(r for r in csv.DictReader(open('branches.csv')) if r['branch']=='StarterFeed')['polyline_mm']))
origin=np.array([-2667.772849,0,392.916892])
def screen(pts):
    g=route(pts,5)
    a=Surface(g.vertices-origin,g.faces)
    return [n for n,q in m.items() if 'GT/Components/CustomLoom/' not in n and 'GT/Components/LoomAudit/' not in n and (a.lo<=q.hi).all() and (a.hi>=q.lo).all() and fcl.collide(a.obj,q.obj,fcl.CollisionRequest(),fcl.CollisionResult())]
variants=[]
for y,z,side in itertools.product([230,315,370,410],[300,333,360], [213,286,393,512]):
    pts=[old[0].tolist(),[359,-330,312],[350,y,z],[133,y,z],[-234,y,z],[-526,side,296],[-810,side,288],[-1380,side,283],[-1840,side,283],[-2220,222,318],[-2280,189,317],[-2328,161,305]]
    hits=screen(pts)
    if not any(k in hits for k in ('Exterior/body','Fluid/FuelReference','Powertrain/FrontDrive','Powertrain/Gearcase')):
        variants.append((len(hits),sum(np.linalg.norm(np.diff(pts,axis=0),axis=1)),pts,hits))
print('clear of body, tank and transmission surfaces',len(variants))
print(sorted(variants)[:1])
