# Rear case access in the previous assembly

**All four projected bracket axes miss the case shells.** Keep the case seats and bracket openings independent. The assembled USD (`../993-turbo-mounts-20261230/EngineInBody.usdc`) and candidate sites (`../993-turbo-mounts-20261230/step_sites.csv`) describe a display model. The [964 donor coverage](../993-turbo-mounts-20261230/scan_notes.md) cannot establish 993 crankcase dimensions or an engine-to-body transform.

Rear view with projected candidate axes and exposed shell patches (`layout-map.png`)

The frame is centred on the crank at time zero, in mm with X forward, Y left and Z up. The shell bounds differ by 59 mm in X.

| USD shell | X | Y | Z |
|---|---:|---:|---:|
| CaseL0/ShellL | −169 to 228 | −12 to 118 | −148 to 98 |
| CaseR0/ShellR | −228 to 169 | −118 to 12 | −148 to 98 |

* **Upper pair** at X −364, Y ±119, Z −88. The lower shell tapers inboard from |Y| 115.5 at Z −69.5 to 94 at Z −144. The first hits are the left timing lid at X −208 and right lid at −262.8, then gaskets and castings. The closest shell points are 195.91 and 137.30 mm from the bracket exits.
* **Lower pair** at X −302, Y ±27, Z −170. These rays pass 22 mm below the shell minimum and 18 mm below the lowest ribs. No centreline hit occurs through X −100. Cylinders of radius 6 on both axes intersect timing lid bosses and nuts. Closest shell distances are 149.12 mm left and 91.81 mm right.
* **Display options**. Radius 10, length 20 virtual pads extending forward from the bracket exits avoid neighbouring vehicle meshes. They end in free space. Separate radius 6, length 15 probes at Y ±79, Z +16 meet flat shell regions at X −167 left and −226 right. The nearest other surfaces are a saddle 0.73 mm away on the left and a rib 1.00 mm away on the right. Neither patch has a corresponding bracket bore. Avoid depicting an uninterrupted stud or treating the timing lids as structural seats.

Run `../../.venv-check/bin/python3 -B layout-check.py` here to regenerate the map and probe results (`layout-probes.csv`). The map samples 95,166 rays at 1 mm spacing in the stated X interval. A shell or rib appears first on 9,117 rays, none below Z zero. Probe checks use the triangle meshes, exclude support geometry and chassis reference markers, and test shell footprints at 0.25 mm spacing. Distances in the CSV are model values. A blank gap means no neighbour reported within 30 mm. These static tests establish neither strength nor running clearance.
