"""Shared display meshes for the offline viewer and slow-motion USDZ."""
from base64 import b64encode
from math import pi, degrees
import subprocess
from itertools import chain
import systems
import accessories
import accessories_details
import controls
import wiring
import interfaces
import supports
import hardware
import outlets
import auxiliaries
import joints
import hoses
import details
import case_details
import exhaust_details
import intake_details

import numpy as np
import trimesh as tm
from pxr import Gf, Usd, UsdGeom, UsdShade, Sdf

from engine import pose, cylinders, slots, r, rod

def rotate(mesh,angle,axis=(1,0,0)):
    return mesh.apply_transform(tm.transformations.rotation_matrix(angle,axis))

def turn(points,along_x=False,half=False):
    m=tm.creation.revolve(points, sections=32 if half else 64, angle=pi if half else 2*pi)
    return rotate(m,pi/2,(0,1,0)) if along_x else rotate(m,-pi/2)

def ring(outer,width,inner=0):
    a,b=-width/2,width/2
    d=min(.7,(outer-inner)/4)
    return turn([(inner,a),(outer-d,a),(outer,a+d),(outer,b-d),(outer-d,b),(inner,b),(inner,a)],True)

def hull(parts):
    return tm.util.concatenate(parts).convex_hull

dome=[(0,41.3),(6,41.3),(19,39.5),(32,36),(41,31.8),(48,31.8),(49,30.5)]

def shapes():
    journals,webs=[],[]
    for i in slots:
        _,(x,y,z)=pose('rod',i,0)
        journals.append(ring(54.98/2,19.4).apply_translation([x,y,z]))
        for dx in (-14.4,14.4):
            cheek=hull([ring(31,9.4).apply_translation([0,r,0]),
                        ring(36,9.4).apply_translation([0,-6,0]),
                        ring(23,9.4).apply_translation([0,-46,0])])
            angle=np.arctan2(z,y)
            webs.append(rotate(cheek,angle).apply_translation([x+dx,0,0]))
    for j in range(7):
        journals.append(ring(59.98/2,20.2).apply_translation([59*(j-3),0,0]))
    journals.extend([ring(15.495,42).apply_translation([-208,0,0]),
                     ring(45,9).apply_translation([191.5,0,0])])
    yield 'crank','Steel','c6d5de',journals
    yield 'crank','Web','708298',webs
    beam=hull([tm.creation.box([9,3,32]).apply_translation([0,32,0]),
               tm.creation.box([9,3,17]).apply_translation([0,112,0])])
    flanges=[hull([tm.creation.box([16,4,4]).apply_translation([0,32,side*15]),
                   tm.creation.box([16,4,4]).apply_translation([0,112,side*8])]) for side in (-1,1)]
    yield 'rod','Beam','cc955b',[ring(37,18.75,29.005),ring(18,19.58,11.505).apply_translation([0,rod,0]),beam,*flanges]
    yield 'rod','Shell','ddd6b8',[ring(29,18.6,27.5)]
    # shortcut: ring positions and crown contours are illustrative until a section is available.
    piston=turn([(45,-22),(49,-22),(49.85,-21),(49.85,11),(49,13),*reversed(dome),
                 (0,25),(38,24),(44,18),(45,-22)])
    bosses=[ring(18,16).apply_translation([side*18.9,0,0]) for side in (-1,1)]
    for side in (-1,1):
        bosses.append(tm.creation.box([16,16,22]).apply_translation([side*18.9,19,0]))
    yield 'piston','Crown','dce6ea',[piston,*bosses]
    bands=[turn([(48.9,v),(49.95,v),(49.95,v+h),(48.9,v+h),(48.9,v)]) for v,h in [(13,3.5),(19,2),(24,1.7)]]
    yield 'piston','Rings','47596b',[*bands,ring(11.5,54,6)]
    top=r+rod+31.8
    base=top-114.5
    shoulder=top-77.27
    liner=turn([(50,base),(53.5,base),(53.5,shoulder),(57.5,shoulder),
                (57.5,shoulder+4),(53.5,shoulder+4),(53.5,top),(50,top),(50,base)],half=True)
    fins=[turn([(53,v),(58,v),(58,v+1.7),(53,v+1.7),(53,v)],half=True)
          for v in np.arange(shoulder+7,top-1.7,5.5)]
    yield 'liner','Cutaway','577589',[liner,*fins]

def pack(x,dtype):
    return b64encode(np.asarray(x,dtype=dtype).tobytes()).decode()

def display_mesh(kind,name,color,m):
    return dict(kind=kind,name=name,color=color,bounds=m.bounds.round(2).tolist(),
                p=pack(np.rint(m.vertices*32),'<i2'),n=pack(np.rint(m.vertex_normals*127),'i1'),
                f=pack(m.faces,'<u4'))

