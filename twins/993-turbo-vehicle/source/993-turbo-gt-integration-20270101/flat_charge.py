"""Paired charge coolers for the P02 flat fan only. Lengths in engine-local mm."""
import math, json, csv
from pathlib import Path
import numpy as np
import trimesh as tm
from engine import E, raw, replace, join, block, ring, CAL
from build import attr

X1,X2=-145.,109.
Y1,Y2=222.,322.
Z1,Z2=318.,373.
X=(X1+X2)/2
L=X2-X1
H=Z2-Z1
Z=(Z1+Z2)/2
FEED=(65.,196.)
HOT=(13.,348.)
TUBES=np.linspace(X1+7,X2-7,25)

def bore(x,y,a,b):
    return tm.creation.cylinder(radius=22,segment=((x,y,a),(x,y,b)),sections=48)

def transition(s):
    # Last run from (-10,420,196) ends at (10,354,278). Match its oblique face.
    axis=np.array([20,-66*s,82.])
    axis/=np.linalg.norm(axis)
    u=np.array([66.,20*s,0.])
    u/=np.linalg.norm(u)
    frames=[(np.array([10,354*s,278]),axis),(np.array([HOT[0],HOT[1]*s,Z1]),np.array([0,0,1]))]
    a=np.arange(48)[:,None]*(2*math.pi/48)
    loops=[p+r*(np.cos(a)*u+np.sin(a)*np.cross(n,u)) for r,idx in [(25,0),(25,1),(22,1),(22,0)] for p,n in [frames[idx]]]
    f=[]
    for i in range(4):
        for j in range(48):
            a,b,c,d=[k%4*48+l%48 for k,l in [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]]
            f.extend([[a,b,c],[a,c,d]])
    m=tm.Trimesh(np.vstack(loops),f)
    assert m.is_volume
    return m

def tank(s,hot):
    # Headers slotted to match individual tubes. Preserve the lid harness corner.
    if hot:
        outer=block((X,s*351,Z),(L,58,H))
        inner=block((X,s*351,Z),(L-4,54,H-4))
        x,y=HOT
    else:
        outer=block((X,s*196,Z),(L,52,H))
        inner=block((X,s*196,Z),(L-4,48,H-4))
        x,y=FEED
    if hot and s<0:
        outer=outer.difference(block((-107,-382,378),(146,100,78)))
        inner=inner.difference(block((-107,-382,378),(150,104,82)))
    slots=join([block((t,s*(323 if hot else 221),Z),(4,4,H-6)) for t in TUBES])
    m=outer.difference(inner).difference(slots).difference(bore(x,s*y,Z1-1,Z1+3))
    assert m.is_volume
    return m

def install(b):
    # Keep upstream risers and bay bellows. Supersede all original core detail and guides.
    for name in ('Cooler0','CoolerMount0','Joints0/GuideGasket','SleeperInduction/Distributor',
                 'SleeperInduction/Left/Feed','SleeperInduction/Left/Bands',
                 'SleeperInduction/Right/Feed','SleeperInduction/Right/Bands'):
        b.hide(E+name)
    for name in ('AirGuide','GuideSeal','CoreDepth','CoreFins','CoreRibs'):
        b.hide('/Turbo/Bay/'+name)
    b.links['Plenums']=[]
    b.links['ChargeCooling']=[E+'Charge0']
    assert b.stage.GetPrimAtPath('/Turbo/Programme/ChargeCooling').GetRelationship('study:inspect').SetTargets([E+'Charge0'])
    def add(name,m,c):
        assert m.is_volume,name
        return b.mesh('ChargeCooling',name,m,c,E+'Charge0')
    for s,side in [(1,'Left'),(-1,'Right')]:
        x,y=FEED
        y*=s
        path='SleeperInduction/'+side+'/Plenum'
        old=raw(b.stage,path)
        cap=block((62,s*177.5,230),(46,3.02,46))
        new=old.union(cap).difference(bore(x,y,267,272))
        assert new.is_volume and np.allclose(new.bounds,old.bounds,atol=.02)
        replace(b,'Plenums',path,new)
        b.mesh('Plenums','Drop',ring((x,y,271),(x,y,Z1),22,25),'828c95',E+'SleeperInduction/'+side)
        b.mesh('Plenums','Clips',join([ring((x,y,z),(x,y,z+6),25,27) for z in (276,Z1-11)]),'afb7bc',E+'SleeperInduction/'+side)
        # Realign the old horizontal clamp to the final inclined segment.
        clamp='Charge0/Clamps'+side[0]
        m=raw(b.stage,clamp)
        low=m.submesh([m.triangles[:,:,2].max(axis=1)<0],append=True,repair=False)
        end=np.array([10,354*s,278])
        d=np.array([20,-66*s,82])
        d=d/np.linalg.norm(d)
        replace(b,'ChargeCooling',clamp,join([low,ring(end-11*d,end-2*d,25.05,28)]))
        add(side+'Adapter',transition(s),'484f54')
        add(side+'Hot',tank(s,True),'888e93')
        add(side+'Cold',tank(s,False),'a6b2ba')
        # Twenty-five flat charge tubes along Y with free vertical cooling slots.
        cy=s*(Y1+Y2)/2
        plates=[]
        for t in TUBES:
            p=block((t,cy,Z),(5,Y2-Y1,H-4))
            v=block((t,cy,Z),(4,Y2-Y1+2,H-6))
            plates.append(p.difference(v))
        core=add(side+'Plates',join(plates),'8997a4')
        attr(core,'faceAreaMm2',L*(Y2-Y1))
        attr(core,'chargeOpenMm2',len(TUBES)*4*(H-6))
        add(side+'Cheeks',join([block((x,cy,Z),(2,Y2-Y1,H)) for x in (X1+1,X2-1)]),'535b62')
        # Thin vertical fins across each full width air gap.
        fins=[block((t+5,s*y,Z),(5,.3,H-4)) for t in TUBES[:-1] for y in np.arange(Y1+5,Y2-3,6)]
        add(side+'Fins',join(fins),'5d676e')
    b.records['Plenums'].update(description='Separate bank airboxes with sealed former side ports and 44 mm top entries',
        interfaces='Side core outlets, short vertical drops, six throttle seats and lid',
        behavior='Per-bank velocity at the 44 mm entry under the shared engine demand schedule')
    b.records['ChargeCooling'].update(description='Paired side cores and four slotted tanks with riser adapters around the flat fan',
        interfaces='Inclined risers, 25 charge passages per bank and two independent plenum drops',
        behavior='Charge heat duty, face area and air demand per face at the original temperature target',
        unknown='Core UA, airflow and duct seals, charge loss, thermal growth, mounts, sensor relocation and lid motion')

