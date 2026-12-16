# Matched upper sill inserts

**Sequence constraint.** Each full insert intersects its installed roof member
by about 263,645 mm³. This pair requires an earlier assembly stage than the
[small shoulder tool](tool_patch.json). The [C2 study](../../../../parts/964-central-cell-f3/derived/cell.step)
supplies the sills and floor. Only the platen from the [trial tools](../cad/tools.step)
is present. Neither the shoulder tool nor the other three trial blocks take
part. No bulkheads, roof, fixtures or surrounding tooling are assumed.

[sill_pair.py](sill_pair.py) subtracts each sill from its own copy shifted
40 mm upwards. This gives an insert of constant **vertical** depth. It follows
the complete door-entry profile from X = 350 to 1,910 mm over the full 155 mm
width. The [reopened pair](../cad/sill-pair.step) and [checks](sill_pair.json) match all five plane and four
R54 cylindrical contact faces on each side, including the two ramps. Each insert
has 320,570.216 mm² of common surface and zero calculated common volume with its
sill. A 0.25 mm downward shift produces 60,450 mm³ of interference per side.

## Continuous release

Translate both parts simultaneously by 200 mm outwards and 40 mm up in one
straight motion. At pull fraction f the lower surface rises by 40 f mm with
no change in X. Each sill is an extrusion of a single-valued Z(X) profile,
so this opens a vertical gap wherever the footprints overlap. After f = 0.775
there is no remaining transverse overlap.

The swept-volume check extends the insert's cross-section outwards by 200 mm
and doubles its vertical depth. This conservative solid includes the complete
path. Only its own sill touches each enclosure. The two enclosures stay
1,264 mm apart. Each insert ends at least 45.48 mm from the fixed assembly.

These ideal rigid solids have zero process compensation. The exercise covers
the upper profiles only. Tool support, adjacent splits, draft allowances,
bagging, cure, distortion and loads remain open. This is a geometric sequence
study with no manufacturing release.

## Replay

Run from the repository root with build123d 0.11.1 and a fresh output path.
The [standard-library tests](../../../../tests/test_964_f3_sill_pair.py)
check retained hashes, recompute all contact areas from tangent lengths
and verify the interference controls and separation.

```sh
python3 twins/964-chassis/cell-f3-20261216/mechanics/sill_pair.py work/sill-pair.step
python3 -m unittest discover -s tests -p test_964_f3_sill_pair.py
```
