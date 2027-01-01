# GTFlatFan rear deck air openings

The intact GT grille has 49 dark patches above a continuous exterior surface. Its spoiler backing also crosses the slot footprints. [The cut](grille_cut.py) uses the original patch outlines in plan, suppresses the dark infill and retains the painted lips and metal inserts. The other three configurations retain their original geometry.

## Closed-lid geometry

World coordinates and areas come from the assembled model. Positive Y is left. The centre three columns fall within |Y| < 202 mm. Two columns feed each side of this packaging study.

| Zone | Slots | X span, mm | Y span, mm | Exterior rim Z, mm | Gross through area, mm² | After lips and bars, mm² |
|---|---:|---:|---:|---:|---:|---:|
| Centre | 21 | −3099.204 to −2748.202 | −197.410 to 197.410 | 831.947 to 916.675 | 54,199.76 | 49,310.98 |
| Left | 14 | −3098.165 to −2740.037 | 211.790 to 449.320 | 802.488 to 908.150 | 33,406.60 | 30,393.35 |
| Right | 14 | −3098.165 to −2740.037 | −449.320 to −211.790 | 802.506 to 908.150 | 33,406.60 | 30,393.34 |
| **Total** | **49** | | | | **121,012.96** | **110,097.67** |

The nominal patches cover 120,897.91 mm². A 0.01 mm perimeter allowance prevents float32 rounding from leaving fragments inside the nominal openings. The original outlines alone yield 110,022.35 mm² after trim. The table includes the allowance. The calculation projects triangles vertically, unions overlapping obstructions once and subtracts both skins and the two trim meshes. It measures the deck only. It excludes screens, ducts, seals and downstream obstructions. No airflow, pressure loss, thermal performance or structural capacity follows from this area.

## Replay and checks

Use `../../.venv-check/bin/python -B grille_cut.py` for an in-memory replay from GTSleeper after the [quarter cuts](quarter_cut.md). To check the packaged asset after assembly, use `../../.venv-check/bin/python -B -c "from grille_cut import Usd,verify; verify(Usd.Stage.Open('GTFlatFan.usdz'))"`.

The shell keeps each cut triangle on its original plane. Subdivided faces inherit the parent panel subset, vertex normals and colour. The resulting surface has 337,643 triangles and 51 boundary loops including the two window openings. A solid subtraction closes the backing edges around the openings. Six slots open into the leading edge of the backing, leaving 43 enclosed holes in one watertight 35,052-triangle part. Its original template area remains the uncut reference for the mass study.

Verify the actual grille, structure, fasteners and weather sealing before interpreting this geometry as a feasible lid. The model has no measured opening dimensions, drainage design, load test or hot engine motion allowance.
