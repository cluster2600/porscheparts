using System.Numerics;
using System.Text.Json;
using PicoGK;
using static System.MathF;

// Packaging study in mm. Origin at the centre of the lower face, +Z toward the lid.
if (args.Length != 4) throw new ArgumentException("stage-results.json pitch-mm new-output tall|low|oval|split|tuned");
var stage = JsonDocument.Parse(File.ReadAllBytes(args[0])).RootElement.GetProperty("300");
var model = stage.GetProperty("model");
var ring = stage.GetProperty("solids").GetProperty("stator").GetProperty("bounds");
float pitch = float.Parse(args[1], System.Globalization.CultureInfo.InvariantCulture);
if (pitch is not (1.5f or 1f) || model.GetProperty("radius").GetSingle() != 150 ||
    model.GetProperty("hub").GetSingle() != 89.3f || model.GetProperty("count").GetInt32()!=15 ||
    Abs(ring[3].GetSingle()-156) > .01f || ring[4].GetSingle()!=-60)
    throw new ArgumentException("Expected the 300 mm fixed stage and study resolution");
if (Directory.Exists(args[2])) throw new IOException("Use a new directory");
Directory.CreateDirectory(args[2]);
const float wall=4, deck=4;
bool tuned=args[3]=="tuned", split=args[3]=="split" || tuned;
float roof=args[3] switch { "tall"=>148, "low" or "oval" or "split" or "tuned"=>100, _=>throw new ArgumentException("Layout") };
float seat=roof+74;
float Blend(float a,float b,float k)
{
    float t=Max(0,k-Abs(a-b));
    return Min(a,b)-t*t/(4*k);
}
float RoundMax(float a,float b,float k) => -Blend(-a,-b,k);
float Norm(float x,float y) => Sqrt(x*x+y*y);
float Outline(float x,float y)
{
    float a=x-269, b=y-138;
    return Norm(Max(a,0),Max(b,0))+Min(Max(a,b),0)-56;
}

float Well(float x,float y) => split ? Norm(x-215,Min(y,Abs(y-118))) : Norm(x-292,Min(y,Abs(y-120)));
float Drive(Vector3 p,float skin)
{
    float x=Abs(p.X);
    float neck=Min(-p.Y,36+skin-Norm(x,p.Z));
    if(!split) return neck;
    float flare=Min(Min(-p.Y-163+skin,83+skin-x),72+skin-p.Z);
    return Max(neck,flare);
}

// Negative inside the air space. Exclude the dry drive corridor and induction wells.
float Air(Vector3 p)
{
    float x=Abs(p.X), y=Abs(p.Y), z=p.Z, r=Norm(x,y);
    float t=Math.Clamp((z-roof)/(seat-roof),0,1);
    float f=t*t*(3-2*t);
    float taper=Math.Clamp((r-162)/190,0,1);
    float ceiling=roof-(roof==148?76:42)*taper*taper*(3-2*taper);
    float cap=Blend(z-ceiling,r-(180-28*f),32);
    float side=Outline(x,y);
    float bank=RoundMax(cap,side,38);
    float core=(split ? 85+4.3f*f : 60+29.3f*f)-r;
    float drive=Drive(p,wall);
    float runner=30-Well(x,y);
    return RoundMax(RoundMax(bank,Max(core,drive),12),runner,10);
}

// Signed outlet profile at the foot of each bank.
float Port(float x,float y)
{
    if(split)
    {
        // Reserve a dry sleeve and an 8 mm annular foot around each straight runner.
        float radius=tuned ? (y<60 ? 78 : 84) : 74;
        float ellipse=Norm((x-205)*54/radius,y<60 ? y*54/56 : y-120)-54;
        return Max(ellipse,34-Well(x,y));
    }
    if(args[3]=="oval" && y<60) y*=54f/58;
    return Norm(x-205,Min(y,Abs(y-120)))-54;
}

float Shell(Vector3 p)
{
    float a=Air(p), x=Abs(p.X), y=Abs(p.Y), z=p.Z;
    float body=Max(a-wall,deck/2-z);

    float lip=Max(Outline(x,y)-14,Max(-z,z-deck));
    float openings=Min(Port(x,y),Well(x,y)-26);
    float floor=Max(lip,Max(-openings,Max((split ? 81 : 56)-Norm(x,y),Drive(p,0))));
    return Min(Max(Max(body,-a),z-seat),floor);
}

using var lib=new Library(pitch);
foreach(bool air in new[]{false,true})
{
    string name=air?"air":"shroud";
    // Cap the inlet and the six outlet planes for a separate connectivity check.
    float Field(Vector3 p)
    {
        if(!air) return Shell(p);
        float ports=Port(Abs(p.X),Abs(p.Y));
        return Max(Max(Air(p),Max(-p.Z,p.Z-seat)),Min(deck-p.Z,ports));
    }
    using var vox=new Voxels(lib,new Implicit(Field),new BBox3(new(-345,-216,-6),new(345,216,228)));
    using var mesh=vox.mshAsMesh();
    mesh.SaveToStlFile(Path.Combine(args[2],name+".stl"),Mesh.EStlUnit.MM);
    Console.WriteLine($"{name}: {mesh.nTriangleCount()} faces");
}
sealed class Implicit(Func<Vector3,float> sdf): IImplicit
{
    public float fSignedDistance(in Vector3 p)=>sdf(p);
}
