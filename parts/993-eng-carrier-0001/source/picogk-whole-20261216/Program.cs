using System.Diagnostics;
using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using PicoGK;

// Build the whole 993 Turbo carrier directly from the project's dimension study.
// This is a separate implicit design. There is no input mesh, STEP or CAD kernel.
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
if (args.Length is < 2 or > 4)
    throw new ArgumentException("STUDY_JSON NEW_OUTPUT_DIRECTORY [PITCH_MM] [reference|taper|ramp]");
string folder = Path.GetFullPath(args[1]);
float pitch = args.Length >= 3 ? float.Parse(args[2]) : .25f;
if (!(pitch >= .125f && pitch <= .5f)) throw new ArgumentException("Pitch outside 0.125–0.5 mm");
if (Directory.Exists(folder) || File.Exists(folder)) throw new IOException("Use a fresh output path");
byte[] input = File.ReadAllBytes(args[0]);
using var study = JsonDocument.Parse(input);
var g = study.RootElement.GetProperty("geometry");
var density = study.RootElement.GetProperty("material").GetProperty("density_tonne_mm3").GetDouble()*1000;
string variant = args.Length == 4 ? args[3] : "reference";
if (variant is not ("reference" or "taper" or "ramp")) throw new ArgumentException("Unknown eye transition");
Carrier carrier = new(g, variant);
Directory.CreateDirectory(folder);
using var library = new Library(pitch);
using var log = new LogFile(Path.Combine(folder,"PicoGK.log"), false);
Library.RegisterGlobalLibrary(library);
Library.RegisterGlobalLog(log);
var timer = Stopwatch.StartNew();
using Voxels vox = new(library,carrier,new BBox3(new(-301,-42,-27),new(301,42,35)));
if (vox.bIsEmpty()) throw new InvalidDataException("Empty implicit body");
vox.CalculateProperties(out float volume, out _);
double fieldSeconds = timer.Elapsed.TotalSeconds;
Console.WriteLine($"Implicit carrier in {fieldSeconds:F2}s, {volume:F1} mm^3");
using Mesh surface = new(vox);
string path = Path.Combine(folder,"carrier.stl");
surface.SaveToStlFile(path);
vox.SaveToVdbFile(Path.Combine(folder,"carrier.vdb"));
timer.Stop();
string Hash(Stream stream) => Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();
using var stl=File.OpenRead(path);
using var vdb=File.OpenRead(Path.Combine(folder,"carrier.vdb"));
var result=new {
    status="whole_implicit_design_study", variant, pitch_mm=pitch,
    dimension_source="Project V6f / bounded webs assumptions, unmeasured",
    input_sha256=Hash(new MemoryStream(input)), assembly_version=typeof(Voxels).Assembly.GetName().Version?.ToString(),
    stl_sha256=Hash(stl), vdb_sha256=Hash(vdb), triangles=surface.nTriangleCount(),
    native_volume_mm3=volume, density_kg_per_mm3=density, native_mass_kg=volume*density,
    field_seconds=fieldSeconds, build_and_export_seconds=timer.Elapsed.TotalSeconds,
    mass_limit_kg=(double?)null, mechanical_result=false, manufacturing_release=false
};
string json=JsonSerializer.Serialize(result,new JsonSerializerOptions { WriteIndented=true });
File.WriteAllText(Path.Combine(folder,"build.json"),json+"\n");
Console.WriteLine(json);

sealed class Carrier : IImplicit
{
    readonly float halfPad, halfDepth, cap, web, eyeX, eyeR, eyeBore, eyeLength, ribHalf, ribY, ribZ;
    readonly float boltX, boltY, boltR, centerX, centerR, secondaryR, rootR;
    readonly Vector2[] secondary;
    readonly Window[] windows;
    readonly Profile[] sections;
    const int samplesPerMm=128;

    readonly record struct Profile(float Edge, float Height, float Void, float Rib, float Top);

    readonly string transition;

