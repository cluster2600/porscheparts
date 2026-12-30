"""Offline playback of the estimated sweep. Review frames are poses, without elapsed physical time."""
import subprocess
import zipfile

import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade

from sweep import OUT, SOURCE, arch, calibrate, checked, norm, shaft, seat_centre, b8

base=SOURCE/'993-AWD.usdc'
path=OUT/'993-Travel.usdc'
# Frame, rack, left travel, right travel, all dimensions in mm.
keys=np.array([(0,0,0,0),(30,60,0,0),(70,60,80,-80),(150,60,-80,80),(190,60,0,0),
               (250,-60,0,0),(290,-60,-80,80),(370,-60,80,-80),(410,-60,0,0),
               (440,0,0,0),(480,0,80,80),(560,0,-80,-80),(600,0,0,0)])
frames=range(601)
inputs=np.array([np.interp(frames,keys[:,0],c) for c in keys.T[1:]]).T
corners=[(i,axle+side,sg) for i,axle in enumerate(['Front','Rear']) for side,sg in [('L',1),('R',-1)]]


def build(fs):
    checked(base,'4f9167d81cfffdcfe674ccd8ca3ffed2aa7ec600fc3a06260829858ef57fb7d1')
    layer=Sdf.Layer.OpenAsAnonymous(str(base))
    stage=Usd.Stage.Open(layer)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(600)
    stage.SetFramesPerSecond(30)
    stage.SetTimeCodesPerSecond(30)
    root=stage.GetDefaultPrim()
    root.SetDocumentation('Estimated 993 Turbo motion. Extended sweep beyond comparison strokes. Carrier photo estimate and assumed seat. Includes overlaps. No validated clearances or limits.')
    commands=[root.CreateAttribute('proxy:'+n,Sdf.ValueTypeNames.Double) for n in ['rackMm','leftMm','rightMm']]
    wheels={name:UsdGeom.Xform.Define(stage,'/Diagram/'+name).AddTransformOp() for _,name,_ in corners}
    edits=Sdf.BatchNamespaceEdit()
    for p in root.GetChildren():
        if not p.IsA(UsdGeom.Mesh):
            continue
        tag,name,*_=p.GetName().split('_')
        if tag in ('Tyre','Rim','Brake','Bearing'):
            edits.Add(p.GetPath(),'/Diagram/'+name+'/'+p.GetName())
        else:
            edits.Add(p.GetPath(),Sdf.Path.emptyPath)
    if not layer.Apply(edits):
        raise ValueError('Cannot group reference wheels')
    ops={}
    def shape(name,colour,a,b,r,t=None):
        if name not in ops:
            obj=(UsdGeom.Sphere if b is None else UsdGeom.Cylinder).Define(stage,'/Diagram/'+name)
            obj.CreateRadiusAttr(r)
            if b is not None:
                obj.CreateHeightAttr(2.)
            mat=UsdShade.Material.Get(stage,'/Diagram/Paint/C'+colour)
            assert mat
            UsdShade.MaterialBindingAPI.Apply(obj.GetPrim()).Bind(mat)
            ops[name]=obj.AddTransformOp()
        matrix=Gf.Matrix4d(1.)
        if b is None:
            matrix.SetTranslate(Gf.Vec3d(*a))
        else:
            axis=Gf.Vec3d(*(b-a))
            matrix.SetScale(Gf.Vec3d(1,1,norm(b-a)/2))
            matrix*=Gf.Matrix4d().SetRotate(Gf.Rotation(Gf.Vec3d.ZAxis(),axis)).SetTranslateOnly(Gf.Vec3d(*((a+b)/2)))
        op=ops[name]
        if not t:
            op.Set(matrix)
        if t is not None:
            op.Set(matrix,t)

    shape('Centre','ffad4c',*shaft['Centre'],16)
    for i,name,sign in corners:
        mirror=np.array([1,sign,1])
        edge=arch(i)*mirror
        for j,(a,b) in enumerate(zip(edge,edge[1:])):
            shape(name+'Lip'+str(j),'fc725d',a,b,4)
        static=fs[i]()
        budget=stage.GetPrimAtPath('/Diagram/'+name).CreateAttribute('proxy:strokeRemainingMm',Sdf.ValueTypeNames.Double)
        labels=['Arm1','Arm5','Arm2','Arm3','Arm4'] if i else ['RearLeg','FrontLeg','TieRod']
        radii=[18]*5 if i else [23,23,13]
        for t,(rack,left,right) in enumerate(inputs):
            if name=='FrontL':
                for attr,value in zip(commands,inputs[t]):
                    attr.Set(value,t)
            pose=fs[i](left if sign>0 else right,0 if i else sign*rack)
            rot=mirror[:,None]*(pose['R']@static['R'].T)*mirror
            # USD transforms row vectors. The base mesh already carries static alignment.
            m=np.eye(4)
            m[:3,:3]=rot.T
            m[3,:3]=pose['hub']*mirror-rot@(static['hub']*mirror)
            matrix=Gf.Matrix4d(m.tolist())
            if t==0:
                wheels[name].Set(matrix)
            wheels[name].Set(matrix,t)
            for label,r,a,b in zip(labels,radii,pose['pins']*mirror,pose['ends']*mirror):
                shape(name+label,'48c2c4',a,b,r,t)
            for key in ('inner','outer'):
                shape(name+key.title()+'CV','90a5af',pose[key]*mirror,None,51,t)
            shape(name+'Shaft','ffad4c',pose['inner']*mirror,pose['outer']*mirror,16,t)
            top,foot=pose['top']*mirror,pose['foot']*mirror
            u=(top-foot)/pose['shock']
            shape(name+'Damper','71bafe',foot,top,29,t)
            budget.Set(b8[i]/2-abs(pose['compression']),t)
            if i:
                ball=pose['ends'][2]*mirror
                shape(name+'EyePin','ffad4c',ball,foot+(foot-ball),9,t)
            lower=foot+u*seat_centre(i,static)
            upper=top-u*.07*static['shock']
            shape(name+'SpringEnvelope','90a5af',lower+6*u,upper-6*u,68,t)
            for seat,point in [('LowerSeat',lower),('UpperSeat',upper)]:
                shape(name+seat,'71bafe',point-6*u,point+6*u,76,t)
    if not layer.Export(str(path)):
        raise ValueError('USD export failed')
    package=path.with_suffix('.usdz')
    if package.exists():
        package.unlink()
    subprocess.run(['usdzip',package.name,path.name],cwd=OUT,check=True)
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None and z.read(path.name)==path.read_bytes()
    for asset in [path,package]:
        asset.chmod(0o600)
        verify(asset,fs)


