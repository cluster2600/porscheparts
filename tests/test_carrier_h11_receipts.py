"""Check the public carrier convergence chain without accessing solver payloads."""

import hashlib
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "docs/reports/carrier-h11-recovery-20261216"


def load(name):
    return json.loads((REPORT / name).read_text())


def sha(name):
    return hashlib.sha256((REPORT / name).read_bytes()).hexdigest()


class CarrierConvergenceReceipts(unittest.TestCase):
    def test_replay_and_assembly(self):
        p = load("plan.json")
        replay = load("replayed-plan.json")
        for k in (
            "plan_sha256",
            "indicators",
            "original",
            "serialized",
            "split_parents",
        ):
            self.assertEqual(p[k], replay[k])
        for prefix, plan_file, source in (
            ("", "plan.json", 20083501),
            ("h12-", "h12-verification.json", p["cells"]),
        ):
            a, d, plan = (
                load(prefix + "assembly.json"),
                load(prefix + "decoding.json"),
                load(plan_file),
            )
            self.assertEqual(a["status"], "both_frames_and_complete_deck_verified")
            self.assertEqual(a["verification_sha256"], sha(plan_file))
            self.assertEqual(a["plan_sha256"], plan["plan_sha256"])
            self.assertEqual(plan["cells"], source + plan["split_parents"])
            self.assertEqual(plan["protected_untouched"], 135)
            self.assertIsNone(plan["mass_limit"])
            for key in ("original", "serialized"):
                self.assertLess(plan[key]["raw_max"], 1e6)
                self.assertLess(plan[key]["normalized_max"], 1e6)
                audit = a["frames"][key]["audit"]
                self.assertEqual(audit["exact_positive_cells"], plan["cells"])
                self.assertEqual(audit["cell_components"], 1)
                self.assertEqual(audit["unused_vertices"], 0)
                self.assertEqual(audit["oriented_boundary_faces"], 5764688)
                self.assertEqual(
                    4 * plan["cells"],
                    5764688 + 2 * audit["oppositely_oriented_interior_faces"],
                )
            self.assertEqual(
                d["coordinate_bytes_sha256"],
                a["contract"]["serialized_vertex_bytes_sha256"],
            )
            self.assertEqual(
                d["connectivity_bytes_sha256"],
                a["contract"]["connectivity_i8_bytes_sha256"],
            )
            self.assertEqual(d["vertices"], plan["vertices"])
            self.assertEqual(d["elements"], plan["cells"])
            for key in ("gravity", "combined", "joint"):
                row = plan["indicators"][key]
                self.assertGreaterEqual(2 * row["selected"], row["total"])
                self.assertAlmostEqual(row["selected"] / row["total"], row["fraction"])

    def test_complete_h11_energy_and_runtime_repeat(self):
        result = load("results.json")
        repeat = load("runtime.json")
        self.assertEqual(result["source"]["assembly_sha256"], sha("assembly.json"))
        self.assertFalse(result["spatial_convergence_demonstrated"])
        self.assertIsNone(result["mass_limit"])
        for key in ("gravity", "combined"):
            data = result["cases"][key]
            self.assertTrue(data["packet_global_checks_passed"])
            self.assertFalse(result["pointwise_stress_converged"])
            self.assertEqual(data["H11"]["protected_count"], 135)
            self.assertTrue(data["H11"]["global_equilibrium_and_energy_passed"])
            row = data["H10_to_H11"]
            norm = math.sqrt(
                2
                * row["stress_difference_compliance_energy_Nmm"]
                / data["H11"]["external_work_Nmm"]
            )
            self.assertAlmostEqual(norm * 100, row["increment_percent"])
            self.assertEqual(norm < 0.01, row["measured_increment_below_one_percent"])
            self.assertGreater(norm, 0.01)
            independently = repeat["cases"][key]
            self.assertTrue(independently["packet_global_checks_passed"])
            self.assertLess(
                independently["H10_runtime_difference"]["increment_percent"], 0.00001
            )
            self.assertAlmostEqual(
                independently["H10_alternate_to_H11"]["normalized_energy_difference"],
                norm,
                places=10,
            )

    def test_complete_energy_projections(self):
        data = load("energy-map.json")
        self.assertEqual(data["comparison_sha256"], sha("results.json"))
        for name, case in data["cases"].items():
            total = load("results.json")["cases"][name]["H10_to_H11"][
                "stress_difference_compliance_energy_Nmm"
            ]
            self.assertAlmostEqual(case["energy_Nmm"], total)
            self.assertAlmostEqual(
                case["children_of_split_parents"]["share"] + case["unchanged"]["share"],
                1,
            )
            for projection in case["projections"].values():
                self.assertEqual(projection["sha256"], sha(projection["filename"]))
                self.assertAlmostEqual(projection["total_Nmm"], total)

    def test_marking_and_inventory(self):
        old = load("jumps-h10.json")
        new = load("jumps-h11.json")
        self.assertEqual(new["sources"], old["sources"])
        self.assertEqual(old["comparison_sha256"], sha("native-h10.json"))
        self.assertEqual(new["verification_sha256"], sha("jumps-h10.json"))
        self.assertEqual(new["comparison_sha256"], sha("results.json"))
        self.assertEqual(
            load("jumps-readback.json")["source_sha256"], sha("jumps-h11.json")
        )
        for case in ("gravity", "combined", "joint"):
            self.assertEqual(old["vectors"][case]["comparison"]["outside_tolerance"], 0)
        full, witness = load("h12-all-edges.json"), load("h12-witnesses.json")
        self.assertEqual(full["tetrahedron_edge_incidences"], 6 * new["cells"])
        self.assertEqual(witness["input_inventory_sha256"], full["inventory_sha256"])
        self.assertEqual(
            witness["eligible_edges"],
            witness["standard_witnesses"] + witness["additional_witnesses"],
        )
        plan, selected = load("h12-verification.json"), load("h12-selection.json")
        self.assertEqual(selected["inventory_sha256"], witness["inventory_sha256"])
        self.assertEqual(selected["plan_sha256"], plan["plan_sha256"])
        self.assertEqual(plan["marking_sha256"], sha("jumps-h11.json"))
        graph = plan["graph"]
        self.assertEqual(
            graph["symmetric_full_scalar_pattern"],
            9 * (2 * graph["lower_blocks"] - graph["free_nodes"]),
        )
        self.assertLess(graph["symmetric_full_scalar_pattern"], 2**31)

    def test_h12_field_chain(self):
        data, old = load("h12-results.json"), load("results.json")
        ref = data["source"]
        for key, name in (
            ("assembly", "h12-assembly"),
            ("verification", "h12-verification"),
            ("H11_assembly", "assembly"),
            ("H11_comparison", "results"),
            ("H11_marking", "jumps-h11"),
        ):
            self.assertEqual(ref[key + "_sha256"], sha(name + ".json"))
        self.assertIsNone(data["mass_limit"])
        self.assertFalse(data["spatial_convergence_demonstrated"])
        self.assertEqual(ref["H12"], load("h12-assembly.json")["contract"])
        design = load("design12/result.json")
        self.assertEqual(design["comparison_sha256"], sha("h12-results.json"))
        self.assertAlmostEqual(
            design["mass_kg"],
            design["material_density_kg_m3"] * design["volume_mm3"] * 1e-9,
        )
        for projection in design["projections"].values():
            name = "design12/" + projection["grid_file"]
            self.assertEqual(sha(name), projection["grid_sha256"])
            for key, factor in (("low_volume_mm3", 0.1), ("volume_mm3", 1)):
                self.assertAlmostEqual(
                    math.fsum(map(math.fsum, load(name)[key])),
                    factor * design["volume_mm3"],
                )
        record = load("map12/energy-map.json")
        self.assertEqual(record["comparison_sha256"], sha("h12-results.json"))
        for name, c in data["cases"].items():
            self.assertEqual(old["cases"][name]["H11"], c["H11"])
            fine, delta = c["H12"], c["H11_to_H12"]
            self.assertTrue(fine["global_equilibrium_and_energy_passed"])
            self.assertAlmostEqual(
                delta["increment_percent"],
                100
                * math.sqrt(
                    2
                    * delta["stress_difference_compliance_energy_Nmm"]
                    / fine["external_work_Nmm"]
                ),
            )
            self.assertGreater(delta["increment_percent"], 1)
            self.assertEqual(
                design["cases"][name]["stress_npy_sha256"], fine["stress_npy_sha256"]
            )
            self.assertEqual(
                load("jumps-h12.json")["stress_sha256"][name], fine["stress_npy_sha256"]
            )
            projection = record["cases"][name]
            self.assertAlmostEqual(
                delta["stress_difference_compliance_energy_Nmm"],
                projection["energy_Nmm"],
            )
            for grid in projection["projections"].values():
                file = "map12/" + grid["filename"]
                self.assertEqual(sha(file), grid["sha256"])
                self.assertAlmostEqual(math.fsum(map(math.fsum, load(file))), 1)

    def test_h13_edge_ceiling_and_face_recovery(self):
        marking = load("jumps-h12.json")
        self.assertEqual(marking["comparison_sha256"], sha("h12-results.json"))
        self.assertEqual(
            4 * marking["cells"],
            2 * marking["counts"]["interior_faces"]
            + marking["counts"]["boundary_faces"],
        )
        grid = load("h13-all-edges.json")
        witness = load("h13-witnesses.json")
        domain = load("h13-continuous.json")
        self.assertEqual(grid["tetrahedron_edge_incidences"], 6 * marking["cells"])
        self.assertEqual(domain["grid_sha256"], grid["inventory_sha256"])
        self.assertEqual(domain["witness_sha256"], witness["inventory_sha256"])
        self.assertEqual(
            witness["eligible_edges"] + domain["candidate_undecided"],
            domain["eligible_edges"],
        )
        self.assertLess(domain["full_no_budget_upper"]["gravity"], 0.5)
        bound = load("h13-bound.json")
        recheck = load("h13-recheck.json")
        self.assertEqual(bound["domain_sha256"], sha("h13-continuous.json"))
        self.assertEqual(bound["prices_sha256"], recheck["prices_sha256"])
        cert = bound["certificate"]
        self.assertEqual(cert, recheck["certificate"])
        self.assertEqual(
            cert["upper_units"], cert["total_price_units"] + cert["all_shortfall_units"]
        )
        self.assertLess(cert["upper_units"] * 2, cert["units"])
        selection = load("h13-selection.json")
        replay = load("h13-selection-replay.json")
        self.assertEqual(selection["draft_sha256"], replay["draft_sha256"])
        self.assertEqual(selection["inventory_sha256"], witness["inventory_sha256"])
        for label, d in (("alt13a", 18), ("alt13b", 32)):
            face = load(f"h13-faces{d}.json")
            self.assertEqual(replay["pins"][label], face["probe_sha256"])
            self.assertEqual(face["inventory_sha256"], domain["inventory_sha256"])
        ver = load("h13-verification.json")
        self.assertEqual(ver["marking_sha256"], sha("jumps-h12.json"))
        self.assertEqual(ver["source_assembly_sha256"], sha("h12-assembly.json"))
        self.assertEqual(ver["protected_untouched"], 135)
        self.assertEqual(
            ver["cells"],
            marking["cells"] + selection["edge_parents"] + 4 * selection["faces"],
        )
        self.assertEqual(
            ver["vertices"],
            marking["vertices"] + selection["edges"] + selection["faces"],
        )
        for case in ("gravity", "combined", "joint"):
            ind = ver["indicators"][case]
            self.assertEqual(ind["total"], marking["vectors"][case]["total"])
            self.assertGreaterEqual(2 * ind["selected"], ind["total"])
        a = load("h13-assembly.json")
        d = load("h13-decoding.json")
        self.assertEqual(a["verification_sha256"], sha("h13-verification.json"))
        self.assertEqual(a["plan_sha256"], ver["plan_sha256"])
        for name, frame in a["frames"].items():
            self.assertEqual(
                frame["boundary_sha256"],
                load("h12-assembly.json")["frames"][name]["boundary_sha256"],
            )
            self.assertEqual(frame["audit"]["exact_positive_cells"], ver["cells"])
        self.assertEqual(
            a["contract"]["connectivity_i8_bytes_sha256"],
            d["connectivity_bytes_sha256"],
        )
        self.assertEqual(
            a["contract"]["serialized_vertex_bytes_sha256"],
            d["coordinate_bytes_sha256"],
        )

    def test_h13_mixed_solve_and_low_energy_overlap(self):
        self.check_mixed_solve(13)

    def test_h14_mixed_solve_and_low_energy_overlap(self):
        self.check_mixed_solve(14)
        self.check_location(14)

    def check_mixed_solve(self, level):
        prev = level - 1
        new, old = load(f"h{level}-results.json"), load(f"h{prev}-results.json")
        self.assertEqual(
            new["status"], "complete_two_case_reconstruction_global_checks_passed"
        )
        self.assertIsNone(new["mass_limit"])
        self.assertFalse(new["two_successive_increments_below_one_percent"])
        for key, tag in (
            ("assembly", f"h{level}-assembly"),
            ("verification", f"h{level}-verification"),
            (f"H{prev}_comparison", f"h{prev}-results"),
            (f"H{prev}_marking", f"jumps-h{prev}"),
        ):
            self.assertEqual(new["source"][key + "_sha256"], sha(tag + ".json"))
        self.assertEqual(
            new["source"]["nested_connectivity"],
            load(f"h{level}-assembly.json")["nesting"],
        )
        common = load(f"h{level}-overlap.json")
        self.assertEqual(
            common["source_comparison_sha256"], sha(f"h{prev}-results.json")
        )
        self.assertEqual(common["comparison_sha256"], sha(f"h{level}-results.json"))
        self.assertEqual(common["plan_sha256"], new["source"]["plan_sha256"])
        self.assertAlmostEqual(common["transferred_low_mm3"], common["source_low_mm3"])
        self.assertAlmostEqual(
            common["retained_fraction"],
            common["common_on_fine"]["volume_mm3"] / common["source_low_mm3"],
        )
        self.assertLessEqual(common["retained_fraction"], 1)
        for n in (f"{prev}", f"{level}"):
            self.assertEqual(
                common["screens_sha256"][n], sha("design" + n + "/result.json")
            )
        screen = load(f"design{level}/result.json")
        record = load(f"map{level}/energy-map.json")
        self.assertEqual(screen["comparison_sha256"], record["comparison_sha256"])
        self.assertEqual(record["comparison_sha256"], sha(f"h{level}-results.json"))
        self.assertEqual(set(new["cases"]), {"gravity", "combined"})
        for key, c in new["cases"].items():
            self.assertEqual(c[f"H{prev}"], old["cases"][key][f"H{prev}"])
            self.assertTrue(c["packet_global_checks_passed"])
            e = c[f"H{prev}_to_H{level}"]
            self.assertAlmostEqual(
                e["increment_percent"],
                100
                * math.sqrt(
                    2
                    * e["stress_difference_compliance_energy_Nmm"]
                    / c[f"H{level}"]["external_work_Nmm"]
                ),
            )
            self.assertAlmostEqual(
                record["cases"][key]["energy_Nmm"],
                e["stress_difference_compliance_energy_Nmm"],
            )
            self.assertEqual(
                e["measured_increment_below_one_percent"], e["increment_percent"] < 1
            )
            self.assertEqual(
                c["two_successive_increments_below_one_percent"],
                e["increment_percent"] < 1
                and old["cases"][key][f"H{level - 2}_to_H{prev}"]["increment_percent"]
                < 1,
            )
            self.assertEqual(
                c[f"H{level}"]["stress_npy_sha256"],
                screen["cases"][key]["stress_npy_sha256"],
            )
            self.assertEqual(
                load(f"jumps-h{level}.json")["stress_sha256"][key],
                c[f"H{level}"]["stress_npy_sha256"],
            )
            for view in record["cases"][key]["projections"].values():
                self.assertEqual(sha(f"map{level}/" + view["filename"]), view["sha256"])
        for view in screen["projections"].values():
            self.assertEqual(
                sha(f"design{level}/" + view["grid_file"]), view["grid_sha256"]
            )

    def test_h14_screen_is_separate_from_convergence(self):
        marking = load("jumps-h13.json")
        self.assertEqual(marking["comparison_sha256"], sha("h13-results.json"))
        self.assertEqual(
            4 * marking["cells"],
            2 * marking["counts"]["interior_faces"]
            + marking["counts"]["boundary_faces"],
        )
        domain = load("h14-continuous.json")
        self.assertEqual(domain["marking_sha256"], sha("jumps-h13.json"))
        self.assertEqual(
            domain["witness_sha256"], load("h14-witnesses.json")["inventory_sha256"]
        )
        self.assertEqual(
            domain["grid_sha256"], load("h14-all-edges.json")["inventory_sha256"]
        )
        bound = load("h14-bound.json")
        self.assertEqual(bound["domain_sha256"], sha("h14-continuous.json"))
        self.assertEqual(bound["certificate"], load("h14-recheck.json")["certificate"])
        self.assertLess(
            2 * bound["certificate"]["upper_units"], bound["certificate"]["units"]
        )
        wider = load("h14-face-bound.json")
        self.assertEqual(wider["domain_sha256"], sha("h14-continuous.json"))
        self.assertFalse(wider["coverage"]["gravity"]["below_half"])
        for den in (18, 32):
            self.assertEqual(
                load(f"h14-faces{den}.json")["inventory_sha256"],
                domain["inventory_sha256"],
            )

    def test_h14_lattice_replay_and_selection(self):
        trials = load("h14-trials.json")
        pins = trials["probes"]
        chosen = load("h14-selection.json")
        marking = sha("jumps-h13.json")
        self.assertEqual(trials["source_marking_sha256"], marking)
        self.assertEqual(chosen["marking_sha256"], marking)
        self.assertEqual(
            chosen["inventory_sha256"], load("h14-witnesses.json")["inventory_sha256"]
        )
        self.assertEqual(pins, chosen["pins"])
        for name, den in (("a14", 18), ("b14", 32)):
            self.assertEqual(pins[name], load(f"h14-faces{den}.json")["probe_sha256"])
        for i in range(1, 5):
            record = load(f"h14-lattice{i}.json")
            self.assertEqual(record["probe_sha256"], pins[f"extra{i}"])
            self.assertEqual(record["marking_sha256"], marking)
            bound = load("h14-wide.json" if i == 4 else "h14-face-bound.json")
            self.assertEqual(record["sample_sha256"], bound["sample_sha256"])
            excluded = [pins["a14"], pins["b14"]]
            if i == 4:
                excluded.extend(pins[f"extra{j}"] for j in range(1, 4))
            self.assertEqual(excluded, record["excluded_sha256"])
            self.assertEqual(
                record["retry_sha256"], pins["extra1"] if i in (2, 3) else None
            )
        log = load("execution.json")["stages"]
        for name, trial in trials["trials"].items():
            self.assertEqual(log[name]["log_sha256"], trial["log_sha256"])
            self.assertEqual(trial["proposal_written"], log[name]["returncode"] == 0)
            self.assertEqual(
                trial["proposal_written"], min(trial["coverage"].values()) >= 0.5
            )
            if trial["proposal_written"]:
                for key in ("edges", "faces", "focus", "rounds", "price"):
                    self.assertEqual(trial[key], chosen[key])
                self.assertEqual(trial["gravity_weight"], chosen["gravity"])
                self.assertEqual(set(trial["probes"]), set(pins))

    def test_h14_two_frame_verification(self):
        draft = load("h14-selection.json")
        ver = load("h14-verification.json")
        mark = load("jumps-h13.json")
        self.assertEqual(ver["status"], "plan_verified_for_assembly")
        self.assertEqual(ver["source_assembly_sha256"], sha("h13-assembly.json"))
        self.assertEqual(ver["marking_sha256"], sha("jumps-h13.json"))
        self.assertEqual(ver["protected_untouched"], 135)
        self.assertEqual(ver["vertices"], mark["vertices"] + draft["new_nodes"])
        self.assertEqual(ver["cells"], mark["cells"] + draft["new_cells"])
        self.assertEqual(
            ver["split_parents"], draft["edge_parents"] + 2 * draft["faces"]
        )
        self.assertEqual(
            ver["cells"], mark["cells"] + draft["edge_parents"] + 4 * draft["faces"]
        )
        self.assertIsNone(ver["mass_limit"])
        self.assertFalse(ver["convergence_claimed"])
        for frame in ("original", "serialized"):
            for key in ("raw_max", "normalized_max"):
                self.assertLess(ver[frame][key], 1e6)
        trial = load("h14-trials.json")["trials"]["pack14d"]
        for case in ("gravity", "combined", "joint"):
            ind = ver["indicators"][case]
            self.assertEqual(ind["total"], mark["vectors"][case]["total"])
            self.assertGreaterEqual(2 * ind["selected"], ind["total"])
            self.assertAlmostEqual(
                ind["selected"] / ind["total"], trial["coverage"][case], delta=5e-9
            )

    def test_h14_assembly_and_readback(self):
        previous, current = load("h13-assembly.json"), load("h14-assembly.json")
        verification = load("h14-verification.json")
        decoded = load("h14-decoding.json")
        self.assertEqual(current["verification_sha256"], sha("h14-verification.json"))
        self.assertEqual(current["plan_sha256"], verification["plan_sha256"])
        self.assertEqual(current["load_decks_sha256"], previous["load_decks_sha256"])
        for name in ("original", "serialized"):
            frame = current["frames"][name]
            self.assertEqual(
                frame["boundary_sha256"], previous["frames"][name]["boundary_sha256"]
            )
            audit = frame["audit"]
            self.assertEqual(audit["exact_positive_cells"], verification["cells"])
            self.assertEqual(
                audit["oriented_boundary_faces"]
                + 2 * audit["oppositely_oriented_interior_faces"],
                4 * verification["cells"],
            )
        for prefix, key in (
            ("connectivity", "connectivity_i8"),
            ("coordinate", "serialized_vertex"),
        ):
            self.assertEqual(
                current["contract"][key + "_bytes_sha256"],
                decoded[prefix + "_bytes_sha256"],
            )

    def test_h13_location_partition(self):
        self.check_location(13)

    def check_location(self, level):
        record = load(f"h{level}-location.json")
        comparison = load(f"h{level}-results.json")
        marking = load(f"jumps-h{level}.json")
        self.assertEqual(record["comparison_sha256"], sha(f"h{level}-results.json"))
        self.assertEqual(record["marking_sha256"], sha(f"jumps-h{level}.json"))
        groups = ("unchanged", "edge_children", "face_children")
        self.assertEqual(sum(record["counts"][k] for k in groups), marking["cells"])
        for key in ("gravity", "combined"):
            case = record["cases"][key]
            for metric in ("increment", "jump"):
                self.assertAlmostEqual(
                    sum(case["shares"][g][metric] for g in groups), 1, places=12
                )
            change = comparison["cases"][key][f"H{level - 1}_to_H{level}"]
            self.assertAlmostEqual(
                case["increment_Nmm"],
                change["stress_difference_compliance_energy_Nmm"],
                places=11,
            )
            self.assertEqual(case["jump_total"], marking["vectors"][key]["total"])
            self.assertEqual(
                case["von_mises_peak"]["element_one_based"],
                comparison["cases"][key][f"H{level}"]["peak_element_one_based"],
            )

    def test_mixed_gain_calibration(self):
        for level in (13, 14):
            d = load(f"h{level}-gain.json")
            cmp = load(f"h{level}-results.json")
            parent = level - 1
            self.assertEqual(d["plan_sha256"], cmp["source"]["plan_sha256"])
            self.assertEqual(d["comparison_sha256"], sha(f"h{level}-results.json"))
            self.assertEqual(
                d["verification_sha256"], sha(f"h{level}-verification.json")
            )
            self.assertEqual(d["marking_sha256"], sha(f"jumps-h{parent}.json"))
            for name, row in d["cases"].items():
                step = cmp["cases"][name][f"H{parent}_to_H{level}"]
                self.assertEqual(row["full_norm_percent"], step["increment_percent"])
                self.assertAlmostEqual(
                    row["full_correction_energy_Nmm"],
                    step["stress_difference_compliance_energy_Nmm"],
                    places=11,
                )
                self.assertAlmostEqual(
                    row["work_gain_Nmm"],
                    row["edge_gain_Nmm"] + row["face_gain_Nmm"],
                    places=11,
                )
                self.assertAlmostEqual(
                    row["children_full_correction_share"],
                    load(f"map{level}/energy-map.json")["cases"][name][
                        "children_of_split_parents"
                    ]["share"],
                    places=11,
                )
                for method in ("jump", "gain"):
                    for fraction in (1, 10):
                        group = row["ranking"][f"top_{fraction}pct_by_{method}"]
                        self.assertEqual(
                            group["stars"],
                            round(sum(d["stars"].values()) * fraction / 100),
                        )
                        self.assertLessEqual(
                            group["full_correction_share"],
                            row["children_full_correction_share"],
                        )

    def check_lattice(self, level):
        base = load(f"h{level}-face-bound.json")
        loose = load(f"h{level}-lattice-bound.json")
        tight = load(f"h{level}-altitude.json")
        for record in (loose, tight):
            self.assertEqual(record["bound_sha256"], sha(f"h{level}-face-bound.json"))
            self.assertEqual(record["marking_sha256"], sha(f"jumps-h{level - 1}.json"))
            self.assertEqual(record["sample_sha256"], base["sample_sha256"])
            for name in ("gravity", "combined", "joint"):
                c = record["coverage"][name]
                self.assertEqual(
                    c["input_upper"], base["coverage"][name]["optimistic_upper"]
                )
                self.assertAlmostEqual(
                    c["input_upper"] - c["additional_excluded"],
                    c["optimistic_upper"],
                    places=11,
                )
                self.assertEqual(c["below_half"], c["optimistic_upper"] < 0.5)
        self.assertGreaterEqual(
            tight["additional_excluded_seeds"], loose["additional_excluded_seeds"]
        )

    def test_h14_lattice_exclusions_keep_admitted_coverage(self):
        self.check_lattice(14)
        for name, c in load("h14-altitude.json")["coverage"].items():
            actual = load("h14-verification.json")["indicators"][name]["fraction"]
            self.assertLessEqual(actual, c["optimistic_upper"])

    def test_h15_face_candidates_and_exact_union(self):
        from fractions import Fraction

        self.check_lattice(15)
        jump = sha("jumps-h14.json")
        data = load("h15-union.json")
        self.assertEqual(data["marking_sha256"], jump)
        self.assertEqual(data["cells"], load("jumps-h14.json")["cells"])
        for key, name in (("continuous", "continuous"), ("witness", "witnesses")):
            branch = data[key]
            receipt = load(f"h15-{name}.json")
            self.assertEqual(branch["receipt_sha256"], sha(f"h15-{name}.json"))
            self.assertEqual(receipt["marking_sha256"], jump)
            self.assertEqual(branch["edges"], receipt["eligible_edges"])
            for case, item in branch["cases"].items():
                edge = Fraction(item["edge_only"]["exact_fraction"])
                union = Fraction(item["with_probes"]["exact_fraction"])
                self.assertLessEqual(edge, union)
                self.assertEqual(float(union), item["with_probes"]["upper"])
                self.assertEqual(union < Fraction(1, 2), case == "gravity")
                self.assertAlmostEqual(
                    float(edge), receipt["full_no_budget_upper"][case]
                )
        self.assertEqual(
            [row["receipt_sha256"] for row in data["probes"]],
            [
                sha(f"h15-{t}.json")
                for t in ("faces18", "faces32", "lattice1", "lattice2")
            ],
        )
        self.assertEqual(
            sha("h15-continuous.json"), load("h15-edge-conflicts.json")["domain_sha256"]
        )

    def test_h15_all_nonedge_parents_accounted_for(self):
        full = load("h15-all-faces.json")
        union = load("h15-union.json")
        self.assertEqual(
            full["seed_count"] + union["continuous"]["edge_parents"] + 135,
            union["cells"],
        )
        self.assertEqual(sum(full["status_counts"].values()), 4 * full["seed_count"])
        self.assertEqual(full["domain_sha256"], sha("h15-continuous.json"))
        self.assertEqual(
            load("h15-deep-altitude.json")["bound_sha256"], sha("h15-deep-faces.json")
        )
        lattice = load("h15-full-lattice.json")
        condition = load("h15-condition.json")
        self.assertEqual(condition["lattice_sha256"], sha("h15-full-lattice.json"))
        self.assertEqual(
            condition["skipped_probe_sha256"],
            [row["probe_sha256"] for row in union["probes"]],
        )
        for record in (lattice, condition):
            self.assertEqual(record["bound_sha256"], sha("h15-all-faces.json"))
            self.assertEqual(record["marking_sha256"], sha("jumps-h14.json"))
            for row in record["coverage"].values():
                self.assertAlmostEqual(
                    row["input_upper"] - row["additional_excluded"],
                    row["optimistic_upper"],
                    places=11,
                )
        for case, row in full["coverage"].items():
            self.assertAlmostEqual(row["untested"], 0.0)
            self.assertEqual(
                row["optimistic_upper"], lattice["coverage"][case]["input_upper"]
            )
            self.assertEqual(
                lattice["coverage"][case]["optimistic_upper"],
                condition["coverage"][case]["input_upper"],
            )

    def test_h15_conflict_prices_replay_independently(self):
        before = load("h15-condition.json")["coverage"]["gravity"]["optimistic_upper"]
        self.assertGreater(before, 0.50)
        for tag, screen, below in (
            ("relaxed", "edge-faces", False),
            ("ceiling", "edge-lattice", True),
        ):
            record = load(f"h15-{tag}.json")
            replay = load(f"h15-{tag}-replay.json")
            for key in (
                "prices_sha256",
                "certificate",
                "gravity",
                "restricted_parents",
                "screen_sha256",
                "domain_sha256",
                "condition_sha256",
                "marking_sha256",
            ):
                self.assertEqual(record[key], replay[key])
            self.assertTrue(replay["verified_saved_prices"])
            self.assertIsNone(replay["iterations"])
            self.assertEqual(record["domain_sha256"], sha("h15-continuous.json"))
            self.assertEqual(record["screen_sha256"], sha(f"h15-{screen}.json"))
            self.assertEqual(record["condition_sha256"], sha("h15-condition.json"))
            self.assertEqual(record["marking_sha256"], sha("jumps-h14.json"))
            self.assertEqual(record["all_faces_sha256"], sha("h15-all-faces.json"))
            s = load(f"h15-{screen}.json")
            self.assertEqual(record["restricted_parents"], s["without_face"])
            cost = record["certificate"]
            total = cost["total_price_units"] + cost["all_shortfall_units"]
            self.assertEqual(cost["fee"], 0)
            self.assertEqual(total, cost["upper_units"])
            result = record["gravity"]
            self.assertEqual(result["incoming_upper"], before)
            self.assertEqual(result["restricted_mass"], s["gravity_without_face"])
            self.assertEqual(total / cost["units"], result["restricted_upper"])
            self.assertAlmostEqual(
                before - result["restricted_mass"] + total / cost["units"],
                result["optimistic_upper"],
                places=11,
            )
            self.assertEqual(result["optimistic_upper"] < 0.5, below)
            self.assertEqual(result["below_half"], below)
        self.assertEqual(
            load("h15-edge-lattice.json")["screen_sha256"], sha("h15-edge-faces.json")
        )

    def test_swap_probe_uses_rejected_pairs_only(self):
        result = load("h15-swaps.json")
        self.assertEqual(result["condition_sha256"], sha("h15-condition.json"))
        self.assertEqual(sum(result["counts"].values()), result["pairs"])
        self.assertEqual(result["pairs"], load("h15-condition.json")["excluded_pairs"])
        self.assertEqual(result["largest_pairs"][0]["outcome"], "zero_volume")
        self.assertLess(result["possible_gravity_fraction"], 0.001)

    def test_fixed_boundary_search_preserves_baseline_and_excludes_targets(self):
        result = load("h15-cavities.json")
        self.assertEqual(result["swaps_sha256"], sha("h15-swaps.json"))
        self.assertEqual(result["source_assembly_sha256"], sha("h14-assembly.json"))
        self.assertEqual(result["marking_sha256"], sha("jumps-h14.json"))
        swaps = load("h15-swaps.json")["largest_pairs"]
        self.assertEqual(len(result["groups"]), 2)
        for group, pair in zip(result["groups"], swaps[:2], strict=True):
            self.assertEqual(
                group["tetrahedra_examined"], math.comb(group["vertices"], 4)
            )
            self.assertEqual(
                group["original"]["surviving_candidates"], group["old_cells"]
            )
            self.assertEqual(group["original"]["missing_boundary_faces"], 0)
            self.assertEqual(group["unrestricted"]["missing_boundary_faces"], 0)
            self.assertEqual(
                sorted(map(int, group["without_individual_cell"])),
                pair["zero_based_parents"],
            )
            for trial in group["without_individual_cell"].values():
                self.assertGreater(trial["missing_boundary_faces"], 0)
