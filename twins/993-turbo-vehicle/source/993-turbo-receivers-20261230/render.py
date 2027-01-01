"""Render the real USD meshes locally in Blender, at frame 0."""
from pathlib import Path
import bpy as b
from mathutils import Vector
import sys

b.ops.wm.read_factory_settings(use_empty=True)
car=False
trial='trial' in sys.argv
body='section' in sys.argv
stage='RejectedCaseTrial.usdc' if trial else 'EngineInBody.usdc'
b.ops.wm.usd_import(filepath=str(Path(stage).absolute()), import_cameras=False, import_lights=False)
s=b.context.scene
s.frame_set(0)
mesh=[o for o in s.objects if o.type=='MESH']
print(len(mesh),[(o.name, o.parent.name if o.parent else '',tuple(o.dimensions)) for o in mesh if o.name.startswith('FoldedCrossmember')],flush=True)
if trial:assert len(mesh)==24
else:assert len(mesh)>=32 and 0.74 < b.data.objects['FoldedCrossmember'].dimensions.y < 0.82
if not body:
    groups=('RejectedCaseTrial','CaseL0','CaseR0','Bracket18') if trial else ('RearStructure','SupportStudy')
    keep=set()
    for name in groups:
        if name in b.data.objects:keep.update(b.data.objects[name].children_recursive)
    for obj in mesh:obj.hide_render=obj not in keep
    if trial:
        for obj in mesh:
            if obj.name.startswith(('SteppedPlate','AccessoryPin','ShellL','ShellR','RibsL','RibsR')):obj.hide_render=False
        assert not b.data.objects['Probe_L_Outer'].hide_render
    else:assert all(not b.data.objects[i].hide_render for i in ['RearChannel','FoldedCrossmember'])
if body:
    # Section view only. Bisect the render copy at X=-2.67 m. No edits to USD.
    import bmesh
    keep=set(b.data.objects['RearStructure'].children_recursive)|set(b.data.objects['Engine'].children_recursive)|set(b.data.objects['RunningGear'].children_recursive)
    remove=set(mesh)-keep
    assert b.data.objects['body'] in remove
    for o in remove:
        if o.type!='MESH':continue
        if o.name=='SupportReferences':
            o.hide_render=True
            continue
        m=o.matrix_world
        xs=[(m@Vector(pt)).x for pt in o.bound_box]
        if min(xs)>-2.67:continue
        if max(xs)<-2.67:
            o.hide_render=True
            continue
        o.data=o.data.copy()
        bm=bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=m.inverted()@Vector((-2.67,0,0)), plane_no=m.to_3x3().transposed()@Vector((1,0,0)),clear_inner=True)
        bm.to_mesh(o.data)
        bm.free()
    b.data.objects['EndPanels'].hide_render=True
    shell=b.data.objects['body']
    assert min((shell.matrix_world@pt.co).x for pt in shell.data.vertices)>-2.671
s.render.engine='CYCLES'
s.cycles.samples=16
s.cycles.max_bounces=4
s.cycles.use_denoising=True
s.render.resolution_x=1600
s.render.resolution_y=980 if body else (950 if car else 760)
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.filepath=str(Path('Section.png' if body else ('Trial.png' if trial else 'Assembly.png')).absolute())
s.world=b.data.worlds.new("Studio")
s.world.color=(.23,.255,.28)
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
focus=Vector((-2.74,0,.355) if trial else (-3.034,0,.401))
if body:focus=Vector((-2.20,0,.56))
def aim(o,offset):
    o.location=focus+Vector(offset)
    o.rotation_euler=(focus-o.location).to_track_quat('-Z','Y').to_euler()
b.ops.object.camera_add()
cam=b.context.object
s.camera=cam
cam.data.type='ORTHO'
cam.data.ortho_scale=.925 if trial else 1.23
aim(cam,(-1.50,3.7,.9) if trial else (2.25,-.96,1.32))
if body:
    cam.data.type='PERSP'
    cam.data.lens=44
    cam.data.clip_start=.02
    aim(cam,(-3.25,2.25,1.26))
for d,w,h,power,tint in [
    ((-1.1,.9,1.6),1.5,.9,62,(1,.94,.85)),((.7,-.2,.91),1.4,.18,58,(.92,.97,1)),
    ((-.45,-1,.27),.18,1.1,23,(.90,.94,1)),((-.9,.05,-.45),1.6,.24,11,(1,.89,.79))]:
    b.ops.object.light_add(type='AREA')
    light=b.context.object
    aim(light,Vector(d)*(1.9 if body else 1))
    light.data.shape='RECTANGLE'
    light.data.size=w
    light.data.size_y=h
    light.data.energy=power*(2.9 if body else .75)
    light.data.color=tint
b.ops.mesh.primitive_plane_add(size=120,location=(focus.x,0,-.005 if body else (-.85 if trial else .174)))
mat=b.data.materials.new('Backdrop')
mat.diffuse_color=(.62,.65,.68,1)
b.context.object.data.materials.append(mat)
b.ops.render.render(write_still=True)
