# G04 single cosine observation, 29 December 2026

The owner authorised one offline observation for [#397](https://github.com/cluster2600/porscheparts/issues/397).
The [earlier probe](PLAN.md) found no Python 3 in the image. Use only
the bundled Perl interpreter and the same binary64 input. Start from
`882e7a73c0a8ee7b327a5139c62364ae13d9505f` and commit this addendum before execution.

## Limits and pins

Verify G01 and G02, both [conversion readers](../fp-chain-20261118/README.md)
and the [existing synthetic controls](check.py). Inspect prior outputs,
processes, containers and available capacity. Use the cached linux/arm64
image `opencfd/openfoam-run@sha256:1db0df068a490178efda0e30831a34f8ebdfa9ba06c7413f4063a46dc0887532`.
Require its exact ID. In one unprivileged read-only container verify
the eleven [runtime files](../fp-chain-20261118/runtime-readback-20261118.json)
from the [fixture generator](prepare.py) and `/usr/bin/perl` with SHA-256
`aa34a37cc178dbe9251789895f9c56b3df58cb2acb0e1231c94579f04c95f62f` from the
hash-checked archive. Stop before calculation on any mismatch.

Disable pulls, networking, host mounts, privilege escalation and all
capabilities. Use UID and GID 65534, one CPU, 1 GiB memory without swap,
128 processes, a 128 MiB temporary directory and a 120 s timeout. Supply
only the digest list and command on stdin. No installation, mesher, solver,
geometry, parameter selection or repeated attempt.

## Method and acceptance

Check the argument against the [frozen conversion receipt](../fp-chain-20261118/conversion-receipt.json).
Run this once with `/usr/bin/perl -we`. Use big-endian binary64 bytes in
both directions to avoid decimal conversion.

```perl
my $hex = "3ff38c35418a5bf6";
my $x = unpack("d>", pack("H*", $hex));
my $read = unpack("H*", pack("d>", $x));
die "input mismatch\n" unless $read eq $hex;
my $y = cos($x);
printf "COS 0x%s 0x%s\n", $read, unpack("H*", pack("d>", $y));
```

Require exit zero, twelve successful digest checks in order and only
one result line. Independently reconstruct the argument by rounding
70 × binary64 π and then dividing by 180. Compare both returned bit
strings exactly. The [two static readers](https://github.com/cluster2600/porscheparts/issues/397)
predict `0x3fd5e3a8748a0bf7`, the nearest neighbour in the receipt.
Retain the raw log privately and publish the digest, exit status and
finding even if rejected. Stop after this observation.

This checks one interpreter call. It cannot establish the OpenFOAM runtime
binding, compiler flags, mesh arithmetic, a general library error bound
or a native turbo input. Keep G04 under investigation, all 153 boxes and
both undecided determinants. The [threshold amendment](../fp-chain-20261118/contract-amendment-20261118.json)
still applies.
