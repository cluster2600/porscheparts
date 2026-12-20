# 964/993 carbon monocoque programme — definition

**Current evidence, 4 November 2026:** the
[30 October interface audit](../twins/964-chassis/interface-exploitation-20261030/README.md)
supersedes the coordinate, network-closure and uncertainty claims in the
historical studies below. The current contract contains 18 manual identities
and 19 span observations; body XYZ, axes and mating faces remain unknown.
The [shape review](../twins/964-chassis/monocoque/shape-review-20261029/README.md)
rejects the old whole-body model as the central-cell baseline. Its stiffness,
mass and member rankings do not qualify a replacement cell. The original donor
is unavailable; [alternative acquisition routes](../twins/964-chassis/alternative-measurement-sources-20261104/README.md)
are now required for missing measurements and physical correlation.

The separate [993 body-dimension review](../twins/964-chassis/993-body-dimensions-20261104/README.md)
adds 25 scalar observations from 19 floor-control rows. Its point crosswalk
identifies eight matching named spans, a P3 dimensional discrepancy and
generation-specific rear attachment numbering. These data support M1/M2
research; they establish no common interface geometry or valid structural model.
The [subsequent drawing audit](../twins/964-chassis/993-body-network-20261104/README.md)
adds 15 observations and checks the rear-subframe projection independently,
for 40 combined 993 scalar observations. Its six documentary longitudinal
stations are not vehicle XYZ and do not change the functional-geometry gate.

Status: **programme definition**. This document contains no geometry and
authorises none. It states what has to be established, in what order, and what
is blocking today.

Target: a replacement carbon monocoque for 964 and 993 restomods, an
alternative to the `SRC-ZESAD-CARBON-MONOCOQUE-964-993` offering, industrialised
in China.

Scope is a decision of the project owner, not a technical conclusion. On
2026-10-08 the owner changed it explicitly: `ROADMAP.md` now opens the
composite monocoque **as a study and digital twin only**; manufacturing,
having manufactured or releasing any load-bearing structure stays out of
scope. The gates in
`SAFETY.md` and `QUALITY_GATES.md`, on the other hand, are not scope choices:
see the "Safety gates" section.

## 1. The axis of differentiation is documentary, not material

The ZESAD record advertises an autoclave-cured prepreg carbon monocoque, in two
configurations, from 129,990 to 219,990 EUR. It **publishes no mass, no
torsional stiffness, no crash test, no homologation, no engineering partner, no
layup sequence and no core material**. Neither does the company's website.

That is the exploitable weakness, and it is structural: for a part that carries
occupant restraint, the absence of published data **is** the product's defect.
A competitor that publishes mass, measured stiffness, protocol, tests and
homologation route differentiates itself on the one axis where the incumbent
offering is bare, and does so without having to be cheaper.

This repository is already equipped for exactly that: sourced records, evidence
levels, quality gates, a documented refusal to claim beyond the evidence. **The
repository's method is the product.** That is a real advantage and it is not
copied quickly.

Design consequence: everything that follows is organised to produce publishable
evidence, not just a part.

## 2. What the repository has already established that bears on the product

Three established results (see `twins/964-chassis/fea/README.md`) drive the
architecture. They are **relative**, and therefore valid despite `ASSUMED`
sections.

**Carbon is the weak lever.** At equal mass, switching to quasi-isotropic carbon
is worth x 1.25 in specific stiffness. Closing the box section is worth x 1.51.
The two multiply. A monocoque does not win because it is carbon: it wins because
it gets the closures **by construction**, in one piece, without the assembly
compromises of a welded sheet-steel body shell.

**Ring closure dominates everything.** From the bare floor pan to a closed cell,
K x 3.7. The ranking does not follow mass: the windscreen frame, 1.1 kg,
returns 172 to 191 times more per kilogram than the roof, 10.5 kg. The
B-pillars and sills, added alone with nothing to close the front, return zero
for 7.5 kg. Verified at three mesh densities.

