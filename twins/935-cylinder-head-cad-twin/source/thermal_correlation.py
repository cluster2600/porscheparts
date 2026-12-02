#!/usr/bin/env python3
"""Correlation of the heat-path assembly with a published operating point (#702).

The rule is ``params/thermal-correlation-contract.json``, committed before the
first solve. No 911-family head temperature at a stated operating point could
be opened, so the contract takes NACA's predicted rear-spark-plug-gasket
temperatures of an R-1830-94 aircraft engine (MR E5G09, Table I) as those of
this head (hypothesis H20). This script:

* solves the reference configuration of the heat-path screen again (the gate);
* fits one common factor on the three calibrated gas-side coefficients so that
  the head alloy on the hotter plug seat reaches the calibration row's
  temperature, with the cooling air at that row's temperature;
* carries the factor to the held-out rows as power to the 0.64 and compares;
* solves the alloy span at the calibration row and the hotter held-out row;
* repeats the fit at the two ends of the published air-coefficient bound.

It drives ``assembly_heat_paths.py`` unchanged and keeps every result beside
its deck as soon as it is solved, so an interrupted run resumes. Solves run
one at a time, one solver thread each, as the contract's solver line says.

    thermal_correlation.py run WORK_DIR PARAMS_DIR SUMMARY.json [HEAVY_LOCK]
        (cadsim image) WORK_DIR holds prepared.npz and prepared.json of the heat-path base mesh

    thermal_correlation.py record SUMMARY.json PARAMS_DIR OUT.json
        (any Python) the committed record, with the verdict worked out from the contract

Nothing here is a measurement, an engine temperature or a material qualification.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import shutil
import signal
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SCHEMA = "935-cad-twin-thermal-correlation/1"
CONTRACT = "thermal-correlation-contract.json"
GAS = ("chamber_gas", "hot_port", "barrel_gas")
CAPTURED = {}


def f_to_c(value_f: float) -> float:
    return (value_f - 32.0) / 1.8


def transfer_factor(contract: dict, row: dict, calibration: dict) -> float:
    """Gas-side factor of a held-out row relative to the calibration row: power ratio to the contract's exponent."""

    exponent = 0.64
    assert "0.64" in contract["transfer_to_holdouts"]["gas_side"]
    return (row["condition"]["brake_horsepower_nominal"] / calibration["condition"]["brake_horsepower_nominal"]) ** exponent


def secant_next(history: list, target: float, low: float, high: float) -> float | None:
    """The contract's fit: 1.0, then 0.6, then the secant through the last two (f, T) pairs, clipped to the range.

    None when the secant is undefined (two equal temperatures): the fit cannot go on."""

    if not history:
        return 1.0
    if len(history) == 1:
        return 0.6
    (f0, t0), (f1, t1) = history[-2:]
    if t1 == t0:
        return None
    return min(max(f1 + (target - t1) * (f1 - f0) / (t1 - t0), low), high)


def verdict(contract: dict, fit_ok: bool, residual_a: float | None, residual_b: float | None) -> str:
    tol = contract["tolerance"]["holdout_C"]
    a = fit_ok and residual_a is not None and abs(residual_a) <= tol
    b = fit_ok and residual_b is not None and abs(residual_b) <= tol
    if a and b:
        return "correlated"
    if a:
        return "partly_correlated"
    return "failed"


# ---------------------------------------------------------------- solving (cadsim image)

def _capture_temperatures():
    import sim_thermal

    if getattr(sim_thermal, "_correlation_capture", False):
        return
    original = sim_thermal.read_frd_temperatures

    def capture(path):
        temps = original(path)
        CAPTURED["temps"] = temps
        return temps

    sim_thermal.read_frd_temperatures = capture
    sim_thermal._correlation_capture = True


