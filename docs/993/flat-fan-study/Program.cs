using System.Numerics;
using System.Text.Json;
using PicoGK;
using static System.MathF;

var data = JsonDocument.Parse(File.ReadAllBytes(args[0])).RootElement;
float R = data.GetProperty("radius").GetSingle(), H = data.GetProperty("hub").GetSingle();
float pitch = float.Parse(args[1], System.Globalization.CultureInfo.InvariantCulture);
if (R is not (135.246f or 150f) || H != 89.3f || pitch is not (.5f or .25f))
    throw new ArgumentException("Unexpected case");
Directory.CreateDirectory(args[2]);
using var lib = new Library(pitch);
foreach (bool rotor in new[]{true,false})
{
    string name = rotor ? "rotor" : "stator";
    int count = rotor ? 7 : data.GetProperty("count").GetInt32();
    var sections = data.GetProperty(rotor?"blades":"vanes").EnumerateArray().Select(s =>
        new Section(s.GetProperty("radius_mm").GetSingle(),s.GetProperty("chord_mm").GetSingle(),
            s.GetProperty("thickness_mm").GetSingle(),s.GetProperty("stagger_deg").GetSingle()*PI/180,
            s.GetProperty("camber_deg").GetSingle()*PI/180)).ToArray();
    float mid = rotor ? 32 : -32;
    float Sdf(Vector3 p)
    {
        float r = Sqrt(p.X*p.X+p.Y*p.Y), z = mid-p.Z;
        // Hollow, unmounted annuli. The stator outer ring extends around the wheel.
        float body = Max(Max(H-(rotor?3:4)-r,r-H),Abs(z)-(rotor?24:28));
        if (!rotor) body = Min(body,Max(Max(R+2-r,r-R-2-4),Abs(p.Z)-60));
        if (r < H-1 || r > R+(rotor?0:3)+2) return body;
        int i = 1;
        while(i<sections.Length-1 && sections[i].r<r) i++;
        Section a=sections[i-1], b=sections[i];
        float t = Math.Clamp((r-a.r)/(b.r-a.r),0,1);
        float c=a.c+(b.c-a.c)*t, h=a.h+(b.h-a.h)*t;
        float g=a.g+(b.g-a.g)*t, angle=a.angle+(b.angle-a.angle)*t;
        float radius=c/(2*Sin(angle/2));
        float theta=Atan2(p.Y,p.X)*count/(2*PI);
        float y=(rotor?-1:1)*(theta-Round(theta))*2*PI*r/count;
        // Circular camber arc in the unwrapped section. Positive z is downstream here.
        float x=z*Cos(g)+y*Sin(g), v=y*Cos(g)-z*Sin(g)+radius;
        float u=Atan2(x,v)/angle+.5f, w=Math.Clamp(u,0,1);
        float half=5*h*(.2969f*Sqrt(w)-.126f*w-.3516f*w*w+.2843f*w*w*w-.1015f*w*w*w*w)+.4f*w;
        float blade=Max(Abs(Sqrt(x*x+v*v)-radius)-half,(Abs(u-.5f)-.5f)*radius*angle);
        return Min(body,Max(blade,Max(H-1-r,r-R-(rotor?0:3))));
    }
    var pad=new Vector3(R+9,R+9,65);
    using var vox=new Voxels(lib,new Field(Sdf),new BBox3(-pad,pad));
    using var mesh=vox.mshAsMesh();
    mesh.SaveToStlFile(Path.Combine(args[2],name+".stl"),Mesh.EStlUnit.MM);
    Console.WriteLine($"{name} {mesh.nTriangleCount()} triangles");
}
record struct Section(float r,float c,float h,float g,float angle);
sealed class Field(Func<Vector3,float> sdf): IImplicit
{
    public float fSignedDistance(in Vector3 p)=>sdf(p);
}
