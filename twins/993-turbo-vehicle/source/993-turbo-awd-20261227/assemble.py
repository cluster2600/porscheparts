"""Rebuild the private layout from source, in millimetres, +X forward, +Y left."""
import base64
import json
import subprocess
import zipfile
import numpy as np
import trimesh as tm
from pxr import Usd,UsdGeom,UsdShade,Gf,Vt,Sdf
from references import OUT, inputs, hashes, replay
from layout import build

def payload(mesh):
    def array(a,fmt):
        return base64.b64encode(np.asarray(a,dtype=fmt).tobytes()).decode()
    p=np.rint(mesh.vertices*8)
    assert np.isfinite(p).all() and np.max(abs(p))<32767
    return dict(p=array(p,'<i2'),n=array(np.rint(np.clip(mesh.vertex_normals,-1,1)*127),'i1'),f=array(mesh.faces,'<u4'))

def export(items):
    root='/Diagram'
    scene=tm.Scene()
    stage=Usd.Stage.CreateInMemory()
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage,root).GetPrim())
    stage.GetDefaultPrim().SetDocumentation('993 Turbo reference. Graphic packaging only. No measured mounts, fit, loading or clearance.')
    UsdGeom.SetStageMetersPerUnit(stage,0.001)
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
    materials={}
    expected={}
    for i,(tag,c,mesh) in enumerate(items):
        if tag=='PhotoBody': continue
        name=tag+'_'+str(i)
        rgb=bytes.fromhex(c)
        if c not in materials:
            mat=UsdShade.Material.Define(stage,root+'/Paint/C'+c)
            sh=UsdShade.Shader.Define(stage,mat.GetPath().AppendChild('Shader'))
            sh.CreateIdAttr('UsdPreviewSurface')
            sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*[(v/255)**2.2 for v in rgb]))
            sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.46)
            mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
            materials[c]=mat
        m=UsdGeom.Mesh.Define(stage,root+'/'+name)
        pts=np.asarray(mesh.vertices,dtype='f4')
        m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pts))
        m.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(mesh.faces.ravel().astype('i4')))
        m.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(mesh.faces),3,'i4')))
        m.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(np.asarray(mesh.vertex_normals,dtype='f4')))
        m.SetNormalsInterpolation('vertex')
        m.CreateExtentAttr([Gf.Vec3f(*p.tolist()) for p in mesh.bounds])
        m.CreateSubdivisionSchemeAttr('none')
        m.CreateDisplayColorAttr([[v/255 for v in rgb]])
        UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(materials[c])
        expected[name]=mesh
        clone=mesh.copy()
        clone.vertices=np.column_stack((pts[:,0],pts[:,2],-pts[:,1]))*.001
        clone.visual.vertex_colors=list(rgb)+[255]
        scene.add_geometry(clone,geom_name=name,node_name=name)
    path=OUT/'993-AWD.usdc'
    assert stage.GetRootLayer().Export(str(path))
    scene.export(str(OUT/'993-AWD.glb'))
    reread=tm.load_scene(OUT/'993-AWD.glb',process=False)
    stage=Usd.Stage.Open(str(path))
    assert UsdGeom.GetStageMetersPerUnit(stage)==.001 and UsdGeom.GetStageUpAxis(stage)=='Z'
    assert len(reread.geometry)==len(expected)
    for key,geom in expected.items():
        m=UsdGeom.Mesh.Get(stage,root+'/'+key)
        assert np.array_equal(np.asarray(m.GetPointsAttr().Get()),geom.vertices.astype('f4'))
        assert np.array_equal(np.asarray(m.GetFaceVertexIndicesAttr().Get()),geom.faces.ravel())
        obj=reread.geometry[key]
        assert np.array_equal(obj.faces,geom.faces)
        assert np.allclose(obj.vertices[:,[0,2,1]]*[1000,-1000,1000],geom.vertices,atol=.0006,rtol=0)
    subprocess.run(['usdzip','993-AWD.usdz','993-AWD.usdc'],cwd=OUT,check=True)
    with zipfile.ZipFile(OUT/'993-AWD.usdz') as f:
        assert f.testzip() is None and f.read('993-AWD.usdc')==path.read_bytes()
    return len(expected)