def build(pet):
    stage=Usd.Stage.CreateNew('M64.usdc')
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage,'/M64').GetPrim())
    stage.GetDefaultPrim().SetDocumentation('M64/60 motion study. Estimated geometry. No installed datum or fit claim.')
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage,.001)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(240)
    stage.SetTimeCodesPerSecond(30)
    stage.SetFramesPerSecond(30)
    UsdGeom.Scope.Define(stage,'/M64/Materials')
    data=[]
    materials=set()
    frames=None
    hose_parts=(item for item in hoses.shapes() if item[1]!='BleederValve')
    wiring.paths.clear()
    base=list(chain(shapes(),systems.shapes(),accessories.shapes(),controls.shapes(),wiring.branches(),supports.shapes(),hardware.shapes(),outlets.shapes(),auxiliaries.shapes(),joints.shapes(),hose_parts,case_details.hosts(),intake_details.hosts(),exhaust_details.hosts(),accessories_details.hosts()))
    extras,audit,counts,routes=details.integrate(base,pet)
    wires=wiring.export(base+extras)
    interfaces.mounts(base,extras,audit)
    interfaces.clearances(wires,routes,base+extras)
    meta={a['meshes']:a for a in audit.values() if a['status']=='placed'}
    for kind,name,color,parts in chain(base,extras):
        if name in materials:
            raise ValueError('Conflicting material '+name)
        materials.add(name)
        m=tm.util.concatenate(parts)
        assert np.isfinite(m.vertices).all() and np.max(abs(m.vertices))<1024
        m=m.smooth_shaded
        data.append(display_mesh(kind,name,color,m))
        if kind in ('Vehicle','Option'):
            continue
        path='/M64/Materials/'+name
        mat=UsdShade.Material.Define(stage,path)
        shader=UsdShade.Shader.Define(stage,path+'/Surface')
        shader.CreateIdAttr('UsdPreviewSurface')
        rgb=Gf.Vec3f(*[(v/255)**2.2 for v in bytes.fromhex(color)])
        shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(rgb)
        shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(.45)
        shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.32)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
        for i in (range(1,7) if kind in ('piston','rod','liner') else [0]):
            parent=f'/M64/{kind}{i}'
            if not stage.GetPrimAtPath(parent):
                xf=UsdGeom.Xform.Define(stage,parent)
                op=xf.AddTransformOp()
                rotor=kind in systems.cam_centres
                valve=kind in systems.motion
                if valve and frames is None:
                    frames=[dict(systems.transforms(t)) for t in range(721)]
                moving=kind in ('crank','rod','piston','Flywheel','Clutch') or rotor or valve
                for t in (range(241) if moving else [None]):
                    if valve:
                        a,b,c,d,y,z=frames[t*3][kind]
                        matrix=Gf.Matrix4d(1,0,0,0,0,a,c,0,0,b,d,0,0,y,z,1)
                        op.Set(matrix,t)
                        if t==0:op.Set(matrix)
                        continue
                    if kind in ('Flywheel','Clutch'):
                        theta,pos=t*pi/60,(0,0,0)
                    elif rotor:
                        theta,pos=-pi*t/120,systems.cam_centres[kind]
                    elif i or kind=='crank':
                        theta,pos=pose(kind,i,3*(t or 0))
                    else:
                        theta,pos=0,(0,0,0)
                    axis=Gf.Vec3d.ZAxis() if kind=='liner' else Gf.Vec3d.XAxis()
                    matrix=Gf.Matrix4d(1).SetRotate(Gf.Rotation(axis,degrees(theta)))
                    op.Set(matrix.SetTranslateOnly(Gf.Vec3d(*pos)),Usd.TimeCode.Default() if t is None else t)
                    if t==0:
                        op.Set(matrix)
            mesh=UsdGeom.Mesh.Define(stage,parent+'/'+name)
            if name in meta:
                a=meta[name]
                mesh.GetPrim().SetDocumentation(f"{a['label']} | PET rows {a['rows']} | estimated on {a['host']}. {a['note']}")
            mesh.CreateSubdivisionSchemeAttr('none')
            mesh.CreatePointsAttr(m.vertices.astype('f'))
            mesh.CreateNormalsAttr(m.vertex_normals.astype('f'))
            mesh.SetNormalsInterpolation('vertex')
            mesh.CreateFaceVertexCountsAttr(np.full(len(m.faces),3,dtype='i'))
            mesh.CreateFaceVertexIndicesAttr(m.faces.flatten().astype('i'))
            mesh.CreateExtentAttr(m.bounds.astype('f'))
            mesh.CreateDoubleSidedAttr(True)
            mesh.CreateDisplayColorAttr([rgb])
            UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat)
    stage.GetRootLayer().Save()
    subprocess.run(['usdzip','M64.usdz','M64.usdc'],check=True)
    return data,{k:np.array([f[k] for f in frames]).round(6).tolist() for k in systems.motion},audit,counts,routes,wires
