"""993 Workshop III 53 68 56 group E. Crank frame in mm, illustrative only."""
from build123d import Solid, Face, Wire, Plane, Axis, Compound, export_step
from pathlib import Path
from math import radians,cos,sin
import json,sys

out=Path(sys.argv[1])
parts=[]
def prism(points,vec):
    return Solid.extrude(Face(Wire.make_polygon(points,close=True)),vec)
def cyl(x,y,z,r,h):
    return Solid.make_cylinder(r,h,Plane(origin=(x,y,z)))
def put(shape,name):
    assert shape.is_valid and len(shape.solids())==1 and shape.volume>0,name
    shape.label=name
    parts.append(shape)
# The prior placement assumes the centre of each seat at P16. The other
# dimensions are visual design choices and cannot establish any true fit.
x=-370
z=82
span=748
rx=-453
outer=467
# Rear channel with top and bottom returns, independent of painted outer skin.
rail=[(rx,37),(rx,130),(rx+8,138),(rx+25,138),(rx+25,135),
      (rx+9,135),(rx+3,129),(rx+3,40),(rx+17,40),(rx+17,37)]
web=prism([(u,-outer,w)for u,w in rail],(0,2*outer,0))
# Stepped centre and latch opening from the 993 service crossmember photograph.
pad=prism([(rx+9,y,h)for y,h in [(-105,136),(-82,150),(82,150),(105,136)]],(16,0,0))
web=web.fuse(pad)
slot=Solid.make_box(16,76,30,Plane(origin=(rx-4,-38,94)))
web=web.cut(slot.fillet(6,slot.edges().filter_by(Axis.X)))
put(web,'RearChannel')
for sign,label in [(1,'L'),(-1,'R')]:
    yc=sign*span/2
    profile=[(-450,282),(-412,282),(-390,288),(-373,306),(-346,316),
             (-319,336),(-308,356),(-303,404),(-290,434),(-290,467),(-450,467)]
    tray=prism([(a,sign*b,z-3)for a,b in profile],(0,0,3))
    curved=[e for e in tray.edges().filter_by(Axis.Z) if e.center().X>-440 and abs(e.center().Y)<450]
    tray=tray.fillet(12,curved)
    # Larger opening through the tray and a short rolled lip on the underside.
    tray=tray.fuse(cyl(x,yc,71,49,9)).cut(cyl(x,yc,70,45,16))
    for hand in (-1,1):
        cx=x+hand*60*sin(radians(24))
        cy=yc+sign*hand*60*cos(radians(24))
        tray=tray.fuse(cyl(cx,cy,69,8.5,11)).cut(cyl(cx,cy,68,4.65,18))
    # Folded edges below the two outer junctions.
    tray=tray.fuse(prism([(a,sign*b,55) for a,b in
        [(-450,285),(-447,285),(-447,464),(-309,464),(-309,467),(-450,467)]],(0,0,25)))
    put(tray,'CornerShelf_'+label)
    rail=[(-453,37),(-453,130),(-415,130),(-375,121),(-290,121),(-256,90),(-256,64),(-361,37)]
    upright=prism([(a,sign*outer,c)for a,c in rail],(0,sign*3,0))
    for h in (42,115):
        upright=upright.fuse(prism([(a,sign*b,h)for a,b in
            [(-450,469),(-369,469),(-376,489),(-450,489)]],(0,0,3)))
    put(upright,'SideReturn_'+label)
assert len(parts)==5
model=Compound(children=parts,label='StudyRearShelf')
assert export_step(model,out/'model.step')
(out/'report.json').write_text(json.dumps(dict(frame='mm crank, display only',measured=False,body_mount_fit=False,
    parameters=dict(assumed_span=span,seat_height=z,opening_radius=45,flange_radius=60,rotation_deg=24,
                    rail_x=rx,side_y=outer),parts={p.label:p.volume for p in parts}),indent=2)+'\n')
