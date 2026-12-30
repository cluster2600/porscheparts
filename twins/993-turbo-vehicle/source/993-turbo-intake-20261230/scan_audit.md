# What the underbody scan can establish

Donor probes (`scan_audit.csv`) · [Original comparison](../993-turbo-20261227/README.md) · [C and D circuit evidence](hose_review.md)

**One visible band crosses two parallel runs near the front of the 964 tunnel.** Its shape is consistent with a retainer. Neither the medium carried by these runs nor the attachment behind the band is visible. The scan does not identify an electrical clip, a body pass-through, a C or D hose, or an installed Turbo clearance. No 993 position was transferred.

## Observations from below

The 964 Carrera 2 donor (`../../catalog/scans/scan-964-widebody-underside.json`) uses a tyre-based pose with X forward, Y left and Z up. Units are provisionally millimetres. A relief view of the full lower surface and enlarged views of the front opening and transmission guided these selections. The measurements use the triangles directly.

| Window in the donor frame | Observation | Limit |
|---|---|---|
| Front right of tunnel, X −490 to −400, Y −180 to −110 | At X −490 the lower faces of two parallel features peak toward the observer at Y −163 and −131, a projected separation of 32 mm. At X −410 they peak at −164 and −128, 36 mm apart. The search windows were Y −167 to −158 and −134 to −127 at 1 mm intervals. | These are local surface minima in Z. Neither pair identifies tube axes or diameters. |
| Band across the features | At Y −145 the visible surface rises toward the observer across both runs. A 2 mm grid gives 15 consecutive first hits with Z below 289 from X −462 to −434. The sampled span is 28 mm. At X −445, Y −145, the first face is 757984 at Z 287.167. | The threshold isolates the lower part of this feature. The sampled span depends on that choice. The underlying seat, fastener and exact band edges remain unknown. |
| Tunnel centre, Y 0, X −1400 to −700 every 10 mm | All 71 rays meet the exterior cover at Z 268.3 to 280.5. The two features disappear behind the surrounding panels. | No visible continuous run to the rear, bulkhead bore or seated grommet can be traced from the opening. |
| Rear powertrain, X −3200 to −2360 and Y −510 to +510 every 30 mm | 939 of 1,015 rays meet a surface. The underside shows the lower engine, exhaust and transmission. The upper intake branches are hidden. | The 76 empty rays are gaps in sampled data. They imply neither free space nor pass-throughs. The coarse grid describes coverage only. |

## C and D in the 993 evidence

The four photographs (`../993-turbo-20261226/body/photos/`) show left, front-left, rear-left and front-right views of the museum Turbo with closed lids. The [photo reconstruction](../993-turbo-20261226/body/README.md) supplies no engine-bay or tunnel interior. Neither these camera views nor the underside scan shows the two branch ends or their supports. The C and D marks in the earlier [964 carrier study](../993-turbo-sources-20261229/README.md) name raised features near the gearbox. They are unrelated to the hose letters.

For a repeatable lookup in the engine study stations (`stations.csv`), C leaves the middle tee at the join of 107-15/22 station 80 and 23 a station 0, displayed at (−85, −21, 216). D leaves the reservoir tee at 23 b station 0 (−53, −32, 217) and reaches station 80 (−125, 194, 202). These are estimates in an independent frame. A useful camera view would show the middle tee and adjacent grommet together with the branch passing through it. A second overlapping view would need to follow the line leaving the reservoir tee to its consumer. The [107-15 drawing](intake_details.md) places a grommet symbol near a branch but cannot identify the body opening.

## Scope and reproducibility

The catalogue (`../../catalog/scans/`) has four scan records. The five comparison sources (`sources.json`) include the extra impeller. The 917 case, 935 head, fan drive and impeller have no car-side routing context. A check of OBJ, PLY, E57, XYZ, PCD, PTS, LAS and LAZ files under the local catalogue, twins and work folders found only a derived 964 shell and 993 photo models. The two local Downloads areas were also checked two levels deep for Porsche and fan mesh names. No 993 mechanical scan with installed harness or hose features surfaced in that inventory.

Input Comparison.usdc (`../993-turbo-20261227/Comparison.usdc`), SHA-256 `0763f8336c57556a933c0fff5191ddebb1124edd51d836b0b737b2c522c0241f`, mesh `/Comparison/Donor964_OpenScan`, 2,400,031 vertices and 4,684,929 triangles. At each CSV coordinate, intersect the vertical line with every projected triangle using inclusive barycentric bounds and reject absolute projected determinants below 1e−12. Count intersected triangles, including shared-edge hits. Record the smallest Z and its zero-based source face. Leave misses blank. An independent plane calculation for all 1,259 recorded first faces out of 1,345 probes agreed within 0.0005 in the saved units. This checks numerical rounding only. Source resolution and the transformation from donor to Turbo are unverified.
