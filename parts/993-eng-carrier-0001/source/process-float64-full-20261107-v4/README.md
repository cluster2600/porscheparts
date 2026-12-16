# 993 Turbo engine carrier — full slicing replay v4

**Use v4 to reproduce all 1,034 part layers** on the recorded macOS arm64 /
CPython 3.11.18 runtime with the original private inputs. The
[completed replay](../../../../docs/reports/carrier-current-am-full-20261107.md#complete-public-recipe-replay-passed)
matched all 3,102 compressed NPZ files and 13,442 arrays byte for byte.
The [replay receipt](../../../../docs/reports/carrier-current-am-full-20261107/public-replay.json)
identifies the exact recipe. Support structures and machine instructions are
separate from these part layers.

The earlier [preparation record](validation.json) covers the layer-517 check
and the three rejected versions. Its pending status predates the full replay.
To check the published sources without private data, run this from the repository root.

```sh
python3 -m unittest discover -s tests -p 'test_carrier_float64_calendar.py'
```

The existing one-layer bundle and native slicing sources remain unchanged.
The three storage/continuation modules are byte-identical copies of the qualified
local modules. `full_driver.py` retains the original scientific worker-loop AST;
the source manifest records that comparison and the original contract identity.
The explicit import/pose adapter executes the unchanged, source-pinned setup
statements of the public layer worker, stopping before its layer-517 assignment.
It releases parent topology caches before starting the single slicing worker.

## Inputs and command

Use the six-path private input manifest and recorded interpreter described by
the [one-layer recipe](../process-float64-20261107/README.md). Keep the filled
`work/carrier-float64-layer-input.json`, runtime file, source mesh and reference
arrays outside Git. No STL conversion occurs.

```sh
python3 scripts/run_part_workflow_v3.py run \
  manufacturing/workflows/993-carrier-float64-full-v4.json \
  --runtime work/carrier-float64-layer-runtime.json \
  --output /absolute/private/output/current-full-replay-001
```

The output parent must exist; a fresh full replay requires at least 12 GiB free.
The unchanged v3 runner executes bounded controls first, then the full recipe.
The full calculation has a 7,200-second deadline, 8 GiB aggregate numerical-group
RSS limit, 4 GiB scientific-output cap and 8 GiB storage reserve. One initialized
worker handles one golden layer-517 replay followed by all 1,034 fixed calendar
indices, including empty planes. It has at most two pending layers and one BLAS
thread. There is no automatic retry, new runtime installation or paid action.

## Acceptance and continuation

Preparation includes the original synthetic storage/serialization and 17 refusal
cases, exact-rational arithmetic/section fixtures, the complete current surface's
outward geometry bounds, and an actual current layer-517 worker replay with
array and complete NPZ byte parity. It also sends an actual outer-stage SIGTERM
to the new guard while its separate worker group contains a TERM-resistant
worker and descendant. Exact group cleanup must complete while an unrelated
sentinel remains alive. The finite outer recipe timeout leaves time for cleanup.

After a fresh run, check the files recorded by the runner.

```sh
python3 scripts/run_part_workflow_v3.py verify /absolute/private/output/current-full-replay-001
```

The command checks the recorded hashes even for a partial run. Confirm that
the workflow and both stages report `executed`. In `full/scientific/full-result.json`,
look for `all_1034_current_part_layers_and_outward_volume_bound_passed` and
`layers_complete` equal to 1,034. The [published comparison](../../../../docs/reports/carrier-current-am-full-20261107.md#complete-public-recipe-replay-passed)
also checked the arrays against the original run independently.

Check the prior attempt's `terminal.json` before resuming. The
[continuation check](continuation.py) accepts only `finite_resource_or_observer_guard`,
`worker_return_nonzero` or `complete` with an intact, incomplete prefix and
verified process cleanup. If the supervisor recorded `supervisor_interrupted`
after Ctrl-C or SIGTERM, start a fresh run in a new directory.

An eligible prefix can only continue under its original contract, private
output root, source identities and four explicit prior marker/terminal identities.
The generic v3 runner always starts a fresh workflow output. Continuation uses
this bundle's `run_full.py` directly with the same original input, controls and
output arguments, a new three-digit `--attempt`, and all of `--resume-marker`,
`--resume-sha256`, `--prior-terminal`, `--prior-terminal-sha256`. Partial leftover
files, relocated prefixes, changed controls or completed outputs refuse.

## Explicit portability boundary

The recorded profile still binds 2,454 absolute source/native-file identities,
the exact interpreter, operating-system image profile and original package tree.
The spawned-worker path additionally binds the exact 51,872-byte CPython
`_posixshmem` extension already observed in the qualified nine-layer run.
Unexpected image paths and wrong extension hashes are explicit refusal controls.
Supplying paths does not qualify runtime relocation, fresh wheel resolution or
Linux. The existing installer and version lock are separate; no new runtime or
platform is qualified by this package. Supports, contacts and a machine-specific
job remain separate stages.
