# 993 Turbo | 300 mm horizontal fan shroud study

![Revised split shell with 300 mm fan](split.png)

**Keep the split shell for the next packaging iteration.** The wider
outlets move 6.0% more air in the model, but 7.3% less crosses the six
projected cylinder footprints. The intake concept collides with the shell.
The revised study needs a new intake and a supported shaft connection.

| Split layout across the central pair | Wider exits seen from below |
|---|---|
| ![Straight intake sleeves beside the centrebody](split-section.png) | ![Six annular exits around the sleeves](tuned-underside.png) |

* [Engine and bay assessment](../flat-fan-installed/README.md) checks the drive against the trial case and tests airflow before the fan and through the fin passages.
* [Installation and interference tests](installation/README.md) cover the M64/60 intake concept, six bank envelopes and the observed 935 drive with 42 joint components.
* [Flow comparison](flow/README.md) uses five PicoGK passages in OpenFOAM and checks six outlets against the fixed stage.
* [Laminate study](laminate/README.md) compares local carbon and carbon/aramid reinforcement on all five layouts.

## Original arrangement

![Original low shell with 300 mm fan](assembly.png)

This is a packing study for the [seven-blade stage with 15 guide vanes](../flat-fan-study/README.md).
The owner's reference screenshot suggested a central circular seat, two sloping
banks and clearance for induction hardware. Its listings mix designs. No
photo pixels or dimensions were copied. The gold colour distinguishes the
shell and does not specify material.

| Shell from above | Lower face |
|---|---|
| ![Shell](shell.png) | ![Underside](underside.png) |

On the original tall and low shells the six **outer** Ø52 mm dry bores are speculative intake clearances. They
remain isolated from the air chamber. The six **inner** Ø108 mm outlets
feed the two banks in the model. Their centres at X ±205 and Y −120, 0
and 120 mm use the shifted [R2d frame](../../../twins/993-installed-cooling-f1/study-r2d.json).
Neither set establishes the distances between real cylinders. The lower
plate with an exterior lip represents a seal boundary. A finished assembly
may use the engine surfaces and separate baffles instead of a plate.

## Axial fit and airflow

![Section through the middle pair](section.png)

The fixed stage underside locates at the shroud top. The rotor is inside
the existing stationary ring. The air passage opens from radii 89.3–152
toward 60–180 mm over 74 mm and blends into a shared chamber. The centre
and front tunnel reserve space for a drive. The shroud should transfer
pressure and vibration to case mounts. The shaft and belt loads belong
on the bearing carrier. No fasteners or functional seats are specified.

| Study | Shell height | With fan | Shell volume | Capped air volume |
|---|---:|---:|---:|---:|
| Tall | 222 mm | 342 mm | 3.104 L | 32.15 L |
| Low | 174 mm | 294 mm | 2.740 L | 23.51 L |
| Low oval | 174 mm | 294 mm | 2.735 L | 23.52 L |
| Split | 174 mm | 294 mm | 2.879 L | 21.29 L |
| Wider exits (tuned) | 174 mm | 294 mm | 2.846 L | 21.32 L |

All five are 678 × 416 mm at the flange. At nominal 4 mm field offset the low
shell removes 11.7% material but sacrifices 26.9% air volume. Offset is
not a uniform laminate thickness. The 300 mm height used for comparison
belongs to the [intercooler assumption](../../../twins/993-intercooler/750-hp/architecture/assumptions.json).
These heights cover the fan and shell only. The split trial with the donor
joint reaches Z 313.25 mm at the four studs, 19.25 mm above the ring.
This exceeds the provisional 300 mm space by 13.25 mm if the two share
the same base. Placing a 150 mm cooler directly on top would require
463.25 mm before clearance allowances. Verify its actual position first.
The [interface contract](../../../twins/993-installed-cooling-f1/interface-contract.json)
still needs measured sealing edges, case holes, shaft, intake, alternator
and cooler positions, deck lid travel and motion allowances.

## Design changes

The oval trial lengthens just the two central Ø108 exits to 108 × 116 mm,
leaving an 8 mm web. It retains the original dry wells. In all three early
layouts the intake centreline misses those wells by 77 mm at the middle pair.

The split study reserves six straight Ø46 mm intake routes inside Ø52 mm
dry sleeves at X ±215 and Y 0, ±118. The openings surround Ø68 mm sleeve
feet. Outer ellipses are 148 × 108 mm at the ends and 148 × 112 mm at
the middle pair. The tuned variant increases their widths to 168 and 156 mm
respectively. Both retain the 10 mm longitudinal webs, expand the central
base bore to Ø162 mm, open the drive tunnel to a 166 mm wide by 72 mm high
recess at Y below −163 mm and use an 85 mm inner air radius at the bottom
of the transition. The straight reservations omit flanges, bends and plenums.

![Exit speed and projection for the two revised layouts](flow/outlets.png)

The drive clears the shell in a lowered position. Its joint sits unsupported
101.4 mm above the highest scanned point. No torque path crosses that space.
The joint also falls short of the rotor band radially. Before locating the
bearing carrier and seal skirts, register the actual engine, head ports,
case bosses, fin packs and drive axes to the same frame. The
[M64/60 register](../../../twins/m64-engine-system/README.md) still lacks
measured interface geometry. A broader opening alone cannot establish
cooling or clearances against actual cylinder heads.

## Replay and checks

Use .NET SDK 9.0.319 with PicoGK 2.3.0 on Apple Silicon, Python with VTK
9.7.1, NumPy and trimesh. Set STAGE to the private 300 mm directory with
the existing assembled.glb. From repository root run

```sh
set -eu
D=docs/993/flat-fan-shroud
O=$(mktemp -d)
cp "$D/Program.cs" "$D/Shroud.csproj" "$O/"
dotnet build "$O/Shroud.csproj" -c Release
for layout in low tall oval split tuned; do
  for pitch in 1 1.5; do
    dest="$O/$layout-$pitch"
    dotnet "$O/bin/Release/net9.0/Shroud.dll" docs/993/flat-fan-study/results.json "$pitch" "$dest" "$layout"
    python3 "$D/readback.py" "$dest" "$layout"
  done
done
for layout in low split tuned; do
  python3 "$D/view_shroud.py" "$O/$layout-1" "$STAGE"
done
```

Run `python3 docs/993/flat-fan-shroud/check.py` to cross-check the saved
geometry, installation, material and CFD evidence without the private files.

The [receipts](checks.json) identify the raw and exact-welded STL outputs
in mm. Readback drops collapsed triangles, checks one connected region,
free and nonmanifold edges, positive volume and minimum area, then samples
the six ports, dry wells, central corridor and annular inlet. The 1.5 and
1 mm shell volumes differ by less than 0.22% for every concept. This does
not check local thickness, self-intersection, load capacity or engine fit.
GLB uses metres and reduced triangles for review.

Rejected trials included reversed port subtraction producing six loose discs,
a coincident floor joint producing nonmanifold edges on the finer grid and
a review simplification with one nonmanifold edge. The floor now overlaps
the shell by 2 mm. The final display mesh keeps twice as many triangles.
No manufacturing release or catalogue part was created.