def plug_seat_faces(ahp, D) -> dict:
    """Interface faces of the plug joint on the 'seat' segment of each plug: slave (plug) and master (alloy) nodes, area."""

    import numpy as np

    d = D["d"]
    sel = np.flatnonzero(d["joint"] == ahp.JOINTS.index("plug"))
    centre = D["xyz"][D["s_nodes"][sel]].mean(axis=1)
    names = list(D["comps"]["plugs"])
    profiles = ahp.profiles(D["comps"], D["g"])["plug"]
    best = np.full(len(sel), np.inf)
    owner = np.full(len(sel), -1)
    segment = np.empty(len(sel), dtype=object)
    for i, solid in enumerate(profiles):
        seg, _, dist = ahp.nearest_segment(centre, [solid])
        closer = dist < best
        best[closer], owner[closer], segment[closer] = dist[closer], i, seg[closer]
    out = {}
    for i, name in enumerate(names):
        mine = (owner == i) & (segment == "seat")
        faces = sel[mine]
        out[name] = {"faces": faces, "area": D["s_area"][faces], "alloy_nodes": D["m_nodes"][faces],
                     "plug_nodes": D["s_nodes"][faces]}
    return out


def configure(ahp, D, contract, air_sink=None, air_h=None, factor=1.0) -> dict:
    """The contract's variant with its calibrated gas-side coefficients times ``factor``, and the air of a row."""

    model = contract["model"]
    config = ahp.resolve(D["base"], D["case"], model["variant"].split(",")[0])
    for name in GAS:
        config["films"][name]["coefficient_W_per_m2K"] = model["calibrated_coefficients_W_per_m2K"][name] * factor
        assert config["films"][name]["sink_temperature_C"] == model["sink_temperatures_C"][name], name
    fin = D["case"]["barrel"]["fin_factor"]["value"]
    if air_sink is not None:
        config["films"]["air"]["sink_temperature_C"] = air_sink
        config["films"]["barrel_fins"]["sink_temperature_C"] = air_sink
    if air_h is not None:
        config["films"]["air"]["coefficient_W_per_m2K"] = air_h
        config["films"]["barrel_fins"]["coefficient_W_per_m2K"] = air_h * fin
    return config


def solve_one(ahp, D, seats, label, k, config) -> dict:
    import numpy as np

    folder = D["work"] / "jobs" / label
    if folder.exists():
        shutil.rmtree(folder)                       # a solve that never reached the summary
    CAPTURED.clear()
    result = ahp.run((label, k, config, False))
    temps = CAPTURED.pop("temps")
    plug = {}
    for name, s in seats.items():
        w = s["area"] / s["area"].sum()
        plug[name] = {"seat_area_mm2": round(float(s["area"].sum()), 1),
                      "alloy_C": round(float(w @ temps[s["alloy_nodes"]].mean(axis=1)), 2),
                      "plug_C": round(float(w @ temps[s["plug_nodes"]].mean(axis=1)), 2)}
    hotter = max(plug, key=lambda n: plug[n]["alloy_C"])
    result["plug_seat"] = plug
    result["compared_C"] = plug[hotter]["alloy_C"]
    result["compared_plug"] = hotter
    result["films"] = {n: (None if f is None else {"sink_temperature_C": f["sink_temperature_C"],
                                                   "coefficient_W_per_m2K": round(f["coefficient_W_per_m2K"], 3)})
                       for n, f in config["films"].items()}
    np.testing.assert_allclose(sum(p["seat_area_mm2"] for p in plug.values()),
                               json.loads((D["work"] / "prepared.json").read_text())["joints"]["plug"]["by_segment_mm2"]["seat"],
                               rtol=1e-3)
    return result


_CTX = {}
HOST_USED_LIMIT_GIB = 20.0      # the owner's cap: 80 % of the host's 25 GB, every process included
SOLVE_RESERVE_GIB = 2.5         # what one CalculiX solve of this mesh may add, kept free before it starts


def contract_digests(params: Path) -> dict:
    """SHA-256 of the contract as it is, and of the same text with H20 read as H16: the contract committed before any solve."""

    text = (Path(params) / CONTRACT).read_bytes()
    return {"current": hashlib.sha256(text).hexdigest(),
            "before_renumbering": hashlib.sha256(text.replace(b"H20", b"H16")).hexdigest()}


