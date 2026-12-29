"""Exercise both F0 command lines without loading NVIDIA libraries or a scene."""
from contextlib import contextmanager, redirect_stdout
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

try:
    import numpy as np
except ImportError:
    np = None


TWINS = Path(__file__).resolve().parents[1] / "twins"
CASES = {"993-door-opener-lever-alsi10mg-f0": 29.0, "993-headlamp-spring-hook-alsi10mg-f0": 17.0}


@unittest.skipIf(np is None, "numpy unavailable")
class RigidScreenRuntimeTests(unittest.TestCase):
    def exercise(self, twin, modern, failure=None):
        events = []
        scene = SimpleNamespace(
            advance_write_floor=lambda ordinal: SimpleNamespace(wait=lambda: events.append("sealed")),
            destroy=lambda: events.append("stage.destroy"),
        )

        def open_usd(stage, path, ordinal, domains):
            self.assertEqual((stage, ordinal, domains), (scene, 1, 2))
            events.append("open")

        population = SimpleNamespace(available=lambda: True, open_usd=open_usd)
        stage = SimpleNamespace(Stage=lambda name: scene, population=population,
                                PopulationDomain=SimpleNamespace(PHYSICS=2),
                                __version__="0.3.0.1791986420" if modern else "0.1.1.355824")
        types = SimpleNamespace(SimObjectType=SimpleNamespace(RIGID_BODY=object()),
                                ObjectScope=SimpleNamespace(ALL=object()))

        @contextmanager
        def vectors(body, attributes, scope):
            self.assertEqual((body, scope), (types.SimObjectType.RIGID_BODY, types.ObjectScope.ALL))
            attribute, = attributes
            self.assertIn(attribute, ("position", "linearVelocity"))
            height = CASES[twin] + (0 if "step" in events else 5)
            values = np.array([[0., 0., height if attribute == "position" else 0.]])
            tensor = SimpleNamespace(numpy=lambda: values) if modern else values
            group = SimpleNamespace(is_delete=False, is_array=False, tensors=[tensor])
            yield SimpleNamespace(groups=[group])
            if modern:
                values.fill(np.nan)  # Detect borrowed views escaping the read block.

        class Physics:
            @staticmethod
            def set_cpu_mode(cpu_only):
                self.assertIs(cpu_only, True)
                events.append("cpu")

            def attach_ovstage(self, stage, *, read_ordinal=1):
                events.append(("attach", stage, read_ordinal))
                return "attach" if modern else None

            def detach_ovstage(self):
                events.append("detach")
                return "detach" if modern else None

            def wait_all(self):
                pass

            def step_sync(self, dt):
                events.append("step")

            if modern:
                def read(self, query, attributes, *, metadata=False):
                    raise TypeError("A type-based read requires read_sync")

                def wait_task(self, task):
                    events.append("wait:" + task)
                    if task == failure:
                        raise RuntimeError(f"{task} failed")

                def is_stage_attached(self, stage=None):
                    return (stage is None or stage is scene) and ("attach", scene, 1) in events and "detach" not in events

                def read_sync(self, object_type, attribute_names, *, scope):
                    return vectors(object_type, attribute_names, scope)

                def destroy(self):
                    events.append("physx.destroy")
            else:
                def read(self, object_type, attribute_names, scope=types.ObjectScope.ALL):
                    return vectors(object_type, attribute_names, scope)

                def release(self):
                    events.append("physx.release")

        version = "0.7.0.74035321" if modern else "0.5.11"
        modules = {"ovphysx": SimpleNamespace(PhysX=Physics, __version__=version),
                   "ovphysx.types": types, "ovstage": stage}
        if modern:
            resources = [Path("PhysxSchema/resources"), Path("OmniUsdPhysicsDeformableSchema/resources")]
            modules["ovphysx.samples.python_samples.schema_support"] = SimpleNamespace(
                physx_schema_paths=lambda: resources)
            population.register_usd_schemas = lambda paths: events.append(list(map(str, paths)))

        script = TWINS / twin / "source/run_ovphysx_rigid_screen.py"
        with tempfile.TemporaryDirectory() as directory, patch.dict(sys.modules, modules):
            report = Path(directory) / "report.json"
            argv = [str(script), "--asset", __file__, "--scene", __file__, "--report", str(report),
                    "--runtime-image-id", "sha256:" + "a" * 64, "--steps", "1"]
            with patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()):
                main = runpy.run_path(str(script))["main"]
                if failure:
                    with self.assertRaisesRegex(RuntimeError, failure + " failed"):
                        main()
                    self.assertFalse(report.exists())
                else:
                    self.assertEqual(main(), 0)
                    result = json.loads(report.read_text())
                    self.assertEqual(result["status"], "PASS")
                    self.assertEqual(result["runtime"]["ovphysx"], version)
                    label = "detach_destroy_stage_destroy_physx" if modern else "detach_destroy_release"
                    self.assertEqual(result["integration_sequence"][-1], label)

        expected = ["cpu"]
        if modern:
            expected.append(list(map(str, resources)))
        expected.extend(["open", "sealed", ("attach", scene, 1)])
        if modern:
            expected.append("wait:attach")
            if failure != "attach":
                expected.append("step")
            expected += ["detach", "wait:detach"]
            if failure != "detach":
                expected.append("stage.destroy")
            expected.append("physx.destroy")
        else:
            expected += ["step", "detach", "stage.destroy", "physx.release"]
        self.assertEqual(events, expected)

    def test_pinned_cpu_runtimes(self):
        for twin in CASES:
            for modern, failure in ((False, None), (True, None), (True, "attach"), (True, "detach")):
                with self.subTest(twin=twin, modern=modern, failure=failure):
                    self.exercise(twin, modern, failure)
