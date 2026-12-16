<div align="center">

**964 F3 · carbon central cell**

[![F3 central cell with the C2 shift tower in orange](twins/964-chassis/cell-f3-20261216/media/cell.jpg)](twins/964-chassis/cell-f3-20261216/README.md)

[12-second film](twins/964-chassis/cell-f3-20261216/media/review.mp4) · [C2 and C4 tunnel views](twins/964-chassis/cell-f3-20261216/README.md) · [OpenUSD scene](twins/964-chassis/cell-f3-20261216/F3.usdc) · [C2 STEP](parts/964-central-cell-f3/derived/cell.step) · [Sill moulds](twins/964-chassis/cell-f3-20261216/mechanics/sill_pair.md)

[15-second twist comparison](twins/964-chassis/cell-f3-20261216/media/lower-cell.mp4) · [Panel energy](twins/964-chassis/cell-f3-20261216/mechanics/energy/README.md) · [Lower cell twist](twins/964-chassis/cell-f3-20261216/mechanics/lower_cell/README.md) · [Lid and divider connections](twins/964-chassis/cell-f3-20261216/mechanics/coupled/README.md) · [Six-point survey check](twins/964-chassis/cell-f3-20261216/survey/README.md)

<sub>Independent packaging study with a flat base and separate drivetrain options. The scan has no qualified registration points yet. Vehicle fit, strength and manufacture remain unverified.</sub>

**Earlier 964 body simulation**

![The 964 body shell traced from the workshop manual, turning, coloured by stress under a twisting load](docs/media/diagrams/964-hero.gif)

<sub><i>A computer simulation of a 964 body shell being twisted. Colours show where the stress goes. It is a calculation, not a product.</i></sub>

**964 monocoque: correcting the dimensional baseline**

The F2 shape study was not constrained to the original body-dimension network.
It is withdrawn as the current reconstruction baseline.

[Source audit and correction requirements](twins/964-chassis/dimensional-correction-20261106/README.md) · [Original frame-data network](twins/964-chassis/owner-frame-data-20261105/README.md) · [Previous F2 diagnostic images and video](twins/964-chassis/sculpted-cell-f2-20261106/README.md)

[Rear datum correspondence review](twins/964-chassis/rear-datum-readiness-20261106/README.md) · [Carbon elastic reference calculation](twins/964-chassis/material-reference-20261106/README.md)

[Additional rear-layer inspection](twins/964-chassis/rear-bracket-depth-20261107/README.md) · [DDK coverage and 993 configuration constraints](twins/964-chassis/ddk-source-coverage-20261107/README.md)

![Layer-by-layer metal 3D printing preview of the 993 cooling-fan impeller, with hypothetical support regions](parts/993-eng-cooling-impeller-we43-f1-0001/media/print-simulation/build.gif)

<sub><i>A layer-by-layer preview of how the 993 cooling-fan impeller would build up in a metal (LPBF) printer, with guessed support regions. It shows geometry only: it models no process physics, and it is neither a build file nor a release to print.</i></sub>

**935 cylinder head: a metal print build, simulated lump by lump**

<table>
<tr>
<td align="center" valign="middle"><a href="twins/935-cylinder-head-cad-twin/README.md#build-screen-the-print-body-grown-lump-by-lump-in-calculix-case-witnesses-record"><img src="twins/935-cylinder-head-cad-twin/media/build-sim.gif" alt="A study body derived from a scanned 935 cylinder head growing on its build plate in 28 steps, coloured by how far its time-averaged temperature sits above the plate; grey columns stand in for supports" width="270"></a></td>
<td align="center" valign="middle"><a href="twins/935-cylinder-head-cad-twin/README.md#build-screen-the-print-body-grown-lump-by-lump-in-calculix-case-witnesses-record"><img src="twins/935-cylinder-head-cad-twin/media/build-sim-result.png" alt="Left, the finished body on its plate, coloured by the stress left in it at room temperature. Right, the body after release from the plate, its distortion exaggerated twenty times" width="520"></a></td>
</tr>
</table>

<sub><i>A computer simulation of a study body, derived from a scanned 935 cylinder head, growing in a metal (LPBF) printer. The animation shows how warm each region runs above its 100 °C plate while the part grows; the grey columns stand in for supports. The still shows the stress left in the part, and its shape once cut from the plate, exaggerated twenty times. With process settings taken from published papers or declared as assumptions, the build takes 43 hours, the hottest region of the part runs 60 to 64 °C above the plate as a time average, and the worst corner ends 1.6 to 2.2 mm out of shape. That last figure still moves with the resolution of the model: it is an order of magnitude, not a prediction. No setting comes from the machine's maker, no support is designed and nothing was printed.</i></sub>

