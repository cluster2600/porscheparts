# 935 | Load paths, bearing revision and rotation

16 December 2026. **Keep B as an inspection candidate. No accepted mechanical joint.**
The measurements assume one mm per OBJ unit and a common donor. Both remain
unverified. The original [PicoGK assembly](COMPONENT_REVIEW.md) stays intact.

| Question | Result and next evidence |
|---|---|
| What turns the hub and what clamps it? | [Shaft study](SHAFT_FIT.md). Order 22, apparent pitch near 1.50 mm. Measure tooth form, thread diameters, axial shoulder and engagement. |
| How can the bearing be supported? | [Bearing trial](BEARING_FIT.md). Bottom insertion restores the cylindrical seat. Verify identification, both race stops, cover attachment, clearances and lubrication. |
| What changed with the windows? | The conditional C3D10 comparison below favours B. Fillets, contacts, local tooth stress and fatigue remain unqualified. |
| How is torque shared? | [Flexible disc](DISC_LOAD.md). The clearance model lacks stiffness before contact. Test the actual bush connection and torque versus angle including unloading. |
| Where could vibration matter? | [Blade study](BLADE_SPIN.md) and two-inertia sensitivity below. Obtain a modal survey and reflected shaft inertia before identifying critical speeds. |

## Three nut hypotheses

