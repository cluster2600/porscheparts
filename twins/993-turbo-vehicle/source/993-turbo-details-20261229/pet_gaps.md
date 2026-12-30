# 993 Turbo engine · PET gaps in the 3D study

Row audit (`pet_gaps.csv`) · Source index (`pet.csv`) · [PET evidence rules](../993-turbo-intake-20261230/pet_readme.md) · Viewer (`index.html`)

**The intake still has open connections.** The second cross duct is an illustrative shell, the cleaner hose has a free end and the bleeder circuit now appears in a separate layout with unassigned endpoints. Survey these on an M64.60 before using this geometry to estimate pressure drop, leakage or flow.

## Review of the former 180 detail rows

The review table (`details.csv`) retains every one of the previously open rows (`../993-turbo-calibration-20261229/pet_gaps.csv`) in order. Search a part number or a group such as PET1699 in Parts (`index.html#parts`). Leading zeros and suffixes matter, so import part numbers as text. The last two columns stay blank because the sources do not give surveyed installation coordinates or a verified joint fit.

| Source notes | Reviewed rows | Groups | Pieces placed on study | Pieces on hose layouts | Loose pieces |
|---|---:|---:|---:|---:|---:|
| [Case, cooling, tin and ignition](case_details.md) | 30 | 26 | 45 | 0 | 5 |
| [Throttle, boost and secondary air](intake_details.md) | 54 | 46 | 81 | 20 | 6 |
| [Exhaust, K16 and scavenge hardware](exhaust_details.md) | 57 | 44 | 182 | 0 | 2 |
| [Clutch, steering hydraulics and compressor](accessories_details.md) | 39 | 29 | 51 | 0 | 11 |
| Total | 180 | 145 | 359 | 20 | 24 |

The 153 distinct catalogue numbers across 20 plates include substitute numbers at the same site and parts used at multiple sites. Grouping uses both site and number. The two case halves each get their own stud from the same pair of alternatives. The pair of 94411120501 seals appears on both the turbo and heat exchanger plates, so rows 1699 and 1812 open one pair. The steering pump pressure connection also appears twice, with two possible bolt numbers.

**Counting.** Each group is named after the first row in `group_rows`. Count `group_examples` once per group. The host supplies the motion frame. `related_meshes` adds context to Show support, including the opposite bank or washers and studs at the same joint. Quantities marked X have one separate example per option. These counts exclude the larger supporting structures such as the six revised air guides, the tank and hose lengths. A piece can contain several geometric surfaces. One clip is symbolic because the listed count and illustration differ. 403-02 in both catalogues lists one 99951246300. Two symbols appear on the drawing.

