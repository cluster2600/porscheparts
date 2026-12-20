# 917 F8 missing interface inputs

20 December 2026 · [#461](https://github.com/cluster2600/porscheparts/issues/461) · [Archived numerical regression](../ARCHIVE.md)

The [F8 preflight](../../twins/reference-917-engine/source/run_interfaces_preflight_f8.py)
reports `blocked_missing_measured_interfaces`. Each row in
`work/917-interfaces-f8/input-audit.json` names a scope, group ID and required
input. All 607 fields lack evidence. The [coverage test](../../tests/test_917_interfaces_f8.py)
checks that each required field appears exactly once per group, regardless of
instance count.

| Scope and source | Groups | Instances | Missing fields | Evidence needed and potential provider |
|---|---:|---:|---:|---|
| [Mechanical connections](../../twins/reference-917-engine/mechanical-connections-f8.json) | 18 | 119 | 143 | A metrology contributor can supply frames, axes, registers, clearances and gear geometry. Component suppliers can document preload, friction, inertia, stiffness, damping and load limits. |
| [Sealing interfaces](../../twins/reference-917-engine/sealing-interfaces-f8.json) | 29 | 194 | 238 | A metrology contributor can supply face, shaft and fitting dimensions, finish and runout. Seal suppliers can document material, compression, installation loads, operating limits and leakage limits. |
| [Ducts](../../twins/reference-917-engine/ducts-f8.json) | 21 | 106 | 190 | A contributor with measured passages can supply internal geometry and roughness. A matching engine or bench data provider can supply fluid properties, pump, injector and fan maps, losses, flow and thermal boundaries. |
| [External interfaces](../../twins/reference-917-engine/external-interfaces-f8.json) | 6 | 6 | 36 | The bench owner can supply reference frames, geometry, connected systems, boundary types, pressure, temperature or flow, operating transients and review records. |
| **Total** | **74** | **425** | **607** | |

The preflight flags ten of the 21 duct groups as coverage gaps. Nine are
absent from F4 and one lacks internal shroud and distribution geometry.
Two other F4 visual routes still lack hose routing or an internal gallery.

## Evidence still required

- **Scan and segmentation.** The licensor must identify the asset revision and
  grant reuse rights under [#462](scan-licence-correspondence-20261107.md).
  [F18](../../twins/reference-917-engine/boundary-review-execution-evidence-f18.json)
  leaves all 944 boundaries awaiting human review, with 19 candidates, 925
  unclassified and zero confirmed interfaces. Component identity remains open.
- **Datums.** [F27](../../twins/reference-917-engine/physical-metrology-campaign-f27.template.json)
  is blank. An [external contributor](../decisions/0019-accept-contributed-measurements.md)
  must identify the exact variant and anonymous specimen and document calibrated
  scale, datums, axes, mating faces, repeats and uncertainty for independent review.
- **Oil priming.** The [F5 and F6 records](../../twins/reference-917-engine/README.md#starter-dynamometer-link-and-oil-priming-f5)
  still lack oil grade, viscosity versus temperature, seven pump curves, flows,
  pressure losses, relief valve data, bearing clearances and sensor thresholds.

F8 supports connectivity and measurement planning only. Physics, pressure
boundaries, fitment, engine start and manufacturing remain blocked.
