# 993 Turbo engine carrier | H11–H14 and the repaired R series

**The energy norm has not converged.** After rebuilding two interior regions, the [R1 → R2 comparison](carrier-h11-recovery-20261216/restart/r2.json) gives **1.60198%** for gravity and **1.57576%** for combined loading. Both increments fell from the previous step. The target is below 1% for each load twice in a row.

On the original mesh sequence, H13 → H14 changed the gravity solution by **2.4432%** and the combined solution by **2.9285%**. Both exceed the preceding step. The maximum displacements changed by only 0.0632% and 0.0770%, so displacement alone would give a misleading impression of stability.

**H15 selection stopped at a [49.99293% gravity ceiling](#why-h15-cannot-proceed-with-these-subdivisions).** H14 is the last mesh solved for both loads in that sequence. A [repaired baseline and new refinement series](#restarting-with-new-interior-points) follow below. The [whole-part PicoGK study](carrier-picogk-whole-20261216.md) builds a new geometry with its own results.

![Energy-norm changes for each load and the one-percent threshold](carrier-h11-recovery-20261216/increments.png)

This continues the 993 Turbo carrier study from [H8 and H9](carrier-h9-native-results-20261107.md) and [H10](carrier-h10-native-results-20261107.md). It keeps the central engine-side load patches, both end restraints and the exterior unchanged to isolate discretization effects. No mass limit was applied.

## What this means for the design

The carrier model contains **292,791.45 mm³** of material. At the [study density](../../parts/993-eng-carrier-0001/README.md) of 4,420 kg/m³ for dense Ti-6Al-4V, this gives **1.29414 kg**. Refinement changes the numerical representation inside that shape. It leaves the mounting surfaces, load patches, material and mass in place.

| Reference for 993 115 021 53 | Listed weight | Difference from the model | Relative difference |
|---|---:|---:|---:|
| [Porsche Poitiers](https://www.boutiqueporschepoitiers.fr/produit/99311502153-berceau-du-moteur-porsche/) | 1.942 kg | 648 g | 33.36% |
| [FVD, 993 Turbo carrier](https://www.fvd.net/en-us/shop/engine-suspension-bracket-carrier-993-turbo-99311502153~p248965) | 1.960 kg | 666 g | 33.97% |

Both listings refer to the [Porsche parts catalogue, plate 109-00, item 17](https://www.porsche.at/media/Kwc_Basic_DownloadTag_Component/4740-45397-124814-downloadTag/default/f5000535/1779978391/kat017-d-911-98-katalog.pdf#page=116) part number. Packaging and the exact supplied assembly are unspecified. These differences compare a calculated volume with catalogue entries. The study has no matched original-part stress and displacement fields under the same support and load definitions. A comparative strength gain remains unknown.

### Where to investigate lighter sections

**99.07% of the low-energy volume persists from H13 to H14.** The [new parent–child overlap](carrier-h11-recovery-20261216/h14-overlap.json) contains **128.21 g**, with 0.2584% of the H14 gravity energy and 0.1715% of the combined energy. The [H14 screen](carrier-h11-recovery-20261216/design14/result.json) still includes constrained material at the mounting ends. Keep these seats out of any weight-reduction proposal.

![Two H14 projections of the lowest-energy tenth of the material by volume](carrier-h11-recovery-20261216/h14-design.png)

**99.87% of the low-energy volume persists from H12 to H13.** The [3D comparison](carrier-h11-recovery-20261216/h13-overlap.json) maps each fine element to its parent and re-integrates the shared subset. This identifies **129.25 g** in common, accounting for 0.2625% of H13 gravity energy and 0.1747% under combined loading. The small energy share is an observation on the intact part.

![H13 screening map for the two loads showing low-energy material on the unchanged carrier](carrier-h11-recovery-20261216/h13-design.png)

The [H13 screen](carrier-h11-recovery-20261216/design13/result.json) and the [earlier H12 map](carrier-h11-recovery-20261216/h12-design.png) use the same scale. Color describes the portion of material in each projected square that belongs to the lowest tenth of the volume. The two projections show the same material from different directions.

The [two-load screen](carrier-h11-recovery-20261216/design12/result.json) divides each cell’s elastic energy per unit volume by the volume mean for that load. We rank each cell by the larger of its two ratios. This prevents a region that carries one load strongly from appearing lightly loaded just because it carries the other weakly.

| Lowest H12 volume by this ranking | Material represented | Gravity energy | Combined energy |
|---|---:|---:|---:|
| 5% | 64.71 g | 0.0686% | 0.0394% |
| 10% | 129.41 g | 0.2632% | 0.1753% |

The two rows overlap. The screen identifies regions for a design study. It cannot predict a mass saving. The end patches carry the restraints and must stay fixed in any comparison. Start with regions away from holes, seats and rib roots. A changed section redistributes stress and requires a fresh solution on the new shape.

For the same force and moment proportions, generalized stiffness is P² / W, with P the nominal downward force and W the external work. H12 gives **2,716.39 N/mm** under gravity and **834.05 N/mm** under the combined load. H13 gives 2,715.12 and 833.56 N/mm, respectively. The combined value includes the work of the applied moment. Compare variants only within a given load case.

## What the two loads tell us

| Complete field | Gravity H10 | Gravity H11 | Combined H10 | Combined H11 |
|---|---:|---:|---:|---:|
| External work (N mm) | 1,471.34359 | 1,471.87019 | 19,164.49027 | 19,175.05271 |
| Maximum displacement (mm) | 0.816535 | 0.816821 | 2.365252 | 2.366405 |
| Volume-weighted von Mises p95 (MPa) | 45.50445 | 45.51545 | 171.86159 | 171.94078 |
| Unresolved von Mises maximum (MPa) | 44,955 | 82,930 | 216,602 | 463,786 |

Gravity applies 2,000 N downward. The combined case applies 4,000 N downward and 850 N m about the y axis. Both cases reuse the same 4,486 loaded nodes and 14,064 restrained nodes. The linear isotropic study uses E = 107,000 MPa and ν = 0.31. The [load definitions and mechanical history](carrier-current-mechanics-20261104.md) describe the assumptions behind these cases.

### H10 → H11 correction energy

![Two orthographic views for each load showing the percentage of the total stress-difference energy in each projected area](carrier-h11-recovery-20261216/h11-energy-map.png)

Each 2 mm square sums the correction energy of all tetrahedra with a centroid projecting into that square. The four views share a scale. A bright area indicates a larger share of the change between solutions. Each projection includes the complete volume.

- Descendants of the 2,224,561 split parents account for **83.25%** of the gravity change energy and **82.77%** under combined loading.
- The leading 1,000 elements contribute about 5% in each case. Reaching half takes **79,526** and **78,880** elements, respectively. The change extends well beyond a single peak.
- Both H11 pointwise stress maxima occur in element 19,199,992, near (34.29, −5.14, 30.00) mm. The greatest energy contributions occur in different elements, near (−32.79, 6.46, 26.71) and (32.14, 5.97, 27.05) mm. The stress peaks are unresolved and cannot support a strength conclusion.

The [localization record](carrier-h11-recovery-20261216/energy-map.json) reconciles both maps to the independently integrated totals. The stress-difference energies are 0.26325531 and 5.28079554 N mm.

## How the H11 mesh was recovered

The archived H11 search had reached 269,976 selected edges and about 45.96% of each traction-jump indicator. Retaining every accepted edge and every earlier exclusion would cap a 75% gravity / 25% combined mixture at **49.9093%**, even with optimistic cell credit under the original indexing estimate. Both individual indicators must reach half. The [checkpoint bound](carrier-h11-recovery-20261216/domain-bound.json) explains why a simple restart could not work.

The revised search reopened choices, screened 3,556,642 edges and evaluated exact rational positions in both the original and serialized coordinate frames. A mixed-integer exchange removed 2,098 stars and inserted 2,854 before the greedy extension. An edge star comprises all tetrahedra around one interior edge. Splitting it as a unit preserves the matching triangles on shared faces.

| H11 mesh check | Result |
|---|---:|
| Disjoint stars | 429,074 |
| Exact off-midpoint splits | 57,245 |
| Gravity / combined / joint marking | 50.0010% / 51.0594% / 50.6286% |
| Nodes / tetrahedra | 5,469,004 / 22,308,062 |
| Free displacement components | 16,364,820 |
| Preserved boundary triangles | 5,764,688 |
| Protected extreme-condition elements left intact | 135 |
| Largest normalized child condition number | 999,994.25 |
| Integrated H11 volume | 292,791.45 mm³ |

The [selection](carrier-h11-recovery-20261216/plan.json) and [independent replay](carrier-h11-recovery-20261216/replayed-plan.json) have identical plan hashes. The [two-frame audit](carrier-h11-recovery-20261216/assembly.json) and [deck readback](carrier-h11-recovery-20261216/decoding.json) checked every element and vertex before solving. Status flags in each receipt refer to that stage alone.

## Separating solver effects from mesh effects

A 17-digit text stream for one H11 case would have needed 5,217,302,594 bytes. The local solver assembled the stiffness matrix directly from the fully decoded deck. It used double-precision sparse Cholesky with METIS ordering and anonymous file-backed factors. It reused one factorization for both load vectors. The independent comparison reconstructed all six stress components and the support reactions from the displacements.

| Cross-check | Gravity | Combined |
|---|---:|---:|
| H10 CalculiX vs local H10, same mesh | 0.000009566% | 0.000005491% |
| H10 CalculiX → local H11 | 1.8913365466% | 2.3469097607% |
| Local H10 → local H11 | 1.8913365466% | 2.3469097607% |
| H11 free-node residual norm / load norm | 2.11 × 10⁻⁵ | 5.08 × 10⁻⁶ |
| H11 relative strain-energy vs work defect | 9.05 × 10⁻⁸ | 2.12 × 10⁻⁸ |
| Relative Galerkin identity defect against archived H10 | 6.14 × 10⁻⁸ | 4.43 × 10⁻⁸ |

The [full comparison](carrier-h11-recovery-20261216/results.json) and [same-mesh repeat](carrier-h11-recovery-20261216/runtime.json) passed the existing force, moment and energy checks at a relative scale of 10⁻⁴. Free-node residuals and Galerkin defects are reported separately. A [restricted internal-node calculation](carrier-h11-recovery-20261216/restricted.json) was used only as a diagnostic.

For each fine tetrahedron, the comparison subtracts its parent stress from its fine stress. Let ΔU be the sum of half the volume times the compliance quadratic form of that difference. With fine external work W, the relative increment is √(2 ΔU / W). Each case needs **two consecutive complete increments strictly below 1%**. A small global equilibrium residual only checks the solution on the current mesh.

## Finding a valid H12 refinement

The [native H10 replay](carrier-h11-recovery-20261216/native-h10.json) verified the size and SHA-256 of each compressed and uncompressed DAT stream. The new [face-pairing routine](carrier-h11-recovery-20261216/jumps-h10.json) reproduced all three H10 indicator totals. None of the 60,250,503 cell values exceeded the absolute plus relative comparison tolerance of 10⁻¹⁶ + 10⁻⁹ |reference|.

On H11 each of the 41,733,780 interior faces contributes half its traction-jump term to each adjacent tetrahedron. The term is the largest face edge times face area times squared traction difference divided by E. The [complete H11 marking](carrier-h11-recovery-20261216/jumps-h11.json) sums to 7,557.161698 N mm and 140,828.865092 N mm. Dividing each by its own external work and adding gives 12.478774. All 22,308,062 joint entries [reproduced bit for bit](carrier-h11-recovery-20261216/jumps-readback.json).

The first search used the 1.2 million highest-ranked cells per load. The old cumulative estimate allowed 814,875 additional parents, limiting even optimistic gravity coverage to [46.3532%](carrier-h11-recovery-20261216/h12-domain.json) for the screened operator. We replaced that estimate with a direct count of the actual free-node graph.

- H11 has 36,004,354 lower-triangular 3 × 3 blocks including 5,454,940 diagonal blocks. An independent edge enumeration reproduced the solver count.
- A closed star with *k* parents adds one diagonal, at most *k* free opposite-vertex links and at most one net endpoint link after deleting the old edge. Disjoint stars share no parent, so no two added vertices connect.
- For *P* split parents and *S* stars, at most *P* + 2*S* lower blocks are added. Since 3*S* ≤ *P*, the full scalar pattern grows by at most 27*P*. Even the structural bound for every unprotected parent is 1,201,297,941 entries, below 2³¹. Factor storage and workspace still require a separate symbolic check.

The [full edge inventory](carrier-h11-recovery-20261216/h12-all-edges.json) covered 30,659,432 edges and 133,848,372 tetrahedron-edge incidences. It gave optimistic credit to large grids. A [second pass](carrier-h11-recovery-20261216/h12-witnesses.json) required actual candidate points. It found 12,522,634 stars among 207 rational fractions and 3,803 more with other rational positions. These sets overlap. Each split parent can appear only once.

| H12 selection | Stars | Split parents | Gravity | Combined | Joint |
|---|---:|---:|---:|---:|---:|
| [First packing](carrier-h11-recovery-20261216/h12-initial.json) | 1,187,282 | 5,531,903 | 50.0010% | 51.1757% | 50.6924% |
| [Selected packing](carrier-h11-recovery-20261216/h12-selection.json) | 1,098,239 | 5,188,616 | 50.0010% | 50.8977% | 50.5288% |

The first independent incidence count failed because multiplying large 32-bit vertex indices overflowed the edge key. Computing the product in 64 bits fixed the verifier. A regression test covers a valid edge above the 32-bit range and a missing incident tetrahedron. H11 verification used 64-bit connectivity throughout.

## H12 full-field results

[Independent verification](carrier-h11-recovery-20261216/h12-verification.json) retained all 135 protected elements. The largest raw and normalized child condition numbers were 999,997.79 and 999,982.40. The [two coordinate frames](carrier-h11-recovery-20261216/h12-assembly.json) each contain one connected volume, with all 27,496,678 tetrahedra positively oriented. The [complete deck readback](carrier-h11-recovery-20261216/h12-decoding.json) reproduced the ordered connectivity and coordinates. The sparse solve used 19,659,537 free displacement components.

| Quantity | Gravity | Combined |
|---|---:|---:|
| External work (N mm) | 1,472.54248 | 19,183.51356 |
| Maximum displacement (mm) | 0.817214 | 2.367334 |
| Volume-weighted von Mises p95 (MPa) | 45.52840 | 172.00277 |
| Unresolved von Mises maximum (MPa) | 147,109 | 521,309 |
| Free-node residual norm / load norm | 3.02 × 10⁻⁵ | 8.72 × 10⁻⁶ |
| Relative strain-energy vs work defect | 3.03 × 10⁻⁸ | 3.81 × 10⁻⁸ |
| Relative Galerkin identity defect | 1.21 × 10⁻⁷ | 1.69 × 10⁻⁸ |
| H11 → H12 correction energy (N mm) | 0.33622989 | 4.23026246 |
| H11 → H12 relative energy increment | **2.13697402%** | **2.10007390%** |

The [full comparison](carrier-h11-recovery-20261216/h12-results.json) passes the equilibrium and energy controls. The stress maxima rose again from H11 to H12. Quoting a safety factor from those maxima or the p95 would be misleading.

![H12 change in the gravity and combined fields viewed from the rear and above](carrier-h11-recovery-20261216/h12-energy-map.png)

In the [H12 energy projections](carrier-h11-recovery-20261216/map12/energy-map.json), descendants of split parents account for 85.93% of the gravity correction and 84.30% of the combined correction. Half the change is now spread over 246,081 and 152,574 elements respectively. Bright patches at the ends are particularly visible under gravity. The combined case highlights the transitions inboard of the arms. Color encodes each square’s share of the change within its load case. Use the totals above to compare magnitudes.

## Why H13 needs a different split

The [H12 marking](carrier-h11-recovery-20261216/jumps-h12.json) pairs all 52,111,012 interior faces. The gravity and combined jump totals are 8,129.13390 and 153,238.97526 N mm. The work-normalized sum is 13.50853. A large jump locates a potential refinement site. It gives no direct measure of strength.

1. The [edge scan](carrier-h11-recovery-20261216/h13-all-edges.json) covered 36,946,287 edges and 164,980,068 incidences. The [finite search](carrier-h11-recovery-20261216/h13-witnesses.json) found 16,590,281 candidate edge stars. Their union covered 49.2426% of the gravity indicator.
2. The [interval test](carrier-h11-recovery-20261216/h13-continuous.json) examined 192,051 remaining candidates. It retained all 14,981 undecided cases, including any position too close to the shape threshold to reject. Even granting credit to all those edges, the union covered only 49.5645% under gravity.
3. The [disjoint packing bound](carrier-h11-recovery-20261216/h13-bound.json) assigns nonnegative prices to cells. A disjoint selection can spend each cell price once. We add every positive shortfall between a star’s indicator sum and its cell prices, even for stars that conflict. Rounding upward in units of 2⁻⁴⁹ gives an upper bound of 271,846,613,262,295 / 562,949,953,421,312 = **48.28966%**. [Recomputing from stored prices](carrier-h11-recovery-20261216/h13-recheck.json) produced the same integer.

The integer bound applies to the retained inventory. The preceding floating-point shape screen includes a one-unit margin at 10⁶ and is a numerical exclusion test. This limits the conclusion to the current single-edge operator. A larger solver alone cannot close the marking deficit.

A point inside a shared triangular face can split the two adjacent tetrahedra into six. Both sides use the same point and matching triangles. The new basis function has support on both sides of the stress jump. A point strictly inside one unloaded linear tetrahedron would have zero residual against its constant stress field, so that split would add no useful correction.

## Recovering H13 with mixed splits

The first [face search](carrier-h11-recovery-20261216/h13-faces18.json) screened one million cells outside the optimistic edge domain with 712 positive barycentric triples. A [second search](carrier-h11-recovery-20261216/h13-faces32.json) tried 4,267 triples on the highest-ranked 400,000 cells. The two passes overlap. We chose disjoint faces, excluded all edge stars touching their parents, and packed the remaining edges against the residual targets.

| H13 check | Result |
|---|---:|
| Edge stars / face stars | 746,114 / 179,399 |
| Split parents / additional tetrahedra | 3,902,183 / 4,260,981 |
| Gravity / combined / joint marking | 50.0010% / 51.9607% / 51.1598% |
| Nodes / tetrahedra | 7,492,756 / 31,757,659 |
| Free displacement components | 22,436,076 |
| Preserved exterior triangles | 5,764,688 |
| Matched interior faces | 60,632,974 |
| Protected elements left intact | 135 |
| Largest normalized child condition number | 999,998.53 |

The [initial selection](carrier-h11-recovery-20261216/h13-selection.json) and [packaged replay](carrier-h11-recovery-20261216/h13-selection-replay.json) produced identical draft bytes. Both generated the same final plan. The [independent verifier](carrier-h11-recovery-20261216/h13-verification.json) checks exact barycentric positions, the two adjacent tetrahedra for every inserted face point, the edge cycles and all child shapes. The [assembly record](carrier-h11-recovery-20261216/h13-assembly.json) confirms positive orientation and the same exterior in both coordinate frames. The [readback](carrier-h11-recovery-20261216/h13-decoding.json) reconstructs every coordinate and element from the 1,761,221,651-byte mesh deck.

## H13 full-field results

The [H13 comparison](carrier-h11-recovery-20261216/h13-results.json) reconstructs H12 from the archived displacements and matches both stored stress and reaction arrays. The solver factored the H13 matrix once for both loads, using 36.78 GB of double-precision factor storage. The solve stage took 646.6 seconds. Both cases passed energy and equilibrium checks.

| Quantity | Gravity | Combined |
|---|---:|---:|
| External work (N mm) | 1,473.22910 | 19,194.71240 |
| Maximum displacement (mm) | 0.817592 | 2.368581 |
| Volume-weighted von Mises p95 (MPa) | 45.54542 | 172.08197 |
| Unresolved von Mises maximum (MPa) | 139,905 | 515,699 |
| Free-node residual norm / load norm | 3.86 × 10⁻⁵ | 1.12 × 10⁻⁵ |
| Relative strain-energy vs work defect | 2.73 × 10⁻⁷ | 1.09 × 10⁻⁷ |
| Relative Galerkin identity defect | 2.42 × 10⁻⁷ | 1.47 × 10⁻⁷ |
| H12 → H13 correction energy (N mm) | 0.34349001 | 5.60082821 |
| H12 → H13 relative energy increment | **2.15941895%** | **2.41574072%** |

![Gravity and combined energy corrections on H13 with a common scale](carrier-h11-recovery-20261216/h13-energy-map.png)

The pointwise peaks decreased slightly on H13, while both full-field increments increased. The [H13 energy projections](carrier-h11-recovery-20261216/map13/energy-map.json) show a more concentrated change around the two central openings. The largest single contribution in both cases is near (32.81, −6.26, 23.05) mm. Children of split parents account for 92.09% and 93.02% of each correction. Under combined loading, 29,021 elements carry half the change, down from 152,574 on H12.

The [next ranking](carrier-h11-recovery-20261216/jumps-h13.json) covers all 60,632,974 internal faces. Gravity and combined jump totals are 8,307.47441 and 155,142.12126 N mm. Their work-normalized sum is 13.72150.

### Where the energy changed

The [cell-by-cell comparison](carrier-h11-recovery-20261216/h13-location.json) separates the measured change from H12 to H13 and the indicator used to select the next mesh. The former integrates a difference in stress over each cell. The latter measures the jump in traction between neighbors. Each column in the chart uses its own total.

![H13 correction energy and jump indicator by refinement type, shape and contact with the prescribed patches](carrier-h11-recovery-20261216/h13-location.png)

Three findings help interpret the slow convergence.

- **Face splits matter.** Their children make up 3.39% of H13 cells. They account for 71.49% of the gravity correction energy and 80.23% of the combined correction.
- **The steepest stresses and largest corrections occur in different places.** Cells with a raw Jacobian condition number above 100,000 carry 63.57% and 58.70% of the two jump indicators, yet just 0.116% and 0.133% of the measured corrections. Both maximum von Mises stresses occur in that group. The largest energy correction for each case is in element 8,793,286, a face child with a condition number below 100.
- **Cells touching a load or restraint contribute little to this step.** Together they account for 0.55% and 0.34% of the two corrections. This observation covers cells sharing nodes with the patches. It does not rule out effects farther away.

The chart looks back one step for the measured change and forward one step for marking. It does not prove how much the next split will help. We kept all three marking targets and both load cases unchanged.

## Finding a compatible H14 mesh

On H13 we [examined 42,132,781 edges](carrier-h11-recovery-20261216/h14-all-edges.json). The search found [19,975,276 usable edge positions](carrier-h11-recovery-20261216/h14-witnesses.json). Even crediting the [17,293 unresolved cases](carrier-h11-recovery-20261216/h14-continuous.json), the gravity coverage ceiling falls from 50.4320% to **49.1947%** once two splits cannot consume the same parent. We [computed the bound](carrier-h11-recovery-20261216/h14-bound.json) and [rechecked the integer sums](carrier-h11-recovery-20261216/h14-recheck.json). This ceiling applies to the screened edge inventory. The geometric exclusions use floating-point tolerances.

A shared face offers additional ways to refine a cell. A point chosen on that face must sit at exactly the same barycentric position in the original mesh and in the exported deck. With the first two searches, a fixed list of fractions with denominators [up to 18](carrier-h11-recovery-20261216/h14-faces18.json) and [up to 32](carrier-h11-recovery-20261216/h14-faces32.json) left the gravity target out of reach for both attempted selections.

The second approach computes a grid of possible fractions separately for each face. Its spacing follows from the actual binary coordinates. We checked [200,000 highly ranked cells](carrier-h11-recovery-20261216/h14-face-bound.json), then [a wider set of 850,000](carrier-h11-recovery-20261216/h14-wide.json). Four passes covered the [initial grid](carrier-h11-recovery-20261216/h14-lattice1.json), a [deeper search](carrier-h11-recovery-20261216/h14-lattice2.json), the [remaining rows](carrier-h11-recovery-20261216/h14-lattice3.json) and [additional cells](carrier-h11-recovery-20261216/h14-lattice4.json). The published code reproduced each candidate file byte for byte. The sets overlap.

| [Selection attempts](carrier-h11-recovery-20261216/h14-trials.json) | Gravity | Combined | Joint | Decision |
|---|---:|---:|---:|---|
| Fixed fractions | 48.1815% | 51.0518% | 49.8722% | Reject |
| More exchanges | 48.4848% | 51.6280% | 50.3363% | Reject |
| Face-specific grids | 49.8903% | 52.7871% | 51.5966% | Reject |
| Wider search | **50.0010%** | **52.5111%** | **51.4795%** | Verify |

Each percentage is the fraction of the respective traction-jump indicator accounted for by split parents. The 50% rule selects where to refine. Only the change in the complete displacement and stress fields measures convergence.

The [final selection](carrier-h11-recovery-20261216/h14-selection.json) has 2,923,021 edge and 181,323 face insertions. The [independent verifier](carrier-h11-recovery-20261216/h14-verification.json) recomputed all three sums, found no repeated or protected parents and checked the positions, child shapes and volumes in both coordinate frames. This gives 10,597,100 nodes, 46,352,595 tetrahedra and 31,749,108 free displacement components. The largest normalized child condition number is 999,998.99, close to the study limit of one million. These highly distorted elements warrant separate scrutiny.

[Assembly](carrier-h11-recovery-20261216/h14-assembly.json) found one connected component, 89,822,846 oppositely oriented interior face pairs and the original 5,764,688 exterior triangles. Both frames passed the orientation check for every cell. The [readback](carrier-h11-recovery-20261216/h14-decoding.json) reproduced all serialized coordinates and the ordered connectivity from a 2,563,203,937-byte deck.

## H14 full-field results

The [H14 comparison](carrier-h11-recovery-20261216/h14-results.json) reproduced the H13 stress, reaction and displacement hashes. It then integrated each stress difference across all 46,352,595 H14 cells. Both solutions passed the equilibrium and energy checks. A single factorization served both loads. The solve stage took 905.5 seconds and used 43.45 GB of file-backed factor storage.

| Quantity | Gravity | Combined |
|---|---:|---:|
| External work (N mm) | 1,474.11203 | 19,211.21184 |
| Maximum displacement (mm) | 0.818109 | 2.370404 |
| Volume-weighted von Mises p95 (MPa) | 45.56656 | 172.19440 |
| Unresolved von Mises maximum (MPa) | 137,922 | 853,615 |
| Free-node residual norm / load norm | 7.85e-05 | 2.17e-05 |
| Relative strain-energy vs work defect | 1.75e-06 | 1.11e-06 |
| Relative Galerkin identity defect | 2.02e-06 | 1.22e-06 |
| H13 → H14 correction energy (N mm) | 0.43998080 | 8.23803159 |
| H13 → H14 relative energy increment | **2.44324273%** | **2.92852775%** |

Generalized stiffness on H14 is 2,713.50 N/mm under gravity and 832.85 N/mm with the combined force and moment. The integrated volume gives 1.29414 kg at the same material density.

The combined peak rose 65.53% while the volume-weighted 95th percentile rose only 0.0653%. The extreme value is retained for diagnosis. It cannot support a strength comparison.

The [H14 ranking](carrier-h11-recovery-20261216/jumps-h14.json) includes all 89,822,846 internal faces. Gravity and combined jump totals are 8,823.28162 and 167,905.81560 N mm. Their work-normalized sum is 14.72548.

![Full H13 to H14 stress-difference energy projected onto two views for each load](carrier-h11-recovery-20261216/h14-energy-map.png)

Both [energy maps](carrier-h11-recovery-20261216/map14/energy-map.json) place the largest individual contribution at (22.39, −14.93, 27.42) mm, near a central opening. The newly subdivided cells carry 92.32% of the gravity correction and 91.38% under combined loading. The smallest groups that account for half the changes contain 333,047 and 204,041 cells, respectively.

The [shape diagnostic](carrier-h11-recovery-20261216/h14-location.json) confirms the difference seen on H13. The 2,506,844 cells with a condition number above 100,000 now carry 67.56% and 63.70% of the respective jump indicators. Their contributions to the preceding corrections are just 0.095% and 0.098%. The combined peak is in a newly formed face child of volume 2.15 × 10⁻¹² mm³. The largest correction for either load occurs in a much larger cell, volume 0.02968 mm³.

![H14 measured energy change and next refinement indicator by group](carrier-h11-recovery-20261216/h14-location.png)

### Which subdivisions contributed most?

We evaluated two ways of ranking the same inserted nodes. One sums the traction jumps on the parent cells. The other holds the old displacements fixed and solves a three-component elasticity problem for each new node. Its score is the predicted drop in potential energy, multiplied by two. Both scores use the earlier solution. The completed solve tells us how much of the actual correction occurred in the children of the top-ranked tenth.

| Measured share of whole-mesh correction | Number of subdivisions | Ranked by jump | Ranked by local energy gain |
|---|---:|---:|---:|
| [H13 gravity](carrier-h11-recovery-20261216/h13-gain.json) | 92,551 | 27.47% | 82.32% |
| H13 combined | 92,551 | 42.86% | 88.54% |
| [H14 gravity](carrier-h11-recovery-20261216/h14-gain.json) | 310,434 | 26.97% | 77.86% |
| H14 combined | 310,434 | 31.84% | 82.05% |

The local calculation identifies more of the observed change at both levels. This comparison includes only the subdivisions actually performed. It cannot predict the error on a mesh built with a different selection. The fixed-node calculation also misses redistribution through the rest of the part. For H14 it gives 2.1875% and 2.6115%, both smaller than the complete increments. The next selection should use this score to prioritize compatible subdivisions while preserving the existing coverage requirement.

### Checking which face points are possible

We revisited the H13 face search using [exact integer coordinates](carrier-h11-recovery-20261216/h14-lattice-bound.json) in both representations and a [minimum-height check](carrier-h11-recovery-20261216/h14-altitude.json). The extra checks ruled out 44,770 more of the 200,000 sampled cells and lowered the optimistic gravity ceiling from 62.87% to 59.72%. None of the 270,277 candidate rows or the selected parents intersected those exclusions. The original numerical screening still limits the scope of this upper bound.

## Why H15 cannot proceed with these subdivisions

**The best numerical upper bound is 49.99293% of the gravity indicator.** The [existing rule](carrier-h10-native-results-20261107.md) requires at least 50% for gravity, combined loading and the joint indicator. Missing even one prevents admission. This is a constraint on the mesh sequence. It tells us nothing about the fraction of load the part can carry.

![Gravity coverage limits for candidate inventories and the wider search over possible faces](carrier-h11-recovery-20261216/h15-selection.png)

### Which points did we find?

The [edge inventory](carrier-h11-recovery-20261216/h15-all-edges.json) tested 59,832,061 edges. The search found [30,694,500 edges with a candidate point](carrier-h11-recovery-20261216/h15-witnesses.json). Of the 818,613 remaining edges tested over continuous intervals, [793,110 were excluded](carrier-h11-recovery-20261216/h15-continuous.json). Counting all 25,503 undecided edges as available still covers just 47.90354% in gravity. Allowing for [edge conflicts](carrier-h11-recovery-20261216/h15-edge-conflicts.json) reduces that ceiling to 46.73246%. This latter figure applies to edges alone.

We searched faces with denominators up to [18](carrier-h11-recovery-20261216/h15-faces18.json) and [32](carrier-h11-recovery-20261216/h15-faces32.json), then sampled the exact grids with [800 trials](carrier-h11-recovery-20261216/h15-lattice1.json) and [a deeper retry](carrier-h11-recovery-20261216/h15-lattice2.json). The [exact sum of the stored indicators](carrier-h11-recovery-20261216/h15-union.json) gives 49.38234% gravity, 51.44462% combined and 50.60637% joint. These values grant credit once to each of the 41,012,730 reachable parents, including unresolved edges, even when competing splits share a parent. The omitted gravity contribution needed to reach half is 54.50 N mm. Other face locations could improve those figures, so we tested the wider domain separately.

### Could different points change the decision?

The [400,000-parent screen](carrier-h11-recovery-20261216/h15-face-bound.json), [grid check](carrier-h11-recovery-20261216/h15-lattice-bound.json) and [minimum heights](carrier-h11-recovery-20261216/h15-altitude.json) first identified the largest unresolved cells. We revisited the [top 5,000 by gravity](carrier-h11-recovery-20261216/h15-deep-faces.json) with [deeper subdivision](carrier-h11-recovery-20261216/h15-deep-altitude.json). The calculation below uses a separate full count and does not add overlapping samples.

| Test on the H14 mesh | Optimistic gravity coverage |
|---|---:|
| [All four faces](carrier-h11-recovery-20261216/h15-all-faces.json) of all 5,718,670 unprotected parents outside the edge inventory | 57.21876% |
| [Coordinate grids and minimum heights](carrier-h11-recovery-20261216/h15-full-lattice.json) in both representations | 52.95879% |
| [Integer bounds on child shape](carrier-h11-recovery-20261216/h15-condition.json) over 59,640 triangular regions | 50.18260% |
| [Conflicts](carrier-h11-recovery-20261216/h15-relaxed.json) for 167,632 parents restricted to edge splits, with [replay](carrier-h11-recovery-20261216/h15-relaxed-replay.json) | 50.01919% |
| [Conflicts after the additional grid check](carrier-h11-recovery-20261216/h15-ceiling.json), with [replay](carrier-h11-recovery-20261216/h15-ceiling-replay.json) | **49.99293%** |

The conflict check grants full credit to any parent that might be split through a face. It also grants full credit to unscreened edge parents. The [four-face check](carrier-h11-recovery-20261216/h15-edge-faces.json) covered 4,160,981 edge-reachable parents. [Checking the coordinate grids](carrier-h11-recovery-20261216/h15-edge-lattice.json) for 605,433 of these ruled out faces for another 12,133. The resulting 179,765 parents can only contribute through edges.

For those parents we kept every incidence of all 30,720,003 edge stars. Assign a nonnegative price to each parent. Disjoint stars can spend each price at most once. Add every positive difference between a star's weight and its total price, even for stars that cannot be chosen together. The result bounds any disjoint selection. The verifier uses upward-rounded weights and recomputes all differences in integer units of 2⁻⁴⁹. Reusing the prices without the optimizer reproduced all 32,912,582,169,622 units. The restricted share is at most 5.84645%, on top of 44.14648% free credit.

**Scope.** The gap is 0.00707 percentage points. The integer arithmetic checks the pricing step and selected geometry exclusions. Earlier shape tests use floating-point arithmetic with guard margins. This is a numerical exclusion for disjoint single-point interior edge and triangular-face insertions on H14. It cannot rule out other meshes, other choices on H13 or general remeshing. No H15 mesh, stress field or convergence increment was accepted.

### What would change the result?

We [tested a different connection](carrier-h11-recovery-20261216/h15-swaps.json) on the 360 pairs rejected by the integer shape check. Replacing two tetrahedra by three around the opposite vertices creates a zero-volume child in 169 cases and inconsistent orientations in 62. Only 129 pass the necessary sign test. The most important pair alone accounts for 2.16458% of the gravity indicator. Its replacement has zero volume. None of the swaps was applied.

We then [expanded the search to two neighborhoods](carrier-h11-recovery-20261216/h15-cavities.json) around the two highest-weight pairs. We kept the original vertices and the oriented triangles on each neighborhood boundary. We examined every four-vertex combination, rejected zero volumes and shapes proven too flat by integer arithmetic, and removed candidates with internal faces that had no possible opposite side. Each original mesh passed this check.

| Neighborhood | Original cells | Fixed boundary triangles | Four-vertex sets | Candidates after face matching | Candidates after removing either target |
|---|---:|---:|---:|---:|---:|
| First pair | 70 | 56 | 40,920 | 602 | 0 |
| Second pair | 54 | 42 | 14,950 | 82 | 0 |

Neither neighborhood permits removal of even one of the two target cells using only the existing vertices. This test allows overlaps during screening. Positive counts alone cannot certify a valid replacement.

This result motivated the use of new interior points while keeping exterior triangles, bolt seats and both loads fixed. A new mesh that crosses the old element boundaries needs stress integration on their intersections, or a fresh nested sequence from the repaired mesh. Comparing element numbers across unrelated meshes would invalidate the energy test. Retain the two successive increments below 1% for both loads before using the result to rank a lighter section.

## Restarting with new interior points

The four difficult cells are already present in H11. Restarting there costs less than restarting at H14 and permits a fresh series of nested refinements. Both [H11](carrier-h11-recovery-20261216/restart/rebuild11.json) and [H14](carrier-h11-recovery-20261216/restart/rebuild14.json) were tested locally. H11 was used for the full solve. Neither local replacement is a nested child of its source mesh.

![Local grid sections and inserted interior points in the two problem areas](carrier-h11-recovery-20261216/pico/sections.png)

1. Optimize six movable interior coordinates and add two edge points. The H11 neighborhoods grow from 61 to 72 cells. A total of 2,556 cell pairs were checked. The H14 local trial goes from 124 to 137 cells with 9,316 pair checks. Exterior faces, loaded and fixed nodes and the protected population remain locked.
2. Probe each rebuilt region using [PicoGK and exact containment checks](../../parts/993-eng-carrier-0001/source/h11-recovery-20261216/pico/README.md). The voxel skins reproduce none of the required interface triangles. Keep the original interfaces. Insert the two selected interior samples at a 1/128 mm pitch, split the two containing tetrahedra and verify each signed child volume in both representations.
3. The [R0 assembly](carrier-h11-recovery-20261216/restart/r0-assembly.json) replaces the 61 cells with 78. All 42 local boundary triangles are unchanged. Both coordinate representations retain the exact patch volume. The complete mesh has 5,469,008 vertices and 22,308,079 positive tetrahedra. The full deck reread preserves 5,764,688 exterior faces, 14,064 fixed nodes, 4,486 loaded nodes and all 135 protected elements.
4. Solve [both loads on R0](carrier-h11-recovery-20261216/restart/r0.json) and [rank every interior face](carrier-h11-recovery-20261216/restart/r0-ranking.json). The [edge search](carrier-h11-recovery-20261216/restart/r0-edges.json) and [face search](carrier-h11-recovery-20261216/restart/r0-faces.json) provide candidate splits. The [R1 selection](carrier-h11-recovery-20261216/restart/r1-selection.json) adds 198,755 edge points and 183,834 face points. [Independent verification](carrier-h11-recovery-20261216/restart/r1-verification.json) covers 50.35318% of the gravity indicator, 50.00100% combined and 50.14426% joint. All clear the unchanged 50% threshold.

### Nested results on the repaired geometry

The [R1 deck](carrier-h11-recovery-20261216/restart/r1-assembly.json) contains 23,988,045 tetrahedra. It has the same exterior hashes and load digests as R0. The [two complete field reconstructions](carrier-h11-recovery-20261216/restart/r1.json) reproduce R0 from its displacements before evaluating the stress difference within each child. R0 is the origin of this series. No H-to-R comparison counts toward convergence.

| Quantity | Gravity | Combined |
| --- | ---: | ---: |
| R0 → R1 peak displacement (mm) | 0.816821 → 0.817141 | 2.366405 → 2.367593 |
| R1 volume-weighted 95th percentile von Mises (MPa) | 45.529 | 172.020 |
| R0 → R1 correction energy (N mm) | 0.292152 | 5.343552 |
| Relative Galerkin identity defect | 4.43e−8 | 2.70e−8 |
| R0 → R1 energy increment | **1.99204%** | **2.36016%** |

The jump ranking on [R1](carrier-h11-recovery-20261216/restart/r1-ranking.json) includes all interior faces. Local extreme stresses remain unstable. The combined peak rises from 234,292 to 498,602 MPa in this idealized model. That extreme is a numerical diagnostic and cannot be used to size the carrier. The original rule requires two consecutive full-field increments strictly below 1% for **both** loads.

### R1 → R2

The [edge inventory](carrier-h11-recovery-20261216/restart/r1-edges.json) and [face search](carrier-h11-recovery-20261216/restart/r1-faces.json) led to a [selection](carrier-h11-recovery-20261216/restart/r2-selection.json) of **704,341 new vertices**. Of these, 646,940 lie on edges and 57,401 on faces. [Independent verification](carrier-h11-recovery-20261216/restart/r2-verification.json) found 50.10301% coverage for gravity, 50.00100% for combined loading and 50.04213% for their joint indicator. These percentages describe the selection before the solve.

The [R2 assembly](carrier-h11-recovery-20261216/restart/r2-assembly.json) has 6,555,938 vertices and 27,242,268 tetrahedra. The exterior and load hashes still match R0. [Both reconstructed fields](carrier-h11-recovery-20261216/restart/r2.json) pass the global balance and energy checks.

| Quantity | Gravity | Combined |
| --- | ---: | ---: |
| R1 → R2 peak displacement (mm) | 0.817141 → 0.817350 | 2.367593 → 2.368128 |
| R2 volume-weighted 95th percentile von Mises (MPa) | 45.538 | 172.047 |
| R1 → R2 correction energy (N mm) | 0.188989 | 2.382515 |
| Relative Galerkin identity defect | 8.84e−8 | 5.74e−8 |
| R1 → R2 energy increment | **1.60198%** | **1.57576%** |

Peak displacements changed by only 0.0257% and 0.0226%. The full-field increments still exceed 1% and the combined stress peak rose another 8.46%. Neither step in this series counts toward the required pair. The [R2 ranking](carrier-h11-recovery-20261216/restart/r2-ranking.json) covers all 51,602,192 interior faces and supplies the indicators for further refinement.

### What prevents the next step?

The third selection stopped before assembly. The two face searches used denominators up to [18](carrier-h11-recovery-20261216/restart/r2-faces.json) and [32](carrier-h11-recovery-20261216/restart/r2-faces32.json). Their [combined inventory](carrier-h11-recovery-20261216/restart/r2-union.json) reaches at most **47.99967%** of the gravity indicator with witnessed edge positions. Even granting all unresolved edge positions raises this to only **48.32633%**. The 50% rule applies before any new solve. There is no R3 energy change.

To test how much the finite search could miss, the [wider screen](carrier-h11-recovery-20261216/restart/r2-bound2.json) visited all 4,106,898 unprotected parents left outside the relaxed edge set. [Integer lattice exclusions](carrier-h11-recovery-20261216/restart/r2-lattice2.json) reduced the optimistic bound to 50.98458%. [Shape exclusions](carrier-h11-recovery-20261216/restart/r2-cond2.json) on the first 2,000 candidates reduced it to 50.65002%. Enforcing edge conflicts and [independently checking the stored prices](carrier-h11-recovery-20261216/restart/r2-confirm2l.json) gave 50.49069%. A [deeper search over 20,000 candidates](carrier-h11-recovery-20261216/restart/r2-cond2deep.json) and a [second price check](carrier-h11-recovery-20261216/restart/r2-confirm2deep.json) give **50.48079%**. This upper bound leaves a narrow unresolved interval above 50%. No verified combination in the stored inventory reaches that interval. The evidence rules out proceeding with that inventory. It leaves other interior subdivisions open.

The [independent R0 replay](carrier-h11-recovery-20261216/restart/r0-replay.json) reproduced both coordinate frames, all connectivity and the complete deck. The builder digest is the only changed field after initializing its cross-frame comparison variable explicitly.

## Reproduction

The [replay guide and source](../../parts/993-eng-carrier-0001/source/h11-recovery-20261216/README.md) cover the numerical controls, plots, archive inputs, local solver and selection stages. The [execution record](carrier-h11-recovery-20261216/execution.json) includes stage timings, the solver work and the hashes of all three replayed plans. The [restart timings](carrier-h11-recovery-20261216/restart/runtime.json) give wall time and sampled peak memory by stage. The R2 solve took 562.4 s for both loads and peaked at 26.25 GiB sampled resident memory. The report includes compact evidence and projected grids. Full nodal vectors, stresses, connectivity, raw geometry and temporary factors stay outside Git.

```mermaid
flowchart TD
    A["H10 archive and native CalculiX fields"] --> B["Check loads and repeat H10 on the local solver"]
    B --> C["Solve H11 and H12 for both loads"]
    C --> D["Pair every interior face and rank traction jumps"]
    D --> E{"Cover 50% in each case and jointly?"}
    E -->|Edges alone fall short| F["Try exact points on shared faces"]
    F --> G["Combine disjoint face and edge splits"]
    E -->|Yes| H["Verify both frames, boundaries and parent map"]
    G --> P{"Is 50% still attainable?"}
    P -->|No| Q["H15 stopped · change mesh strategy"]
    P -->|Yes and verified| H
    H --> I["Read back the deck and solve both loads"]
    I --> J{"Equilibrium and energy checks pass?"}
    J -->|No| K["Reject the comparison"]
    J -->|Yes| L["Integrate the stress difference over all fine cells"]
    L --> M{"Both increments below 1% twice in a row?"}
    M -->|No| D
    M -->|Yes| N["Record energy convergence for these loads"]
    L --> O["Track low-energy material across the two meshes"]
```