**Product corollary, and a reading of the competing offering.** ZESAD sells a
"monocoque with steel windscreen frame" configuration. Our own calculation says
the windscreen frame is the most cost-effective element of the whole body
shell. Putting steel precisely there is therefore defensible, and probably not
an aesthetic compromise: it is the most loaded ring, the one where a laminated
composite handles concentrated loads and glass bonding least well.
**Hypothesis, to be verified** — the record does not say why this option
exists.

**The material criterion is `G/rho`, not `E/rho`.** The box section works in
membrane shear. A sandwich core changes nothing there where the skin works in
in-plane shear. This drives the layup: it needs +/-45 degree plies oriented
along the shear paths, not a uniform quasi-isotropic layup chosen for
convenience.

## 3. The lock that drives the programme: the reference frame

**No monocoque geometry can be designed today.** Not on safety principle, but
because it is metrologically impossible.

A monocoque replaces the body shell. It must therefore carry, in a single
reference frame and to better than its tolerance, at minimum:

| interface | required tolerance | state in the repository |
|---|---|---|
| front subframe and suspension points | ~ +/- 1 mm | P3 and P5 placed from published dimensions, +/- 1.9 mm (95 %) |
| rear trailing-arm mounts | ~ +/- 1 mm | P13, P14 scaled off plate 50-05a, +/- 8.6 mm |
| engine and gearbox mounts | ~ +/- 1 mm | P12, P21 from published diagonals (+/- 9 mm); P15 scaled, +/- 8.6 mm |
| seat belt and seat anchorages | regulatory | not established |
| hinges, strikers, windscreen aperture | ~ +/- 1 mm | not established |

**Update 2026-10-08: the front and centre of the chain are closed.** Plate
50-05a of volume V dimensions P1, P3 and P5 from a 0 line through the front
strut mounts, and plate 50-02 draws dimension P as longitudinal. Two
independent published paths then place P17 within 1.9 mm of each other, and
the network P20, P3, P5, P17, P18, P19 is fixed to +/- 2 to 4 mm without any
third-party data. Tied to the scan it lands on identified features (P5 bosses
within 2 mm laterally). See "The longitudinal chain, closed from plate
50-05a" and "The rear of the chain" in `twins/964-chassis/README.md`.

**Same day, the rear.** Diagonals O and N, read unbracketed, place P12 and
P21; plates 50-05a and 50-02 agree with that P12 within 3 to 6 mm, and the
scan's engine-mount cradle with P21 within 7 mm. The rear mounts P13, P14 and
P15 are scaled off plate 50-05a (+/- 8.6 mm). The governing span P5 to P12 is
1535.6 mm, both ends published. Every interface of the contract now has a
position; what is missing is tolerance, not existence: +/- 7 to 9 mm where
a tool needs +/- 1 mm.

Before that update, `twins/964-chassis/README.md` established that **the
longitudinal registration of the datum network was not resolved**: P21 landed
at X = -3112 mm inside the rear bumper, and the search for point 17 on the
scan was a solid negative result.

**This lock used to be a documentation task. It becomes the product's critical
path.** As long as it holds, there is no monocoque: there is an object that
looks like a body shell and does not bolt up.

It is not opened by calculation. It is opened by data, and the leads are
already sorted in `docs/research/964-closing-the-data-gap.md`: a jig bench
survey (Autorobot, Car-O-Data, Celette), the Rennlist 993 point table, a scan
of a production body. **The jig bench survey goes from "desirable" to
"blocking".** It is the first budget to commit.

**A 911-shaped shell exists (2026-10-08).** The programme's whole-body
model was a box cell. `twins/964-chassis/monocoque/` now carries a body
shell whose outline is traced from plate 50-05a, with the sections modelled,
and a first torsion run on it. It is a design envelope for M5, not a design:
no thickness, layup or tolerance is proposed.

