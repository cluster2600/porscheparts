using System.Numerics;
using PicoGK;
using static System.MathF;

// Tapered splitter noses at the two central dry sleeves, installed coordinates in mm.
if(args.Length!=1 || Directory.Exists(args[0])) throw new ArgumentException("New output directory required");
using var lib=new Library(.5f);
foreach(var (name,reach,half,tip) in new[]{("short",18f,13f,0f),("medium",28f,17f,0f),("long",38f,21f,0f),
                                              ("swept",20f,14.5f,-7f),("reverse",20f,14.5f,7f)})
{
    string folder=Path.Combine(args[0],name);
    Directory.CreateDirectory(folder);
    foreach(int sign in new[]{-1,1})
    {
        float Field(Vector3 p)
        {
            float x=sign*p.X, d=215-x;
            float sleeve=32.5f-Sqrt(d*d+p.Y*p.Y);
            float u=Math.Clamp((d-27)/(reach+3),0,1);
            float span=Abs(p.Y-tip*u)-(half-(half-5)*u);
            float extent=Max(d-30-reach,21-d);
            float plan=Max(sleeve,Max(span,extent));
            float z=Abs(p.Z-30)-22;
            float a=Max(plan,0),b=Max(z,0);
            return Min(Max(plan,z),0)+Sqrt(a*a+b*b)-2;
        }
        using var vox=new Voxels(lib,new Implicit(Field),new BBox3(new(sign*170-45,-36,0),new(sign*170+45,36,65)));
        using var mesh=vox.mshAsMesh();
        string part=sign<0?"Guide_L":"Guide_R";
        mesh.SaveToStlFile(Path.Combine(folder,part+".stl"),Mesh.EStlUnit.MM);
    }
}

sealed class Implicit(Func<Vector3,float> field): IImplicit
{
    public float fSignedDistance(in Vector3 p)=>field(p);
}
