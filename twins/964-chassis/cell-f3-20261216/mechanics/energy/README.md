# Where does the lower cell store strain energy?

[Watch the 15-second comparison](../../media/lower-cell.mp4) · [Panel energies and hashes](result.json)

At the same prescribed twist, blocking axial movement at the grips
reduces the tunnel's share of total strain energy from **28.57% to 1.94%**
without a divider. The tunnel still rotates with the walls. Its rotation
alone cannot establish its contribution to the response.

| Sill grips | Edge bands | Divider | Total (N·mm) | Sills | Floor | Tunnel | Walls |
|---|---|---|---:|---:|---:|---:|---:|
| Free | Uniform | No | 423.70 | 68.30% | 2.13% | 28.57% | 1.01% |
| Free | Uniform | Yes | 484.91 | 59.68% | 10.86% | 27.10% | 2.36% |
| Locked | Uniform | No | 2991.93 | 72.94% | 19.66% | 1.94% | 5.47% |
| Locked | Uniform | Yes | 2993.91 | 72.84% | 19.80% | 1.93% | 5.43% |
| Free | Soft lid | No | 295.16 | 98.03% | 0.08% | 1.84% | 0.04% |
| Free | Soft lid | Yes | 405.14 | 71.43% | 10.24% | 16.60% | 1.73% |
| Free | Soft divider | Yes | 433.34 | 66.78% | 2.95% | 29.04% | 1.24% |
| Free | Both soft | Yes | 311.95 | 92.76% | 0.39% | 6.52% | 0.33% |

All rows use the 30 mm grid, flexible walls, ported rear bulkhead and
C2 shifter opening. Each soft band uses 1% of the uniform modulus.
The floor includes the whole bottom of the tunnel. The tunnel column
includes the webs, lid and optional divider. The classification affects
the shares. Each percentage uses its own row total, which also changes
with the grips. Compare absolute values in the JSON before interpreting
differences. The film shows axial displacement at full load on a common
±0.35 mm scale and magnifies static displacements up to 150 times.
Playback speed has no physical meaning.

## What was checked

The [replay](energy.py) adds element sets and ELSE requests to eight
[uniform](../lower_cell/README.md) and eight [edge sensitivity](../coupled/README.md)
runs at 30 and 38 mm. These are repeated solves with the same loads,
materials and connectivity. The original input digest must match first.
All panel sums recover the total within 1.5 × 10⁻⁷ relative error. All
torques and total energies reproduce their references within 10⁻⁶.
The largest change in a group's share between the two grids is 0.417
percentage points or less. The [tests](../../../../../tests/test_964_f3_energy.py)
regenerate all 16 decks and recompute the fractions.

The energy distribution is sensitive to the support assumptions. These
percentages do not measure torque fractions, joint strength or vehicle
stiffness. The next physical comparison needs measured grip movement,
rotation at the tunnel and sills, and relative displacement at the lid.

Use the [pinned local image](../finite/README.md#reproduction) and
a fresh raw directory. Replay uses the existing files offline.

```sh
E=twins/964-chassis/cell-f3-20261216/mechanics/energy
R=work/964-f3-replay/energy
mkdir -p "$(dirname "$R")"
python3 -I -B "$E/energy.py" "$R" > "$R.json"
python3 -I -B "$E/energy.py" "$R" --replay | cmp - "$R.json"
python3 -I -B -m unittest discover -s tests -p test_964_f3_energy.py
```
