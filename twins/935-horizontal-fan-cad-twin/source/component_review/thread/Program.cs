using System.Numerics;
using System.Text.Json;
using PicoGK;
using static System.MathF;

if (args.Length!=3 || Directory.Exists(args[2]))
    throw new ArgumentException("profile.json pitch-mm new-directory");
var study = JsonDocument.Parse(File.ReadAllBytes(args[0])).RootElement;
float pitch = float.Parse(args[1], System.Globalization.CultureInfo.InvariantCulture);
if (pitch is not (.2f or .1f or .05f) || study.GetProperty("manufacturing_authorized").GetBoolean())
    throw new ArgumentException("Inspection only");
Directory.CreateDirectory(args[2]);
using var lib = new Library(pitch);
foreach (var row in study.GetProperty("trials").EnumerateArray())
{
    int d = row.GetProperty("diameter_mm").GetInt32();
    float shift = row.GetProperty("phase_mm").GetSingle();
    using var vox = new Voxels(lib, new Nut(d,shift),
        new BBox3(new Vector3(-18,-18,27),new Vector3(18,18,38)));
    using var mesh = vox.mshAsMesh();
    mesh.SaveToStlFile(Path.Combine(args[2], $"M{d}.stl"), Mesh.EStlUnit.MM);
    Console.WriteLine($"{pitch} mm M{d} {mesh.nTriangleCount()} triangles");
}

// Same external envelope as the inspection nut. No pitch diameter tolerance or runout.
sealed class Nut(int diameter, float phase) : IImplicit
{
    public float fSignedDistance(in Vector3 p)
    {
        float x = Abs(p.X), y = Abs(p.Y);
        float hex = Max(x,.5f*x+.8660254f*y)-14.5f;
        float z = Max(28.27f-p.Z,p.Z-36.27f);
        const float step = 1.5f;
        float h = Sqrt(3)*step/2;
        float dz = p.Z-step*Atan2(p.Y,p.X)/(2*PI)-phase;
        float wave = Abs(dz-step*Round(dz/step));
        float depth = Math.Clamp(.375f*h-Sqrt(3)*(step/4-wave),0,.625f*h);
        return Max(Max(z,hex),.5f*(diameter/2f-depth-Sqrt(x*x+y*y)));
    }
}
