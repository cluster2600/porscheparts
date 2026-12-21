using PicoGK;
using System.Numerics;
using static System.MathF;

// M64/60 research envelope only. Charge moves along +Y, cooling air along -Z then outboard.
if(args.Length!=1 || Directory.Exists(args[0])) throw new ArgumentException("Expected new private folder");
Directory.CreateDirectory(args[0]);
using var lib=new Library(2f);
float Norm(float x,float y)=>Sqrt(x*x+y*y);
float Rounded(float x,float y,float a,float b,float r)
{
    float i=Abs(x)-a+r,j=Abs(y)-b+r;
    return Norm(Max(i,0),Max(j,0))+Min(0,Max(i,j))-r;
}
void Save(string name,Vector3 lo,Vector3 hi,Func<Vector3,float> field)
{
    using var solid=new Voxels(lib,new Implicit(field),new BBox3(lo-new Vector3(10),hi+new Vector3(10)));
    using var mesh=solid.mshAsMesh();
    mesh.SaveToStlFile(Path.Combine(args[0],name+".stl"),Mesh.EStlUnit.MM);
    Console.WriteLine($"{name}: {mesh.nTriangleCount()} triangles");
}
foreach(int sign in new[]{-1,1})
{
    string side=sign<0?"L":"R";
    float x=sign*372;
    // Porous core represented by its outside envelope. Internal channels belong to the thermal model.
    Save("Core_"+side,new(x-159,-235,310),new(x+159,235,490),p=>
        Max(Rounded(p.X-x,p.Z-400,158.7f,90,4),Abs(p.Y)-235));
    Save("Collar_"+side,new(x-159,-235,490),new(x+159,235,508),p=>
        Max(Abs(Rounded(p.X-x,p.Y,156.7f,233,6))-2,Abs(p.Z-499)-9));
    foreach(int end in new[]{-1,1})
    {
        float y=end*282, bottom=end<0?236:300;
        Save((end<0?"Inlet_":"Outlet_")+side,new(x-159,y-47,bottom),new(x+159,y+47,490),p=>{
            float u=p.X-x,v=end*(p.Y-y),z=p.Z-400;
            float tank=Max(Rounded(u,z,158.7f,90,12),Abs(v)-47);
            float inside=Max(Rounded(u,z,154.7f,86,8),v-43);
            float port=Norm(u,v);
            float tube=Max(port-44,Max(bottom-p.Z,p.Z-322));
            float air=Min(inside,Max(port-40,p.Z-322));
            return Max(Min(tank,tube),-air);
        });
    }
    Save("Discharge_"+side,new(x-160,-235,160),new(x+160,235,310),p=>{
        float u=sign*p.X;
        // A ramp takes the flow below the runner height only outboard of X = 360 mm.
        float turn=Math.Clamp((u-360)/148,0,1);
        float z0=218-56*turn;
        float pocket=Rounded(u-372,p.Y,158.7f,235,12);
        float throat=Rounded(p.Y,p.Z-232,168,70,24);
        float outer=Min(Max(pocket,Max(z0-p.Z,p.Z-310)),Max(throat,Max(512-u,u-548)));
        float inner=Min(Max(pocket+4,z0+4-p.Z),Max(throat+4,512-u));
        return Max(outer,-inner);
    });
}
Save("Collector",new(-416,220,150),new(416,344,300),p=>{
    float x=Abs(p.X), y=p.Y-282,z=p.Z-235;
    float arc=x<317?Abs(z):z>55?Abs(x-372):Abs(Norm(x-317,z-55)-55);
    float branch=Norm(arc,y);
    float spout=Norm(x,y);
    float shell=Min(Max(branch-44,p.Z-300),Max(spout-60.57f,Max(150-p.Z,z-44)));
    float bore=Min(branch-40,Max(spout-56.57f,z-40));
    return Max(shell,-bore);
});
sealed class Implicit(Func<Vector3,float> field) : IImplicit
{
    public float fSignedDistance(in Vector3 p)=>field(p);
}
