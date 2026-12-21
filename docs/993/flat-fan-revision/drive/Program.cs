using System.Numerics;
using PicoGK;
using static System.MathF;

if(args.Length!=1 || Directory.Exists(args[0])) throw new ArgumentException("Use a fresh directory");
Directory.CreateDirectory(args[0]);
using var lib=new Library(.5f);
void Save(string name,Vector3 lo,Vector3 hi,Func<Vector3,float> fn)
{
    var pad=new Vector3(3);
    using var body=new Voxels(lib,new Field(fn),new BBox3(lo-pad,hi+pad));
    using var mesh=body.mshAsMesh();
    mesh.SaveToStlFile(Path.Combine(args[0],name+".stl"),Mesh.EStlUnit.MM);
    Console.WriteLine($"{name} {mesh.nTriangleCount()} faces");
}
float Norm(float a,float b)=>Sqrt(a*a+b*b);
float R(Vector3 p)=>Norm(p.X,p.Y);
float H(Vector3 p)=>Norm(p.X,p.Z-17);
float Inside(float x,float low,float high)=>Max(low-x,x-high);
float Ring(float r,float inner,float outer,float z,float a,float b)=>
    Max(Inside(r,inner,outer),Inside(z,a,b));
float Box(Vector3 p,float x,float y,float z)=>Max(Abs(p.X)-x,Max(Abs(p.Y)-y,Abs(p.Z)-z));

// Trial crank and jackshaft in the negative-Y bay. Smooth effective pitch surfaces.
foreach(bool top in new[]{false,true})
{
    float level=top?17:-100;
    float radius=top?40:37.5f;
    Save(top?"Driven":"Driver",new(-41,-261,level-41),new(41,-239,level+41),p=>
        Ring(Norm(p.X,p.Z-level),top?7.2f:14.2f,radius,p.Y,-261,-239));
}
Save("CrankStub",new(-14,-265,-114),new(14,-203,-86),p=>
    Max(Norm(p.X,p.Z+100)-14,Inside(p.Y,-265,-203)));
Save("Belt",new(-44,-259,-142),new(44,-241,61),p=>{
    // External tangent of two unequal circles and the two wrap arcs.
    float k=2.5f/117, c=Sqrt(1-k*k), x=Abs(p.X), t=p.Z+100, s=k*x+c*t;
    float d=s<0?Norm(x,t)-37.5f:s>117*c?H(p)-40:c*x-k*t-37.5f;
    return Ring(d,.25f,3.25f,p.Y,-259,-241);
});

Save("InputShaft",new(-7,-265,10),new(7,-9,24),p=>Max(H(p)-7,Inside(p.Y,-265,-9)));
Save("Spindle",new(-9,-9,26),new(9,9,287),p=>Max(R(p)-9,Inside(p.Z,27,287)));
// 1:1 pitch cones inset 0.55 mm from contact to isolate swept bodies.
Save("Pinion",new(-15,-22,2),new(15,-9,32),p=>
    Ring(H(p),7.2f,Min(-p.Y-.55f,14),-p.Y,9.5f,21));
Save("Wheel",new(-15,-15,26),new(15,15,38),p=>
    Ring(R(p),9.2f,Min(p.Z-17.55f,14),p.Z,27.5f,38));
foreach(int y in new[]{-213,-40})
    Save(y==-213?"PulleyBearing":"PinionBearing",new(-13,y-6,4),new(13,y+6,30),
         p=>Ring(H(p),7.2f,13,p.Y,y-6,y+6));
foreach(int z in new[]{52,214})
    Save(z==52?"LowerBearing":"UpperBearing",new(-17,-17,z-7),new(17,17,z+7),
         p=>Ring(R(p),9.2f,17,p.Z,z-7,z+7));

Save("Carrier",new(-43,-225,-2),new(43,32,224),p=>{
    float shaft=Max(H(p)-15.5f,Inside(p.Y,-225,0));
    float tower=Max(R(p)-22,Inside(p.Z,-1.5f,224));
    float housing=Box(p-new Vector3(0,-3,21),22,25,22.5f);
    float basePlate=Box(p-new Vector3(0,0,1.5f),43,32,3);
    float foot=Box(p-new Vector3(0,-186,2),22,14,3.5f);
    float solid=Min(Min(tower,shaft),Min(housing,Min(basePlate,foot)));
    float through=Max(H(p)-13.3f,p.Y);
    float bore=Max(R(p)-17.3f,26-p.Z);
    float chamber=Box(p-new Vector3(0,-4,21),17,20,19.75f);
    return Max(solid,-Min(chamber,Min(through,bore)));
});
Save("SpindleShoulder",new(-18,-18,228),new(18,18,242),p=>Ring(R(p),9.2f,17,p.Z,228,242));
Save("RotorWeb",new(-87,-87,242),new(87,87,279),p=>{
    float r=R(p);
    float hub=Ring(r,9.2f,22,p.Z,242.25f,274);
    float land=Ring(r,80,86,p.Z,250,272);
    float spacing=2*PI/7,theta=Atan2(p.Y,p.X);
    float side=Abs(r*Sin(theta-spacing*Round(theta/spacing)));
    float spoke=Max(Ring(r,17,83,p.Z,255,267),side-(10-.052f*r));
    return Min(hub,Min(land,spoke));
});
Save("Retainer",new(-19,-19,274),new(19,19,286),p=>{
    float phi=Atan2(p.Y,p.X),r=R(p);
    float flats=r*Cos(phi-PI/3*Round(3*phi/PI))-14;
    return Max(Ring(r,9.2f,18,p.Z,274.25f,286),Min(flats,p.Z-277));
});
sealed class Field(Func<Vector3,float> f) : IImplicit
{
    public float fSignedDistance(in Vector3 p)=>f(p);
}
