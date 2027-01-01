# STEP inspection of the support group

Run `../../.venv-check/bin/python3 -B step_check.py` in this directory after each CAD export. Read step_status.json (`step_status.json`) for the input hashes and current counts. Measurements use the study crank frame in millimetres with X forward, Y left and Z up. Rounding and model tolerances below describe computation only.

**No independent physical fit is established for any of the six interfaces.** The script reads the 993 Turbo interface contract (`../../twins/993-engine-mount-system-f0/interface-contract.json`) and stops if independent measurements have been added. It reads the exported STEP geometry without importing the CAD generator. Keep the catalogue constraints, assumed CAD dimensions and verified body measurements separate.

## What is checked

* Solids (`step_solids.csv`) — Product labels, order, component count, face counts and volumes against `solids.csv`. Each solid is checked for OCCT validity. Volumes and optimal bounds are compared against the combined support export.
* Pairs (`step_pairs.csv`) — Every unordered pair within the support group. Bounding boxes give a lower bound on separation. For bounds within 0.00001 mm, OCCT computes common solid volume and checks the remaining pairs for contact by distance. A blank gap means the bounds already proved separation. The screening thresholds are 0.00001 mm³ for interference and 0.00001 mm for touch. The connected component containing the carrier counts adjacency only. Vehicle shell and engine surfaces are outside this STEP group.
* Planes (`step_seating.csv`) — Intersections of oppositely oriented, coincident trimmed planar faces. The area is the nominal common patch before loading. It gives no pressure, preload, compliance or force capacity.
* Sites (`step_sites.csv`), parallel flats (`step_keys.csv`) and cylindrical faces (`step_cylinders.csv`) — Geometric axis locations and spans, selected by nominal study diameters. Cylinder coordinates use the midpoint of the face's axial extent. The radial allowance subtracts axis offset from half the diameter difference. The key profile has both curved and flat regions. Bolt projection is the exposed smooth shaft length beyond the last modelled receiving surface.

## Interpreting the six edges

See step_interfaces.csv (`step_interfaces.csv`) for each result. The bracket and carrier have matching clearance holes, but the M10 screws have no thread receiver. The left and right carrier ends have matching keyed envelopes and shoulder seating. The smooth nut bore leaves clearance around the nominal M12 shank. Both flange pairs contain M8 bolts, with body-side lands and threads absent. None of the unmatched bracket bores has an independently located crankcase counterpart. Their number in the study cannot be used as the factory attachment count.

The original trial geometry produced two small intersections at the carrier bends totalling 26.38435 mm³. Extending the straight region cleared those intersections. The current export has a revised bow. Use the rerun reports for the current geometry. Appearance, static contact and absence of internal overlap cannot certify the load path, operation in Isaac Sim or manufacturing fit.
