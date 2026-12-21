using System.Numerics;
using PicoGK;
using static System.MathF;

// Packaging study in mm. No bearing or fastener coordinates follow from these envelopes.
if(args.Length!=1 || Directory.Exists(args[0])) throw new ArgumentException("Use a new folder");
Directory.CreateDirectory(args[0]);
float Norm(float x,float y)=>Sqrt(x*x+y*y);
float RoundBox(float x,float y,float a,float b,float r) {
    x=Abs(x)-a+r; y=Abs(y)-b+r;
    return Norm(Max(x,0),Max(y,0))+Min(Max(x,y),0)-r;
}
float Bore(float z) {
    float u=Math.Clamp((z-294)/216,0,1);
    return 152+39*u*u*(3-2*u);
}
float Nose(float r,float z)=>Norm(r,(z-290)*89.3f/145)-89.3f;

void Save(Library lib,string id,Vector3 lo,Vector3 hi,Func<Vector3,float> field) {
    using var solid=new Voxels(lib,new Implicit(field),new BBox3(lo,hi));
    using var mesh=solid.mshAsMesh();
    mesh.SaveToStlFile(Path.Combine(args[0],id+".stl"),Mesh.EStlUnit.MM);
    Console.WriteLine($"{id} {mesh.nTriangleCount()}");
}
using(var fine=new Library(1f)) {
    Save(fine,"Bell",new(-202,-202,288),new(202,202,516),p=>
         Max(Abs(Norm(p.X,p.Y)-Bore(p.Z)-2)-2,Abs(p.Z-402)-108));
    Save(fine,"Spinner",new(-95,-95,284),new(95,95,441),p=>
         Max(Abs(Nose(Norm(p.X,p.Y),p.Z)+1.5f)-1.5f,290-p.Z));
    Save(fine,"Air",new(-201,-201,288),new(201,201,536),p=>{
        float r=Norm(p.X,p.Y);
        return Max(Abs(p.Z-412)-118,Max(r-Bore(p.Z),-Nose(r,p.Z)));
    });
}
using(var lid=new Library(2f)) {
    Save(lid,"Lid",new(-572,-400,500),new(572,400,540),p=>{
        float shell=Max(RoundBox(p.X,p.Y,562,362,44),Abs(p.Z-520)-10);
        float y=Abs(p.Y)-14.5f;
        float slot=RoundBox(Abs(p.X)-372,y-29*Math.Clamp(Round(y/29),0,7),150,12.5f,4);
        return Max(shell,-Min(Norm(p.X,p.Y)-191,slot));
    });
}
sealed class Implicit(Func<Vector3,float> field) : IImplicit {
    public float fSignedDistance(in Vector3 p)=>field(p);
}
