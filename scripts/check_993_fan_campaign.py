"""Check the private 993 Turbo fan session split before opening raw holdouts (#512)."""
import argparse
from pathlib import Path

from scripts import validate_operational_twin as contract
from scripts.replay_operational_twin import utc


def check(plan, digest, acquisition_log, bundles):
    """Check metadata only. The reviewer holds the preregistered plan digest."""
    if contract.canonical_sha256(plan) != digest:
        raise ValueError("campaign plan digest changed")
    roles = ("calibration", "validation", "update_review")
    bindings = ("slice_contract", "calibration_register")
    if set(plan) != {*roles, *(kind + "_sha256" for kind in bindings)}:
        raise ValueError("incomplete campaign plan")
    pending = set()
    for role in roles:
        if not isinstance(plan[role], list) or not plan[role]:
            raise ValueError("missing campaign group")
        for name in plan[role]:
            # The schema's $ anchor can match before a final newline in an ID or digest.
            if not isinstance(name, str) or name != name.strip() or name in pending:
                raise ValueError("invalid or duplicate planned session")
            pending.add(name)

    if not isinstance(acquisition_log, dict) or set(acquisition_log) != pending:
        raise ValueError("acquisition log differs from planned sessions")
    placeholder = contract.load_json(contract.BUNDLE["slice_contract"])["specimen"]["specimen_id"]
    intervals, hashes = [], set()
    for bundle in bundles:
        if set(bundle) != set(contract.BUNDLE):
            raise ValueError("expected one complete session bundle")
        for kind in bindings:
            if contract.canonical_sha256(bundle[kind]) != plan[kind + "_sha256"]:
                raise ValueError("session differs from frozen " + kind)
        if contract.validate_documents(bundle):
            raise ValueError("invalid observation contract or session metadata")
        obs = bundle["observation_set"]
        specimen = bundle["slice_contract"]["specimen"]
        specimen_id = specimen["specimen_id"]
        if (specimen["identity_class"] != "anonymous_physical_specimen"
                or specimen_id != specimen_id.strip() or specimen_id == placeholder
                or obs["provenance"]["data_class"] != "measured" or obs["provenance"]["generator"] is not None):
            raise ValueError("expected a physical specimen and measured observations")
        if obs["observation_set_id"] not in pending:
            raise ValueError("unexpected or repeated session")
        if acquisition_log[obs["observation_set_id"]] != contract.canonical_sha256(obs):
            raise ValueError("session differs from the acquisition log")
        pending.remove(obs["observation_set_id"])
        start = utc(obs["timebase"]["epoch_utc"])
        duration = obs["operating_case"]["duration_s"]
        intervals.append((start, duration))
        instruments = {i["instrument_id"]: i for i in bundle["calibration_register"]["instruments"]}
        for channel in obs["channels"]:
            instrument = instruments[channel["instrument_id"]]
            if (utc(instrument["valid_from_utc"]) > start
                    or (utc(instrument["valid_until_utc"]) - start).total_seconds() < duration):
                raise ValueError("certificate does not cover the session")
            ref = channel["samples_ref"]
            if not ref["count"] or len(ref["sha256"]) != 64 or ref["sha256"] in hashes:
                raise ValueError("empty, invalid or reused channel data")
            hashes.add(ref["sha256"])
    if pending:
        raise ValueError("missing planned session")
    intervals.sort()
    for (start, duration), (following, _) in zip(intervals, intervals[1:]):
        # The offline replay accepts samples at both endpoints.
        if (following - start).total_seconds() <= duration:
            raise ValueError("overlapping session intervals")
    return len(intervals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("digest")
    parser.add_argument("acquisition_log", type=Path)
    parser.add_argument("bundles", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        count = check(contract.load_json(args.plan), args.digest, contract.load_json(args.acquisition_log),
                      map(contract.load_json, args.bundles))
    except (ValueError, TypeError, KeyError, OSError, OverflowError):
        parser.exit(1, "Blocked. Check the frozen plan and each private session bundle.\n")
    print(f"Checked {count} session headers. Physical admission remains blocked.")


if __name__ == "__main__":
    main()
