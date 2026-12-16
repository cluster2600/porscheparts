using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using PicoGK;
using static System.MathF;

// Each field is sampled independently, including the tool that preserves the outer wheel.
if (args.Length != 3) throw new ArgumentException("inputs.json pitch-mm new-directory");
string Hash(string path)
{
    using var s = File.OpenRead(path);
    return Convert.ToHexString(SHA256.HashData(s)).ToLowerInvariant();
}

var input = JsonDocument.Parse(File.ReadAllBytes(args[0])).RootElement;
float pitch = float.Parse(args[1], System.Globalization.CultureInfo.InvariantCulture);
if (pitch is not (.4f or .2f or .1f or .05f) || input.GetProperty("manufacturing_authorized").GetBoolean()
    || input.GetProperty("calibrated").GetBoolean() || input.GetProperty("lobes").GetInt32() != 22)
    throw new ArgumentException("Expected a conditional 935 case");
var profile = input.GetProperty("shaft_profile").Deserialize<float[]>()!;
if (profile.Length != 1408 || profile.Any(x => !(x > 10 && x < 13)))
    throw new ArgumentException("Invalid shaft profile");
string folder = Path.GetFullPath(args[2]);
if (Directory.Exists(folder)) throw new IOException("Use a new output directory");
Directory.CreateDirectory(folder);
using var lib = new Library(pitch);
var rows = new List<object>();
var pad = new Vector3(4*pitch);

void Make(string name, float reach, float low, float high, Func<Vector3,float> sdf,
          Vector2 centre = default)
{
    // Local volume convergence check for the four smallest hex caps only.
    if (pitch == .05f && !name.StartsWith("Cap", StringComparison.Ordinal)) return;
    Vector3 min = new(centre.X-reach, centre.Y-reach, low);
    Vector3 max = new(centre.X+reach, centre.Y+reach, high);
    using var vox = new Voxels(lib, new Field(sdf), new BBox3(min-pad, max+pad));
    vox.CalculateProperties(out float volume, out _);
    using var mesh = vox.mshAsMesh();
    if (volume <= 0 || mesh.nTriangleCount() < 10) throw new InvalidDataException(name);
    string file = Path.Combine(folder, name+".stl");
    mesh.SaveToStlFile(file, Mesh.EStlUnit.MM);
    rows.Add(new { name, volume_mm3 = volume, faces = mesh.nTriangleCount(), sha256 = Hash(file) });
    Console.WriteLine($"{name} {volume:F3} mm3, {mesh.nTriangleCount()} triangles");
    File.WriteAllText(Path.Combine(folder, "parts.json"), JsonSerializer.Serialize(new {
        input_sha256 = Hash(args[0]), pitch_mm = pitch, picogk = "2.3.0", parts = rows,
        manufacturing_authorized = false, fit_verified = false
    }));
}

static float Band(float x, float low, float high) => Max(low-x, x-high);
static float Slab(float xy, float z, float bottom, float top) => Max(xy, Band(z,bottom,top));
static Vector2 XY(Vector3 p) => new(p.X, p.Y);
static Vector2 Unit(float degrees) => new(Cos(degrees*PI/180), Sin(degrees*PI/180));
static Vector2 Turn(Vector2 p) => new(-p.Y, p.X);
static float Hex(Vector2 xy, float across)
{
    var a = Vector2.Abs(xy);
    return Max(a.X, .5f*a.X+.8660254f*a.Y)-across/2;
}
static float PairHoles(Vector2 p, Vector2 offset) =>
    Min((p-offset).Length(), (p+offset).Length());
static float Holes(Vector2 p, Vector2[] centres)
{
    float d = float.PositiveInfinity;
    foreach (var c in centres) d = Min(d, Vector2.DistanceSquared(p,c));
    return Sqrt(d);
}
static float Jaw(Vector2 p, Vector2 axis, float r, float inner, float outer)
{
    float along = Abs(Vector2.Dot(p,axis));
    float across = Abs(Vector2.Dot(p,Turn(axis)));
    return Max(Band(r,inner,outer), .9063078f*across-.4226183f*along);
}

