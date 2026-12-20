# Offline native observations for G04

The owner authorised an offline synthetic probe for [#397](https://github.com/cluster2600/porscheparts/issues/397)
on 20 December 2026. Commit this method before executing the image. Start at
`8d0150dc51f242e8f71b95e796f582fe3a5d6577` in an isolated checkout.
The [original contract](../fp-chain-20261118/conversion-contract.json),
[amendment](../fp-chain-20261118/contract-amendment-20261118.json) and
[expected results](../fp-chain-20261118/conversion-receipt.json) stay frozen.

## Before running

Verify G01/G02 with the existing prerequisite checker. Inspect local processes,
containers, prior receipts and capacity. Require the exact locally cached
linux/arm64 image and [runtime hashes](../fp-chain-20261118/runtime-readback-20261118.json).
At launch check the five pinned executables, libOpenFOAM, the control
dictionary and four runtime libraries against this receipt. Refuse any mismatch.
Use one unprivileged, read-only container per attempt with no network or
pulls, one CPU, 1 GiB RAM, at most 128 processes, 128 MiB temporary storage
and a 120-second wall limit. Expose only the synthetic fixture directory
read-only. Keep raw logs and inputs private. Preserve the exit status and
hashes of each attempt including failures. Allow a fresh attempt only to fix
setup or parsing errors, with the original criteria and fixtures unchanged.

## Observations and acceptance

1. Reuse the 17 frozen rational witnesses at their S1 text and 13 literal
   witnesses, including the 128-digit refusal. Use the image's
   `foamDictionary` on isolated entries without expansion. Require explicit
   errors for the length and range refusals. Compare readable scalar output
   with the expected S2 values at the utility's observed display precision.
   Retain sign, refusal and representation differences. Rounded display
   text cannot prove exact bits or distinguish every parser branch.
2. Construct only RC1–RC4 and RB from the fixed rational maps, face order
   and owner/neighbour lists. Use the independent reader at the S1 boundary.
   Refuse a discrepancy with the recorded S2 point bits or block hash.
   Use separate ASCII polyMesh cases, one uncoupled boundary patch each,
   `writePrecision 16`. Run the pinned `checkMesh -constant` once per case.
   Require exit zero, completed output with `Mesh OK.`, exact point, face,
   internal-face and cell counts, and boundary and cell openness below
   the fixed 1e-6 limit. Preserve every refusal. No inference of bitwise
   equality from a closure verdict. The isolated guard faces form no cell.
3. If the image supplies Python 3, observe its native libm cosine at the
   one frozen binary64 threshold argument. Record the argument and result
   bits. A library observation alone cannot certify the compiler path,
   error bound or native criterion. Otherwise leave the observation missing.

These are software observations only. No mesher, solver, physical geometry,
case 084, PR229 dictionary, PR238–256 traversal, new candidate or automation.
Keep all 153 boxes, endpoints and both undecided determinants. Leave G03,
G04 and dependent gates closed. Preserve every prior receipt and make no
commercial, geometry or physical claim.
