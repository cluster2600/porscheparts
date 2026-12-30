"""Slices from the review surface and orthographic area of the display geometry."""
import csv,json
from pathlib import Path
import numpy as np
import trimesh
from skimage.measure import approximate_polygon

body=trimesh.load('body-mm.ply',process=False)
pair=trimesh.load('mirrors-mm.ply',process=False)
axles=[(0,705.5,225),(-2272,752,285)]
# If a triangle touches the finite tyre cylinder its centroid is within the longest centroid-to-vertex span.
triangles=body.triangles
p=triangles.mean(1)
bound=np.linalg.norm(triangles-p[:,None,:],axis=2).max(1)
for x,track,width in axles:
    radial=np.maximum(0,np.hypot(p[:,0]-x,p[:,2]-305)-305)
    for side in [-1,1]:
        axial=np.maximum(0,np.abs(p[:,1]-side*track)-width/2)
        gap=np.hypot(radial,axial)-bound
        print('numerical separation bound',x,side,gap.min())
        assert np.all(gap>0)
    # An enclosed cylinder also has no surface intersection. Check a centre ray from the outboard side.
    band=triangles[(triangles[:,:,0].min(1)<=x)&(triangles[:,:,0].max(1)>=x)&
                   (triangles[:,:,2].min(1)<=305)&(triangles[:,:,2].max(1)>=305)]
    assert abs(band[:,:,1]).max()<track-width/2
stations=sorted(set([*range(-3250,901,50),-2272,-1136]))
display=[]
with open('sections.csv','w',newline='') as f:
    out=csv.writer(f)
    out.writerow(['station_x_mm','loop','point','y_mm','z_mm'])
    for x in stations:
        section=body.section(plane_normal=[1,0,0],plane_origin=[x,0,0])
        assert section.is_closed
        loops=[]
        for i,pts in enumerate(section.discrete):
            assert np.allclose(pts[:,0],x) and np.allclose(pts[0],pts[-1])
            out.writerows((x,i,j,round(y,3),round(z,3)) for j,(_,y,z) in enumerate(pts))
            loops.append(approximate_polygon(pts[:,1:],.7).round(1).tolist())
        lo,hi=section.bounds
        display.append(dict(x=x,width=round(hi[1]-lo[1],1),top=round(hi[2],1),paths=loops))
print(len(display),'closed section stations')
Path('sections.json').write_text(json.dumps(display,separators=(',',':'))+'\n')

# Vector review copies in the vehicle coordinate frame. No inferred faces between stations.
import ezdxf
doc=ezdxf.new('R2010',units=ezdxf.units.MM)
doc.layers.add('PHOTO_ESTIMATE_ONLY',color=4)
space=doc.modelspace()
for station in display:
    for loop in station['paths']:
        space.add_polyline3d([(station['x'],y,z) for y,z in loop[:-1]],close=True,
                             dxfattribs={'layer':'PHOTO_ESTIMATE_ONLY'})
doc.saveas('993-sections.dxf')
check=ezdxf.readfile('993-sections.dxf')
assert check.units==ezdxf.units.MM and not check.audit().has_errors
expected=[(s['x'],loop) for s in display for loop in s['paths']]
assert len(check.modelspace())==len(expected)
for entity,(x,loop) in zip(check.modelspace(),expected):
    pts=np.array(list(entity.points()))
    assert entity.is_closed and (pts[:,0]==x).all() and np.allclose(pts[:,1:],loop[:-1])
