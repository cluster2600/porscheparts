# 964 F3 · carbon central cell

[Review film, 12 s](media/review.mp4) · [OpenUSD](F3.usdc) · [C2 STEP](../../../parts/964-central-cell-f3/derived/cell.step) · [C4 STEP](cad/c4.step) · [Catalogue](../../../parts/964-central-cell-f3/README.md)

![Central cell with removable tunnel lid and space for the shifter](media/cell.jpg)

**Characterise the lid and the bulkhead connections before selecting a
partition.** Keep the continuous flat floor and the C2 shifter aperture.
The first full-length sill inserts must come out before the roof goes on.
Keep C4 separate. Vehicle fit and strength remain unresolved.

## What changes when the tunnel joins the floor?

[15-second twist comparison](media/lower-cell.mp4) · [Strain energy](mechanics/energy/README.md) · [Lower cell](mechanics/lower_cell/README.md) · [Combined edge trials](mechanics/coupled/README.md) · [Lid sensitivity](mechanics/seams/README.md) · [End springs](mechanics/restraint/README.md) · [Six-point survey](survey/README.md)

![How much of the imposed sill twist reaches the two tunnel ends](mechanics/lower_cell/transfer.svg)

The studies retain 106 local CPU solves plus 16 repeats with panel energy output. At the finest
lower-cell grid the ideal divider adds **14.45%** to the integrated response
when sill ends can warp. Blocking axial movement at the grips leaves a
difference of **0.066%**, smaller than the grid sensitivity. In the soft
lid trial, a perfect divider restores some response but still falls
**4.4% short of the uniform lid without a divider**. The edge bands are
hypothetical. The separate CAD panel has installation gaps and receives no
structural credit. The next physical comparison needs the same grip
conditions, measured edge compliance and independent rotation readings on
the sills and the tunnel.

F3 is an original study inspired by the central cell architecture shown in
the ZESAD reference. All shapes and positions are design assumptions. The
[dimensional correction](../dimensional-correction-20261106/README.md) remains
in force. The [registration preflight](interfaces.md) finds 18 manual point
identities, 19 spans and **zero qualified scan contacts**. No scan transform
is applied. Only the 964 Carrera 2 identification is owner-reported. The year
and gearbox remain unknown. The 1,200 kg objective refers to the car.
There is no mass estimate for the composite cell.

## Geometry and changes

Each STEP cell has 20 named solid envelopes. Read [parameters.json](parameters.json)
and [build.py](build.py) together. X runs rearward from the assumed front axle,
Y across the car and Z upwards, in millimetres. The floor slab has uninterrupted
1,610 × 1,264 mm lower and upper planes at Z = 163 and 197 mm. The inner walking
surface is interrupted by the raised footwells, supports, webs and rear ramps.
The sills rise into the pillar feet. Two roof members and two headers reserve
the upper structure. The envelopes include empty space. They cannot be weighed
as solid carbon or treated as a bonded assembly.

| Conflict in the earlier September mock-up | F3 change | Smallest static separation |
|---|---|---:|
| C2 shifter tower occupied 990,000 mm³ of the lid | Rounded 240 × 266 mm opening and rear rod passage | 7.528 mm at the tower |
| C4 tube crossed the 38 mm front wall, guide also intersected | Separate plain lid and two ported bulkheads | 8.000 mm at the guide |
| Service reservations crossed 16 solid regions | Four 28 mm ducts with 36 mm passages | 4.000 mm to the cell |
| Mandrel cut 1 mm into the floor and 19 mm into the front wall | Shorter, raised trial core, lifted before lid installation | 3 mm nominal side and bottom gaps |

