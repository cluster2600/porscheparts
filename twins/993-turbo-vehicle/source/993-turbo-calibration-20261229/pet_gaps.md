# 993 Turbo engine · PET gaps in the 3D study

Row audit (`pet_gaps.csv`) · Source index (`pet.csv`) · [PET evidence rules](../993-turbo-intake-20261230/pet_readme.md) · Viewer (`index.html`)

**The intake still has open connections.** The second cross duct is an illustrative shell, the cleaner hose has a free end and the detached bleeder valve has two open ports. Survey these on an M64.60 before using this geometry to estimate pressure drop, leakage or flow.

## Additional parts placed provisionally

These 11 rows now have a schematic representation. The turbocharging and ignition plate headings identify the variant. The oil hose holder is shared. Alternatives and repeated positions make the row count different from an installed quantity.

| PDF page · plate · position | Schematic part | Evidence to obtain |
|---|---|---|
| 104 · 107-20 · 4, 17, 19 | Turbocharging sleeves 99311036851, 99311069352 and 99311039750 or 99311039751 | Survey duct seats and clamps. The new 107-10 intake sleeves are separate parts. |
| 596 · 901-01 · 2, 10 | Dust cover 93060291800 and protection cap 99360280100 | Check the distributor section and coil connection. |
| 596 · 901-01 · 25, 26 and unnumbered positions | Cable holders 92860232300, 92860232200 and lead supports 99360209200, 91160209100 | Locate retainers on both banks and measure clip spacing. |
| 70 · 104-01 · 40 | Hose holder 99320733201 | Identify retained line, attachment and clearance. |

## What the new geometry establishes

- [Intake hoses](hoses.md) cover the elbow and 41 × 46 × 300 mm cleaner hose on page 86, the two pairs of couplers and six runner sleeves on page 92, and the bleeder, oil separator and bracket on pages 101–102. The cleaner hose bend and destination remain unresolved.
- [Case fittings and sender](joints.md) include the retainer, clip and plate on page 37, a collar on the **intermediate shaft** for 103-15 position 31, a sender fitting and oil branch on page 93 and two gasket edges on page 106. The gallery tap, actual collar stack, gasket section and installed seals remain open. The cap 99970342240 and screw 90038200402 are loose samples.
- **DME harness.** A shortened display route represents position 6 on plate 902-20, pages 622–623. Choose among 99361217317, 99361217319 and 99361217318 using chassis break 99TS3 71089/71090 and M150. Check pinout and body routing separately. The engine loom at position 5 has its own engine-number break.

## Further work

- **Valve train.** Page 61, 103-10 position 25 lists three hydraulic tappet grades or alternatives. The follower ends leave internal travel and bleed unresolved. Measure lift against crank angle with the installed cam pair.
- **Oil flow.** Pages 144 and 580 list the same pump bracket family 99310700552 or 99310700553. Count one assembly. The main pump on plate 104-00, page 67, falls outside this filter. Its 96410701114 entry flags rework and rod clearance. Confirm installed pump identity and measure delivery for both stages at known speed, viscosity and pressure.
- **Heat and air.** Obtain exchanger sections and measured flow for 202-10 positions 1–2. Confirm secondary-air equipment on 108-07. Page 141, 202-15 positions 5–6 leaves 1997-on muffler numbers blank.
- **Vehicle interfaces.** Steering hydraulic routes beyond the pump and the gearbox release linkage remain absent. Check steering side on page 252, 403-02, and G64.51 hardware on page 153, 301-05.

## Audit scope

The CSV preserves **963 rows on 51 plates** from the 2,897-row index, including 54 blank numbers. `pet_row` is the original one-based data-record index. Each space-separated `scene_ref` token matches one exact `name` in the viewer's 315 scene definitions. All 185 names resolve across 48 groups. For instance, `CoolingBlades` and `CoolingCentre` belong to the engine fan group `Fan`. The mesh named `Fan` belongs to the oil cooler. Blank references receive no geometry credit.

| Status | Explicit | Mixed | Interpretation |
|---|---:|---:|---|
| detail | 23 | 157 | Unresolved hardware, seals, fittings or unlocated samples |
| partial | 68 | 194 | Fragment, detached component or approximate route |
| proxy | 36 | 47 | Representative envelope or motion |
| boundary | 41 | 34 | Vehicle or gearbox items outside the assembly |
| context | 13 | 350 | Other engines, options, service sets or unresolved applicability |
| **Total** | **181** | **782** | **Catalogue lines including alternatives** |

Loose examples of nominal rings or fasteners do not count as assembly geometry. The 23 explicit detail rows include case studs and filter fittings. Of the 180 detail rows, 73 have a nominal loose example in the viewer. That still leaves 107 detail rows without a dimensioned sample. No row verifies fit, calibration or installed revision. The engine carrier 99311502153 on page 116 has an unqualified row outside this filter. X50 control units are excluded from the 408 PS baseline.