def host_used_gib() -> float:
    """Memory in use on the host (MemTotal - MemAvailable); a container reads the host's /proc/meminfo."""

    info = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, value = line.split(":", 1)
        info[key] = int(value.split()[0])
    return (info["MemTotal"] - info["MemAvailable"]) / 1048576.0


def _children(name: str) -> list:
    """Process ids of this process's children called ``name``."""

    out = []
    me = os.getpid()
    for stat in Path("/proc").glob("[0-9]*/stat"):
        try:
            text = stat.read_text()
        except OSError:
            continue
        comm = text[text.index("(") + 1:text.rindex(")")]
        ppid = int(text[text.rindex(")") + 2:].split()[1])
        if ppid == me and comm == name:
            out.append(int(stat.parent.name))
    return out


class _Guard:
    """One solve at a time on the host: the heavy-job lock, memory left for the priority jobs, ccx stopped if they grow."""

    def __init__(self, lock_path):
        self.lock_path = lock_path
        self.killed = False
        self.peak_kib = 0
        self._stop = threading.Event()

    def __enter__(self):
        while True:
            while host_used_gib() + SOLVE_RESERVE_GIB > HOST_USED_LIMIT_GIB:
                time.sleep(60)
            self.fh = open(self.lock_path, "a") if self.lock_path else None
            if self.fh:
                fcntl.flock(self.fh, fcntl.LOCK_EX)
            if host_used_gib() + SOLVE_RESERVE_GIB <= HOST_USED_LIMIT_GIB:
                break
            self._release()
        self.killed, self.peak_kib = False, 0
        self._stop.clear()
        self.thread = threading.Thread(target=self._watch, daemon=True)
        self.thread.start()
        return self

    def _watch(self):
        while not self._stop.wait(10):
            for pid in _children("ccx"):
                try:
                    hwm = next(int(l.split()[1]) for l in Path(f"/proc/{pid}/status").read_text().splitlines() if l.startswith("VmHWM"))
                    self.peak_kib = max(self.peak_kib, hwm)
                except (OSError, StopIteration):
                    pass
            if host_used_gib() > HOST_USED_LIMIT_GIB:
                for pid in _children("ccx"):
                    self.killed = True
                    os.kill(pid, signal.SIGKILL)

    def _release(self):
        if self.fh:
            fcntl.flock(self.fh, fcntl.LOCK_UN)
            self.fh.close()
            self.fh = None

    def __exit__(self, *exc):
        self._stop.set()
        self.thread.join()
        self._release()
        return False


def _cached(label):
    path = _CTX["D"]["work"] / "jobs" / label / "result.json"
    return json.loads(path.read_text()) if path.exists() else None


def _solve(label, k, config, **meta):
    """One solve, one at a time; kept beside its deck as soon as it is done, so an interrupted run resumes."""

    done = _cached(label)
    if done is not None:
        return done
    while True:
        t0 = time.time()
        with _Guard(_CTX["lock"]) as guard:
            try:
                r = solve_one(_CTX["ahp"], _CTX["D"], _CTX["seats"], label, k, config)
            except RuntimeError:
                if not guard.killed:
                    raise
                print(label, "stopped: the host passed", HOST_USED_LIMIT_GIB, "GiB in use; waiting to solve again", flush=True)
                continue
        break
    r.update(meta, wall_s=round(time.time() - t0, 1), contract_sha256=_CTX["sha"],
             ccx_peak_rss_GiB=round(guard.peak_kib / 1048576.0, 2), ran="one job at a time")
    (_CTX["D"]["work"] / "jobs" / label / "result.json").write_text(json.dumps(r) + "\n")
    print(label, meta, "compared", r["compared_C"], "peak", r["peak_C"]["alloy"], "ccx", r["ccx_s"], "s", flush=True)
    _CTX["save"]()
    return r