The [input fingerprints](provenance.json) identify the earlier local studies.
The [checker](check_step.py) reconstructs the two main interference controls.
The [C2](cad/drive_c2.step) and [C4](cad/drive_c4.step) drive reservations
are alternatives. The shaft sits inside the C4 tube by design. These are
occupied spaces, so internal drive overlaps are excluded. The [services](cad/services.step)
include a joint brake/fuel space claim. Independent routing, separation,
connections and protection remain open. No suspension, steering or restraint
attachment is placed on an unverified point. The 993 requires separate
front and rear measurements. The two printed P3 ranges have a 58.5 mm gap
and their physical endpoints have yet to be matched.

| C2 linkage | C4 shaft tunnel and guide |
|---|---|
| ![C2 open tunnel](media/tunnel.jpg) | ![C4 open tunnel](media/driveline.jpg) |

## What the checks establish

* [STEP reimport](clearance.json) covered 966 pair checks across parts, tools
  and their paths, including 176 Boolean operations. None exceeded the
  numerical overlap threshold of 0.00001 mm³. There were 128 contact results,
  including repeated checks of the same faces. Contact alone cannot transfer
  a specified load. The 1,250 mm interior gauge line clears at an assumed station.
* [Movement sensitivity](motion.json) gives at least 2.527 mm C2 and 2.999 mm
  C4 remaining for a rigid translation of at most 5 mm total. Both collide
  at ±10 mm sideways. Actual selection travel, joint rotation, mount movement
  and tolerances are unknown. The four fixed tyre proxies clear C2 in 80 pair
  checks. Steering and suspension travel still need measured geometry.
* [Ideal section calculations](mechanics/README.md) compare 2.542 MN·m²
  closed-path torsional rigidity with the tunnel lid carrying shear and
  0.792 MN·m² when only two sills contribute closed paths. Give the lid no
  structural credit pending evidence. The [finite element check](mechanics/fea/README.md)
  brackets the **closed tunnel alone** at 1.758–1.759 MN·m². The cross-section
  omits the opening, joints and end loads. Whole-car torsion, resistance to
  failure, fatigue, crash performance and road or circuit approval remain open.
* [Process checks](mechanics/README.md) cover a small developable woven patch
  and heat diffusion through inert slabs. They cannot predict whole-tool
  drape, reaction heat, cure, shrinkage, defects or spring-in.

### An alternative beneath the shifter

![Tunnel cross sections at the shifter tower](mechanics/aperture/sections.svg)

At X = 980 mm the opening leaves only two 32 mm lips. Of the
[six idealised profiles](mechanics/aperture/README.md), a closed lower box
deserves a C2 trial. It leaves 17 mm beneath the assumed rod and reaches
about 19% of the uninterrupted tunnel reference, compared with about 2%
for two closed side boxes. This comparison extends each profile indefinitely.
The baseline STEP and OpenUSD scene omit the lower box.

**The end conditions dominate the result.** In 35 [CalculiX simulations](mechanics/finite/README.md)
of the finite 1,369 mm tunnel, the opening spans 240 mm. At the finest mesh
the ideal connected divider increases equivalent torsional rigidity by
52.4% with free axial warping and 2.2% with axial movement restrained.
Keep both results visible. The joint and bulkhead response must be established
before assigning any benefit to a real divider.

* The [flush C2 divider](mechanics/lower/README.md) clashes with the original
  mandrel. Two sequential gauges clear by 3 mm each, but the panel has zero
  installation clearance. An offset of 0.25 mm causes interference.
* The [C2 panel and rails](mechanics/lap/README.md) leave at least 0.50 mm
  during the assumed independent ±0.25 mm translations. The gaps mean
  there is **no structural connection** in that layout. Neither the
  calculated rigidity nor the assumed gaps are approved design values.
  The divider crosses the C4 tube and is excluded from C4.

## Tooling and inspection

![Trial blocks leaving the open tub](media/tools.jpg)

1. The [paired female inserts](cad/sill-pair.step) match 18 upper sill
   faces. [Their release](mechanics/sill_pair.md) assumes only the floor,
   platen and sills. The installed roof would intersect each insert by
   263,645 mm³. The [local R54 tool](cad/sill-tool.step) is a separate trial.