    public Carrier(JsonElement g, string variant)
    {
        transition=variant;
        float Get(string s) => g.GetProperty(s).GetSingle();
        var arm=g.GetProperty("arm_shell");
        var ribs=g.GetProperty("central_back_ribs");
        halfPad=Get("thickness_mm")/2;
        halfDepth=arm.GetProperty("depth_mm").GetSingle()/2;
        cap=arm.GetProperty("cap_mm").GetSingle();
        web=arm.GetProperty("web_mm").GetSingle();
        eyeX=g.GetProperty("end_centres_x_mm")[1].GetSingle();
        eyeR=Get("end_outer_radius_mm");
        eyeBore=Get("end_bore_radius_mm");
        eyeLength=Get("end_length_mm");
        ribHalf=ribs.GetProperty("width_mm").GetSingle()/2;
        ribY=ribs.GetProperty("inboard_y_mm").GetSingle();
        ribZ=ribs.GetProperty("top_z_mm").GetSingle();
        boltX=g.GetProperty("central_bolt_centres_xy_mm")[3][0].GetSingle();
        boltY=g.GetProperty("central_bolt_centres_xy_mm")[3][1].GetSingle();
        boltR=Get("central_bore_radius_mm");
        centerX=g.GetProperty("central_opening_centres_x_mm")[1].GetSingle();
        centerR=Get("central_opening_radius_mm");
        secondaryR=Get("secondary_radius_mm");
        secondary=g.GetProperty("secondary_centres_xy_mm").EnumerateArray()
            .Select(p=>new Vector2(p[0].GetSingle(),p[1].GetSingle())).ToArray();
        if (!(halfPad==4 && halfDepth==22 && eyeX==280 && eyeLength==46 && eyeR==16 &&
              eyeBore==6.75 && boltX==50 && boltY==20 && boltR==5.5 && centerX==20 &&
              centerR==12.5 && secondary.Length==2 && secondaryR==2 && ribZ==30 &&
              cap>=1.5 && cap<=4 && web>=1.6 && web<=4 && ribHalf>0 && ribHalf<2.5))
            throw new InvalidDataException("Incompatible study dimensions");
        rootR=Get("root_gusset_radius_mm");
        float inset=Get("window_edge_inset_mm"), scale=Get("window_scale");
        windows=[
            new(new(78,-25),new(146,-20),new(80,24),6,scale,inset),
            new(new(105,24),new(217,18),new(156,-22),7,scale,inset),
            new(new(172,-20),new(255,-14),new(243,15),5,Get("end_window_scale"),inset)
        ];
        sections=Enumerable.Range(0,310*samplesPerMm).Select(i=>Section(i/(float)samplesPerMm)).ToArray();
    }

    // Invert monotone cubic x(t) once per tabulated section. Endpoints included.
    static float Curve(float x,float a,float b,float c,float d,float y0,float y1,float y2,float y3)
    {
        static float Eval(float t,float a,float b,float c,float d)
        {
            float u=1-t;
            return u*u*(a*u+3*b*t)+t*t*(3*c*u+d*t);
        }
        if (x<=a) return y0;
        if (x>=d) return y3;
        float lo=0,hi=1;
        for(int k=0;k<20;k++)
        {
            float m=(lo+hi)/2;
            if (Eval(m,a,b,c,d)<x) lo=m; else hi=m;
        }
        return Eval((lo+hi)/2,y0,y1,y2,y3);
    }

    Profile Section(float x)
    {
        float width=Curve(x,65,100,220,278,36,36,20,22);
        float height=x<150 ? Curve(x,65,78,87,100,halfPad,halfPad,halfDepth,halfDepth)
                           : Curve(x,240,255,270,278,halfDepth,halfDepth,halfPad,halfPad);
        float core=halfDepth-cap;
        float hollow=x<150 ? Curve(x,65,78,87,100,0,0,core,core)
                           : Curve(x,240,255,260,268,core,core,0,0);
        // The reference boss blend fills the hollow at X = +/-260. Close the
        // cavity progressively from both skins, preserving the external profile.
        if (transition=="taper") hollow=MathF.Min(hollow,0.8f*(260-x));
        // Carry the ramp to the inner tangent of the eye, keeping the seat solid.
        if (transition=="ramp") hollow=MathF.Min(hollow,0.95f*(eyeX-eyeR-x));
        float rib=x<50 ? Curve(x,22,27,29,35,16,16,ribY,ribY)
                       : Curve(x,65,80,90,105,ribY,ribY,25,25);
        float top=Curve(x,65,80,90,105,ribZ,ribZ,halfDepth,halfDepth);
        return new(width,height,hollow,rib,top);
    }

