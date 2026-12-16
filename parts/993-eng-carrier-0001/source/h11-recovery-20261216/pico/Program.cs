using System.Numerics;
using System.Text.Json;
using PicoGK;

// Native H14 probe. All points are relative to a local origin, in millimetres.
if (args.Length != 2) throw new ArgumentException("INPUT_JSON NEW_DIRECTORY");
string folder = Path.GetFullPath(args[1]);
if (Directory.Exists(folder)) throw new IOException("Fresh output required");
Directory.CreateDirectory(folder);
using var input = JsonDocument.Parse(File.ReadAllText(args[0]));
var root = input.RootElement;
int n = root.GetProperty("half").GetInt32();
float h = root.GetProperty("step").GetSingle();
if (n < 1 || n > 160 || !(h >= 1f/256 && h <= 1f/16))
    throw new ArgumentException("Invalid grid");
using Library lib = new(h);
using LogFile log = new(Path.Combine(folder, "PicoGK.log"), false);
Library.RegisterGlobalLibrary(lib);
Library.RegisterGlobalLog(log);
using Mesh surface = new(lib);
foreach (var q in root.GetProperty("vertices").EnumerateArray())
{
    Vector3 point = new(q[0].GetSingle(), q[1].GetSingle(), q[2].GetSingle());
    surface.nAddVertex(point);
}
foreach (var t in root.GetProperty("triangles").EnumerateArray())
    surface.nAddTriangle(t[0].GetInt32(), t[1].GetInt32(), t[2].GetInt32());

using Voxels domain = new(surface);
if (domain.bIsEmpty()) throw new InvalidDataException("Empty local field");
domain.CalculateProperties(out float volume, out _);
using Mesh extracted = new(domain);
using (BinaryWriter stream = new(File.Create(Path.Combine(folder, "surface.bin"))))
{
    void Write(Vector3 p) { stream.Write(p.X); stream.Write(p.Y); stream.Write(p.Z); }
    for (int i = 0; i < extracted.nTriangleCount(); ++i)
    {
        extracted.GetTriangle(i, out Vector3 a, out Vector3 b, out Vector3 c);
        Write(a); Write(b); Write(c);
    }
}
int inside = 0;
using (BinaryWriter stream = new(File.Create(Path.Combine(folder, "inside.bin"))))
    for (int i = -n; i <= n; ++i)
        for (int j = -n; j <= n; ++j)
            for (int k = -n; k <= n; ++k)
            {
                bool hit = domain.bIsInside(new Vector3(i*h, j*h, k*h));
                stream.Write(hit);
                if (hit) inside++;
            }
File.WriteAllText(Path.Combine(folder, "native.json"), JsonSerializer.Serialize(new {
    native_volume_mm3 = volume, occupied = inside,
    source_faces = surface.nTriangleCount(), extracted_faces = extracted.nTriangleCount()
}));