**Comparisons.** The Mac 2017 PET (local source) matches the [Porsche Classic PDF](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf) byte for byte. Treat them as one source. [The 2010 catalogue, update 248](https://porschecarshistory.com/wp-content/old/manuals/E/E_993_KATALOG.pdf) gives same-plate number hits for 147 rows. PorscheFanatics (`../993-turbo-20261226/body/pf-all.csv`) gives 166. See the cross-check (`edition_check.csv`). Both comparisons test presence on a plate only. A miss cannot establish a revision change.

Four rows have neither comparison hit. The two N0210747 listings are the same pressure bolt. [Porsche Marseille](https://www.boutiqueporschemarseille.fr/produit/n0210747-n-0210747-vis-creuse-porsche/) identifies it as hollow. [Porsche Grenoble](https://www.boutiqueporschegrenoble.fr/pieces/911-classic/993/1996/901-001/) corroborates 9000760100B as an M6 nut with a quantity of two, and marks 90007601002 deleted. For 54709222 the 2017 PET usage note is retained. No choice of plug terminal has been assumed.

## Outstanding placement evidence

- Seventeen loose rows (`loose.csv`) represent the optional fan shims, cap and screw without leader lines, two grommet types, M150 port parts, rack connection hardware, disputed return clamp, pump support screws and optional plug terminal. Check vehicle options, installed plug type, pulley adjustment and actual bracket photographs with labelled holes.
- Ten rows on the separate hose layouts have an illustrated order but no measured installed routing. One 350 mm length remains outside that layout. Hose 41 is an end sample. Confirm the clamp on the 93 mm hose against the physical OD.
- On plate 813-20 the plain bracket 96412602600 no longer counts toward Turbo geometry. The engine-specific alternative with the oil pump appears once across both 813-20 and 202-16. This moves one earlier partial row to context.

## Earlier provisional placements

These 11 rows now have a schematic representation. The turbocharging and ignition plate headings identify the variant. The oil hose holder is shared. Alternatives and repeated positions make the row count different from an installed quantity.

| PDF page · plate · position | Schematic part | Evidence to obtain |
|---|---|---|
| 104 · 107-20 · 4, 17, 19 | Turbocharging sleeves 99311036851, 99311069352 and 99311039750 or 99311039751 | Survey duct seats and clamps. The new 107-10 intake sleeves are separate parts. |
| 596 · 901-01 · 2, 10 | Dust cover 93060291800 and protection cap 99360280100 | Check the distributor section and coil connection. |
| 596 · 901-01 · 25, 26 and unnumbered positions | Cable holders 92860232300, 92860232200 and lead supports 99360209200, 91160209100 | Locate retainers on both banks and measure clip spacing. |
| 70 · 104-01 · 40 | Hose holder 99320733201 | Identify retained line, attachment and clearance. |

## Related work in the earlier model

- [Intake hoses](hoses.md) cover the elbow and 41 × 46 × 300 mm cleaner hose on page 86, the two pairs of couplers and six runner sleeves on page 92, and the bleeder, oil separator and bracket on pages 101–102. The cleaner hose bend and destination remain unresolved.
- [Case fittings and sender](joints.md) include the retainer, clip and plate on page 37, a collar on the **intermediate shaft** for 103-15 position 31, a sender fitting and oil branch on page 93 and two gasket edges on page 106. The gallery tap, actual collar stack, gasket section and installed seals remain open. The cap 99970342240 and screw 90038200402 are loose samples.
- **DME harness.** A shortened display route represents position 6 on plate 902-20, pages 622–623. Choose among 99361217317, 99361217319 and 99361217318 using chassis break 99TS3 71089/71090 and M150. Check pinout and body routing separately. The engine loom at position 5 has its own engine-number break.

## Further work

- **Valve train.** Page 61, 103-10 position 25 lists three hydraulic tappet grades or alternatives. The follower ends leave internal travel and bleed unresolved. Measure lift against crank angle with the installed cam pair.
- **Oil flow.** Pages 144 and 580 list the same pump bracket family 99310700552 or 99310700553. Count one assembly. The main pump on plate 104-00, page 67, falls outside this filter. Its 96410701114 entry flags rework and rod clearance. Confirm installed pump identity and measure delivery for both stages at known speed, viscosity and pressure.
- **Heat and air.** Obtain exchanger sections and measured flow for 202-10 positions 1–2. Confirm secondary-air equipment on 108-07. Page 141, 202-15 positions 5–6 leaves 1997-on muffler numbers blank.
- **Vehicle interfaces.** Steering hydraulic routes beyond the pump and the gearbox release linkage remain absent. Check steering side on page 252, 403-02, and G64.51 hardware on page 153, 301-05.

## Audit scope

The audit (`pet_gaps.csv`) preserves the same 963 rows on 51 plates, including 54 blank numbers. The source index has 2,897 entries including other variants. Each `pet_row` indexes one data record starting at 1. Every token in `scene_ref` is a viewer mesh name. A blank reference carries no assembly credit. Use the separate group field for loose samples.

| Status | Explicit Turbo | Mixed | Interpretation |
|---|---:|---:|---|
| placed | 21 | 132 | Detail on an estimated engine or accessory position |
| bench | 0 | 10 | Separate straight hose layouts |
| loose | 2 | 15 | Detached example |
| partial | 68 | 193 | Fragment, detached component or approximate route |
| proxy | 36 | 47 | Representative envelope or motion |
| boundary | 41 | 34 | Vehicle or gearbox items outside this assembly |
| context | 13 | 351 | Alternatives, service sets or unresolved applicability |
| Total | 181 | 782 | Includes shared entries and alternatives |

The broader filter omits the unqualified 99311502153 carrier row on p. 116. X50 control units are outside the 408 PS baseline. No status certifies a surveyed joint, manufacturing accuracy or a complete installed bill of materials.