**A monocoque architecture in it, in PicoGK (2026-10-08).**
`twins/964-chassis/monocoque/picogk/` voxelises a ZESAD-type carbon
monocoque inside that shell with the pinned PicoGK kernel. Every aperture
is framed by a closed section, the sills, tunnel and rails are closed boxes,
and the floor and bulkheads are sandwich panels: the closures of section 2,
by construction. The mass estimate is about 95 kg, from assumed layups.
In torsion, on a shell model of the same members, K is 21,469 N·m/deg in
steel and 19,900 in CFRP on the finest mesh, in S6 shells, still rising 8
to 10% on the last refinement: lower bounds, not converged values. The
architecture is more than forty times stiffer than the open shell, which
keeps softening with the mesh. Carbon gives ×1.46 to ×1.58 in specific
stiffness; the architecture is the bigger lever. (Until 2026-10-12 these
read 47,300 and 35,500, "converged", and ×1.17 to ×1.20: values of the
locking S3 element, see the correction below.) Every member size is a hypothesis, and
the architecture is still `prohibited_pending_engineering`.

**Two PicoGK architectures compared (2026-10-09).** The second study,
`picogk-rings/`, closes the body with discrete tubes tangent to the skin.
On the same mesh and load, the result of the tubes hinges on how they are
bonded to the skin. Tied at single points, they sink into the skin and the
model never converges. Tied over a strip, it converges, but K then follows
the strip width assumed: from ×0.78 to ×1.89 the skin-formed boxes per
kilogram, between 0 and 60 mm. The ranking is not settled. What it does
show is the design point: a tube architecture is as stiff as its
tube-to-skin joint, which the skin-formed boxes do not have. With the tubes
meshed as shells and bonded along a line, the physical case, the tube model
does not converge: the skin between the tubes stays open, and its
flexibility keeps growing. On the finest mesh the skin boxes lead by ×1.18
per kg, and the gap grows. The direction holds: form the closed sections
with the skin. (Corrected on
2026-10-11: the first comparison claimed ×1.4 to ×1.9 for the boxes.)

