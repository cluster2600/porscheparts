using System.Diagnostics;
using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using PicoGK;

// One implicit stock evaluation. No previous carrier, input STL or manually patched triangles.
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
if (args.Length is < 2 or > 5 || (args.Length == 5 && args[4] != "--legacy-6"))
    throw new ArgumentException("STUDY_JSON NEW_DIRECTORY [PITCH_MM] [nominal|0..255] [--legacy-6]");
string folder = Path.GetFullPath(args[1]);
float pitch = args.Length >= 3 ? float.Parse(args[2]) : .5f;
if (!(pitch >= .125f && pitch <= .5f)) throw new ArgumentException("Pitch outside 0.125–0.5 mm");
if (Directory.Exists(folder) || File.Exists(folder)) throw new IOException("Use a new directory");
string which = args.Length >= 4 ? args[3] : "nominal";
int? corner = which == "nominal" ? null : int.Parse(which);
if (corner is < 0 or > 255) throw new ArgumentOutOfRangeException(nameof(corner));
string Hash(Stream stream) => Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();
byte[] input = File.ReadAllBytes(args[0]);
string digest = Hash(new MemoryStream(input));
if (digest != "a1afdccd8e917e05c8b902367cb9ba99c646bbd35cd0306b14623c9b6239df59")
    throw new InvalidDataException("Review new study inputs first");
using var study = JsonDocument.Parse(input);
var span = study.RootElement.GetProperty("span");
var point = new Dictionary<string,float>();
float Pick(JsonElement nominal, JsonElement bounds) =>
    corner is int i ? bounds[i >> (7-point.Count) & 1].GetSingle() : nominal.GetSingle();
point["span"] = Pick(span.GetProperty("study_value_mm"), span.GetProperty("study_range_mm"));
foreach (string group in new[] { "bolt_pattern", "bend" })
    foreach (var p in study.RootElement.GetProperty("photo_estimates").GetProperty(group)
                                .GetProperty("values_mm").EnumerateObject())
        point[p.Name] = Pick(p.Value.GetProperty("study"), p.Value.GetProperty("cover"));
if (point.Count != 8) throw new InvalidDataException("Expected eight dimensions");
// Reproduce the first comparison only when explicitly requested.
float endBlend = args.Length == 5 ? 6f : 5f;
Blank blank = new(point, endBlend);
Directory.CreateDirectory(folder);
using var library = new Library(pitch);
using var log = new LogFile(Path.Combine(folder,"PicoGK.log"), false);
Library.RegisterGlobalLibrary(library);
Library.RegisterGlobalLog(log);
var timer = Stopwatch.StartNew();
using Voxels vox = new(library, blank, new BBox3(new(-410,-65,-33), new(410,65,50)));
if (vox.bIsEmpty()) throw new InvalidDataException("Empty implicit body");
vox.CalculateProperties(out float volume, out _);
double fieldSeconds = timer.Elapsed.TotalSeconds;
using Mesh surface = new(vox);
string path = Path.Combine(folder,"raw.stl");
surface.SaveToStlFile(path);
vox.SaveToVdbFile(Path.Combine(folder,"stock.vdb"));
timer.Stop();
using var stl = File.OpenRead(path);
using var vdb = File.OpenRead(Path.Combine(folder,"stock.vdb"));
var result = new {
    status="unmachined_concept_only", corner=which, inputs_mm=point, pitch_mm=pitch, end_blend_mm=endBlend,
    input_sha256=digest, assembly_version=typeof(Voxels).Assembly.GetName().Version?.ToString(),
    stl_sha256=Hash(stl), vdb_sha256=Hash(vdb), triangles=surface.nTriangleCount(),
    native_volume_mm3=volume, field_seconds=fieldSeconds,
    build_and_export_seconds=timer.Elapsed.TotalSeconds,
    material=(string?)null, mass_limit_kg=(double?)null, manufacturing_authorized=false
};
string json=JsonSerializer.Serialize(result,new JsonSerializerOptions { WriteIndented=true });
File.WriteAllText(Path.Combine(folder,"build.json"),json+"\n");
Console.WriteLine(json);

sealed class Blank : IImplicit
{
    readonly float end, rise, bend, endBlend;
    readonly Vector2[] pads;

    public Blank(Dictionary<string,float> d, float endBlend)
    {
        this.endBlend = endBlend;
        end = d["span"]/2;
        rise = d["middle_to_tube_line"];
        bend = d["arms_lean_from_centre"];
        float s = d["group_sideways"], h = d["group_above_tube_middle"];
        float u = d["upper_pair_apart"]/2, l = d["lower_pair_apart"]/2, r = d["rows_apart"]/2;
        pads = [new(s-u,h+r), new(s+u,h+r), new(s-l,h-r), new(s+l,h-r)];
    }

    static float Ramp(float x, float a, float b)
    {
        float t = Math.Clamp((x-a)/(b-a), 0, 1);
        return t*t*(3-2*t);
    }

    // Rounded intersection of signed half-spaces. Negative values are solid.
    static float Round(float a, float b, float radius)
    {
        a += radius;
        b += radius;
        if (MathF.Min(a,b) <= 0) return MathF.Max(a,b)-radius;
        return MathF.Sqrt(a*a+b*b)-radius;
    }

    static float Join(float a, float b, float width)
    {
        float t = MathF.Max(width-MathF.Abs(a-b),0);
        return MathF.Min(a,b)-t*t/(4*width);
    }

    public float fSignedDistance(in Vector3 p)
    {
        float x = MathF.Abs(p.X), y = MathF.Abs(p.Y);
        float z = p.Z-rise*Ramp(x,bend,end-40);
        float taper = Ramp(x,94,215);
        float edge = 56-25*taper;
        float gauge = 6-2*taper;
        float depth = 22-12*Ramp(x,end-60,end-8);
        // Only blend the inside corner. Keep the outside and datum plane unchanged.
        float inside = Join(-z-gauge, edge-4-y, 4);
        float channel = Round(y-edge, MathF.Max(z,-depth-z), 1.5f);
        float field = MathF.Max(x-(end-1), MathF.Max(channel,inside));
        if (x < 102 && p.Z < -2)
        {
            foreach (var pad in pads)
            {
                float radial = Vector2.Distance(new(p.X,p.Y),pad)-12;
                float boss = Round(radial, -p.Z-9, 1);
                field = Join(field, boss, 2);
            }
        }
        if (x > end-32)
        {
            float radial = Vector2.Distance(new(x,p.Z),new(end,rise))-19;
            float blank = Round(radial, y-36, 2);
            // At |Y| = 36 the nearest channel wall is at least 5 mm away.
            // A wider join adds material on the nominal clamping planes.
            field = Join(field, blank, endBlend);
        }
        return field;
    }
}