float radius = input.GetProperty("stud_radius").GetSingle();
var b = Unit(input.GetProperty("b_deg").GetSingle());
var a = -Turn(b);
var studs = new[] { radius*a, radius*b, -radius*a, -radius*b };
var bolts = Enumerable.Range(0,8).Select(i => input.GetProperty("outer_radius").GetSingle()
            * Unit(input.GetProperty("outer_deg").GetSingle()+45*i)).ToArray();

// Unobserved seats, widths, fastener envelopes and axial stack are study parameters only.
var screws = Enumerable.Range(0,4).Select(i => 23.25f*Unit(-8+90*i)).ToArray();
const float seat = .20f, hubTop = 26.27f, padTop = 40.27f, bushTop = 50.27f;
const float lower = 5.35f, upper = 16.25f, clamp = 20.05f;
const float studR = 2.5f, shankR = 2.75f, studHole = 2.82f, boltHole = 3.15f;

Make("Hub", 36, seat, padTop, p => {
    var xy = XY(p);
    float r = xy.Length(), z = p.Z;
    float u = (Atan2(p.Y,p.X)/(2*PI)+1)*profile.Length;
    int i = (int)u;
    float bore = float.Lerp(profile[i%profile.Length], profile[(i+1)%profile.Length], u-i);
    bore = float.Lerp(13.10f, bore, Math.Clamp((z-1.05f)/.75f,0,1));
    float body = Slab(r-17.5f,z,seat,15);
    body = Min(body, Slab(r-26.68f,z,14.25f,hubTop));
    body = Max(body,-Slab(Holes(xy,screws)-2.26f,z,12,20.8f));
    body = Min(body, Slab(r-29.75f,z,24.27f,hubTop));
    // Preserve a path from above between the carrier's B/D jaws.
    // This relief changes the hidden upper bearing land and is a hypothesis.
    float window = .8829476f*Abs(Vector2.Dot(xy,a))-.4694716f*Abs(Vector2.Dot(xy,b));
    body = Max(body, -Max(18.85f-r,window));
    body = Min(body, Slab(Jaw(xy,a,r,19.40f,29.70f),z,25,padTop));
    body = Min(body, Slab(Jaw(xy,a,r,19.40f,35.60f),z,26.67f,padTop));
    body = Max(body, -Slab(PairHoles(xy,studs[0])-studHole,z,31.25f,45));
    return Max(body, bore-r);
});

// Install the bearing and the detachable retainer from below the two sets of jaws.
Make("Retainer",30,9.35f,14.25f,p =>
    Slab(Max(Band(XY(p).Length(),17.8f,29.75f),2.26f-Holes(XY(p),screws)),p.Z,9.35f,14.25f));
for (int i=0;i<4;i++) {
    var c = screws[i];
    Make("Screw"+(i+1),5,5.25f,20.3f,p => {
        float r = (XY(p)-c).Length();
        return Min(Slab(r-4.65f,p.Z,5.25f,9.35f),Slab(r-1.95f,p.Z,8,20.3f));
    },c);
}

Make("Bearing", 35, 14.25f, 23.9f, p =>
    Slab(Band(XY(p).Length(),26.90f,34.50f),p.Z,14.25f,23.9f));

Make("Carrier", 58, 0, padTop, p => {
    var xy = XY(p);
    float r = xy.Length(), z = p.Z;
    float wall = Slab(Band(r,34.8f,44.4f),z,0,20.5f);
    wall = Min(wall, Slab(Band(r,34.8f,42.25f),z,18,26.25f));
    wall = Min(wall, Slab(Band(r,32.3f,42.25f),z,23.9f,26.25f));
    wall = Min(wall, Slab(Band(r,36.4f,57.55f),z,0,lower));
    wall = Min(wall, Slab(Jaw(xy,b,r,32.55f,37.75f),z,25,padTop));
    wall = Min(wall, Slab(Jaw(xy,b,r,19.40f,37.75f),z,26.67f,padTop));
    wall = Max(wall, -Slab(PairHoles(xy,studs[1])-studHole,z,31.25f,45));
    return r>46 ? Max(wall,boltHole-Holes(xy,bolts)) : wall;
});