2. In the later open-tub check the [four trial blocks](cad/tools.step) move
   along independent axes. Their complete swept boxes clear one another and
   have no volume conflict with the remaining 15 envelopes. The platen and
   cheeks touch the tub. The lid, roof, headers, services and drives are
   absent at this stage. These checks cover separate assembly states.
   A complete split mould and the sequence between states remain to be designed.
3. Open [F3.usdc](F3.usdc) and select the **configuration** variant on
   `/F3`. Choose Carrera2, Carrera4, C2open, C4open or ToolRelease. Scrub
   frames 0–96 at 24 fps in ToolRelease for the four blocks. The two sill
   studies are separate STEP files. The [CPU OpenUSD check](stage.json)
   reloaded 55 meshes, verified buffers and visibility, and ran the compliance
   checker. Native Omniverse, RTX and vehicle physics remain untested.

## Requirements and next evidence

```mermaid
flowchart LR
    A[Reviewed dimensional sources] --> B{Independent scan contacts?}
    B -->|None| C[Assumed packaging frame]
    C --> D[STEP and clearance controls]
    D --> E[OpenUSD and CPU review]
    D --> F[Section and tool studies]
    B -->|Future measurements| G[Check rigid fit and held-out points]
    G --> H[Review interfaces before functional CAD]
```

Follow the [survey and load-path plan](interfaces.md) using another accessible
C2 or a licensed calibrated dataset. Resolve both B/H pairs in the same
mounted state, check an off-plane feature and keep an independent check out
of the fit. Confirm travel and uncertainty before sizing the tunnel. Measure
each module, seat, restraint and pillar interface. Compare lid shear transfer
and an independent bypass on equivalent fixtures. Correlate material, bond,
insert, manufacturing and full-cell tests with the responsible engineer and
approval specialist before a manufacturing or TÜV decision.

## Reproduce

From the repository root use a fresh output folder and the environments listed
in [provenance.json](provenance.json). The generator refuses to promote new
registration data automatically. The physical gate
`interfaces.py --require-registration` currently exits with status 1.

```sh
F=twins/964-chassis/cell-f3-20261216
R=work/964-f3-replay
python3 "$F/interfaces.py"
python3 "$F/build.py" --dir "$R/cad"
python3 "$F/check_step.py" --dir "$R/cad"
python3 "$F/motion.py" --dir "$R/cad"
python3 "$F/mechanics/screen.py"
python3 "$F/mechanics/fea/section.py"
python3 "$F/mechanics/drape.py"
python3 "$F/mechanics/tool_patch.py" "$R/sill-tool.step"
python3 "$F/mechanics/sill_pair.py" "$R/sill-pair.step"
# With the stage environment, after matching the six STEP hashes in clearance.json
python3 "$F/stage.py" --dir "$R/cad" --output "$R/F3.usdc" > "$R/stage.json"
python3 "$F/display.py" "$R/F3.usdc" "$R/data.json"
python3 -m unittest discover -s tests -p 'test_964_f3*.py' -v
# With bpy and Pillow, then FFmpeg and a local bold TrueType font
python3 "$F/studio.py" "$R/data.json" "$R/stills"
python3 "$F/studio.py" "$R/data.json" "$R/frames" --film
python3 "$F/publish_media.py" "$R" "$R/media" "$FONT_PATH"
```

### Optional single-file viewer

With the display buffers above, use a local copy of the
[three.js 0.180.0 package](https://registry.npmjs.org/three/-/three-0.180.0.tgz).
The [bundler](viewer/build.py) checks the archive digest, embeds its MIT
licence and produces a standalone WebGL 2 page. No package scripts run.
Open the file locally, switch configurations, orbit, select the underside
or hover to inspect a component's bounding dimensions.

```sh
python3 "$F/viewer/build.py" "$R/data.json" /path/to/three-0.180.0.tgz "$R/F3.html"
```

The studio uses lighting and material shading for readability. No shading
effect changes the STEP. New CAD needs new checks before export.