The original smooth-bore nut remains an unengaged placeholder in both inspection
scenes. For a separate test, [thread_profile.py](source/component_review/thread_profile.py)
sweeps 300 phases over one turn on 5,214 tip vertices in the nut's axial span
(Z 28.27 to 36.27 mm, radius above 8). The nominal metric profile uses a 60°
V truncated at D and D − 1.082532p, with pitch diameter D − 0.649519p.
Compare the [6H basic table](https://amesweb.info/screws/metric-internal-thread-dimensions-chart.aspx).
For all three trials pitch is 1.50 mm and the phase maximizing minimum radial gap
is 0.22 mm. Even counting only the fewest intrusions at any tested phase gives
5,079 for M18 and 988 for M20. M22 has no engagement. No nominal diameter selected.

| Trial | Worst analytical radial gap, mm | Inside PicoGK solid at 0.20 / 0.10 / 0.05 mm | Deeper than 0.2 mm, finest |
|---|---:|---|---:|
| M18 | −1.403 | 5,206 / 5,208 / 5,212 | 4,924 |
| M20 | −0.403 | 1,256 / 1,373 / 1,402 | 75 |
| M22 | +0.597 | 0 / 0 / 0 | 0 |

The [PicoGK cutter](source/component_review/thread/Program.cs) tests a simplified
helix with no tolerance, lead-in, runout or load. The acquisition lacks part of
the circumference. These are penetration counts on the selected samples, not
a gauge inspection. Rechecking the revised B hub against the original drive
triangles repeats the first axial crossing at 0.040 mm (0.035 clear) and 3,495
crossing pairs when closing the nominal 0.2 mm. The seat cannot simply be moved.

## Isolated hub

Use the original unrelieved hub as a **blocked control**, A as the relieved
assembly and B as the revised housing trial. Only A and B pass sampled assembly.
B changes both the arms and the journal, so differences cannot be attributed
to the windows alone. The bearing, its cover and the flexible element exert no
load in this isolated calculation. No result certifies the assembly.

[hub_load.py](source/component_review/hub_load.py) rebuilds the screw holes,
jaws and seats as Gmsh OCC solids using the same trial dimensions. Replace the
spline and entry by an area-equivalent bore of radius 11.9935 mm and clamp all
bore degrees of freedom. Suppress the 0.05 mm ledge at the neck. The initial
meshes there had minimum signed inverse condition numbers down to 0.000047
and were rejected. Smooth B's narrow shoulder remnant to radius 29 mm. The
rebuilt volumes differ by less than 0.5% from the three pinned STL volumes.
Neither volume nor the clamp validates a contact boundary.

Gmsh 4.15.2, straight-sided C3D10, CalculiX 2.23, one SPOOLES thread. Tested
a prescribed uniform strain of 0.001 with lateral contraction −0.00033.
All four integration points returned 70 MPa in the loading direction. The
analysis uses N, mm, s, tonne. One basis applies a balanced 20 N·m couple to
the opposing A/C bore walls using area-weighted quadratic face loads. A second
uses [CENTRIF](https://web.mit.edu/calculix_v2.7/CalculiX/ccx_2.7/doc/ccx/node190.html)
at 12,000 rpm about Z. The unloaded and
[prestressed frequency steps](https://web.mit.edu/calculix_v2.7/CalculiX/ccx_2.7/doc/ccx/node126.html)
retain six ordered modes. The latter follows the centrifugal step alone.
No gyroscopic split or mode tracking was inferred.

[hub_results.py](source/component_review/hub_results.py) reconstructs body
loads by four-point quadrature and checks support equilibrium against loads
on free nodes. Maximum relative force or moment residual 3.02e−8. For fixed
Poisson ratio and homogeneous linear elasticity, combine stress **tensors**
before taking von Mises. Scale torque by T/20, body load by density ratio
times (rpm/12000)², displacement additionally by inverse modulus ratio.
[Material cards](../fan-alloy-comparison-f0/materials.json) are provisional
at 20 °C. Scenarios span 5, 10, 20 N·m and 3,000, 6,000, 9,000, 12,000 rpm.
Loads are independent sensitivities, not measured operating points.

| AlSi10Mg, 12,000 rpm and 20 N·m | Unrelieved | A | B |
|---|---:|---:|---:|
| Finest elements | 22,674 | 20,768 | 22,169 |
| Effective torsional stiffness, N·m/rad | 165,079 | 158,949 | 167,764 |
| Volume-weighted stress P95, MPa | 8.92 | 9.37 | 7.00 |
| RMS stress, MPa | 4.32 | 4.65 | 3.57 |
| Maximum displacement, mm | 0.01700 | 0.01724 | 0.01166 |
| First clamped frequency at rest, Hz | 8,922 | 8,857 | 10,988 |
| First clamped frequency after spin, Hz | 8,923 | 8,859 | 10,989 |

Mesh sizes are 4.5, 2.8, 2.2 mm (B starts at 3.3 mm). Minimum accepted
SICN > 0.10. Across all cases, worst final changes were 1.81% for P95,
0.72% for RMS, 1.54% for displacement, 0.51% for stiffness and 0.65% for
the six ordered frequencies. P95 is exceeded in 5% of the volume. It cannot
bound a local peak at a tooth or sharp corner. No safety factor is inferred.

## Rotor and drive sensitivity

[spin.py](source/component_review/spin.py) integrates signed tetrahedra about
the shaft for all 44 solids and checks volumes against the archived audits.
The alloy scenario applies to the wheel, hub, carrier, cover, retainer and
clamp. Fasteners, bushes and strips use 7.85 g/cm³, the disc 1.15 g/cm³.
The bearing annulus represents the [NSK 6811P6](https://www.nsk.com/engineering/products/bearings/ball-bearings/deep-groove-ball-bearings/single-row-deep-groove-ball-bearings/6811p6-apn.html)
catalogue mass of 81 g. The ring and disc inertias split equally. The shaft,
gearbox, additional keeper hardware and unseen internals are excluded.
The rotating mass supposes the unfastened cover is attached to the carrier.

| Scenario | Wheel kg | 44 bodies kg | Polar inertia kg·m² | Energy at 12,000 rpm kJ | Per-blade resultant outside R92 kN |
|---|---:|---:|---:|---:|---:|
| AlSi10Mg | 2.434 | 3.154 | 0.01876 | 14.82 | 8.75 |
| WE43 | 1.669 | 2.254 | 0.01298 | 10.25 | 5.99 |
| Ti-6Al-4V | 4.012 | 5.007 | 0.03067 | 24.22 | 14.41 |

The blade resultant uses the horizontal centroid vector. Integrating scalar
radii in the isolated beam gives a slightly higher total since directions
differ across the swept planform. At 12,000 rpm the tip speed is 170 m/s
and 1 g·mm imbalance would produce 1.58 N. Across all azimuths from R13.1
outward B retains only a 0.017 mm axial lower bound to the open drive, less
than the declared scan accuracy. No dynamic clearance is established.

For the **bonded** linear disc only, the nonrigid two-inertia frequency is
sqrt(K(1/Jin + 1/Jout))/(2π). At assumed E = 10 MPa and K = 49.94 N·m/rad,
AlSi10Mg gives 95.46 Hz with zero additional input inertia and 8.24 Hz with
a prescribed input angle. Multiplying the modelled input inertia by 2, 11 or
101 gives 67.8, 29.8 or 12.5 Hz. A 1× crossing at 5,728 rpm is therefore
only one hypothetical case. Neither forcing amplitudes nor damping are known.
The loose, unbonded model does not justify this stiffness. The B solids
repeat the first sampled rigid hub-to-carrier collision at ±40°. That
angle describes the two envelopes only, not the flexible element’s travel. Bearing speed
ratings cannot be applied directly without relative ring speed and lubrication.

## Reproduction

Start with the [private component run](COMPONENT_REVIEW.md) as `PRE`, including
the archived `final1c/Hub.stl` and audit as the negative control. Keep `OUT`
outside Git. Run the linked shaft, bearing, disc and blade studies in
`OUT/shaft`, `OUT/bearing`, `OUT/disc` and `OUT/blade`. Use their Python
environment as `P` and an absolute path to CalculiX 2.23 as `CCX`.

```sh
set -eu
umask 077
S="$PWD/twins/935-horizontal-fan-cad-twin/source/component_review"
U="$OUT/thread"
"$P" "$S/thread_profile.py" "$PRE" "$U"
mkdir "$U/build"
cp "$S/Components.csproj" "$S/global.json" "$S/thread/Program.cs" "$U/build/"
(cd "$U/build" && dotnet build -c Release)
for pitch in 0.2 0.1 0.05
do
  dotnet "$U/build/bin/Release/net9.0/Components.dll" "$U/profile.json" "$pitch" "$U/s${pitch#0.}"
done
"$P" "$S/thread_profile.py" "$PRE" "$U" --verify
for variant in final1c corrected bearing
do
  first=4.5
  if [ "$variant" = bearing ]; then first=3.3; fi
  for size in "$first" 2.8 2.2
  do
    "$P" "$S/hub_load.py" "$PRE" "$OUT/review/$variant-$size" "$CCX" "$variant" "$size"
  done
done
"$P" "$S/hub_results.py" "$OUT/review" "$OUT/hub-results.json"
"$P" "$S/spin.py" "$PRE" "$OUT"
"$P" "$S/inspection_b.py" "$PRE" "$OUT" "$OUT/scene"
(cd "$OUT/scene" && usdzip 935-B.usdz 935-B.usdc && usdchecker 935-B.usdz)
mkdir -p work
"$P" -m unittest discover -s tests -p 'test_935*.py'
```

The stage contains the unmodified scan and 44 inspection solids, selectable
under `/Fan935` in assembled, detail and exploded poses. No physical joints.
Private receipts from the study have these SHA-256 digests.

| Receipt | SHA-256 |
|---|---|
| thread/pico.json | `d18a211fdad8743c084186f7748344be339e50c73c75b42c29ccecc38040517c` |
| hub-results.json | `c44b4587c43101f388d3d6407639f21aa93bbe45581dff961162b13bd57808fd` |
| spin.json | `61674517abb80b0f0358ca57a33d03ae01bba1e897a5ff932bb42f782fc3eb7b` |
| scene/935-B.usdc | `2bc32d2e865cd758e928bf0b6e785bf6fb4dbc6ff87572bf5df650d813ede626` |