Make("ClampRing",58,upper,clamp,p =>
    Slab(Max(Band(XY(p).Length(),44.85f,57.55f),boltHole-Holes(XY(p),bolts)),p.Z,upper,clamp));

// The separate wheel tool removes the old merged core, heads and tails from the audited rotor.
Make("WheelTool",59,-12,48,p => {
    float r = XY(p).Length();
    float d = Min(r-44.85f,Max(r-58.12f,-Band(p.Z,lower,upper)));
    if (r>46) d=Min(d,Holes(XY(p),bolts)-boltHole);
    return Slab(d,p.Z,-12,48);
});

Make("Washer",17.3f,hubTop,28.27f,p => Slab(Band(XY(p).Length(),10.4f,17),p.Z,hubTop,28.27f));
Make("Nut",18,28.27f,36.27f,p =>
    Slab(Max(10.17f-XY(p).Length(),Hex(XY(p),29)),p.Z,28.27f,36.27f));

Make("Coupling",37,padTop+.25f,bushTop-.25f,p => {
    var xy = XY(p);
    float x = Abs(Vector2.Dot(xy,a)), y = Abs(Vector2.Dot(xy,b));
    float d = Holes(xy,studs);
    float bridge = Abs(x+y-radius)*.70710678f-5.05f;
    return Slab(Max(Min(d-7.85f,bridge),5.27f-d),p.Z,padTop+.25f,bushTop-.25f);
});

const float strap = 1.55f;
foreach (bool raised in new[] {false,true}) {
    var axis = raised ? a : b;
    Make(raised ? "StrapAC" : "StrapBD",34,bushTop,bushTop+4,p => {
        var xy = XY(p);
        float x = Abs(Vector2.Dot(xy,axis)), y = Abs(Vector2.Dot(xy,Turn(axis)));
        float lift = raised ? 2.1f*Math.Clamp((20-x)/9,0,1) : 0;
        float outline = new Vector2(Max(x-radius,0),y).Length()-5.95f;
        return Slab(Max(outline,studHole-PairHoles(xy,axis*radius)),p.Z-lift,bushTop,bushTop+strap);
    });
}

for (int i=0;i<4;i++) {
    var c = studs[i];
    char id = "ABCD"[i];
    Make("Sleeve"+id,5.2f,padTop,bushTop,p =>
        Slab(Band((XY(p)-c).Length(),studHole,5),p.Z,padTop,bushTop),c);
    Make("Stud"+id,3,31.60f,58.05f,p =>
        Slab((XY(p)-c).Length()-studR,p.Z,31.60f,58.05f),c);
    Make("Cap"+id,6.3f,bushTop+strap,56.82f,p =>
        Slab(Max(studHole-(XY(p)-c).Length(),Hex(XY(p)-c,10)),p.Z,bushTop+strap,56.82f),c);
}
for (int i=0;i<8;i++) {
    var c = bolts[i];
    Make("Bolt"+(i+1),6,-6.75f,25.65f,p => {
        float r = (XY(p)-c).Length();
        return Min(Slab(r-5.4f,p.Z,-6.75f,0),Slab(r-shankR,p.Z,-1,25.65f));
    },c);
    Make("Lock"+(i+1),6,clamp,24.55f,p =>
        Slab(Max(boltHole-(XY(p)-c).Length(),Hex(XY(p)-c,9.5f)),p.Z,clamp,24.55f),c);
}

sealed class Field(Func<Vector3,float> distance) : IImplicit
{
    public float fSignedDistance(in Vector3 point) => distance(point);
}
