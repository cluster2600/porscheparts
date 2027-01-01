"""Measure only study-level surface clearances against frame zero."""
from meshdata import *
import csv,sys,trimesh
sys.path.insert(0,str(old))
from clash import Surface,compare
def additions():
    b=np.load(here/'shelf.npz')
    geo={k[:-2]:trimesh.Trimesh(b[k],b[k[:-2]+'_t']) for k in b.files if k.endswith('_p')}
    for file in sorted((here/'pads').glob('*.stl')):
        geo[file.stem]=trimesh.load(file,force='mesh')
    assert all(x.is_volume and x.body_count==1 for x in geo.values())
    return geo
def screen():
    parts={k:Surface(m.vertices,m.faces)for k,m in additions().items()}
    results=[]
    count=0
    for key,v,t in meshes():
        if key=='/Turbo/Chassis/SupportReferences':continue
        low,high=v.min(0),v.max(0)
        item=None
        for name,m in parts.items():
            count+=1
            if np.linalg.norm(np.maximum(0,np.maximum(m.lo-high,low-m.hi)))>8:continue
            if item is None:item=Surface(v,t)
            status,gap,points,i,j=compare(m,item)
            if gap>8:continue
            results.append((name,key,round(gap,6),*points[0]))
            if gap<1.1:print(name,key,round(gap,5),points[0])
    with open('screen.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['model','scene','gap_mm','x_mm','y_mm','z_mm'])
        w.writerows(results)
    print('Total mesh pairs',count,'within 8 mm',len(results))
if __name__=='__main__':screen()