[How the build screen works, and what it does not say](twins/935-cylinder-head-cad-twin/README.md#build-screen-the-print-body-grown-lump-by-lump-in-calculix-case-witnesses-record) · [The CAD twin of the scanned head](twins/935-cylinder-head-cad-twin/README.md)

**K33 turbocharger: from a 3D scan to a study model, and how far apart they are**

<img src="docs/media/k33-scan-twin-20261119/scan-model-deviation.png" alt="Three views of a K33 turbocharger from the same angle: the owner's 3D scan in grey, the study model rebuilt from it in pale blue, and the scan coloured by its distance from the model" width="800">

<sub><i>Left, the owner's 3D scan of a K33 turbocharger. Middle, a study model rebuilt from it: a revolved centre housing, and scrolls and ducts lofted from sections fitted to the scan. Right, the scan coloured by its distance from the model: grey within 0.5 mm, blue where the model is too big, red where it is too small or leaves a feature out. Over the outside of the part, 59 % of the scanned surface lies within 1 mm of the model and 43 % within 0.5 mm. The compressor housing fits best (71 % within 1 mm) and the centre housing worst (34 %), because it sits 1 to 2 mm off the shaft axis the model revolves it about. Bolts, fittings and the wheels are not modelled. This is a study model, not a print file and not an inspected part: the scanner's 0.25 mm is its point spacing, not its accuracy. The scan and the model files stay private.</i></sub>

[What the figure records: inputs, method and fingerprints](docs/media/k33-scan-twin-20261119/provenance.json) · [A second reconstruction of the same scan, and why its 89.6 % within 0.5 mm is not comparable](docs/k33-digital-twin/README.md)

# porscheparts

**Studying and redesigning parts of the Porsche 911 (964 and 993 generations) on a computer,
with nature-inspired 3D shapes. Nothing is manufactured or sold.**

[![Validate catalogue](https://github.com/cluster2600/porscheparts/actions/workflows/validate.yml/badge.svg)](https://github.com/cluster2600/porscheparts/actions/workflows/validate.yml)
[![Licence: all rights reserved](https://img.shields.io/badge/license-all%20rights%20reserved-lightgrey)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![Active phase](https://img.shields.io/badge/active%20phase-manufactures%20nothing-critical)](docs/SAFETY.md)
[![Docs](https://img.shields.io/badge/docs-English-brightgreen)](docs/TRANSLATION.md)

</div>

> [!NOTE]
> **In 30 seconds**
> - **What:** a research project that studies parts of two classic Porsche 911
>   generations, the 964 (1989–1994) and the 993 (1994–1998), and designs
>   possible replacements on a computer.
> - **How:** the shapes are generated by software, often organic, "bionic"
>   shapes inspired by bone and plant structures. Then they are tested in
>   simulation.
> - **Rule:** every claim is tied to a source or a calculation anyone can rerun.
>   Claims that stop holding are withdrawn, and the project says so.
> - **Status:** no part is validated, fitted to a car, manufactured or sold.
> - **Technical detail:** [docs/ENGINEERING_OVERVIEW.md](docs/ENGINEERING_OVERVIEW.md).

## Why this project exists

Classic cars outlive their supply chains. Many 964 and 993 parts are no longer
made, or cost a lot when they appear. Metal and polymer 3D printing could, in
principle, reproduce them, and sometimes make them lighter or better cooled.

But a car part is only useful if it fits and if it is safe. A shape on a
screen proves neither. So this project focuses on the evidence first: where
each dimension comes from, what is measured and what is assumed, and what a
calculation does and does not show. Parts that could hurt someone if they
failed, such as brakes, suspension or engine internals, stay blocked until a
qualified engineer reviews them.

## How it works, in plain words

1. **Collect sources.** Workshop manuals, factory part catalogues, supplier
   data sheets and scans. Each source is recorded with where it came from and
   whether it may be reused.
2. **Record each part.** Every part gets a structured record: what it is,
   which car it fits, how risky its failure would be, and how far it has been
   checked.
3. **Generate the geometry.** New shapes are built in code with PicoGK, an
   open-source design engine by LEAP 71. It is known for organic structures
   such as gyroid lattices. Existing CAD drawings are kept where they already
   describe a part well.
4. **Simulate.** The shapes are tested on the computer: how air flows through a
   cooling fan, or where stress builds up in a bracket.
5. **Check independently.** On each change, automated checks validate the
   records, run the tests, regenerate pages and compare file fingerprints. A
   result produced by a model is never allowed to approve itself.
6. **Only then, a prototype.** A physical part would come only after a
   professional engineering review. For now, the project manufactures nothing.
   It only publishes a few print files for non-critical trim tests and
   engraved display mock-ups.

### Glossary

| term | meaning |
|---|---|
| **PicoGK** | Free, open-source software by LEAP 71 that builds 3D shapes from code. It works in small 3D pixels (voxels), which makes organic shapes and lattices easy. |
| **Bionic design / topology optimisation** | Letting software decide where material is needed, like bone grows where it is loaded. The result often looks organic. |
| **Gyroid lattice core** | A repeating, sponge-like internal structure. It can make a part light while keeping it stiff. |
| **LPBF metal 3D printing** | Laser powder-bed fusion: a laser melts thin layers of metal powder, one on top of the other, to build a part. |
| **CAD** | Computer-aided design: the digital drawings and 3D models engineers work from. |
| **FE / CFD simulation** | Finite-element analysis computes stress and stiffness. Computational fluid dynamics computes airflow and heat. |
| **Concept model** | A design study. It is not a copy of the original part and not a validated replacement. |

## What the project demonstrates

For readers assessing the work, this is what the repository shows in practice:

- **Computational design.** Parts are described as code and parameters, not
  drawn by hand, so a design change can be regenerated and compared.
- **Engineering simulation.** Structural, airflow and print-build studies with
  open-source solvers (CalculiX, OpenFOAM), including mesh checks and
  comparisons against published reference cases.
- **Evidence and data governance.** Every source carries its provenance and
  usage rights. Key files are fingerprinted (SHA-256 digests) so that results
  cannot be changed silently. Withdrawn claims stay on record.
- **Safety-first judgment.** A written [safety policy](docs/SAFETY.md) decides what
  may be published. When in doubt, a part is blocked, not promoted.
- **Local AI model training.** [qwen-picogk](https://github.com/cluster2600/qwen-picogk)
  is a small language model, adapted with MLX on Apple Silicon, that proposes design
  parameters. Its proposals are checked by independent code before any shape
  is built, and model output never counts as engineering approval.
- **Testing and automation.** One command, `make check`, validates the
  catalogue, runs the test suite and verifies that generated pages are up to
  date. Continuous integration runs it on every push and pull request (the
  badge above).
- **Documentation and architecture.** Decisions, requirements and evidence
  are linked in written [architecture records](docs/architecture/README.md).

## The parts

Each picture links to the part's own page, which shows the concept next to
links to the original part.

<!-- BEGIN PART GALLERY -->

> [!CAUTION]
> Every picture below is a computer-generated concept model. It is not the
> original Porsche part, not a validated part and not for sale.

*48 part records; all of them are design studies (status `concept`). 30 are blocked until a professional engineering review (29 prohibited pending engineering, 1 safety-critical). 0 are released.*

<table>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/964-central-cell-assumed-f1/README.md"><img src="parts/964-central-cell-assumed-f1/media/preview.png" alt="Concept render of 964 central carbon cell" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/964-central-cell-assumed-f1/README.md"><b>964 central carbon cell</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/964-central-cell-f3/README.md"><img src="parts/964-central-cell-f3/media/preview.png" alt="Concept render of 964 F3 central carbon tub" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/964-central-cell-f3/README.md"><b>964 F3 central carbon tub</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/964-central-cell-sculpted-f2/README.md"><img src="parts/964-central-cell-sculpted-f2/media/preview.png" alt="Concept render of Archived F2 sculpted central-cell study" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/964-central-cell-sculpted-f2/README.md"><b>Archived F2 sculpted central-cell study</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-body-front-impact-support-alsi10mg-f0-0001/README.md"><img src="parts/993-body-front-impact-support-alsi10mg-f0-0001/media/gyroid.png" alt="Concept render of 993 front impact support" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-body-front-impact-support-alsi10mg-f0-0001/README.md"><b>993 front impact support</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-body-front-lid-0001/README.md"><img src="parts/993-body-front-lid-0001/media/gyroid.png" alt="Concept render of Front lid" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-body-front-lid-0001/README.md"><b>Front lid</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-ca-charge-pipe-set-pet-0001/README.md"><img src="parts/993-ca-charge-pipe-set-pet-0001/media/gyroid.png" alt="Concept render of 993 Turbo charge-air tract transcribed parts (group 107-45)" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-ca-charge-pipe-set-pet-0001/README.md"><b>993 Turbo charge-air tract transcribed parts (group 107-45)</b></a><br><sub>Design study: low-risk part, needs a fit check</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-ca-turbo-intake-manifold-pet-0001/README.md"><img src="parts/993-ca-turbo-intake-manifold-pet-0001/media/gyroid.png" alt="Concept render of 993 Turbo turbocharging intake tract (group 107-20)" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-ca-turbo-intake-manifold-pet-0001/README.md"><b>993 Turbo turbocharging intake tract (group 107-20)</b></a><br><sub>Design study: low-risk part, needs a fit check</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-elec-headlamp-spring-hook-f0-0001/README.md"><img src="parts/993-elec-headlamp-spring-hook-f0-0001/media/gyroid.png" alt="Concept render of Headlamp spring hook repair" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-elec-headlamp-spring-hook-f0-0001/README.md"><b>Headlamp spring hook repair</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-bracket-0001/README.md"><img src="parts/993-eng-bracket-0001/media/gyroid.png" alt="Concept render of Turbo engine center bracket" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-bracket-0001/README.md"><b>Turbo engine center bracket</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-carrier-0001/README.md"><img src="parts/993-eng-carrier-0001/media/gyroid.png" alt="Concept render of Turbo engine carrier (Motortraeger)" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-carrier-0001/README.md"><b>Turbo engine carrier (Motortraeger)</b></a><br><sub>Design study: safety-critical, blocked until a formal engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-chain-case-0001/README.md"><img src="parts/993-eng-chain-case-0001/media/gyroid.png" alt="Concept render of 993 timing chain case and its lids" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-chain-case-0001/README.md"><b>993 timing chain case and its lids</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-chain-case-lid-ti-f0-0001/README.md"><img src="parts/993-eng-chain-case-lid-ti-f0-0001/media/gyroid.png" alt="Concept render of Left chain case lid 964 105 107 01" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-chain-case-lid-ti-f0-0001/README.md"><b>Left chain case lid 964 105 107 01</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-connecting-rod-ti64-f0-0001/README.md"><img src="parts/993-eng-connecting-rod-ti64-f0-0001/media/gyroid.png" alt="Concept render of 993/993 Turbo connecting rod" width="240"></a><br><sub><i>Concept model — not the original part; display mock-up only, never for use</i></sub><br><a href="parts/993-eng-connecting-rod-ti64-f0-0001/README.md"><b>993/993 Turbo connecting rod</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-cooling-impeller-alsi10mg-f0-0001/README.md"><img src="parts/993-eng-cooling-impeller-alsi10mg-f0-0001/media/preview.png" alt="Concept render of 993 engine cooling fan — archived Carrera F0 concept" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-cooling-impeller-alsi10mg-f0-0001/README.md"><b>993 engine cooling fan — archived Carrera F0 concept</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-cooling-impeller-we43-f1-0001/README.md"><img src="parts/993-eng-cooling-impeller-we43-f1-0001/media/gyroid.png" alt="Concept render of Engine cooling fan impeller" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-cooling-impeller-we43-f1-0001/README.md"><b>Engine cooling fan impeller</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-cylinder-head-4v-f0-0001/README.md"><img src="parts/993-eng-cylinder-head-4v-f0-0001/media/gyroid.png" alt="Concept render of M64 four-valve water-cooled cylinder head — creation prepar…" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-cylinder-head-4v-f0-0001/README.md"><b>M64 four-valve water-cooled cylinder head — creation prepar…</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-exhaust-manifold-in625-f0-0001/README.md"><img src="parts/993-eng-exhaust-manifold-in625-f0-0001/media/gyroid.png" alt="Concept render of 993 Turbo three-into-one exhaust manifold" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-exhaust-manifold-in625-f0-0001/README.md"><b>993 Turbo three-into-one exhaust manifold</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-exhaust-valve-f1-0001/README.md"><img src="parts/993-eng-exhaust-valve-f1-0001/media/gyroid.png" alt="Concept render of 993 exhaust valves" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-exhaust-valve-f1-0001/README.md"><b>993 exhaust valves</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-fan-housing-alsi10mg-f0-0001/README.md"><img src="parts/993-eng-fan-housing-alsi10mg-f0-0001/media/gyroid.png" alt="Concept render of Stationary engine fan housing" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-fan-housing-alsi10mg-f0-0001/README.md"><b>Stationary engine fan housing</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-fan-stator-alsi10mg-f1-0001/README.md"><img src="parts/993-eng-fan-stator-alsi10mg-f1-0001/media/gyroid.png" alt="Concept render of Engine cooling fan guide-vane ring (stator)" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-fan-stator-alsi10mg-f1-0001/README.md"><b>Engine cooling fan guide-vane ring (stator)</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-flat-fan-rotor-we43-f0-0001/README.md"><img src="parts/993-eng-flat-fan-rotor-we43-f0-0001/media/preview.png" alt="Concept render of Flat (horizontal) engine cooling fan rotor for a 993" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-flat-fan-rotor-we43-f0-0001/README.md"><b>Flat (horizontal) engine cooling fan rotor for a 993</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-intake-valve-f1-0001/README.md"><img src="parts/993-eng-intake-valve-f1-0001/media/gyroid.png" alt="Concept render of 993 intake valve" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-intake-valve-f1-0001/README.md"><b>993 intake valve</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-intake-valve-ti64-hollow-f0-0001/README.md"><img src="parts/993-eng-intake-valve-ti64-hollow-f0-0001/media/gyroid.png" alt="Concept render of 993 hollow Ti64 intake valve" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-intake-valve-ti64-hollow-f0-0001/README.md"><b>993 hollow Ti64 intake valve</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-intercooler-bracket-ti-f0-0001/README.md"><img src="parts/993-eng-intercooler-bracket-ti-f0-0001/media/gyroid.png" alt="Concept render of 993 Turbo/GT2 intercooler bracket" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-intercooler-bracket-ti-f0-0001/README.md"><b>993 Turbo/GT2 intercooler bracket</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-intercooler-bracket-ti-f1-0001/README.md"><img src="parts/993-eng-intercooler-bracket-ti-f1-0001/media/preview.png" alt="Concept render of 993 Turbo/GT2 intercooler bracket" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-intercooler-bracket-ti-f1-0001/README.md"><b>993 Turbo/GT2 intercooler bracket</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-intercooler-end-tank-alsi10mg-f0-0001/README.md"><img src="parts/993-eng-intercooler-end-tank-alsi10mg-f0-0001/media/gyroid.png" alt="Concept render of 993 Turbo intercooler end tank" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-intercooler-end-tank-alsi10mg-f0-0001/README.md"><b>993 Turbo intercooler end tank</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-k16-compressor-wheel-al2139-f1-0001/README.md"><img src="parts/993-eng-k16-compressor-wheel-al2139-f1-0001/media/gyroid.png" alt="Concept render of K16 compressor wheel" width="240"></a><br><sub><i>Concept model — not the original part; display mock-up only, never for use</i></sub><br><a href="parts/993-eng-k16-compressor-wheel-al2139-f1-0001/README.md"><b>K16 compressor wheel</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-k16-compressor-wheel-alsi10mg-f0-0001/README.md"><img src="parts/993-eng-k16-compressor-wheel-alsi10mg-f0-0001/media/gyroid.png" alt="Concept render of 993 K16 compressor wheel" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-k16-compressor-wheel-alsi10mg-f0-0001/README.md"><b>993 K16 compressor wheel</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-k16-turbine-wheel-in718-f0-0001/README.md"><img src="parts/993-eng-k16-turbine-wheel-in718-f0-0001/media/gyroid.png" alt="Concept render of K16 turbine wheel" width="240"></a><br><sub><i>Concept model — not the original part; display mock-up only, never for use</i></sub><br><a href="parts/993-eng-k16-turbine-wheel-in718-f0-0001/README.md"><b>K16 turbine wheel</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-mounting-0001/README.md"><img src="parts/993-eng-mounting-0001/media/gyroid.png" alt="Concept render of Turbo engine mount" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-mounting-0001/README.md"><b>Turbo engine mount</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-oil-filter-console-alsi10mg-f0-0001/README.md"><img src="parts/993-eng-oil-filter-console-alsi10mg-f0-0001/media/gyroid.png" alt="Concept render of Engine oil filter console with integrated galleries" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-oil-filter-console-alsi10mg-f0-0001/README.md"><b>Engine oil filter console with integrated galleries</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-piston-cp1-gallery-f0-0001/README.md"><img src="parts/993-eng-piston-cp1-gallery-f0-0001/media/gyroid.png" alt="Concept render of M64/60 piston with cooling gallery" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-piston-cp1-gallery-f0-0001/README.md"><b>M64/60 piston with cooling gallery</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-three-runner-intake-alsi10mg-f0-0001/README.md"><img src="parts/993-eng-three-runner-intake-alsi10mg-f0-0001/media/gyroid.png" alt="Concept render of 993 three-runner intake manifold" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-three-runner-intake-alsi10mg-f0-0001/README.md"><b>993 three-runner intake manifold</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-turbo-heat-shield-in625-f0-0001/README.md"><img src="parts/993-eng-turbo-heat-shield-in625-f0-0001/media/gyroid.png" alt="Concept render of 993 left turbo heat shield cover" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-turbo-heat-shield-in625-f0-0001/README.md"><b>993 left turbo heat shield cover</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-turbo-oil-return-line-in625-f0-0001/README.md"><img src="parts/993-eng-turbo-oil-return-line-in625-f0-0001/media/gyroid.png" alt="Concept render of Turbo oil line (feed or return unassigned)" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-turbo-oil-return-line-in625-f0-0001/README.md"><b>Turbo oil line (feed or return unassigned)</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-eng-upper-valve-cover-alsi10mg-f0-0001/README.md"><img src="parts/993-eng-upper-valve-cover-alsi10mg-f0-0001/media/gyroid.png" alt="Concept render of Upper valve cover with COP towers" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-eng-upper-valve-cover-alsi10mg-f0-0001/README.md"><b>Upper valve cover with COP towers</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-exh-cat-converter-pair-pet-0001/README.md"><img src="parts/993-exh-cat-converter-pair-pet-0001/media/gyroid.png" alt="Concept render of 993 Turbo catalytic converters (front muffler section)" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-exh-cat-converter-pair-pet-0001/README.md"><b>993 Turbo catalytic converters (front muffler section)</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-exh-heat-exchanger-pair-pet-0001/README.md"><img src="parts/993-exh-heat-exchanger-pair-pet-0001/media/gyroid.png" alt="Concept render of 993 Turbo exhaust heat exchangers (manifolds)" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-exh-heat-exchanger-pair-pet-0001/README.md"><b>993 Turbo exhaust heat exchangers (manifolds)</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-exh-oval-tip-in625-f0-0001/README.md"><img src="parts/993-exh-oval-tip-in625-f0-0001/media/gyroid.png" alt="Concept render of 993 oval exhaust tip" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-exh-oval-tip-in625-f0-0001/README.md"><b>993 oval exhaust tip</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-exh-oval-tip-ti-f1-0001/README.md"><img src="parts/993-exh-oval-tip-ti-f1-0001/media/gyroid.png" alt="Concept render of Oval exhaust tip" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-exh-oval-tip-ti-f1-0001/README.md"><b>Oval exhaust tip</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-int-dashboard-trim-0001/README.md"><img src="parts/993-int-dashboard-trim-0001/media/gyroid.png" alt="Concept render of Dashboard trim" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-int-dashboard-trim-0001/README.md"><b>Dashboard trim</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-int-door-opener-lever-f0-0001/README.md"><img src="parts/993-int-door-opener-lever-f0-0001/media/gyroid.png" alt="Concept render of 993 interior door opener lever" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-int-door-opener-lever-f0-0001/README.md"><b>993 interior door opener lever</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-int-door-pull-0001/README.md"><img src="parts/993-int-door-pull-0001/media/gyroid.png" alt="Concept render of Interior door pull handle" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-int-door-pull-0001/README.md"><b>Interior door pull handle</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-int-seat-rail-cover-0001/README.md"><img src="parts/993-int-seat-rail-cover-0001/media/gyroid.png" alt="Concept render of Seat rail cover" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-int-seat-rail-cover-0001/README.md"><b>Seat rail cover</b></a><br><sub>Design study: low-risk part, needs a fit check</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-int-switch-blank-0001/README.md"><img src="parts/993-int-switch-blank-0001/media/gyroid.png" alt="Concept render of Switch blank" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-int-switch-blank-0001/README.md"><b>Switch blank</b></a><br><sub>Design study: low-risk part, needs a fit check</sub></td>
</tr>
<tr>
<td align="center" valign="top" width="33%"><a href="parts/993-int-switch-trim-ring-f1-0001/README.md"><img src="parts/993-int-switch-trim-ring-f1-0001/media/gyroid.png" alt="Concept render of Aluminum switch trim ring" width="240"></a><br><sub><i>Concept model — not the original part; a print file exists, fit not checked</i></sub><br><a href="parts/993-int-switch-trim-ring-f1-0001/README.md"><b>Aluminum switch trim ring</b></a><br><sub>Design study: low-risk part, needs a fit check</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-turbocharger-k16-pair-0001/README.md"><img src="parts/993-turbocharger-k16-pair-0001/media/gyroid.png" alt="Concept render of Pair of K16 turbochargers of the 993 Turbo" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-turbocharger-k16-pair-0001/README.md"><b>Pair of K16 turbochargers of the 993 Turbo</b></a><br><sub>Design study: blocked until a professional engineering review</sub></td>
<td align="center" valign="top" width="33%"><a href="parts/993-whl-center-cap-alsi10mg-f0-0001/README.md"><img src="parts/993-whl-center-cap-alsi10mg-f0-0001/media/gyroid.png" alt="Concept render of 993 centre cap" width="240"></a><br><sub><i>Concept model — not the original part, not a print file</i></sub><br><a href="parts/993-whl-center-cap-alsi10mg-f0-0001/README.md"><b>993 centre cap</b></a><br><sub>Design study: functional part, needs documented testing</sub></td>
</tr>
</table>

*Generated from `catalog/parts/*.json` by `scripts/render_readme_gallery.py`; click a part to see it next to the original.*

<!-- END PART GALLERY -->

## Honest status

- **No part is validated.** Every record is still at the first step,
  `concept`. None has been fitted to a car, tested or released.
- **Nothing is manufactured or sold.** The active phase is digital only. A few
  print files for non-critical trim tests, such as a trim ring and a fit-test
  kit, are described with their limits in the
  [technical overview](docs/ENGINEERING_OVERVIEW.md#2-993-parts-for-additive-manufacturing).
- **The first titanium candidate is a study, not a part.** The oval exhaust
  tip is the Phase 3 candidate
  ([decisions 0007 and 0014](docs/decisions/0014-exhaust-tip-route-matrix-conditional-titanium.md));
  its go/no-go is closed today and nothing is printed.
- **Safety-critical parts are blocked.** Most engine, turbocharger and
  structural parts are marked as prohibited until a documented professional
  engineering review lifts that status. The counts at the top of the gallery
  are computed from the catalogue.
- **Simulations are not proof.** A picture or a calculation is not evidence
  that a real part would fit, last or perform. Only measurements and physical
  tests can show that.

## Learn more

| if you want… | read |
|---|---|
| the full technical detail | [docs/ENGINEERING_OVERVIEW.md](docs/ENGINEERING_OVERVIEW.md) |
| what may and may not be built | [SAFETY.md](docs/SAFETY.md) |
| every figure and render on one page | [docs/GALLERY.md](docs/GALLERY.md) |
| the project's phases and next steps | [ROADMAP.md](docs/ROADMAP.md) |
| how to contribute a part or a source | [CONTRIBUTING.md](docs/CONTRIBUTING.md) |
| the carbon monocoque programme | [docs/MONOCOQUE_964_993_PROGRAMME.md](docs/MONOCOQUE_964_993_PROGRAMME.md) |
| the engine cooling fan programme | [twins/993-engine-cooling-fan-system-f0/README.md](twins/993-engine-cooling-fan-system-f0/README.md) |
| the 935 cylinder-head CAD twin and its simulated print build | [twins/935-cylinder-head-cad-twin/README.md](twins/935-cylinder-head-cad-twin/README.md) |
| the horizontal 935 rotor correction and mesh status | [25 October continuation](docs/research/935-horizontal-cooling/ROOT_MESH_RESUME_20261025.md) |
| the corrected 935 rotor analysis surface and new fluid input | [bounded analysis checkpoint](docs/research/935-horizontal-cooling/CORRECTED_ANALYSIS_20261025.md) |
| the original-export-bounded 935 assembly and rotor sweep | [assembly checkpoint](docs/research/935-horizontal-cooling/ORIGINAL_BOUND_ASSEMBLY_20261028.md) |
| the original-export-bounded 935 facet and fluid-volume sweep | [mesh checkpoint](docs/research/935-horizontal-cooling/ORIGINAL_BOUND_FACET_SWEEP_20261028.md) |
| the original-export-bounded 935 volume-node relocation | [relocation checkpoint](docs/research/935-horizontal-cooling/ORIGINAL_BOUND_VOLUME_RELOCATION_20261028.md) |
| the original-export-bounded 935 weak rotor-wall face audit | [wall diagnostic](docs/research/935-horizontal-cooling/ORIGINAL_BOUND_WALL_DIAGNOSTIC_20261028.md) |
| the original-export-bounded 935 near-planar ring-flip trial | [surface and volume checkpoint](docs/research/935-horizontal-cooling/ORIGINAL_BOUND_RING_FLIP_20261028.md) |
| the original-export-bounded 935 annular edge-split rejection | [edge-split checkpoint](docs/research/935-horizontal-cooling/ORIGINAL_BOUND_RING_EDGE_SPLIT_20261028.md) |
| the corrected 935 rotor patch-smoothing CFD mesh rejection | [smoothing trial](docs/research/935-horizontal-cooling/SNAP_SMOOTHING_TRIAL_20261028.md) |
| the corrected 935 rotor snap-tolerance and wall-fidelity CFD mesh rejection | [tolerance trial](docs/research/935-horizontal-cooling/SNAP_TOLERANCE_TRIAL_20261028.md) |
| the corrected 935 rotor uniform-level surface CFD mesh rejection | [surface-level trial](docs/research/935-horizontal-cooling/UNIFORM_SURFACE_LEVEL_TRIAL_20261028.md) |
| the corrected 935 rotor uniform-level-4 CFD mesh rejection | [level-4 trial](docs/research/935-horizontal-cooling/UNIFORM_LEVEL4_TRIAL_20261028.md) |
| the observed 935 drive lower-flange eight-opening candidate | [flange audit](docs/research/935-horizontal-cooling/DRIVE_LOWER_FLANGE_20261028.md) |
| the observed 935 drive inner-flange eight-opening candidate | [inner flange audit](docs/research/935-horizontal-cooling/DRIVE_INNER_FLANGE_20261028.md) |
| the PicoGK lower-flange witness surfaces and scan overlay | [witness checkpoint](docs/research/935-horizontal-cooling/PICOGK_FLANGE_WITNESS_20261028.md) |
| the 935 inspection USD with eight PicoGK flange witnesses | [USD composition checkpoint](docs/research/935-horizontal-cooling/USD_FLANGE_WITNESS_20261028.md) |
| the 935 inspection USD with a provisional rotor revolution | [kinematic USD checkpoint](docs/research/935-horizontal-cooling/KINEMATIC_USD_20261028.md) |
| the local AI model | [qwen-picogk](https://github.com/cluster2600/qwen-picogk) · [local training evidence](docs/QWEN_TRAINING.md) |
| our Porsche information catalogue | [porschefanatics.com](https://porschefanatics.com/) |
| the licence | [LICENSE](LICENSE) · [third-party licences](docs/LICENSES.md) |

To run the checks locally, clone onto a native Linux file system (ext4, not a
WSL `/mnt/c` mount), install `uv` and `make`, then create the isolated
Python 3.12 environment used by this repository:

```bash
git clone https://github.com/cluster2600/porscheparts.git
cd porscheparts
make check-setup
make check
```

`check-setup` installs the same numerical dependency versions as CI into
`.venv-check/`. Subsequent Make commands automatically use this environment,
including their Python subprocesses. The system Python and specialised CAD/AI
environments stay separate. Run `make check-setup` again after dependency updates.
Use `.venv-check/bin/python` when running a check script directly.
[Local host setup](docs/LOCAL_HOST_SETUP.md) covers skip budgets, heavy jobs on
WSL and the native PicoGK install; [the container index](docs/CONTAINER_INDEX.md)
lists every image recipe, its lock and its workflow.

## Repository map

Most top-level folders stay where they are on purpose: locked container
recipes and frozen evidence files cite their paths, so they are not moved
([AGENTS.md](AGENTS.md)). Only paths nothing pinned depends on were
consolidated: the requirement sets into `requirements/` and the simulation
case decks into `models/simulation/` (2026-11-09).

| folder | what it holds |
|---|---|
| [`catalog/`](catalog/) | the catalogue records, the source of truth (`catalog/parts/*.json`) and registers |
| [`parts/`](parts/) | one folder per catalogued part: geometry, README and public media |
| [`components/`](components/) | shared interface proxies (for example Fuchs wheel hubs) used by parts and images |
| [`twins/`](twins/) | digital twins and their workstreams: code, contracts and evidence |
| [`models/`](models/) | larger reconstruction models (917 engine, horizontal fan) and the tracked simulation case decks in [`models/simulation/`](models/simulation/) |
| [`manufacturing/`](manufacturing/) | manufacturing runtimes and process workflows |
| [`benchmarks/`](benchmarks/) | solver and process benchmarks (LPBF, GPU geometry, free tools) |
| [`outils/`](outils/README.md) | frozen: the F25 OpenFOAM verification benchmark, whose path is pinned by two CFD image recipes; new benchmarks go in `benchmarks/` |
| [`containers/`](containers/) | reproducible, digest-locked images for heavy compute |
| [`deploy/`](deploy/) | host and cloud deployment (Intel hosts, OpenBao secrets, Vast) |
| [`training/`](training/) | local model training runs and their recorded evaluation |
| [`scripts/`](scripts/) | generators, validators and audit scripts run by `make` |
| [`tests/`](tests/) | the test suite run by `make check` |
| [`requirements/`](requirements/) | the pinned requirement sets CI and `make check-setup` install |
| [`docs/`](docs/) | documentation, research notes, architecture and media |
| [`archive/`](archive/) | archived studies kept for provenance |

`work/` is git-ignored local scratch for runs and private outputs; nothing in
it is tracked.

## Disclaimer and licence

This repository provides research data without warranty. Printing, fitting and
road use remain the responsibility of whoever makes and installs a part. Read
[SAFETY.md](docs/SAFETY.md) first. Porsche and 911 are trademarks of their
respective owners. This project is independent and not affiliated with
Porsche AG.

**© 2026 Maxime Grenu. All rights reserved.** You may view this repository,
but copying, modifying, manufacturing parts, redistributing, commercial use
and AI training need prior written permission; see the [licence](LICENSE).
Third-party sources keep their own licence ([LICENSES.md](docs/LICENSES.md)).
Revisions published before 2026-09-25 were under the MIT License.
