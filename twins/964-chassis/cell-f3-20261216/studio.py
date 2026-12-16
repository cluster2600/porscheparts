"""CPU studio views of the reopened stage. Appearance is illustrative only."""
import argparse
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("buffers", type=Path)
cli.add_argument("output", type=Path)
cli.add_argument("--film", action="store_true")
cli.add_argument("--proof", action="store_true")
args = cli.parse_args()
data = json.loads(args.buffers.read_text())
out = args.output.resolve()
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 5 if args.film or args.proof else 32
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.render.threads_mode = "FIXED"
scene.render.threads = 7
scene.render.resolution_x, scene.render.resolution_y = (1024, 640) if args.film or args.proof else (1920, 1200)
scene.render.resolution_percentage = 100
scene.render.use_persistent_data = True
scene.world = bpy.data.worlds.new("Studio")
scene.world.color = (0.28, 0.32, 0.39)
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'


def material(label, rgb, metallic=0.0, roughness=0.36):
    mat = bpy.data.materials.new(label)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


carbon = material("Graphite", (0.023, 0.032, 0.045), .28, .34)
cover = material("Lid", (.062, .086, .105), .35)
orange = material("Transmission space", (.98, .155, .014), .3)
bronze = material("Shift guide", (.87, .45, .08), .2)
teal = material("Services", (.015, .51, .55), .25)
tools = material("Tool motion", (.075, .36, .56), .5)
objects = {}
for key, geo in data["meshes"].items():
    group, name = key.split("/")[-2:]
    m = bpy.data.meshes.new(key)
    i = geo["indices"]
    m.from_pydata([[x*.001 for x in v] for v in geo["points"]], [],
                  list(zip(i[::3], i[1::3], i[2::3], strict=True)))
    m.update()
    ob = bpy.data.objects.new(key, m)
    objects[key] = ob
    scene.collection.objects.link(ob)
    mat = {"Transmission": bronze if name=="Guide" else orange, "Gearshift": orange,
           "Services": teal, "Tooling": tools}.get(group, cover if name=="Cover" else carbon)
    m.materials.append(mat)
    # Bevel normals only in the surface shader. Do not alter the geometry.
    if not mat.node_tree.nodes.get("Bevel"):
        node = mat.node_tree.nodes.new("ShaderNodeBevel")
        node.inputs["Radius"].default_value = .003
        node.samples = 4
        mat.node_tree.links.new(node.outputs[0], mat.node_tree.nodes.get("Principled BSDF").inputs["Normal"])

bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0))
ground = bpy.context.object
ground.data.materials.append(material("Backdrop", (.64,.69,.73), .08, .55))
aim = Vector((1.13,0,.60))
for location, power, size in [((-1,1,4),340,3.5), ((3,2,2.5),260,2.6), ((1,-3,3),450,3)]:
    bpy.ops.object.light_add(type="AREA",location=location)
    light = bpy.context.object
    light.data.shape = 'DISK'
    light.data.energy = power
    light.data.size = size
    light.rotation_euler = (aim-light.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add()
camera = scene.camera = bpy.context.object
camera.data.type = "ORTHO"


def capture(label, variant, angle, elevation, width, lift=0):
    for key, ob in objects.items():
        ob.hide_render = key not in data["scenes"][variant]
        ob.location = Vector(data["meshes"][key]["travel"])*(.001*lift)
    ground.location.z = -.32 if variant == "ToolRelease" else .163
    focus = Vector(aim)
    focus.z = .69 if variant.startswith("Carrera") else (.67 if variant=="ToolRelease" else .47)
    phi, theta = math.radians(angle), math.radians(elevation)
    camera.location = focus + 6*Vector((math.cos(phi)*math.cos(theta),
                                        math.sin(phi)*math.cos(theta),math.sin(theta)))
    camera.rotation_euler = (focus-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale = width
    scene.render.filepath = str(out / (label+".png"))
    bpy.ops.render.render(write_still=True)


if args.film:
    for i in range(144):
        if i < 56:
            params = ("Carrera2", -152+2.15*i, 29, 3.61, 0)
        elif i < 80:
            params = ("C2open", -126+1.5*(i-56), 57, 3.92, 0)
        elif i < 104:
            params = ("C4open", -151+1.9*(i-80), 40, 4.22, 0)
        else:
            params = ("ToolRelease", -62, 20, 4.7, (i-104)/39)
        capture(f"{i:03d}", *params)
else:
    capture("cell", "Carrera2", -55, 31, 3.72)
    capture("tunnel", "C2open", -99, 61, 3.55)
    capture("driveline", "C4open", -142, 41, 4.25)
    capture("tools", "ToolRelease", -62, 20, 4.7, .66)
