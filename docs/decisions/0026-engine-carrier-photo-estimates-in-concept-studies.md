# ADR 0026 — Engine carrier: photo estimates may start concept studies

## Status

**Accepted** by the project owner on 2026-12-23, in a working session, by
answering "yes" to the question whether the bolt and bend numbers from the
photographs may go into the repository, marked as assumptions and for concept
studies only. It applies to `993-ENG-CARRIER-0001`, the Turbo carrier
993 115 021 53, and to nothing else.

It is an exception, for this part and for the two groups of values below, to the
rule of [issue #482](https://github.com/cluster2600/porscheparts/issues/482) and
of the [PET study](../../parts/993-eng-carrier-0001/source/pet-redo/README.md):
do not scale the PET perspective or vendor photographs into dimensions.

## Context

- Nobody in this project has the part, and none has been measured or scanned.
  [Decision 0019](0019-accept-contributed-measurements.md) accepts a contributed
  measurement and [decision 0024](0024-engine-carrier-interfaces-from-a-scan.md)
  a contributed scan. Neither has arrived.
- The V5 and V6f studies filled the gap with bolt rectangles that have no source,
  and with a flat bar. The photographs of the original contradict both
  ([corrected inputs](../../parts/993-eng-carrier-0001/source/web-geometry-20261223/README.md)).
- A concept study needs a bolt pattern. With that value left null, the next study
  would have to guess again.

## Decision

1. **Two groups of values may be used as declared assumptions:** the pattern of
   the four M10 bolt holes, and the bend of the bar. They are in
   [study-inputs.json](../../parts/993-eng-carrier-0001/source/web-geometry-20261223/study-inputs.json)
   under `photo_estimates`, each with its margin.
2. **For concept studies only.** They never serve as geometry meant to fit, as a
   manufacturing drawing, as a check of a scan, or as evidence for D01 to D09 of
   the measurement plan. Those stay open.
3. **A study that uses them says so** and covers the stated range.
4. **The first admitted measurement or scan replaces them.** They are not averaged
   with it, and they do not decide whether it is right.
5. **Nothing else is read from photographs.** Sheet thickness, depth of the folded
   edges, tube sizes and openings stay null. The PET drawing is still not scaled.

## How the values were estimated

The FVD listing shows the whole part twice, once from its flat side and once from
its open side. The outlines of the bolt holes, the two large holes and the end
tubes were read as ellipses in both pictures. One shape and one camera per picture
were then fitted to all of them together. The remaining error is 0.26 pixel; with
the bar forced flat it doubles to 0.53 pixel.

The pictures carry no scale. It comes from the 748 mm between the end tubes, which
is itself an assumption, so every value changes in proportion to it. The margins
are 2 sigma of 40 repeats with noise on the readings, the image centre and the
lens. They cover neither a wrong 748 mm nor a part that differs from the one in
the pictures.

Two small holes in one arm give a second estimate of the bend, 18.9 mm against
19.0 mm. The other arm has none and is assumed to be the same.

The photographs belong to FVD. They stay outside the repository, and so does the
fit with its pixel readings.

## Unchanged

- The part stays `concept` and `safety_critical`. Nothing here supports fit,
  strength or manufacture.
- [Decision 0021](0021-engine-carrier-turbo-variant-and-v5-verdict.md) stands, and
  so do decisions 0019 and 0024. Issue #482 stays open until a measurement or a
  scan is admitted.
