# Porsche 993 Turbo · Rear support assembly

**The two mount flanges now bear on reconstructed corner shelves in the model. The engine is still positioned provisionally.** The four candidate crankcase studs miss the bracket in the trial. All six interfaces require independent measurements before physical acceptance. No load, torque or fabrication approval follows from this study.

Gold carrier, steel bracket, two mounts and the new teal rear structure (`Assembly.png`)

## Inspect the assembly

Keep the extracted files together. Each scene uses metres, kilograms and Z up. Forward is +X, left is +Y. The STEP assembly uses millimetres in the crank frame.

| File | View |
|---|---|
| Mounts.usda (`Mounts.usda`) | All 37 support pieces isolated. Frame the selection on `/Turbo/RearStructure` and `/Turbo/Engine/SupportStudy`. |
| EngineInBody.usdc (`EngineInBody.usdc`) | Complete private vehicle study with the existing window intake and 20-second replay. New rear structure lives under the body, independent of the engine. |
| Cutaway.usda (`Cutaway.usda`) | Engine installation with outer body groups and the end tin hidden. |
| IsaacInspection.usda (`IsaacInspection.usda`) | Frozen kinematic engine with three coarse interior query volumes. [Runtime test procedure](isaac_notes.md). No Isaac Sim or Kit runtime test was performed. |
| RejectedCaseTrial.usdc (`RejectedCaseTrial.usdc`) | Separate frame-zero comparison of the two case halves and the bracket. The four amber bosses and red probes occur only here. |
| SupportAndRearStructure.step (`SupportAndRearStructure.step`) | Reopened CAD assembly of 32 prior solids plus five rear structure solids. Contains no trial bosses. |

Rear section of the unshifted powertrain in the existing body (`Section.png`)

The cut shown in the image was applied only in the renderer. The USD retains the complete exterior. The lower edge of an internal decorative shadow screen was trimmed at crank Z +156 mm because it crossed all five new solids. The separate rim seal, engine parts and wiring were preserved. The previously reported 1.08 mm loom gap is still a measurement priority.

## Six interfaces

| Connection | Checked in this revision | What is unresolved |
|---|---|---|
| Case to bracket | Rejected four trial stud positions | Original case bosses, actual stud mapping, intervening hardware and the console plane |
| Bracket to carrier | Retained four aligned bolt stacks | Actual bolt pattern, seats and retention |
| Carrier to left mount | Retained left keyed sleeve and shoulder | Recess, loaded height, stud and preload |
| Carrier to right mount | Retained right keyed sleeve and shoulder | Independent right-side measurements and compliance |
| Left mount to body | Two aligned axes and 1,842 mm² modeled flange contact | Real landing position, body threads, welded edges and load capacity |
| Right mount to body | Two aligned axes and 1,842 mm² modeled flange contact | Same evidence needed independently on the right |

The seating measurements (`seating.csv`) come from reopened STEP faces. The bolt holes use the prior visual mount pattern by construction. Porsche Workshop 53 68 56, figure 1922-53 E, shows the rear crossmember with its corner shelves. The [original part photograph](https://www.eleven-engineering.de/products/reparaturblech-quertraeger-hinten-porsche-993-porsche-originalteil) supports the returns and latch aperture. The 748 ±1 mm P16 body span was used provisionally for mount spacing. The 640 ±1 mm P22 dimension remains a distinct reference. An inner bolt lies 5.765 mm from the estimated P22 on either side if compared in XY. The 964 underside cannot resolve this. Only side-rail stubs are present. The structural joins to the rest of the shell are missing.

## Why the case trial failed

The isolated case-side trial, with orange stud probes falling short of the bracket (`Trial.png`)

The [left](https://charm.li/images/IMP61Q313/euro425/556262715/) and [right](https://charm.li/images/IMP61Q313/euro425/556308668/) service tables show an outer projection of 95 −1 mm. The lower inboard entries differ. Their mapping to the M64/60 catalogue and to the bracket holes is unresolved. [Porsche TI 3/20](https://static.nhtsa.gov/odi/tsbs/2020/MC-10180465-0001.pdf#page=2) requires carrier-side studs appropriate to the engine variant.

The trial assumed a 15 mm boss extension from the modeled case surface and two rough zones in Y and Z per half. Neither location came from measured parts. Results (`axial_limits.csv`) use the longest tabulated projection in each scenario. The axial gap ends at the nearest bracket surface, before any thread engagement. The offsets compare matching assumed outer or lower sites. They describe this model only.

| Trial | Probe length | Axial gap | Offset across the bore axes |
|---|---:|---:|---:|
| Left outer | 95 mm | 89.1 mm | 33.2 mm |
| Right outer | 95 mm | 30.1 mm | 33.2 mm |
| Left lower | 36 mm | 97.9 mm | 44.3 mm |
| Right lower | 59 mm | 15.9 mm | 44.3 mm |

Even starting from each simplified shell's rearmost X coordinate, the outer probes with 15 mm bosses would fall at least 85 mm short on the left and 26 mm on the right. Adjusting the lateral positions alone cannot close that gap. Actual trial paths cross timing covers, chain geometry and the pump region. The existing case halves also end 59 mm apart along X. These findings call for better case-end geometry and registration. They cannot establish a real spacing or stud length.

**Next measurement.** Capture both case halves, the crank axis, four candidate stud tips and their local exit faces, the 993 107 005 53 pump and compressor support, and both faces of bracket 993 115 103 52 in one reference frame. Determine which studs pass through the accessory support. Measure each landing to P16, P22 and body datums with loaded mount heights. Leave the car pose unchanged until those independent dimensions are available.

## Validation and provenance

[NVIDIA NOCA Lite](https://github.com/NVIDIA/NOCA/blob/v0.0.1/agent/docs/guides/lite.md) ran the CAD script through the local terminal controller in offline Docker. A fresh stock CAD container produced the identical STEP DATA section. The receipt (`NOCA.json`) verifies reproducibility of this script. PicoGK generated the separate diagnostic shapes at 0.4 mm voxel pitch. Their casing ends were trimmed against the simplified shell.

Readback (`validation.json`) covers six USD entry points. The new solids passed 3,810 frame-zero mesh comparisons, including 48 exact triangle surface screens, and 475 analytic primitive bounds comparisons. Only the two intended flange contacts were observed against the existing vehicle meshes. All 659,715 moving-object bounding-box comparisons at 721 replay times stayed separate. These checks exclude between-sample motion, material response, containment, fastener retention and load transfer.

Private study. The existing photo-derived body uses Valder137's 9 June 2013 Porsche Museum photographs under [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). [Side](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSide_PorscheM_9June2013_%2815012266682%29.jpg) · [Front left](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSideFront_PorscheM_9June2013_%2814826107677%29.jpg) · [Rear left](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSideRear_PorscheM_9June2013_%2814989643726%29.jpg). Adaptations include measured image coordinates, inferred geometry, mirrored regions and projected vertex colours.