def fit_loop(tag, air_h=None) -> dict:
    """The contract's fit of the gas-side factor at the calibration row; each step needs the one before."""

    ahp, D, contract, cal = _CTX["ahp"], _CTX["D"], _CTX["contract"], _CTX["cal"]
    low, high = contract["adjusted_input"]["declared_range"]
    target = cal["published_temperature"]["value_C"]
    air = contract["inputs_set_to_the_operating_point"]["air.sink_temperature_C"][cal["id"]]
    history, labels, stop = [], [], "8 solves"
    for step in range(8):
        f = secant_next(history, target, low, high)
        if f is None:
            stop = "two equal temperatures: the secant is undefined"
            break
        if history and f == history[-1][0]:
            stop = f"the secant asks for a factor outside the declared range, clipped to {f:g} again"
            break
        label = f"fit{tag}-{step}"
        r = _solve(label, contract["model"]["alloy_conductivity_W_per_mK"], configure(ahp, D, contract, air, air_h, f),
                   factor=f, row=cal["id"], air_coefficient=air_h)
        history.append((f, r["compared_C"]))
        labels.append(label)
        if abs(r["compared_C"] - target) <= 1.0:
            return {"converged": True, "factor": f, "steps": labels, "history": history}
    return {"converged": False, "factor": None, "steps": labels, "history": history, "stopped": stop}


