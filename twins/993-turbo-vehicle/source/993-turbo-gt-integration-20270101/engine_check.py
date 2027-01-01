"""Independent readback of the R4 engine in memory or in an exported R4 stage."""
import csv,sys
from pathlib import Path
import numpy as np
from pxr import Usd,UsdGeom as G
import fcl
from build import PRE, Builder, source
sys.path.insert(0,str(PRE.parent/'993-turbo-mounts-20261230'))
from clash import Surface
if len(sys.argv)==1:
    from engine import install
    s=source()
    install(Builder(s))
else:s=Usd.Stage.Open(sys.argv[1])
e='/Turbo/Engine/'
def vertices(name):
    g=G.Mesh.Get(s,e+name)
    return np.array(g.GetPointsAttr().Get())*1000

belt=vertices('Belts0/AccessoryLoops')
assert np.allclose([belt[:,0].min(),belt[:,0].max()],[-306.75,-297.25])
pairs=[('Fan0/CoolingBlades','Duct0/Shroud')]
for name,y in [('L',442),('R',-442)]:
    for kind,x,n in [('Compressor',-14,12),('Turbine',-147,24)]:
        part='Rotors0/'+kind+name+'Wheel'
        v=vertices(part)
        tip=v[np.isclose(v[:,0],x,atol=.001)]
        radii=np.linalg.norm(tip[:,1:]-[y,-116],axis=1)
        assert np.isclose(radii.max(),25,atol=.001)
        assert len(np.unique(np.round(tip[np.isclose(radii,25,atol=.001)],3),axis=0))==n
        pairs.append((part,'K160/'+kind+name))
    pairs.append(('Rotors0/CommonShaft'+name,'K160/BearingPair'+name))
for i in range(1,7):
    for letter in 'IE':
        path='Valve'+letter+str(i)+'0/Retainer'+letter+str(i)
        pairs.append((path,'Valves0/Retainers'))
for part in ('SumpScavenge','ReturnScavenge','Pressure','Pumps'):
    for side in 'LR':pairs.append(('Oil0/'+part,'Case'+side+'0/Shell'+side))
shapes={}
for k in {a for pair in pairs for a in pair}:
    g=G.Mesh.Get(s,e+k)
    shapes[k]=g.GetPrim(),Surface(vertices(k),np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))
samples={k:[] for k in pairs}
for t in np.arange(241)*2.5:
    cache=G.XformCache(t)
    for prim,surf in shapes.values():
        T=np.array(cache.GetLocalToWorldTransform(prim))
        surf.obj.setTransform(fcl.Transform(T[:3,:3].T,T[3,:3]*1000))
    for k in pairs:
        if t and k[0].startswith('Oil0'):continue
        d=fcl.distance(shapes[k[0]][1].obj,shapes[k[1]][1].obj,fcl.DistanceRequest(),fcl.DistanceResult())
        samples[k].append(max(d,0))
with open('engine_pairs.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['component','against','samples','min_model_mm','contact_count','verified_gap_mm'])
    for pair,values in samples.items():
        w.writerow([*pair,len(values),round(min(values),5),sum(d<.001 for d in values),None])
assert sum(map(len,samples.values()))==241*19+8
print('Pairs containing one or more contacts:',[k for k,v in samples.items() if min(v)<.001])