**What each member is worth (2026-10-11).** Removing the members of
`picogk/` one by one shows that the cabin is carried by the door rings
(27-31% of the cabin's torsional stiffness), the windscreen frame (24-27%),
the quarter-window rings (17-20%, for 1.1 kg) and the sills (8-11%). The
engine-lid ring is worth nothing in torsion. The B-ring, rear-window ring,
tunnel and front rails are each worth little, but removed together they
cost 14 to 16% of the cabin stiffness for 11 to 15 kg. Pruning them is a
trade, and the B-ring (roll-over, side impact) and the tunnel (C4
driveline) have roles torsion does not judge.

**Where the carbon pays (2026-10-11).** A ply on the skin that forms a
closed section returns four to seven times more cabin stiffness per kg
than one on the floor or the bulkheads. F1 applies it at constant mass:
engine-lid ring out, bulkhead faces 2.4 to 1.9 mm, skin boxes 2.0 to
2.5 mm. It gains 6% in torsion for the same mass.

**Bending (2026-10-11).** Under vertical bending between the axles, the
`picogk/` boxes stiffen the shell by about four times, against five to
fifteen in torsion. The cabin members are the same, with other weights:
the sills carry 28-37% of the cabin's bending stiffness, the door rings
20-21%, the windscreen frame and quarter windows 3-5%. The weak members
that torsion would prune cost about 1% in bending. Torsion decides the
architecture; bending adds the sills to the members that deserve the
effort.

**Correction (2026-10-11).** Every torsion value published from #139 to
#147 was computed without the bulkheads, which the shell builder dropped.
They are corrected above; see the monocoque README, section Corrections.

**Correction (2026-10-12): S3 locks in bending.** CalculiX's S3 triangle
finds 7 to 21% of the reference deflection on the Scordelis-Lo roof, S6 82
to 100%. Every stiffness of the 964 monocoque studies from #139 to #156,
and the S3 strength audit of 2026-10-12, over-stated the model: the CFRP
boxes ×1.8 (35,462 against 19,900 N·m/deg), the open shell ×10 to ×31.
Redone in S6, the boxes gain ×45 to ×206 over the open shell in torsion
and ×5.7 to ×17 in bending; the cabin is carried by the windscreen frame,
the door rings and the quarter windows, then the sills; the B-ring is no
longer among the weak members, and pruning the four left costs 6 to 10% of
the torsional stiffness (under 1% in bending, on 300 sections); F1 gains
7.5 to 8.1% in cabin torsion at constant mass. The comparison with the
tubes meshed as shells (×1.18 for the skin boxes, "the direction holds") is
withdrawn, not redone: its S6 solve does not fit the 6 GB container this
host allows. The paragraphs above keep their S3 figures as dated records;
the
[monocoque README](../twins/964-chassis/monocoque/README.md#s6-correction-2026-10-12-every-stiffness-redone)
has the S6 values and a linear buckling screen of the thin walls.

## 4. The missing denominator is measured, no longer searched for

Lock B — no published 964 torsional stiffness — was treated as a
literature-search problem. Two campaigns, one of them in German, produced
nothing citable.

**It is a measurement problem, not a bibliography problem.** A body-in-white
torsion test is a workshop test: clamping on the rear suspension points, torque
applied at the front strut towers, rotation measured with dial gauges at
several stations. It needs neither a laboratory nor a homologation budget.

Measuring a donor 964 body shell in torsion delivers at once:

- the denominator nobody publishes, ZESAD included;
- validation of the shell model, whose absolute values are all currently
  invalidated by `ASSUMED` sections and non-convergence of the mesh;
- the commercial argument: "x times the original body shell, protocol
  published".

**It is the most cost-effective recommendation in this document.** It is under
our control, depends on no third party, and turns all the existing FEA work
from qualitative into quantitative.

## 5. Target specification — to be filled, method fixed

No value is entered here until section 4 is done. Entering a number now would
be exactly what this repository refuses to do.

| requirement | unit | method of establishment |
|---|---|---|
| bare body-shell torsional stiffness | N.m/deg | multiple of the measured 964; to be set after the test |
| bare body-shell mass | kg | weighing; compare with the measured 964, not with a forum value |
| torsional natural frequency | Hz | modal test, follows from K and inertia |
| interface positions | mm | registered datum network, tolerance +/- 1 mm |
| seat belt anchorages | — | regulatory requirement of the target market |
| crashworthiness | — | see section 7 |
| manufacturing tolerance | mm | capability of the chosen process |

Rule: **every published line carries its protocol and its uncertainty**, or is
not published. That is the product.

## 6. Manufacturing in China — capacity is not the constraint

**Things must be said the right way round: on manufacturing, China does not
merely match ZESAD, it surpasses it.** ZESAD is a German workshop founded in
2013, a developer of competition parts. The aerospace-grade Chinese composites
industry — autoclave infrastructure built around the domestic civil aircraft
programmes, the world's largest carbon fibre capacity — works at a higher
level, on larger parts and under more demanding quality systems.

The question is therefore not "will we manage to do as well". It is "will we
manage to **choose** the right shop", which is a different and easier problem.

**Correction of an analysis error.** A previous version of this document ruled
out the autoclave on the grounds that amortising it would be brutal at low
volume. That is wrong as soon as the work is **subcontracted**: autoclave time
is rented from someone who already owns one; the vessel is not amortised by us.
ZESAD's exact route — autoclave-cured prepreg — is therefore fully accessible,
and it is in China that it is most accessible. Tooling cost remains, and it is
real, but it bears no comparison with European tooling.

| route | fibre volume fraction | tooling | remark |
|---|---|---|---|
| autoclave prepreg | highest, most consistent | expensive | ZESAD route, accessible through subcontracting; **the reference to aim for** |
| out-of-autoclave (OOA) prepreg, oven | close to autoclave | medium | credible alternative if the autoclave brings nothing measurable |
| vacuum infusion (VARTM) | lower, more scattered | cheapest | to be adopted only if the scatter is proven under control |
| RTM / C-RTM | high, very consistent | very expensive, press | only if volume rises |

The choice is decided on the **measured scatter** of fibre volume fraction and
coupon properties, not on a preference or on the listed price.

**The real trap in Chinese sourcing is not capacity, it is sorting.** The
Chinese automotive carbon industry is huge but overwhelmingly **cosmetic**:
panels, aero, trim, often wet layup, optimised for the look of the twill weave
and not for a structural property. A safety part is not ordered from that pool.
The relevant shops are the aerospace- or motorsport-grade ones, which exist and
are numerous, but which are a distinct population. Confusing the two is the only
real risk in this part of the programme, and it is handled by the requirements
below.

**Fibre.** China produces its own T700/T800-class fibre — candidates to be
verified: Weihai Guangwei, Zhongfu Shenying, Hengshen, Jilin. That is a real
advantage and not only a cost one: high-modulus, high-strength fibre falls
under dual-use export-control regimes, and a domestic supply chain avoids those
import frictions. **To be verified with the datasheet in hand**: advertised
T700/T800 equivalences require coupon qualification, not a catalogue reading.

**What to require from a subcontractor, and what sorts them quickly:**

- quality system: AS9100 is more meaningful than IATF 16949 for structural
  composites; having neither is not disqualifying but requires a control plan
  written by us;
- prepreg batch traceability, with a log of out-of-freezer life;
- cure-cycle recording for each part, with thermocouples in the tool;
- **witness coupons cured with every part**, and mechanical tests on them:
  without that there is no evidence that the delivered part is worth the
  calculated part;
- non-destructive testing: through-transmission or phased-array ultrasound on
  the critical zones, with a written acceptance criterion;
- ownership of the tooling and of the ply book contractually ours.

**The main risk is neither price nor capacity, it is scatter.** A monocoque
whose stiffness varies by 20 % from one unit to the next is not a publishable
product under the method adopted in section 1. The coupon plan is therefore a
design requirement, not a quality clause.

**And what cannot be subcontracted, anywhere.** An excellent shop manufactures
what it is given: it provides neither design authority, nor layup, nor
validation, nor the homologation dossier. That is precisely what ZESAD does not
publish, so precisely where the difference is made. If manufacturing is not the
constraint — and it is not — then **all of the value and all of the risk are
concentrated in sections 3, 4 and 7 of this document**.

## 7. Vehicle identity and homologation

This is the real commercial constraint, and it takes precedence over the
technical side.

The body shell carries the chassis number. Replacing the unibody structure
raises, depending on the market, the question of whether the vehicle remains
the same vehicle or becomes a new one — with, in the second case, a type
approval dossier out of all proportion to a restomod.

This document does not settle that question: it is legal, it depends on the
country of registration, and it must be investigated market by market
**before** any tooling commitment. A hypothesis to be verified: the ZESAD
configuration "with steel windscreen frame" could serve to retain an original
element carrying the identity, as much as to meet the structural need
identified in section 2.

**Sequencing point:** the homologation study is cheap and can kill the
programme. It therefore comes before detailed design, not after.

### M0 questions for counsel, 20 December 2026

[Issue #439](https://github.com/cluster2600/porscheparts/issues/439) remains
open. On 20 December the owner selected **Germany, road registration** for
the first assessment. No donor, ruling or legal opinion is on file. France
and Great Britain remain comparison questions. This selection authorises
neither contacting counsel nor committing to tooling.

Assess one existing 964 or 993 at a time. Specify model year, body style,
drivetrain, original registration and modifications in a private brief.
The proposal replaces the load-bearing steel passenger cell with a carbon
cell, including sills, floor and bulkheads, with interfaces to separate
front and rear structures. Compare retention of the original steel windscreen
frame with complete replacement. Neither case assumes continuity of identity.
Use the [cell review](../twins/964-chassis/monocoque/shape-review-20261029/README.md)
to distinguish this proposal from exterior panels. The joint design and
restraint loads are unresolved.

| Jurisdiction and official starting point checked on 20 December | Questions for qualified local counsel |
|---|---|
| France · [Ministry guidance on vehicle approval](https://www.ecologie.gouv.fr/politiques-publiques/homologation-vehicules) | Can DREAL or DRIEAT consider either configuration as a transformed vehicle under individual approval? Who must authorise the shell change, what evidence will the service require and how is identity recorded? |
| Germany · [StVZO §19](https://www.gesetze-im-internet.de/stvzo_2012/__19.html), [§21](https://www.gesetze-im-internet.de/stvzo_2012/__21.html), [§59](https://www.gesetze-im-internet.de/stvzo_2012/__59.html) and [FZV §15](https://www.gesetze-im-internet.de/fzv_2023/__15.html) | Who decides vehicle identity and the treatment of the original identification markings? What happens to the existing operating permit? For each frame option, identify the applicable dates, required records, competent authority, technical service, tests and registration procedure. |
| Great Britain · [DVLA guidance on structural modifications](https://www.gov.uk/vehicle-registration/structurally-modified-vehicles) | How does DVLA classify a non-original replacement cell? What donor records, inspections, approval and registration steps apply if it cannot be treated as a modification? |

For each case, ask who may determine identity, what manufacturer records
and component traceability are required, and which impact, roof, seat, belt
and airbag tests apply. Name the witnessing authority, accepted laboratory
and required engineering signatures in the [crash plan](MONOCOQUE_CRASH_VALIDATION_PLAN_STUB.md).
For track use, ask the organiser and governing body separately about class
eligibility, technical inspection and driver protection.

Record a dated, publishable summary of the qualified opinion, jurisdiction,
configuration, evidence gaps and owner decision in #439. Keep correspondence
and identifiers private. Until a route is documented or the owner stops the
programme, M0 remains open and tooling stays on hold. M1–M7 retain their
own checks.

## 8. Safety gates — what stays closed

`SAFETY.md` presumes occupant restraint, suspension, jacking points and primary
fasteners to be critical. A monocoque carries all of them. It is therefore
`prohibited_pending_engineering`: **never published as a released part** in its
current state.

This class prohibits neither studying, nor calculating, nor specifying, nor
measuring. It prohibits **releasing geometry** without a formal engineering
review and an approved validation plan. Nothing in this programme asks to lift
that gate, and sections 3 to 6 are precisely the work that will one day allow
it to be examined seriously.

One non-negotiable point, and it is not a question of scope: the
crashworthiness of a composite structure **cannot be calculated credibly
without physical tests**. A composite failure criterion is not a von Mises
stress; failure happens by delamination, debonding and local buckling,
mechanisms the current shell model does not represent at all. No safety claim
will come out of this repository without tests.

This position is recorded in [ADR 0018](decisions/0018-composite-crash-no-claim.md),
with a [validation-plan stub](MONOCOQUE_CRASH_VALIDATION_PLAN_STUB.md) that
lists the questions only (issue #441).

## 9. Phases and exit criteria

| phase | content | exit criterion | dependency |
|---|---|---|---|
| M0 | identity and homologation study, market by market | route identified or programme stopped | lawyer |
| M1 | identify and register measured interface datums; existing scalar spans alone do not close the network | `F2_interface` with verified axes, mating faces and interface-specific tolerances accepted by the engineering reviewer | qualified nominal/contact data and common-frame measurements from another reference body or licensed dataset |
| M2 | torsion test on a donor 964 body shell | denominator measured, protocol published | donor body shell |
| M3 | recalibration of the shell model against M2 | model/measurement gap known and documented | M1, M2 |
| M4 | target specification filled | section 5 table complete | M2, M3 |
| M5 | architecture concept and layup | rings closed, shear paths defined | M4 |
| M6 | process and subcontractor qualification | coupon plan validated, scatter measured | M5 |
| M7 | engineering review and physical test plan | review signed in the sense of `SAFETY.md` | M6 |

M0, M1 and M2 are the current preparation paths. **M1 and M2 drive the later
phases.** With the original donor unavailable, M2 also requires another suitable
reference body or an admissible existing test dataset; no physical test is
currently scheduled or authorised by this document.

## 10. What this document is not

- It is not a design. No dimension, no layup, no geometry.
- It is not an authorisation. The `prohibited_pending_engineering` class is
  unchanged.
- It is not a market study, nor a business plan, nor an evaluation of the ZESAD
  product, of which nothing structural is published and therefore nothing can
  be checked against.
- The fibre producers named are candidates to be verified, not qualified
  suppliers. None has been contacted.
- The scope of `ROADMAP.md` was changed by the owner on 2026-10-08, to a
  study-only track; this document does not widen it.
