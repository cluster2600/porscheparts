# Native G04 synthetic probe, 20 December 2026

For [#397](https://github.com/cluster2600/porscheparts/issues/397), the pinned
OpenCFD v2406 binaries ran on the Mac in a local linux/arm64 container.
All eleven runtime pins matched on launch. The [display and closure plan](PLAN.md)
was committed in `a3575ed4` before execution and the [binary addendum](ROUNDTRIP.md)
in `4a348d6a` before conversion. The original November revision is unchanged.

**G04 remains investigated.** The native execution gap is narrower. The tests
observed scalar conversion bits and mesh diagnostics. They did not record
the intermediate geometry operations or establish a compiler configuration.
The original probe lacked Python 3 for the optional cosine observation.
The [threshold amendment](../fp-chain-20261118/contract-amendment-20261118.json)
still applies. No sensitivity certificate or admissible turbo input exists.
Keep all 153 boxes and both undecided determinants. G03 and G05 remain closed.

## Results

- `foamDictionary` printed 28 matching values at six significant digits.
  It rejected the above-VGREAT and 128-digit entries with exit 1.
- `foamFormatConvert` then exposed the exact bits on the same readable
  controls. Four fields each held eight entries, including four repeat
  controls. All 32 first reads, 32 precision-16 writes and 32 second reads
  matched the [frozen receipt](../fp-chain-20261118/conversion-receipt.json).
  The double-rounding witness read as `0x3ff0000000000000`, wrote `1` and
  reread identically. Direct binary64 rounding would land one bit higher.
- `checkMesh -constant` returned zero, expected topology, `Mesh OK.` and
  `End` for each of RC1–RC4 and RB. The largest cell openness was
  8.272e-17, below 1e-6. A separate read of the private logs confirmed
  all 96 entries, the two refusals and all five closure decisions.
- [Observations](observations.json) contain the displayed values, binary
  results, mesh counts and openness. The inputs hash covers the combined
  fixture set, including the scalar list added after the display check.
  The printed diagnostics cannot certify bitwise geometry or a physical part.

## Attempt history

The initial mesh fixtures lacked the required `divSchemes` dictionary.
All five commands exited 1 despite wrapper exit 0. Only `fvSchemes`
changed for the second attempt. The wrapper now propagates unexpected
exits. The first conversion staged two records whose `x_bits` key existed
with a null value. The utility refused the above-VGREAT token in the fourth
field. The corrected generator requires 28 non-null entries and repeats
the first four. Neither failure changed a witness or tolerance.

| Attempt | Outcome | SHA-256 of private log |
|---|---|---|
| Display and mesh 1 | Five setup failures | `9a0f680e87e4049916400e9f60ed67fceabd5d865615cc4ee11365e241540456` |
| Display and mesh 2 | All controls matched, exit 0 | `c551efd2d069f8106ea6a2f99ab774dabb964bcb4cc5dbf6b23beabe97fab834` |
| Conversion 1 | Invalid field staging, exit 1 | `439f1558fff81a9ffb55299dc18a07503ba40298bd55bb49eb7e3b7d2784558a` |
| Conversion 2 | All three stages matched, exit 0 | `4e5366da8ebb9113482752020690c8d992c6b667a7a128e57551b9dda22606ac` |

## Single cosine observation, 29 December 2026

The [addendum](COSINE.md) was committed in `c5e06936` before
the single offline call. The eleven existing files and the bundled Perl
interpreter matched their hashes. The container exited zero. The
[observed result](cosine.json) for `0x3ff38c35418a5bf6` was
`0x3fd5e3a8748a0bf7`, exactly the nearest binary64 neighbour from
the conversion receipt. Both [static calculations](https://github.com/cluster2600/porscheparts/issues/397)
predicted the same bits. The offline test reconstructs the complete
console output from the ordered checks and the two bit strings.

This confirms one result through Perl. OpenFOAM did not run in this
observation. Its actual runtime binding, settings, intermediate geometry
values and sensitivity remain unverified. G04 stays under investigation.

## Recheck

From the repository root the following commands verify the published data
and regenerate synthetic inputs in a temporary directory without Docker.

```sh
python3 -IB twins/bionic-turbo-f1/native-probe-20261220/check.py
python3 -m unittest tests.test_bionic_turbo_native_probe
```

For a separately authorised reproduction, use a fresh private checkout on
arm64 with the exact cached image. Run the prerequisite checks first.
Keep the logs private. The scripts mount only `work/synthetic` and have no
network. They run no solver or mesher. New logs have different timestamps
and machine identifiers, so their hashes will differ.

```sh
probe=twins/bionic-turbo-f1/native-probe-20261220
python3 -IB twins/bionic-turbo-f1/fp-chain-20261118/fpchain.py check
mkdir -m 700 work
python3 -IB "$probe/prepare.py" work/synthetic
bash "$probe/run.sh" > work/mesh.log 2>&1
bash "$probe/roundtrip.sh" > work/conversion.log 2>&1
python3 -IB "$probe/check.py" work/mesh.log work/conversion.log
```
