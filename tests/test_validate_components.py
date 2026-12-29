import json
import unittest
from copy import deepcopy

from scripts.validate_components import ROOT, source_registry, twin_interfaces, validate_assembly, validate_component


def _load(*parts: str) -> dict:
    return json.loads((ROOT.joinpath(*parts)).read_text(encoding="utf-8"))


class ComponentValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.front = json.loads(
            (ROOT / "catalog" / "components" / "comp-fuchs-37024.013.json").read_text(encoding="utf-8")
        )
        cls.rear = json.loads(
            (ROOT / "catalog" / "components" / "comp-fuchs-37026.013.json").read_text(encoding="utf-8")
        )

    def test_complete_components_are_valid(self) -> None:
        self.assertEqual(validate_component(self.front), [])
        self.assertEqual(validate_component(self.rear), [])

    def test_conversion_flywheel_is_inventory_only(self) -> None:
        product = _load("catalog", "components", "comp-pms-flw-964-102-239-31-lw.json")
        self.assertEqual(validate_component(product), [])
        physical = product["physical"]
        self.assertAlmostEqual(physical["mass"]["value_g"], 11 * 453.59237)
        self.assertIsNone(physical["mass"]["tolerance_g"])
        self.assertEqual([(p["parameter_id"], p["value"], p["unit"]) for p in physical["size_parameters"]],
                         [("FRICTION_TRACK_WIDTH", 41, "mm")])
        self.assertFalse(product["eligibility"]["logical_assembly"])
        self.assertFalse(product["eligibility"]["spatial_check"])
        self.assertEqual(product["geometry"]["master_format"], "none")
        self.assertEqual(product["geometry"]["derived_files"], [])

    def test_aasco_flywheel_keeps_insert_dimensions_and_nominal_mass_separate(self) -> None:
        product = _load("catalog", "components", "comp-aasco-106413-11.json")
        self.assertEqual(validate_component(product), [])
        self.assertEqual(product["vehicle"]["variants"], ["Non-turbo 3.6 L M64, G50 six-speed, OBD II only"])
        self.assertEqual(product["vehicle"]["model_years"], {"from": 1996, "to": 1998})
        physical = product["physical"]
        self.assertEqual(physical["mass"]["source_id"], "SRC-AASCO-106413-11")
        self.assertAlmostEqual(physical["mass"]["value_g"], 14 * 453.59237)
        self.assertIsNone(physical["mass"]["tolerance_g"])
        self.assertIn("13.6 lb", " ".join(product["geometry"]["limitations"]))
        self.assertCountEqual(
            [(p["parameter_id"], p["value"], p["unit"], p["source_id"]) for p in physical["size_parameters"]],
            [("INSERT_OD", 9.5, "in", "SRC-AASCO-HS9565"), ("INSERT_ID", 6.5, "in", "SRC-AASCO-HS9565"),
             ("INSERT_HOLES", 12, "count", "SRC-AASCO-HS9565")],
        )
        self.assertFalse(product["eligibility"]["logical_assembly"])
        self.assertFalse(product["eligibility"]["spatial_check"])
        self.assertEqual(product["geometry"]["master_format"], "none")
        self.assertIsNone(product["geometry"]["interface_accuracy_mm"])

    def test_h1_inventory_keeps_category_dimensions_and_net_mass_separate(self) -> None:
        lamp = _load("catalog", "components", "comp-philips-12258prc1-82985660.json")
        self.assertEqual(validate_component(lamp), [])
        self.assertEqual(lamp["vehicle"]["variants"], ["Standard H1 headlamps without M601 Litronic"])
        self.assertIn({"system": "Philips ordering code", "value": "82985660"}, lamp["identifiers"])
        physical = lamp["physical"]
        self.assertEqual(physical["mass"]["value_g"], 6.255)
        self.assertEqual(physical["mass"]["source_id"], "SRC-PHILIPS-12258PRC1-82985660")
        self.assertEqual([(p["parameter_id"], p["value"], p["unit"], p["source_id"])
                          for p in physical["size_parameters"]],
                         [("H1_E", 25, "mm", "SRC-UNECE-RE5-H1"), ("H1_F", 5, "mm", "SRC-UNECE-RE5-H1")])
        self.assertFalse(lamp["eligibility"]["logical_assembly"])
        self.assertFalse(lamp["eligibility"]["spatial_check"])
        self.assertIsNone(lamp["geometry"]["interface_accuracy_mm"])

    def test_h3_fog_lamp_keeps_the_minimum_out_of_nominal_dimensions(self) -> None:
        lamp = _load("catalog", "components", "comp-philips-12336wvs2-77872730.json")
        self.assertEqual(validate_component(lamp), [])
        self.assertEqual(lamp["vehicle"]["positions"], ["front fog light"])
        self.assertIn({"system": "Philips ordering code", "value": "77872730"}, lamp["identifiers"])
        physical = lamp["physical"]
        self.assertEqual(physical["mass"]["value_g"], 6.38)
        self.assertEqual(physical["mass"]["source_id"], "SRC-PHILIPS-12336WVS2-77872730")
        self.assertEqual([(p["parameter_id"], p["value"], p["unit"], p["source_id"])
                          for p in physical["size_parameters"]], [("H3_E", 18, "mm", "SRC-UNECE-RE5-H3")])
        self.assertFalse(lamp["eligibility"]["logical_assembly"])
        self.assertFalse(lamp["eligibility"]["spatial_check"])
        self.assertIsNone(lamp["geometry"]["interface_accuracy_mm"])

    def test_w5w_uses_net_unit_mass_and_nominal_filament_dimension_only(self) -> None:
        lamp = _load("catalog", "components", "comp-philips-12961cp-8711500490902.json")
        self.assertEqual(validate_component(lamp), [])
        self.assertIn({"system": "EAN1", "value": "8711500490902"}, lamp["identifiers"])
        self.assertEqual(lamp["vehicle"]["positions"], ["side indicator"])
        physical = lamp["physical"]
        self.assertEqual(physical["mass"]["value_g"], 1.13)
        self.assertEqual(physical["mass"]["basis"], "manufacturer")
        self.assertEqual([(p["parameter_id"], p["value"], p["unit"])
                          for p in physical["size_parameters"]], [("W5W_E", 12.7, "mm")])
        self.assertFalse(lamp["eligibility"]["logical_assembly"])
        self.assertFalse(lamp["eligibility"]["spatial_check"])

    def test_schemas_are_valid_json(self) -> None:
        for name in ("component.schema.json", "assembly.schema.json"):
            schema = json.loads((ROOT / "catalog" / "schemas" / name).read_text(encoding="utf-8"))
            self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")

    def test_unknown_mass_source_is_rejected(self) -> None:
        record = deepcopy(self.front)
        record["physical"]["mass"]["source_id"] = "UNKNOWN"
        self.assertTrue(any("mass.source_id" in error for error in validate_component(record)))

    def test_registry_link_must_resolve_to_the_same_document(self) -> None:
        record = deepcopy(self.front)
        record["sources"][0]["registry_source_id"] = "SRC-DOES-NOT-EXIST"
        self.assertTrue(any("is not a registered source" in error for error in validate_component(record)))
        record["sources"][0]["registry_source_id"] = "SRC-FUCHS-993-APPLICATION-LEAFLET-2020"
        self.assertTrue(any("different URL" in error for error in validate_component(record)))

    def test_spatial_check_requires_accuracy(self) -> None:
        record = deepcopy(self.front)
        record["eligibility"]["spatial_check"] = True
        self.assertTrue(any("requires known interface accuracy" in error for error in validate_component(record)))

    def test_positioned_assembly_requires_transforms(self) -> None:
        assembly = json.loads(
            (ROOT / "catalog" / "assemblies" / "asm-993-fuchs-17-wheel-set.json").read_text(encoding="utf-8")
        )
        assembly["status"] = "positioned"
        known = {self.front["component_id"]: self.front, self.rear["component_id"]: self.rear}
        self.assertTrue(any("required for positioned" in error for error in validate_assembly(assembly, known)))

    def test_invalid_component_physical_values_cannot_reach_an_assembly(self):
        for bad in (True, float("nan"), float("inf"), -1, 0):
            with self.subTest(value=bad):
                record = deepcopy(self.front)
                record["physical"]["mass"]["value_g"] = bad
                record["geometry"]["interface_accuracy_mm"] = bad
                record["eligibility"]["spatial_check"] = True
                errors = validate_component(record)
                self.assertTrue(any("mass.value_g" in e for e in errors))
                self.assertTrue(any("accuracy" in e for e in errors))

    def test_iridium_plug_alternatives_keep_their_own_stock_and_mass_sources(self):
        for code, stock, part_number in (("IK22", "5310", "067700-8431"), ("VK22", "5610", "267700-0731")):
            with self.subTest(code=code):
                plug = _load("catalog", "components", f"comp-denso-{code.lower()}-{stock}.json")
                self.assertEqual(validate_component(plug), [])
                identifiers = {item["system"]: item["value"] for item in plug["identifiers"]}
                self.assertEqual(identifiers["DENSO"], code)
                self.assertEqual(identifiers["DENSO stock number"], stock)
                self.assertEqual(identifiers["DENSO part number"], part_number)
                physical = plug["physical"]
                gap = next(p for p in physical["size_parameters"] if p["parameter_id"] == "ELECTRODE_GAP")
                self.assertEqual((gap["value"], gap["unit"], gap["source_id"]), (0.8, "mm", f"SRC-DENSO-PLUG-{stock}"))
                self.assertEqual(physical["mass"], {
                    "value_g": 43, "basis": "distributor_net", "source_id": f"SRC-ARNOLD-CLARK-{code}", "tolerance_g": None,
                })
                self.assertFalse(plug["eligibility"]["logical_assembly"])
                self.assertFalse(plug["eligibility"]["spatial_check"])

    def test_distributor_net_mass_cannot_enter_an_assembly(self):
        plug = _load("catalog", "components", "comp-denso-k22pbr-s-5062.json")
        self.assertEqual(validate_component(plug), [])
        self.assertEqual(plug["physical"]["mass"], {
            "value_g": 43, "basis": "distributor_net", "source_id": "SRC-ARNOLD-CLARK-K22PBRS", "tolerance_g": None,
        })
        for flag in ("logical_assembly", "spatial_check"):
            claimed = deepcopy(plug)
            claimed["eligibility"][flag] = True
            self.assertTrue(any("inventory only" in e for e in validate_component(claimed)))

        front = deepcopy(self.front)
        front["physical"]["mass"]["basis"] = "distributor_net"
        assembly = _load("catalog", "assemblies", "asm-993-fuchs-17-wheel-set.json")
        known = {front["component_id"]: front, self.rear["component_id"]: self.rear}
        self.assertTrue(any("ineligible" in e for e in validate_assembly(assembly, known)))

    def test_distributor_mass_cannot_be_relabelled_or_detached_from_its_source(self):
        plug = _load("catalog", "components", "comp-denso-k22pbr-s-5062.json")
        mass = plug["physical"]["mass"]
        original = mass["source_id"]
        mass["source_id"] = "SRC-DENSO-PLUG-5062"
        self.assertTrue(any("mass.basis" in e for e in validate_component(plug)))
        source = next(s for s in plug["sources"] if s["source_id"] == original)
        linked = dict(source, source_id="LINKED", registry_source_id=original)
        alias = dict(source, source_id="INLINE")
        plug["sources"].extend([linked, alias])
        for identifier in (original, "LINKED"):
            mass.update(source_id=identifier, basis="distributor_net")
            self.assertEqual(validate_component(plug), [])
            mass["basis"] = "manufacturer"
            self.assertTrue(any("mass.basis" in e for e in validate_component(plug)))

        assembly = _load("catalog", "assemblies", "asm-993-fuchs-17-wheel-set.json")
        front = deepcopy(self.front)
        front["sources"].append(alias)
        front["physical"]["mass"]["source_id"] = "INLINE"
        known = {front["component_id"]: front, self.rear["component_id"]: self.rear}
        for url in (source["url"], source["url"] + "?item=5062", "https://example.org/unregistered"):
            alias["url"] = url
            mass.update(source_id="INLINE", basis="distributor_net")
            self.assertTrue(any("mass.basis" in e for e in validate_component(plug)))
            self.assertTrue(any("mass.basis" in e for e in validate_component(front)))
            self.assertTrue(any("ineligible" in e for e in validate_assembly(assembly, known)))

    def test_mass_basis_requires_the_registered_type_and_exact_url(self):
        front = deepcopy(self.front)
        mass = front["physical"]["mass"]
        source = next(s for s in front["sources"] if s["source_id"] == mass["source_id"])
        linked = source["registry_source_id"]
        for basis, kind in (("manufacturer", "manufacturer"), ("official_document", "official"),
                            ("measured", "measured")):
            mass["basis"] = basis
            registry = source_registry().copy()
            registry[linked] = {"url": source["url"], "source_type": kind}
            self.assertEqual(validate_component(front, sources=registry), [])
            registry[linked]["source_type"] = "community"
            self.assertTrue(any("mass.basis" in e for e in validate_component(front, sources=registry)))
            registry[linked].update(source_type=kind, url=source["url"] + "?other")
            self.assertTrue(any("mass.basis" in e for e in validate_component(front, sources=registry)))

    def test_mass_needs_a_net_basis_and_valid_tolerance(self):
        for field, value in (("basis", "shipping_weight"), ("basis", None),
                             ("tolerance_g", -1), ("tolerance_g", float("nan"))):
            with self.subTest(field=field, value=value):
                record = deepcopy(self.front)
                record["physical"]["mass"][field] = value
                self.assertTrue(any(field in e for e in validate_component(record)))

    def test_component_needs_application_and_eligibility(self):
        for key, value in (("generation", "964"), ("variants", []), ("positions", [" "])):
            with self.subTest(key=key):
                record = deepcopy(self.front)
                record["vehicle"][key] = value
                self.assertTrue(any("vehicle" in e for e in validate_component(record)))
        assembly = _load("catalog", "assemblies", "asm-993-fuchs-17-wheel-set.json")
        for flag in ("complete_physical_record", "logical_assembly"):
            with self.subTest(flag=flag):
                front = deepcopy(self.front)
                front["eligibility"][flag] = False
                known = {front["component_id"]: front, self.rear["component_id"]: self.rear}
                self.assertTrue(any("eligib" in e for e in validate_assembly(assembly, known)))

    def test_a_transform_cannot_position_a_pair_of_inventory_proxies(self):
        assembly = _load("catalog", "assemblies", "asm-993-fuchs-17-wheel-set.json")
        known = {c["component_id"]: c for c in (self.front, self.rear)}
        assembly["status"] = "positioned"
        for instance in assembly["instances"]:
            instance["transform"] = [1, 0, 0, 8, 0, 1, 0, 4, 0, 0, 1, 2, 0, 0, 0, 1]
        errors = validate_assembly(assembly, known)
        self.assertTrue(any("quantity" in e for e in errors))
        self.assertTrue(any("spatial_check" in e for e in errors))
        self.assertTrue(any("frame" in e for e in errors))
        self.assertTrue(any("transform_source_id" in e for e in errors))

    def _positioned_fixture(self):
        assembly = _load("catalog", "assemblies", "asm-993-fuchs-17-wheel-set.json")
        # Synthetic values exercise the contract. No actual component is promoted.
        known = {c["component_id"]: deepcopy(c) for c in (self.front, self.rear)}
        assembly["status"] = "positioned"
        assembly["physical_summary"]["mass_g"] /= 2
        sources = assembly["relationship_sources"]
        sources.append({"source_id": "PLACEMENT", "url": "https://example.org/fixture",
                        "accessed_on": "2026-12-20", "claim": "synthetic fixture positions"})
        for i, row in enumerate(assembly["instances"]):
            row.update(quantity=1, frame=f"fixture_{i}", transform_source_id="PLACEMENT",
                       transform=[0, -1, 0, 8, 1, 0, 0, i, 0, 0, 1, 2, 0, 0, 0, 1])
            known[row["component_id"]]["eligibility"]["spatial_check"] = True
            known[row["component_id"]]["geometry"]["interface_accuracy_mm"] = 0.1
        return assembly, known

    def test_positioning_with_individual_frames_and_a_sourced_rigid_transform(self):
        assembly, known = self._positioned_fixture()
        sources = assembly["relationship_sources"]
        row = assembly["instances"][-1]
        self.assertEqual(validate_assembly(assembly, known), [])
        for extra in ({"source_id": "INCOMPLETE"}, dict(sources[-1], url="https://example.org/alternate")):
            with self.subTest(extra=extra):
                self.assertTrue(validate_assembly(dict(assembly, relationship_sources=sources + [extra]), known))
        frame = row["frame"]
        row["frame"] = "fixture_unpositioned "
        self.assertTrue(any("frame" in e for e in validate_assembly(assembly, known)))
        row["frame"] = frame
        row["transform"][1] = 1
        self.assertTrue(any("determinant" in e for e in validate_assembly(assembly, known)))
        row["transform"][1] = -1
        row["transform_source_id"] = "MISSING"
        self.assertTrue(any("transform_source_id" in e for e in validate_assembly(assembly, known)))

    def test_two_copies_cannot_occupy_one_placement_in_the_same_frame(self):
        assembly, known = self._positioned_fixture()
        other = deepcopy(assembly["instances"][0])
        other["instance_id"] = "OTHER_FRONT_WHEEL"
        assembly["instances"].append(other)
        assembly["physical_summary"]["mass_g"] += known[other["component_id"]]["physical"]["mass"]["value_g"]
        self.assertTrue(any("duplicate placement" in e for e in validate_assembly(assembly, known)))
        other["frame"] = "other_axle_frame"
        self.assertEqual(validate_assembly(assembly, known), [])
        other["frame"] = assembly["instances"][0]["frame"]
        other["transform"][3] += 1
        self.assertEqual(validate_assembly(assembly, known), [])

    def test_interface_checked_requires_a_verdict_on_each_linked_interface(self):
        assembly, known = self._positioned_fixture()
        assembly["status"] = "interface_checked"
        errors = validate_assembly(assembly, known)
        for name in ("IF_FRONT_17_HUB", "IF_REAR_17_HUB"):
            self.assertTrue(any(name in e and "missing_data" in e for e in errors))
        twins = deepcopy(twin_interfaces())
        hub = twins["TWIN-993-WHEEL-HUB-INTERFACES-0001"]
        hub["IF_FRONT_17_HUB"]["status"] = "passed"
        for status in ("ready", "partially_satisfied"):
            hub["IF_REAR_17_HUB"]["status"] = status
            self.assertTrue(validate_assembly(assembly, known, twins=twins))
        # A negative result still records an executed check.
        hub["IF_REAR_17_HUB"]["status"] = "failed"
        self.assertEqual(validate_assembly(assembly, known, twins=twins), [])

    def test_interface_checked_cannot_omit_interface_evidence(self):
        assembly, known = self._positioned_fixture()
        twins = deepcopy(twin_interfaces())
        for interface in twins["TWIN-993-WHEEL-HUB-INTERFACES-0001"].values():
            interface["status"] = "passed"
        front, rear = assembly.pop("mounting_relations")
        unlinked = deepcopy(rear)
        del unlinked["counterpart"]["twin_interfaces"]
        empty = deepcopy(rear)
        empty["counterpart"]["twin_interfaces"] = []
        for relations in (None, [], [front], [front, unlinked], [front, empty]):
            record = dict(assembly)
            if relations is not None:
                record["mounting_relations"] = relations
            self.assertEqual(validate_assembly(record, known, twins=twins), [])
            record["status"] = "interface_checked"
            errors = validate_assembly(record, known, twins=twins)
            self.assertTrue(any("interface_checked" in e for e in errors))

    def test_quantity_and_total_cannot_bypass_the_mass_sum(self):
        known = {c["component_id"]: c for c in (self.front, self.rear)}
        assembly = _load("catalog", "assemblies", "asm-993-fuchs-17-wheel-set.json")
        broken = deepcopy(known)
        broken[self.front["component_id"]]["physical"]["mass"]["value_g"] = float("nan")
        self.assertTrue(validate_assembly(assembly, broken))
        assembly["physical_summary"]["mass_g"] = float("nan")
        self.assertTrue(any("mass_g" in e for e in validate_assembly(assembly, known)))
        assembly["physical_summary"]["mass_g"] = 23400
        assembly["instances"][0]["quantity"] = 10**308
        self.assertTrue(validate_assembly(assembly, known))
        assembly["instances"][0]["quantity"] = True
        self.assertTrue(any("quantity" in e for e in validate_assembly(assembly, known)))

    def test_assembly_mass_must_match_component_sum(self) -> None:
        assembly = json.loads(
            (ROOT / "catalog" / "assemblies" / "asm-993-fuchs-17-wheel-set.json").read_text(encoding="utf-8")
        )
        assembly["physical_summary"]["mass_g"] = 1
        known = {self.front["component_id"]: self.front, self.rear["component_id"]: self.rear}
        self.assertTrue(any("does not match component sum" in error for error in validate_assembly(assembly, known)))


class MountingRelationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.known = {}
        for path in sorted((ROOT / "catalog" / "components").glob("*.json")):
            record = json.loads(path.read_text(encoding="utf-8"))
            cls.known[record["component_id"]] = record
        cls.wheels_17 = _load("catalog", "assemblies", "asm-993-fuchs-17-wheel-set.json")

    def _errors(self, assembly: dict, **registries) -> list[str]:
        return validate_assembly(assembly, self.known, **registries)

    def test_all_component_and_assembly_records_are_valid(self) -> None:
        for component_id, record in self.known.items():
            self.assertEqual(validate_component(record), [], component_id)
        for path in sorted((ROOT / "catalog" / "assemblies").glob("*.json")):
            record = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(self._errors(record), [], path.name)

    def test_wheel_sets_record_the_sourced_hub_fastening(self) -> None:
        for name in ("asm-993-fuchs-17-wheel-set.json", "asm-993-fuchs-18-wheel-set.json"):
            relations = _load("catalog", "assemblies", name)["mounting_relations"]
            self.assertEqual({item["instance_ids"][0] for item in relations}, {"FRONT_WHEELS", "REAR_WHEELS"})
            for relation in relations:
                self.assertEqual(relation["fastener"]["thread"], "M14x1.5")
                self.assertEqual(relation["fastener"]["count_per_unit"], 5)
                self.assertEqual(relation["tightening_torque"]["value"], 130)
                self.assertEqual(relation["tightening_torque"]["source_id"], "SRC-PORSCHE-WORKSHOP-MANUAL-993")

    def test_relation_instance_must_exist(self) -> None:
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relations"][0]["instance_ids"] = ["SPARE_WHEEL"]
        self.assertTrue(any("unknown instance SPARE_WHEEL" in error for error in self._errors(assembly)))

    def test_fastener_count_must_equal_the_sourced_component_parameter(self) -> None:
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relations"][0]["fastener"]["count_per_unit"] = 4
        self.assertTrue(any("is not the BOLT_COUNT count" in error for error in self._errors(assembly)))

    def test_fastener_count_needs_a_parameter(self) -> None:
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relations"][0]["fastener"]["count_parameter_id"] = None
        self.assertTrue(any("must name the component parameter" in error for error in self._errors(assembly)))

    def test_unknown_count_and_torque_stay_null(self) -> None:
        assembly = deepcopy(self.wheels_17)
        relation = assembly["mounting_relations"][0]
        relation["fastener"]["count_per_unit"] = None
        relation["fastener"]["count_parameter_id"] = None
        relation["tightening_torque"] = None
        self.assertEqual(self._errors(assembly), [])

    def test_torque_must_match_the_cited_manual_value(self) -> None:
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relations"][0]["tightening_torque"]["value"] = 120
        self.assertTrue(any("does not state 120 Nm" in error for error in self._errors(assembly)))

    def test_torque_thread_must_match_the_cited_manual_value(self) -> None:
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relations"][0]["fastener"]["thread"] = "M12x1.5"
        self.assertTrue(any("is for thread" in error for error in self._errors(assembly)))

    def test_torque_rejects_unknown_manual_value(self) -> None:
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relations"][0]["tightening_torque"]["measurement_refs"][0]["value_id"] = "MNL-TORQUE-9999"
        self.assertTrue(any("not in MEAS-MANUAL-993-ALL" in error for error in self._errors(assembly)))

    def test_torque_rejects_unreviewed_ocr(self) -> None:
        measurements = {
            "MEAS-FAKE": {
                "V1": {
                    "record_type": "torque_spec",
                    "unit": "Nm",
                    "numeric_values": [130.0],
                    "extraction_status": "ocr_unreviewed",
                    "source_id": "SRC-PORSCHE-WORKSHOP-MANUAL-993",
                    "details": {"thread": "M 14x 1.5"},
                }
            }
        }
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relations"][0]["tightening_torque"]["measurement_refs"] = [
            {"measurement_id": "MEAS-FAKE", "value_id": "V1"}
        ]
        errors = self._errors(assembly, measurements=measurements)
        self.assertTrue(any("ocr_unreviewed is not admissible" in error for error in errors))

    def test_relation_sources_must_be_cited_and_registered(self) -> None:
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relations"][0]["fastener"]["source_id"] = "FUCHS-37026-APPROVAL"
        self.assertTrue(any("not cited in source_ids" in error for error in self._errors(assembly)))
        assembly = deepcopy(self.wheels_17)
        assembly["relationship_sources"][-1]["url"] = "https://example.org/manual"
        self.assertTrue(any("URL differs from the catalog/sources record" in error for error in self._errors(assembly)))
        self.assertTrue(any("is not a record in catalog/sources" in error for error in self._errors(assembly, sources={})))

    def test_twin_interface_link_must_resolve(self) -> None:
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relations"][0]["counterpart"]["twin_interfaces"][0]["interface_id"] = "IF_NOWHERE"
        self.assertTrue(any("IF_NOWHERE is not an interface" in error for error in self._errors(assembly)))

    def test_component_counterpart_must_exist(self) -> None:
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relations"][0]["counterpart"] = {"kind": "component", "ref": "COMP-UNKNOWN"}
        self.assertTrue(any("counterpart.ref: unknown component" in error for error in self._errors(assembly)))

    def test_torque_without_a_measurement_value_is_rejected(self) -> None:
        # A typed torque with no cited measurement value must not pass, whatever its value or source.
        for value, source_id in ((999, "SRC-PORSCHE-WORKSHOP-MANUAL-993"), (50, "FUCHS-37024-APPROVAL")):
            assembly = deepcopy(self.wheels_17)
            torque = assembly["mounting_relations"][0]["tightening_torque"]
            torque.update({"value": value, "source_id": source_id, "measurement_refs": [], "corroborated_by": []})
            with self.subTest(value=value, source_id=source_id):
                self.assertTrue(
                    any("must cite at least one measurement value" in error for error in self._errors(assembly))
                )

    def test_torque_schema_requires_a_measurement_value(self) -> None:
        schema = _load("catalog", "schemas", "assembly.schema.json")
        relation = schema["properties"]["mounting_relations"]["items"]["properties"]
        self.assertEqual(relation["tightening_torque"]["properties"]["measurement_refs"]["minItems"], 1)
        self.assertTrue(relation["instance_ids"]["uniqueItems"])

    def test_twin_interface_link_must_match_the_axle_and_size(self) -> None:
        for interface_id in ("IF_REAR_18_HUB", "IF_REAR_17_HUB", "IF_FRONT_18_HUB"):
            assembly = deepcopy(self.wheels_17)
            assembly["mounting_relations"][0]["counterpart"]["twin_interfaces"][0]["interface_id"] = interface_id
            with self.subTest(interface_id=interface_id):
                self.assertTrue(
                    any(
                        f"{interface_id} does not involve the geometry of COMP-FUCHS-37024.013" in error
                        for error in self._errors(assembly)
                    )
                )

    def test_twin_interface_link_must_be_a_fastener_interface(self) -> None:
        twins = {
            "TWIN-993-WHEEL-HUB-INTERFACES-0001": {
                "IF_FRONT_17_HUB": {
                    "kind": "contact",
                    "geometry_files": {"components/wheels/fuchs/derived/37024.013-interface-proxy.step"},
                },
                "IF_REAR_17_HUB": {
                    "kind": "fastener",
                    "geometry_files": {"components/wheels/fuchs/derived/37026.013-interface-proxy.step"},
                },
            }
        }
        errors = self._errors(deepcopy(self.wheels_17), twins=twins)
        self.assertEqual(
            errors,
            ["mounting_relations[0].counterpart.twin_interfaces: IF_FRONT_17_HUB is a contact interface, not a fastener interface"],
        )

    def test_duplicate_instance_in_a_relation_is_rejected(self) -> None:
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relations"][0]["instance_ids"] = ["FRONT_WHEELS", "FRONT_WHEELS"]
        self.assertIn("mounting_relations[0].instance_ids: duplicate instance FRONT_WHEELS", self._errors(assembly))

    def test_unhashable_ids_are_reported_not_raised(self) -> None:
        mutations = {
            "instance_ids": lambda record: record["mounting_relations"][0].update(instance_ids=[["FRONT_WHEELS"]]),
            "source_ids": lambda record: record["mounting_relations"][0]["source_ids"].append({"id": "X"}),
            "counterpart": lambda record: record["mounting_relations"][0].update(
                counterpart={"kind": "component", "ref": ["COMP-FUCHS-37024.013"]}
            ),
            "twin_id": lambda record: record["mounting_relations"][0]["counterpart"]["twin_interfaces"][0].update(
                twin_id=["TWIN-993-WHEEL-HUB-INTERFACES-0001"]
            ),
            "interface_id": lambda record: record["mounting_relations"][0]["counterpart"]["twin_interfaces"][0].update(
                interface_id={"id": "IF_FRONT_17_HUB"}
            ),
            "measurement_id": lambda record: record["mounting_relations"][0]["tightening_torque"]["measurement_refs"][0].update(
                measurement_id=["MEAS-MANUAL-993-ALL"]
            ),
            "value_id": lambda record: record["mounting_relations"][0]["tightening_torque"]["measurement_refs"][0].update(
                value_id=["MNL-TORQUE-0134"]
            ),
            "component_id": lambda record: record["instances"][0].update(component_id=["COMP-FUCHS-37024.013"]),
            "relationship_source_id": lambda record: record["instances"][0].update(relationship_source_id=["X"]),
            "relationship_sources": lambda record: record["relationship_sources"][0].update(source_id=["X"]),
            "status": lambda record: record.update(status=["logical"]),
        }
        for name, mutate in mutations.items():
            assembly = deepcopy(self.wheels_17)
            mutate(assembly)
            with self.subTest(field=name):
                self.assertTrue(self._errors(assembly))
        component = deepcopy(self.known["COMP-FUCHS-37024.013"])
        component["physical"]["mass"]["source_id"] = ["FUCHS-PRODUCT"]
        component["kind"] = ["aftermarket"]
        errors = validate_component(component)
        self.assertIn("physical.mass.source_id: unknown source", errors)
        self.assertIn("kind: unknown", errors)

    def test_record_local_source_url_must_match_the_component_source(self) -> None:
        assembly = deepcopy(self.wheels_17)
        index = next(
            position
            for position, source in enumerate(assembly["relationship_sources"])
            if source["source_id"] == "FUCHS-37024-APPROVAL"
        )
        assembly["relationship_sources"][index]["url"] = "https://www.fuchsfelge.com/other.pdf"
        self.assertIn(
            f"relationship_sources[{index}].source_id: URL differs from the FUCHS-37024-APPROVAL source of COMP-FUCHS-37024.013",
            self._errors(assembly),
        )

    def test_unknown_assembly_field_is_rejected(self) -> None:
        assembly = deepcopy(self.wheels_17)
        assembly["mounting_relation"] = []
        self.assertTrue(any("unknown fields: mounting_relation" in error for error in self._errors(assembly)))