def verify(asset,fs):
    stage=Usd.Stage.Open(str(asset))
    assert stage.GetEndTimeCode()==600 and stage.GetTimeCodesPerSecond()==30
    assert UsdGeom.GetStageMetersPerUnit(stage)==.001 and UsdGeom.GetStageUpAxis(stage)=='Z'
    for i,name,sign in corners:
        wheel=UsdGeom.Xform.Get(stage,'/Diagram/'+name)
        rod=UsdGeom.Cylinder.Get(stage,'/Diagram/'+name+'Shaft')
        assert len(wheel.GetPrim().GetChildren())==9 and len(wheel.GetTimeSamples())==601
        s=np.array([1,sign,1])
        zero=fs[i]()
        for t in sorted(set(range(0,601,37))|set(map(int,keys[:,0]))):
            rack,left,right=inputs[t]
            v=fs[i](left if sign>0 else right,0 if i else rack*sign)
            m=wheel.GetLocalTransformation(t)
            margin=wheel.GetPrim().GetAttribute('proxy:strokeRemainingMm').Get(t)
            assert abs(margin-b8[i]/2+abs(v['compression']))<1e-6
            if i:
                stud=UsdGeom.Cylinder.Get(stage,'/Diagram/'+name+'EyePin').GetLocalTransformation(t)
                np.testing.assert_allclose(stud.ExtractTranslation(),v['foot']*s,rtol=0,atol=1e-6)
                np.testing.assert_allclose(stud.Transform(Gf.Vec3d(0,0,-1)),v['ends'][2]*s,rtol=0,atol=1e-6)
            hub=m.Transform(Gf.Vec3d(*(zero['hub']*s)))
            axis=m.TransformDir(Gf.Vec3d(*(zero['R'][:,1]*s)))
            np.testing.assert_allclose(hub,v['hub']*s,rtol=0,atol=1e-6)
            np.testing.assert_allclose(axis,v['R'][:,1]*s,rtol=0,atol=1e-8)
            for z,key in [(-1,'inner'),(1,'outer')]:
                end=rod.GetLocalTransformation(t).Transform(Gf.Vec3d(0,0,z))
                np.testing.assert_allclose(end,v[key]*s,rtol=0,atol=1e-6)
    print('Reopened and checked',asset.name)


if __name__=='__main__':
    build(calibrate()[0])