    static float Radius(float x,float y) => MathF.Sqrt(x*x+y*y);
    static float Union(float a,float b,float width)
    {
        float h=MathF.Max(width-MathF.Abs(a-b),0);
        return MathF.Min(a,b)-h*h/(4*width);
    }

    public float fSignedDistance(in Vector3 p)
    {
        float x=MathF.Abs(p.X), y=MathF.Abs(p.Y), z=MathF.Abs(p.Z);
        if(x>300 || y>40 || z>34) return 4;
        Profile q=sections[(int)MathF.Round(x*samplesPerMm)];
        float outside=MathF.Max(y-q.Edge,MathF.Max(x-278,z-q.Height));
        float core=MathF.Max(y-q.Edge+web,MathF.Max(z-q.Void,MathF.Max(65-x,x-268)));
        float shell=MathF.Max(outside,-core);
        Vector2 xy=new(x,p.Y);
        if (x>70 && x<263)
            foreach (var window in windows) shell=MathF.Max(shell,-window.Distance(xy));
        if (x>65 && x<88)
            shell=MathF.Min(shell,MathF.Max(Radius(x-76,y-29)-rootR,z-q.Height));
        if (x<110)
        {
            float rib=MathF.Max(MathF.Abs(y-q.Rib)-ribHalf,
                MathF.Max(x-105,MathF.Max(p.Z-q.Top,-p.Z)));
            shell=Union(shell,rib,1.5f);
            float tools=Radius(x-boltX,y-boltY);
            shell=MathF.Max(shell,MathF.Min(12.5f-tools,p.Z-halfPad));
            shell=MathF.Max(shell,boltR-tools);
            shell=MathF.Max(shell,centerR-Radius(x-centerX,y));
        }
        if (x>235)
        {
            float radius=Radius(x-eyeX,z);
            float boss=MathF.Max(radius-eyeR,y-eyeLength/2);
            shell=MathF.Min(shell,boss);
            // Blend the root in XZ only, inside the arm width, leaving the seats flat.
            float fillet=Union(MathF.Max(z-q.Height,x-278),radius-eyeR,6);
            shell=MathF.Min(shell,MathF.Max(fillet,MathF.Max(y-q.Edge,260-x)));
            if (transition=="ramp") shell=MathF.Max(shell,-core);
            shell=MathF.Max(shell,eyeBore-radius);
        }
        if (p.X < -140 && p.X > -200)
            foreach (Vector2 center in secondary)
            {
                float r=Vector2.Distance(new(p.X,p.Y),center);
                shell=MathF.Max(MathF.Min(shell,MathF.Max(r-4,z-halfDepth)),secondaryR-r);
            }
        return shell;
    }
}

// Shrink each triangle by the rounding radius, then offset the resulting
// polygon outward by radius minus inset. This preserves the tangent points.
sealed class Window
{
    readonly Vector2 a,b,c;
    readonly float radius;
    public Window(Vector2 p,Vector2 q,Vector2 r,float fillet,float scale,float inset)
    {
        float u=(r-q).Length(),v=(p-r).Length(),w=(q-p).Length();
        var center=(p+q+r)/3;
        var inc=(u*p+v*q+w*r)/(u+v+w);
        float inner=MathF.Abs(Cross(q-p,r-p))/(u+v+w);
        Vector2 Shift(Vector2 vertex)=>center+scale*(inc-center+(vertex-inc)*(1-fillet/inner));
        a=Shift(p);b=Shift(q);c=Shift(r);
        if(Cross(b-a,c-a)<0) (b,c)=(c,b);
        radius=fillet*scale-inset;
        if (!(radius>0 && fillet<inner && scale<=1)) throw new InvalidDataException("Invalid window");
    }
    static float Cross(Vector2 p,Vector2 q)=>p.X*q.Y-p.Y*q.X;
    static float Segment(Vector2 p,Vector2 e)
        => (p-e*Math.Clamp(Vector2.Dot(p,e)/e.LengthSquared(),0,1)).LengthSquared();
    public float Distance(Vector2 p)
    {
        if(Cross(b-a,p-a)>=0 && Cross(c-b,p-b)>=0 && Cross(a-c,p-c)>=0) return -radius;
        float d=MathF.Min(Segment(p-a,b-a),MathF.Min(Segment(p-b,c-b),Segment(p-c,a-c)));
        return MathF.Sqrt(d)-radius;
    }
}