def screen():
    from build import source,Builder,ITEMS
    import engine,drive,shell,electrical
    from probe import read, pairs, Surface
    b=Builder(source())
    from unittest.mock import patch
    with patch.object(electrical,"save"):
        for mod in (engine,drive,shell,electrical):
            mod.install(b)
    install(b)
    assert set(b.links)==set(b.records)==set(ITEMS)
    for k,links in b.links.items():
        assert links and all(b.stage.GetPrimAtPath(t) and b.stage.GetPrimAtPath(t).IsActive() for t in links),k
    for key in b.links:
        assert b.stage.GetPrimAtPath('/Turbo/Programme/'+key).GetRelationship('study:inspect').SetTargets(b.links[key])
    missing=[(str(r.GetPath()),str(t)) for p in b.stage.Traverse() for r in p.GetRelationships() if r.GetName().startswith('study:') for t in r.GetTargets() if not b.stage.GetPrimAtPath(t) or not b.stage.GetPrimAtPath(t).IsActive()]
    assert not missing,missing
    print('Validated',len(b.links),'links and active study targets')
    m=read(b.stage)
    for name,r,z0,z1 in [('diffuser',128,511,633),('stator',156,633,753),('bell',165,753,826)]:
        g=tm.creation.cylinder(radius=r,segment=[(-2717+2667.772849,0,z-392.91689218) for z in [z0,z1]],sections=180)
        m[name]=Surface(g.vertices,g.faces)
    target=[n for n in m if n.startswith(('Charge0/Left','Charge0/Right')) or n.startswith('SleeperInduction/') and n.split('/')[-1] in ('Drop','Clips','Plenum')]
    assert len(target)==18
    near=list(pairs(m,target,20.))
    for n,q,d in near:
        if q in target or q.startswith('SleeperInduction/') and 'ITB' in q:continue
        if d<3 or q in ('stator','bell','diffuser','Exterior/body'): print(n,q,round(d,3))
        if d<.001:
            assert (n,q) in [('Charge0/LeftAdapter','Charge0/RisersL'),('Charge0/RightAdapter','Charge0/RisersR'),
                             ('SleeperInduction/Left/Plenum','Sensors0/BoostSender')],(n,q)
    print('Air throat per side mm2',(L-4-len(TUBES)*5)*(Y2-Y1)-24*5*.3*16)
    assert not any(q in ('stator','bell','diffuser','Exterior/body') and d<1 for n,q,d in near)
    air=json.loads((CAL/'assumptions.json').read_text())['air']
    rho=air['pressure_Pa']/air['gas_constant']/(air['ambient_C']+273.15)
    area=2*L*(Y2-Y1)*1e-6
    print('Total face area mm2',area*1e6,'old area ratio',area/(2*.270*.260))
    with Path('engine_sim.csv').open() as f:
        rows=list(csv.DictReader(f))
    for case in ['712','890']:
        active=[r for r in rows if r['request_Nm']==case and r['cooler_kW']]
        row=max(active,key=lambda r:float(r['cooler_kW']))
        print(case,'Nm peak heat at',row['rpm'],'rpm',row['cooler_kW'],'kW at 40 K air rise. Required face m/s',float(row['duct_feed_no_leak_kg_s'])/(rho*area),'peak feed m/s',max(float(r['feed_each_m_s']) for r in active))

if __name__=='__main__': screen()
