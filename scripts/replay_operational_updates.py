"""Replay the synthetic fan state policy into a new receipt. No live or measured input."""

import argparse
import hashlib
import json
from pathlib import Path

from scripts import replay_operational_twin as replay
from scripts import validate_operational_twin as contract


def _transitions(frames):
    state = checkpoint = window = None
    quarantined = False
    for i, frame in enumerate(frames):
        if window != frame["steady_window"]:
            window = frame["steady_window"]
            checkpoint = state

        reasons = set()
        discrepant = False
        for name, output in frame["outputs"].items():
            verdict = output["verdict"]
            if verdict != "consistent":
                reasons.update(output["reasons"] or [f"{name}:{verdict}"])
            if verdict == "discrepant":
                discrepant = True

        if quarantined:
            action = "quarantine"
        elif discrepant:
            # A residual alone cannot distinguish model drift from a sensor bias.
            action, state, quarantined = "rollback", checkpoint, True
        elif reasons or window is None:
            action = "hold"
        else:
            action, state = "advance", i
        yield {"t_s": frame["t_s"], "action": action, "state_frame": state, "reasons": sorted(reasons)}


def replay_updates():
    run = contract.load_json(replay.DEFAULT_RUN)
    # Bind this experiment to one synthetic run, including its five input hashes.
    if contract.canonical_sha256(run) != "9aaa9b09dbcaaf6a4c7e7e64f4ab26af472c9dd35677360b363c5f640d383778":
        raise replay.ReplayRejected("RUN_MISMATCH", "Only RUN-993T-FAN-SYN-0001 is eligible")
    report = replay.replay(run)
    digest = hashlib.sha256(replay.render(report).encode()).hexdigest()
    if digest != replay.file_sha256(run["report"]):
        raise replay.ReplayRejected("REPLAY_MISMATCH", "The committed replay no longer reproduces")

    return {
        "policy": "993-fan-synthetic-v1",
        "policy_sha256": replay.file_sha256("scripts/replay_operational_updates.py"),
        "run_id": run["run_id"],
        "data_class": report["data_class"],
        "replay_sha256": digest,
        "parameter_updates": False,
        "physical_correlation": "blocked",
        "events": list(_transitions(report["frames"])),
    }


def write_receipt(path: Path):
    receipt = replay_updates()
    with path.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    try:
        write_receipt(parser.parse_args().output)
    except (OSError, replay.ReplayRejected) as error:
        parser.error(str(error))
