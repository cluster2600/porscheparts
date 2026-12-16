// Independent voxel screen for a checked specimen export. Never close or offset the input.
using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using PicoGK;

if (args.Length != 4)
    throw new ArgumentException("rotor.stl audit.json pitch-mm new-directory");

string Hash(string name)
{
    using var stream = File.OpenRead(name);
    return Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();
}

var source = Hash(args[0]);
using var doc = JsonDocument.Parse(File.ReadAllText(args[1]));
var audit = doc.RootElement;
if (audit.GetProperty("stl_sha256").GetString() != source ||
    !audit.GetProperty("mesh_pass").GetBoolean())
    throw new InvalidDataException("Missing matching mesh audit");
float pitch = float.Parse(args[2], CultureInfo.InvariantCulture);
if (pitch is not (1f or .5f or .25f))
    throw new ArgumentOutOfRangeException(nameof(pitch));

var folder = Path.GetFullPath(args[3]);
if (Directory.Exists(folder))
    throw new IOException("Use a new output directory");
Directory.CreateDirectory(folder);
using var lib = new Library(pitch);
using var mesh = Mesh.mshFromStlFile(args[0], Mesh.EStlUnit.MM, 1f, null, lib);
var size = mesh.oBoundingBox().vecSize();
if (mesh.nTriangleCount() != audit.GetProperty("faces").GetInt32() ||
    Math.Abs(size.X - 270.3f) > 1f || Math.Abs(size.Y - 270.5f) > 1f ||
    Math.Abs(size.Z - 78.4f) > 1f)
    throw new InvalidDataException("Unexpected STL scale or triangle count");
using var vox = new Voxels(mesh);
vox.CalculateProperties(out float volume, out BBox3 bounds);
using var surface = vox.mshAsMesh();
var path = Path.Combine(folder, "surface.stl");
surface.SaveToStlFile(path, Mesh.EStlUnit.MM);
int boreBlocked = 0;
for (int i = -25; i <= -2; i++)
    if (vox.bIsInside(new Vector3(0, 0, i))) boreBlocked++;
var result = new {
    source_sha256 = source, surface_sha256 = Hash(path),
    pitch_mm = pitch, volume_mm3 = volume, triangles = surface.nTriangleCount(),
    centreline_blocked_samples = boreBlocked, centreline_samples = 24,
    status = "inspection_only", manufacturing_authorised = false
};
if (!(volume > 0 && float.IsFinite(volume)) || surface.nTriangleCount() == 0)
    throw new InvalidDataException("Empty voxel result");
File.WriteAllText(Path.Combine(folder,"voxel.json"), JsonSerializer.Serialize(result));
Console.WriteLine(JsonSerializer.Serialize(result));