class ConnectingRodInventoryTests(unittest.TestCase):
    def test_rod_is_inventory_only_with_its_process_gap_recorded(self) -> None:
        rod = _load("catalog", "components", "comp-pauter-993-230-580-1270f.json")
        self.assertEqual(validate_component(rod), [])
        self.assertEqual(rod["geometry"]["master_format"], "none")
        self.assertEqual(rod["geometry"]["derived_files"], [])
        self.assertFalse(rod["eligibility"]["spatial_check"])
        self.assertIsNone(rod["physical"]["mass"]["tolerance_g"])
        self.assertIn("not declared", rod["physical"]["material"]["process"])
        self.assertTrue(any("MEZGER-P010" in item for item in rod["geometry"]["limitations"]))
        # Position numbers are a record convention, not the Porsche cylinder numbering.
        self.assertEqual(rod["vehicle"]["positions"], [f"position_{index}" for index in range(1, 7)])

    def test_rod_set_has_six_instances_and_no_unsourced_relation(self) -> None:
        rod = _load("catalog", "components", "comp-pauter-993-230-580-1270f.json")
        assembly = _load("catalog", "assemblies", "asm-993-pauter-rod-set.json")
        self.assertEqual(validate_assembly(assembly, {rod["component_id"]: rod}), [])
        self.assertEqual(sum(item["quantity"] for item in assembly["instances"]), 6)
        self.assertEqual(assembly["physical_summary"]["mass_g"], 6 * 535)
        self.assertNotIn("mounting_relations", assembly)

    def test_registry_source_id_must_resolve(self) -> None:
        rod = _load("catalog", "components", "comp-pauter-993-230-580-1270f.json")
        self.assertTrue(any("is not a record in catalog/sources" in error for error in validate_component(rod, sources={})))


if __name__ == "__main__":
    unittest.main()
