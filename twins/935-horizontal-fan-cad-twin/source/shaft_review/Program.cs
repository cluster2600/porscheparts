// Compare acquired shaft points on local solid sections. Full rotor remains intact on disk.
using System.Globalization;
using System.Numerics;
using System.Security.Cryptography;
using System.Text.Json;
using PicoGK;

if (args.Length != 3)
    throw new ArgumentException("trial-folder pitch-mm new-report.json");
string Hash(string name)
{
    using var stream = File.OpenRead(name);
    return Convert.ToHexString(SHA256.HashData(stream)).ToLowerInvariant();
}

string folder = Path.GetFullPath(args[0]);
var witness = Path.Combine(folder, "shaft.f32");
using var trial = JsonDocument.Parse(File.ReadAllText(Path.Combine(folder, "trial.json")));
if (trial.RootElement.GetProperty("witness_sha256").GetString() != Hash(witness)
    || new FileInfo(witness).Length != 12226 * 12)
    throw new InvalidDataException("Wrong witness data");
var pitch = float.Parse(args[1], CultureInfo.InvariantCulture);
if (pitch is not (.5f or .25f or .125f))
    throw new ArgumentException("Unexpected grid");
using var library = new Library(pitch);
var rows = new List<object>();
foreach (var label in new[] { "order22_plus_0.0", "order22_plus_0.3" })
{
    var path = Path.Combine(folder, label, "rotor.stl");
    using var audit = JsonDocument.Parse(File.ReadAllText(Path.Combine(folder, label, "audit.json")));
    var info = audit.RootElement;
    if (!info.GetProperty("mesh_pass").GetBoolean() ||
        info.GetProperty("stl_sha256").GetString() != Hash(path))
        throw new InvalidDataException("Expected checked triangle mesh");
    using var mesh = Mesh.mshFromStlFile(path, Mesh.EStlUnit.MM, 1f, null, library);
    if (mesh.nTriangleCount() != info.GetProperty("faces").GetInt32())
        throw new InvalidDataException("Triangle count mismatch");
    using var vox = new Voxels(mesh);
    int inside = 0, blocked = 0;
    using var reader = new BinaryReader(File.OpenRead(witness));
    for (int i = 0; i < 12226; i++)
    {
        var p = new Vector3(reader.ReadSingle(), reader.ReadSingle(), reader.ReadSingle());
        if (vox.bIsInside(p)) inside++;
    }
    for (int z = 1; z <= 19; z++)
        if (vox.bIsInside(new Vector3(0, 0, z))) blocked++;
    if (blocked != 0) throw new InvalidDataException("Blocked axis");
    rows.Add(new { label, stl_sha256 = Hash(path), inside, blocked, witnesses = 12226 });
}
using var output = new FileStream(args[2], FileMode.CreateNew);
JsonSerializer.Serialize(output, new { pitch_mm = pitch, shaft_sha256 = Hash(witness), rows,
    scope = "independent voxel sensitivity only", accepted_fit = false });
