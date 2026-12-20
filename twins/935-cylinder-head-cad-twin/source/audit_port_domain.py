"""Upstream audit for the port CFD row: is there an admissible fluid domain?

The repository rule is to establish that an input is admissible before any
solver consumes it. A steady port-flow calculation needs a closed duct from
the flange face to the chamber, with the valve, its seat and its guide in
place, and walls that are traceable to acquired data. This audit reads what
the twin holds for each port and states the verdict; it runs no solver.

Gates (declared before reading the numbers):
  1. the port's sections are closed curves along the whole centreline;
  2. at least WALL_OBSERVED_MIN of the wall points lie on acquired facets;
  3. the valve, seat and guide are modelled (hypothesis H05 retired or built).

Usage: audit_port_domain.py PARAMS_DIR HYPOTHESES.json OUT.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

WALL_OBSERVED_MIN = 0.95
FAILING_MEANS = {
    "closed_sections_along_whole_centreline": "the open sections",
    "wall_observed_share_at_least_min": "the unobserved walls",
    "valve_seat_guide_modelled": "the missing valve",
}


def wall_share(observed):
    """Keep the full fraction for gate 2. Rounding to three places can promote a share below 95%."""
    return float(observed.mean())


def audit(fit, hypotheses):
    h05, = (i for i in hypotheses["items"] if i["id"] == "H05-valve-seats-guides")
    valve_modelled = h05["status"] in (
        "modelled_from_specification", "modelled_from_published_values_and_declared_assumptions", "retired"
    )
    step = fit["method"]["station_step_mm"]
    ports = []
    for p in fit["ports"]:
        # fit_ports also records lofted cavities that never reach a flange.
        if "cavity" in p and p["cavity"]["port"] is False:
            continue
        # fit_ports can truncate the loft at a recentering jump even when every section is closed.
        length = (p["stations"] - 1) * step
        closed_all = (p["closed_stations"] == p["stations"] and p["loft_length_mm"] == round(length, 1)
                      and ("loft_station_range" not in p or p["loft_station_range"] == [0, p["stations"]]))
        share = p["wall_points_observed_share"]
        gates = {
            "closed_sections_along_whole_centreline": closed_all,
            "wall_observed_share_at_least_min": type(share) in (int, float) and WALL_OBSERVED_MIN <= share <= 1,
            "valve_seat_guide_modelled": valve_modelled,
        }
        ports.append({
            "name": p["name"],
            "centreline_length_mm": round(length, 1),
            "stations": p["stations"],
            "closed_stations": p["closed_stations"],
            "lofted_length_mm": p["loft_length_mm"],
            "lofted_share_of_centreline": round(p["loft_length_mm"] / length, 3),
            "wall_points_observed_share_on_loft": share,
            "gates": gates,
            "admissible": all(gates.values()),
        })
    if not ports:
        raise ValueError("no fitted port to audit")
    failing = [g for g in ports[0]["gates"] if any(not p["gates"][g] for p in ports)]
    return {
        "schema": "935-cad-twin-port-cfd-audit/1",
        "wall_observed_min": WALL_OBSERVED_MIN,
        "hypothesis_h05_status": h05["status"],
        "ports": ports,
        "verdict": "admissible" if all(p["admissible"] for p in ports) else "not_admissible",
        # The wording follows the gates; the gates themselves are the three above, unchanged.
        "consequence": ("a solver may run on this domain, under the hypotheses it carries" if not failing else
                        "no port-flow solver run: a flow number on this domain would record "
                        + " and ".join(FAILING_MEANS[g] for g in failing) + ", not the port"),
        "retire_with": "registered sections of the port bend and valve pocket (CT, moulds or borescope, H04) "
                       "and the valve, seat and guide geometry (H05)",
    }


def main(params, hypotheses, out):
    fit = json.loads((Path(params) / "port-fit.json").read_text())
    res = audit(fit, json.loads(Path(hypotheses).read_text()))
    Path(out).write_text(json.dumps(res, indent=2) + "\n")
    for p in res["ports"]:
        print(p["name"], "admissible" if p["admissible"] else "not admissible", p["gates"])
    print("verdict:", res["verdict"])


if __name__ == "__main__":
    main(*sys.argv[1:4])