def run(work, params, summary_path, lock_path="") -> None:
    """Every solve of the contract, one job at a time, in the order: gate, fit, held-out rows, alloy span, air bound."""

    import assembly_heat_paths as ahp

    work, params, summary_path = Path(work), Path(params), Path(summary_path)
    contract = json.loads((params / CONTRACT).read_text())
    digests = contract_digests(params)
    for name in ("npz", "json"):
        digest = hashlib.sha256((work / f"prepared.{name}").read_bytes()).hexdigest()
        if digest != contract["model"]["mesh"][f"prepared_{name}_sha256"]:
            raise SystemExit(f"prepared.{name} {digest} is not the contract's mesh")
    D = ahp._setup(work, params)
    D["g"] = ahp.barrel_geometry(D["case"])
    if not (work / "mesh.inc").exists():
        ahp.write_mesh(work / "mesh.inc", D["d"])
    (work / "jobs").mkdir(exist_ok=True)
    _capture_temperatures()
    cal = next(r for r in contract["operating_points"] if r["role"] == "calibration")
    s = json.loads(summary_path.read_text()) if summary_path.exists() else {
        "schema": SCHEMA + "-summary", "solves": {}, "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
    for label, r in s["solves"].items():               # solves of an earlier start carry the contract they ran under
        r.setdefault("contract_sha256", s.get("contract_sha256"))
        path = work / "jobs" / label / "result.json"
        if path.parent.exists():
            path.write_text(json.dumps(r) + "\n")
    if {r["contract_sha256"] for r in s["solves"].values()} - set(digests.values()):
        raise SystemExit("a kept solve ran under another contract")
    s["contract_sha256"] = digests["current"]
    s["contract_sha256_before_renumbering"] = digests["before_renumbering"]
    s["prepared_npz_sha256"] = contract["model"]["mesh"]["prepared_npz_sha256"]
    s["execution"] = {"one_job_at_a_time": True, "threads_per_solve": 1, "memory_cap": "5 GB for the container",
                      "host_guard": f"each solve waits for {SOLVE_RESERVE_GIB} GiB below {HOST_USED_LIMIT_GIB} GiB in use "
                                    "on the host and for the heavy-job lock; it is stopped and solved again if the "
                                    "host passes the limit"}

    def save():
        for folder in sorted((work / "jobs").iterdir()):
            if (folder / "result.json").exists():
                s["solves"][folder.name] = json.loads((folder / "result.json").read_text())
        summary_path.write_text(json.dumps(s, indent=1) + "\n")

    _CTX.update(ahp=ahp, D=D, seats=plug_seat_faces(ahp, D), contract=contract, cal=cal, save=save,
                sha=digests["current"], lock=lock_path or None)
    k_ref = contract["model"]["alloy_conductivity_W_per_mK"]
    air_t = contract["inputs_set_to_the_operating_point"]["air.sink_temperature_C"]

    # 1. The gate: the reference configuration, unchanged.
    gate = _solve("gate", k_ref, configure(ahp, D, contract), factor=1.0, row="reference")
    must, tol = contract["reproduction_gate"]["must_reproduce"], contract["reproduction_gate"]["tolerance"]
    s["gate"] = {"peak_alloy_C": gate["peak_C"]["alloy"], "heat_into_the_assembly_W": gate["heat_into_the_assembly_W"],
                 "passed": abs(gate["peak_C"]["alloy"] - must["peak_alloy_C"]) <= tol["peak_alloy_C"]
                 and abs(gate["heat_into_the_assembly_W"] / must["heat_into_the_assembly_W"] - 1.0) <= tol["heat_relative"]}
    save()
    if not s["gate"]["passed"]:
        raise SystemExit(f"reproduction gate failed: {s['gate']}")

    # 2. The fit at the calibration row.
    s["fit"] = fit_loop("")
    save()
    if s["fit"]["converged"]:
        # 3. The held-out rows by the contract's rule, then the alloy span at the calibration row and the hotter held-out row.
        f_star = s["fit"]["factor"]
        factor = {row["id"]: f_star * (1.0 if row["role"] == "calibration" else transfer_factor(contract, row, cal))
                  for row in contract["operating_points"]}

        def solve_row(label, row_id, k):
            return _solve(label, k, configure(ahp, D, contract, air_t[row_id], None, factor[row_id]),
                          factor=factor[row_id], row=row_id)

        held = {row["id"]: solve_row(f"holdout-{row['id']}", row["id"], k_ref)
                for row in contract["operating_points"] if row["role"] != "calibration"}
        hotter = max(held, key=lambda row_id: held[row_id]["compared_C"])
        for row_id in (cal["id"], hotter):
            for k in (95.0, 191.0):
                solve_row(f"span-{row_id}-k{k:g}", row_id, k)
    else:
        print("fit failed", s["fit"], flush=True)
    # 4. The fit again at the two ends of the published air-coefficient bound: reported, not judged.
    s["air_bound_fits"] = {f"{h:g}": fit_loop(f"-air{h:g}", h) for h in (116.0, 233.0)}
    s["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    save()
    print("done", flush=True)


# ---------------------------------------------------------------- record (any Python)

def _row_result(r: dict) -> dict:
    return {"gas_side_factor": round(r["factor"], 5),
            "coefficients_W_per_m2K": {n: r["films"][n]["coefficient_W_per_m2K"] for n in GAS},
            "air": r["films"]["air"],
            "wall_loading_kW_per_m2": r["wall_loading_kW_per_m2"],
            "plug_seat": r["plug_seat"], "compared_C": r["compared_C"], "compared_plug": r["compared_plug"],
            "peak_C": r["peak_C"], "peak_alloy_at_mm": r["peak_alloy_at_mm"], "mean_alloy_C": r["mean_alloy_C"],
            "part_peak_C": r["part_peak_C"], "heat_into_the_assembly_W": r["heat_into_the_assembly_W"],
            "heat_out_W_by_group": r["heat_out_W_by_group"], "energy_imbalance_relative": r["energy_imbalance_relative"]}


PUBLISHED = [
    {"source": "naca-mr-e5g09", "where": "Table I, p. 21 of the report (PDF p. 22)",
     "quote": "Normal rated power | 2600 | 42.7 | 1100 | Automatic rich | 1/4 to 1/3 open | 450 | 335 | 287 | 440 | 334 | 286",
     "columns": "operating condition, engine speed (rpm), manifold pressure (in. Hg abs.), brake horsepower (nominal), "
                "mixture setting, cowl-flap position, manufacturer's limits head/flange/barrel (°F), predicted maximum "
                "head/flange/barrel (°F)", "used_for": "the calibration row"},
    {"source": "naca-mr-e5g09", "where": "Table I, p. 21",
     "quote": "Military power | 2800 | 50.8 | 1350 | Automatic rich | 1/3 open | 500 | 335 | 287 | 456 | 337 | 289",
     "used_for": "holdout A"},
    {"source": "naca-mr-e5g09", "where": "Table I, p. 21",
     "quote": "Take-off | 2800 | 52.0 | 1350 | Automatic rich | 1/4 to 1/3 open | 500 | 335 | 303 | 543 | 405 | 362",
     "used_for": "holdout B"},
    {"source": "naca-mr-e5g09", "where": "Table I, footnote a", "quote": "Rear-spark-plug-gasket temperatures T12.",
     "used_for": "what the head columns are"},
    {"source": "naca-mr-e5g09", "where": "Table I, footnote e",
     "quote": "Calculations for take-off power and normal landing appraoch [sic] based on sea-level pressure altitude and "
              "cooling-air and carburetor-air temperatures of 100° F. Other operating conditions based on pressure "
              "altitude of 7000 feet and cooling-air and carburetor-air temperatures of 60° F.",
     "used_for": "the cooling-air temperature of each row"},
    {"source": "naca-tr-612", "where": "p. 14, equation (19), Pratt & Whitney 1340-H cylinder, head",
     "quote": "Th − Ta = (Tg − Ta) / (15.0 (ΔPp/p0)^0.34 / I^0.64 + 1)",
     "used_for": "the exponent 0.64 that carries the gas side to the held-out rows"},
    {"source": "naca-tr-645", "where": "p. 19",
     "quote": "In a multicylinder engine, variations of as much as 50° F. occur between the maximum temperatures of the "
              "various cylinders.", "used_for": "the tolerance, half of 50 °F"},
    {"source": "naca-tr-645", "where": "p. 19",
     "quote": "It is the practice at present to use the temperature of the rear spark-plug gasket as the index of the "
              "cooling of a cylinder.", "used_for": "the location compared"},
    {"source": "porsche-newsroom-turbo-motorsport", "where": "press kit '50 years Porsche Turbo', motorsport chapter",
     "quote": "While the 935 was launched in 1976 with a 2.85-litre single-turbo engine and 434 kW (590 PS)",
     "used_for": "the 935 brake power beside the model's heat (reported, not judged)"},
]
EXTRA_SOURCES = {
    "porsche-newsroom-turbo-motorsport": {
        "title": "Porsche and turbo technology in motorsport: from pioneer to world champion",
        "url": "https://newsroom.porsche.com/en/press-kits/50-years-porsche-turbo/"
               "Porsche-and-turbo-technology-in-motorsport--from-pioneer-to-world-champion.html",
        "accessed": "2026-11-22", "re_read": "2026-11-25, in a copy saved that day (sha256 "
        "2d7dfa24892262f36748e31fcee9ad1d14c58241344006e3c20dd4f7b1dd50a4, private)",
        "terms": "quoted in a few words only"},
}


def record(summary_path, params, out, side_by_side="") -> None:
    s = json.loads(Path(summary_path).read_text())
    params = Path(params)
    contract = json.loads((params / CONTRACT).read_text())
    digests = contract_digests(params)
    solves = s["solves"]
    if s["contract_sha256"] != digests["current"] or {r["contract_sha256"] for r in solves.values()} - set(digests.values()):
        raise SystemExit("the summary was solved under another contract")
    cal = next(r for r in contract["operating_points"] if r["role"] == "calibration")
    fit = s["fit"]
    fit_rows = [{"step": i, "label": fit["steps"][i], "gas_side_factor": round(f, 5), "compared_C": t}
                for i, (f, t) in enumerate(fit["history"])]
    comparisons = []
    residual = {}
    for row in contract["operating_points"]:
        label = (fit["steps"][-1] if fit["converged"] else None) if row["role"] == "calibration" else f"holdout-{row['id']}"
        if label not in solves:
            continue
        r = solves[label]
        published = row["published_temperature"]["value_C"]
        res = round(r["compared_C"] - published, 2)
        residual[row["role"]] = res
        comparisons.append({
            "row": row["id"], "role": row["role"], "label": label, "published_C": published,
            "published_what": row["published_temperature"]["what"], "model_C": r["compared_C"],
            "model_location": f"head alloy on the seat of {r['compared_plug']}", "residual_C": res,
            "judged": row["role"] != "calibration",
            "within_tolerance": None if row["role"] == "calibration" else abs(res) <= contract["tolerance"]["holdout_C"],
            **_row_result(r)})
    result = verdict(contract, fit["converged"], residual.get("holdout A"), residual.get("holdout B"))
    hold = [c for c in comparisons if c["role"] != "calibration"]
    hotter = max(hold, key=lambda c: c["model_C"])["row"] if hold else None
    span = []
    for row_id in ((cal["id"], hotter) if fit["converged"] else ()):
        if row_id is None:
            continue
        mid = next(c for c in comparisons if c["row"] == row_id)
        for k, label in ((95.0, f"span-{row_id}-k95"), (150.0, mid["label"]), (191.0, f"span-{row_id}-k191")):
            r = solves.get(label)
            if r is None:
                continue
            span.append({"row": row_id, "label": label, "alloy_conductivity_W_per_mK": k, "peak_C": r["peak_C"],
                         "peak_alloy_at_mm": r["peak_alloy_at_mm"], "compared_C": r["compared_C"],
                         "exhaust_valve_peak_C": r["part_peak_C"].get("exhaust_valve")})
    air = {}
    for h, f in (s.get("air_bound_fits") or {}).items():
        last = solves[f["steps"][-1]] if f["steps"] else None
        air[h] = {"air_coefficient_W_per_m2K": float(h), "converged": f["converged"],
                  "gas_side_factor": round(f["factor"], 5) if f["converged"] else None,
                  "steps": [{"label": lab, "gas_side_factor": round(ff, 5), "compared_C": t}
                            for lab, (ff, t) in zip(f["steps"], f["history"])],
                  "stopped": f.get("stopped"),
                  "peak_C": last["peak_C"] if last and f["converged"] else None,
                  "heat_into_the_assembly_W": last["heat_into_the_assembly_W"] if last and f["converged"] else None}
    cal_row = next((c for c in comparisons if c["role"] == "calibration"), None)
    per_cylinder_kW = 434.0 / 6.0
    heat = {"what": contract["reported_not_judged"][1],
            "rule_source": "Mackerle 1961, eq. 36, as registered in params/thermal-literature-bounds.json (not re-read there)",
            "power_source": "porsche-newsroom-turbo-motorsport",
            "brake_power_per_cylinder_kW": round(per_cylinder_kW, 2),
            "rule_W": [round(0.6 * per_cylinder_kW * 1000.0), round(0.8 * per_cylinder_kW * 1000.0)]}
    if cal_row:
        heat["model_heat_into_the_assembly_W"] = cal_row["heat_into_the_assembly_W"]
        heat["ratio_to_rule"] = [round(cal_row["heat_into_the_assembly_W"] / (0.8 * per_cylinder_kW * 1000.0), 3),
                                 round(cal_row["heat_into_the_assembly_W"] / (0.6 * per_cylinder_kW * 1000.0), 3)]
    repeat = []
    if side_by_side:
        for folder in sorted(Path(side_by_side).iterdir()):
            earlier = json.loads((folder / "result.json").read_text())
            again = solves.get(folder.name)
            if again is None:
                continue
            repeat.append({"label": folder.name, "factor": earlier["factor"], "air_coefficient": earlier["air_coefficient"],
                           "compared_C_side_by_side": earlier["compared_C"], "compared_C_one_at_a_time": again["compared_C"],
                           "peak_alloy_C_side_by_side": earlier["peak_C"]["alloy"],
                           "peak_alloy_C_one_at_a_time": again["peak_C"]["alloy"],
                           "heat_W_side_by_side": earlier["heat_into_the_assembly_W"],
                           "heat_W_one_at_a_time": again["heat_into_the_assembly_W"]})
    gate = s["gate"]
    labels = {"correlated": contract["label_if_it_passes"],
              "partly_correlated": "partly correlated to a published operating point under declared hypotheses",
              "failed": "a failed correlation with a published operating point under declared hypotheses"}
    rec = {
        "schema": SCHEMA, "date": s.get("finished", time.strftime("%Y-%m-%d"))[:10], "issue": 702,
        "contract": {"file": "params/" + CONTRACT, "sha256": digests["current"],
                     "sha256_as_committed_before_any_solve": digests["before_renumbering"],
                     "committed_before_any_solve_in": "1cbf061a",
                     "renumbering": "the only change since: hypothesis H16-operating-point-transfer renumbered "
                                    "H20-operating-point-transfer (the four branches of 2026-11-22 had each appended H16 "
                                    "onward); the file with H20 read as H16 has the first hash"},
        "label": labels[result],
        "verdict": result,
        "verdict_rule": contract["verdict"],
        "hypotheses_after": {
            "H12": "narrowed to the fitted gas-side factor under H20" if result == "correlated" else "kept",
            "H11": "kept", "H20": "added by the contract; open"},
        "mesh": {"prepared_npz_sha256": s["prepared_npz_sha256"], "tets": contract["model"]["mesh"]["tets"]},
        "reproduction_gate": {**gate, "must_reproduce": contract["reproduction_gate"]["must_reproduce"],
                              "tolerance": contract["reproduction_gate"]["tolerance"]},
        "fit": {"row": cal["id"], "target_C": cal["published_temperature"]["value_C"], "converged": fit["converged"],
                "gas_side_factor": round(fit["factor"], 5) if fit["converged"] else None,
                "declared_range": contract["adjusted_input"]["declared_range"], "steps": fit_rows,
                "stopped": fit.get("stopped")},
        "transfer_to_holdouts": {"rule": contract["transfer_to_holdouts"]["gas_side"],
                                 "factor_ratio": round(transfer_factor(contract, contract["operating_points"][1], cal), 5)},
        "tolerance_C": contract["tolerance"]["holdout_C"],
        "comparisons": comparisons,
        "alloy_consequence": {"for": contract["alloy_consequence"]["for"], "verdict": result, "rows": span,
                              "note": "peaks of a hypothesis model at an aircraft engine's operating point carried by H20; "
                                      "no alloy is chosen here"},
        "air_bound_fits": air,
        "heat_beside_the_935": heat,
        "published_values": {"rule": "owner's decision of 2026-11-22: a published value enters as a declared hypothesis "
                                     "with its URL, access date and the exact quote re-read in the saved copy",
                             "sources": {**contract["sources"], **EXTRA_SOURCES},
                             "accessed": "2026-11-22",
                             "re_read": "2026-11-25: the NACA quotes in page images rendered from the saved files, whose "
                                        "SHA-256 are those of the contract",
                             "quotes": PUBLISHED},
        "solves": len(solves),
        "solver_wall_s": round(sum(r.get("wall_s", 0.0) for r in solves.values()), 1),
        "execution": {
            **s.get("execution", {}), "contract_solver_line": contract["model"]["solver"],
            "history": "The gate ran alone on 2026-11-22 under the contract as committed (first hash). That start then "
                       "solved four configurations side by side in one 5 GB container, against the solver line; two of "
                       "them finished before the host stopped and none of them is used. Every solve of this record "
                       "after the gate ran one at a time, from 2026-11-25. The two side-by-side results were solved "
                       "again one at a time and are compared below.",
            "side_by_side_repeat": repeat},
        "claims": "a hypothesis model loaded to an aircraft engine's published operating point through H20: not a "
                  "temperature of this head, of a 935 engine or of any engine, not a validation and not a material "
                  "qualification",
    }
    Path(out).write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"verdict": result, "fit": rec["fit"]["gas_side_factor"],
                      "comparisons": [(c["row"], c["published_C"], c["model_C"], c["residual_C"]) for c in comparisons]}))


if __name__ == "__main__":
    {"run": run, "record": record}[sys.argv[1]](*sys.argv[2:])
