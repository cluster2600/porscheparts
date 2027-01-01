"""Oblique view of the actual inspection export. Only the render copy is cut."""
from pathlib import Path
import bpy as b
from mathutils import Vector
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.wm.usd_import(filepath=str(Path('Vehicle.usdc').absolute()),import_lights=False,import_cameras=False)
s=b.context.scene
s.frame_set(0)
parts=['Cassette','Flash','Mk3','Core','VA15','LampGuide','Supply','Discharge','SupplySeal','DischargeSeal']
objs=b.data.objects
assert all(o in objs for o in parts)
print('Modules',[(k,tuple(round(q,3) for q in objs[k].dimensions)) for k in parts],flush=True)
for o in objs:
    if o.type!='MESH':continue
    if o.name in parts:
        if o.name in parts[:5]:
            edge=o.modifiers.new('Display highlight','BEVEL')
            edge.width=.002
            edge.segments=3
        continue
    world=[o.matrix_world@Vector(p) for p in o.bound_box]
    if o.name in ['body','QuadPass','LeftLamps','SupportReferences','nose25_inset25','aft25_inset25']:
        o.hide_render=True
s.render.engine='CYCLES'
s.cycles.samples=12
s.cycles.max_bounces=4
s.cycles.use_denoising=True
s.render.resolution_x=1440
s.render.resolution_y=980
s.render.resolution_percentage=100
s.render.filepath=str(Path('Placement.png').absolute())
s.world=b.data.worlds.new('Studio')
s.world.color=(.26,.31,.35)
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
focus=Vector((.12,0,.425))
def look(o,where):
    o.location=focus+Vector(where)
    o.rotation_euler=(focus-o.location).to_track_quat('-Z','Y').to_euler()
b.ops.object.camera_add()
c=b.context.object
s.camera=c
c.data.type='ORTHO'
c.data.ortho_scale=2.28
look(c,(2.85,1.55,3.20))
for loc,w,h,power in [((1,-.5,2),2,1,80),((0,1.4,1.8),1.3,.3,85),((-.75,-1,.85),1.7,.55,65)]:
    b.ops.object.light_add(type='AREA')
    l=b.context.object
    look(l,loc)
    l.data.shape='RECTANGLE'
    l.data.size=w
    l.data.size_y=h
    l.data.energy=power
b.ops.mesh.primitive_plane_add(size=20,location=(0,0,-.006))
mat=b.data.materials.new('Ground')
mat.diffuse_color=(.55,.58,.6,1)
b.context.object.data.materials.append(mat)
objs['body'].hide_render=False
s.render.filepath=str(Path('Vents.png').absolute())
focus=Vector((.514,.11,.57))
c.data.ortho_scale=1.78
look(c,(2.7,1.22,3.25))
b.ops.render.render(write_still=True)
for o in objs:
    if o.type=='MESH' and o.name not in parts and o.name!='Plane':
        if o.name in ['body','QuadPass','LeftLamps','SupportReferences'] or max((o.matrix_world@Vector(p)).x for p in o.bound_box)<-.43:
            o.hide_render=True
focus=Vector((.12,0,.425))
c.data.ortho_scale=2.28
look(c,(2.85,1.55,3.20))
s.render.filepath=str(Path('Placement.png').absolute())
b.ops.render.render(write_still=True)
# Isolate the two actual exports on either side of the estimated fan and coil stack.
for o in objs:
    if o.type=='MESH':o.hide_render=o.name not in ['Supply','Discharge','SupplySeal','DischargeSeal','Core','VA15','Plane']
focus=Vector((.535,.24,.538))
c.data.ortho_scale=.92
look(c,(-1.05,3.4,2.7))
s.render.filepath=str(Path('Ducts.png').absolute())
b.ops.render.render(write_still=True)