def verify_wheels(items,wheels):
    for i,w in enumerate(wheels):
        for s,side in [(1,'L'),(-1,'R')]:
            k=('Rear' if i else 'Front')+side
            tire=next(m for t,c,m in items if t=='Tyre_'+k)
            assert abs(tire.bounds[0,2])<1e-6
            centre=np.array([w['x_mm'],s*w['track_mm']/2,w['display_unloaded_z_mm']])
            assert np.allclose(tire.bounds.mean(0),centre,atol=.001)
            # Recover the local axle direction independently from the circular tyre.
            u=np.linalg.eigh(np.cov(tire.vertices.T))[1][:,0]
            u*=s*np.sign(u[1])
            toe=np.degrees(np.arctan2(u[0],abs(u[1])))*60
            camber=-np.degrees(np.arcsin(u[2]))*60
            assert abs(toe-w['toe_in_minutes'])<1e-4 and abs(camber-w['camber_minutes'])<1e-4
            for tag,od,width in [('Tyre',w['diameter_mm'],w['width_mm']),('Brake',322,w['rotor_width_mm'])]:
                v=np.vstack([m.vertices for t,c,m in items if t==tag+'_'+k and (tag=='Tyre' or c=='e4ecec')])-centre
                r=np.linalg.norm(np.cross(v,u),axis=1)
                assert abs(r.max()*2-od)<.001 and abs(np.ptp(v@u)-width)<.001
            for tag,bore,od,h in [('Bearing',w['bearing_id_mm'],w['bearing_od_mm'],w['bearing_width_mm']),
                                  ('Brake',103,322,w['rotor_height_mm'])]:
                v=np.vstack([m.vertices for t,c,m in items if t==tag+'_'+k and c!='df493c'])-centre
                d=np.linalg.norm(np.cross(v,u),axis=1)*2
                assert np.allclose([d.min(),d.max(),np.ptp(v@u)],[bore,od,h],atol=.001,rtol=0)
                if tag=='Brake':
                    assert abs(max(v@u)-w['ET_mm'])<.001

def main():
    vehicle,wheels,rows=inputs()
    points=replay(vehicle)
    items=build(wheels)
    verify_wheels(items,wheels)
    # Preserve flat contact faces on the displayed rings, housings and discs.
    items=[(t,c,m if t=='PhotoBody' else tm.graph.smooth_shade(m,angle=np.deg2rad(48),facet_minarea=None)) for t,c,m in items]
    count=export(items)
    summary=dict(profile=vehicle['id'],axes=vehicle['axes'],reference=vehicle['transmission'],front_final_candidate=[31,9],
        wheels=wheels,alignment_scope='1997 Turbo service comparison. Front negative camber sign follows 993 family booklet. Display only.',
        diagram_meshes=count,shaft_speed_samples=len(points),geared=sum(p['gear']>0 for p in points),
        unavailable=vehicle['unknowns']|dict(torque_split=None,front_final_revision=None,shaft_centres=None,
        installed_bearing_revision=None,steering_map=None,bump_steer=None,clearance=None),
        claim='Layout study. All illustrated pickups, component centres, routing and cross sections without evidence are graphic only.',
        inputs=hashes)
    (OUT/'evidence.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(count,'meshes /',len(rows),'catalogue entries /',len(points),'samples',wheels[0]['display_unloaded_z_mm'],wheels[1]['display_unloaded_z_mm'])
    data=dict(info=summary,rows=rows,points=points,objects=[dict(name=t,color=c,**payload(m)) for t,c,m in items])
    html=(OUT/'viewer.html.in').read_text()
    assert html.count('@@MODEL@@')==1
    (OUT/'index.html').write_text(html.replace('@@MODEL@@',json.dumps(data,separators=(',',':'))))

if __name__=='__main__':
    main()
