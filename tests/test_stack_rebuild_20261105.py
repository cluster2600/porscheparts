"""Protect frozen recipes and keep the replacement inventory complete."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
STACK = ROOT / "containers/stack-20261105"


class StackRebuildTests(unittest.TestCase):
    def test_results_cover_current_recipes_and_bind_passing_receipts(self):
        rows = json.loads((STACK / "build-results.json").read_text())["images"]
        self.assertEqual({r["name"] for r in rows}, {p.stem for p in STACK.glob("*.Dockerfile")})
        for row in rows:
            with self.subTest(image=row["name"]):
                digest = hashlib.sha256((ROOT / row["recipe"]).read_bytes()).hexdigest()
                self.assertEqual(row["current_recipe_sha256"], digest)
                if row["passed"]:
                    receipt = next(a for a in row["attempts"] if a["receipt"] == row["current_receipt"])
                    self.assertEqual((receipt["build_exit"], receipt["smoke_exit"]), (0, 0))
                    self.assertEqual(receipt["recipe_sha256"].split()[0], digest)

    def test_refresh_requires_complete_matching_cpu_receipts(self):
        image = "sha256:" + "a" * 64 + " linux/amd64 123"
        for failure, changes in {
            "success": {},
            "build": {"build-exit-code.txt": "1"},
            "smoke": {"smoke-exit-code.txt": "1"},
            "missing_smoke": {"smoke-exit-code.txt": None},
            "interrupted_build": {"build-exit-code.txt": None, "smoke-exit-code.txt": None, "finished.txt": None},
            "ambiguous_latest": {"started.txt": "2026-11-05T00:00:01Z"},
            "stale_recipe": {},
            "missing_image": {"image.txt": None},
            "missing_iid": {"image-id.txt": None},
            "empty_iid": {"image-id.txt": ""},
            "malformed_iid": {"image-id.txt": image},
            "different_image": {"image-id.txt": "sha256:" + "b" * 64},
            "bad_digest": {"image.txt": "sha256:abc linux/amd64 123"},
            "wrong_platform": {"image.txt": image.replace("amd64", "arm64")},
            "empty_image": {"image.txt": image.replace("123", "0")},
            "missing_start": {"started.txt": None},
            "missing_binding": {"recipe.sha256": None},
            "bad_binding": {"recipe.sha256": "corrupt fixture.Dockerfile"},
            "missing_finish": {"finished.txt": None},
            "invalid_date": {"finished.txt": "2026-11-31T00:00:00Z"},
            "reversed_times": {"finished.txt": "2026-11-05T00:00:01Z"},
        }.items():
            with self.subTest(case=failure), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                shutil.copyfile(STACK / "refresh-receipts.py", root / "refresh-receipts.py")
                (root / "fixture.Dockerfile").write_text("FROM scratch\n")
                digest = hashlib.sha256((root / "fixture.Dockerfile").read_bytes()).hexdigest()
                (root / "inventory.json").write_text(
                    '{"recipes":[{"original_recipe":"fixture.Dockerfile"}],"recipe_count":1}')
                for number in (1, 2):
                    receipt = root / "receipts" / f"fixture.{number}"
                    receipt.mkdir(parents=True)
                    files = {
                        "started.txt": f"2026-11-05T00:00:0{number}Z",
                        "finished.txt": f"2026-11-05T00:00:0{number + 1}Z",
                        "recipe.sha256": ("0" * 64 if failure == "stale_recipe" else digest) + " fixture.Dockerfile",
                        "image.txt": image,
                        "image-id.txt": image.split()[0],
                        "build-exit-code.txt": "0",
                        "smoke-exit-code.txt": "0",
                    }
                    if number == 2:
                        files.update(changes)
                    for name, value in files.items():
                        if value is not None:
                            (receipt / name).write_text(value)
                subprocess.run([sys.executable, str(root / "refresh-receipts.py"), str(root / "receipts")],
                               check=True, capture_output=True, text=True)
                row = json.loads((root / "build-results.json").read_text())["images"][0]
                self.assertEqual(row["passed"], failure == "success")
                self.assertEqual(len(row["attempts"]), 2)
                updated = json.loads((root / "inventory.json").read_text())["recipes"][0]
                self.assertEqual(updated["status"], "built_cpu_smoke_passed" if row["passed"] else "prepared_not_passed")

    def test_refresh_preserves_evidence_without_receipts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "refresh-receipts.py"
            shutil.copyfile(STACK / script.name, script)
            (root / "fixture.Dockerfile").write_text("FROM scratch\n")
            originals = {"inventory.json": '{"recipes":[],"recipe_count":0}', "build-results.json": '{"images":[]}'}
            for name, content in originals.items():
                (root / name).write_text(content)
            (root / "empty").mkdir()
            for path in (root / "missing", root / "empty"):
                with self.subTest(path=path.name):
                    result = subprocess.run([sys.executable, str(script), str(path)], capture_output=True)
                    self.assertNotEqual(result.returncode, 0)
                    for name, content in originals.items():
                        self.assertEqual((root / name).read_text(), content)

    def test_partial_refresh_cannot_drop_a_previous_attempt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "refresh-receipts.py"
            shutil.copyfile(STACK / script.name, script)
            (root / "fixture.Dockerfile").write_text("FROM scratch\n")
            (root / "inventory.json").write_text('{"recipes":[],"recipe_count":0}')
            folder = root / "receipts"
            for name in ("first", "second"):
                receipt = folder / f"fixture.{name}"
                receipt.mkdir(parents=True)
                (receipt / "started.txt").write_text("2026-11-05T00:00:00Z")
            command = [sys.executable, str(script), str(folder)]
            subprocess.run(command, check=True, capture_output=True)
            # An in-progress attempt may acquire its exit code after the first refresh.
            first = folder / "fixture.first"
            exit_code = first / "build-exit-code.txt"
            exit_code.write_text("0")
            image = first / "image.txt"
            image.touch()  # The shell creates this before docker inspect writes the ID.
            subprocess.run(command, check=True, capture_output=True)
            image.write_text(f"sha256:{'a' * 64} linux/amd64 100")
            subprocess.run(command, check=True, capture_output=True)
            summaries = [root / name for name in ("build-results.json", "inventory.json")]
            original = [p.read_bytes() for p in summaries]
            self.assertEqual(json.loads(original[0])["images"][0]["attempts"][0]["build_exit"], 0)
            for fault in ("changed_exit", "missing_exit", "missing_attempt"):
                with self.subTest(fault=fault):
                    if fault == "changed_exit":
                        exit_code.write_text("1")
                    elif fault == "missing_exit":
                        exit_code.rename(root / "withheld-exit")
                    else:
                        first.rename(root / "withheld")
                    result = subprocess.run(command, capture_output=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual([p.read_bytes() for p in summaries], original)

    def test_original_recipe_hashes_remain_unchanged(self):
        inventory = json.loads((STACK / "inventory.json").read_text())
        self.assertEqual(inventory["recipe_count"], len(inventory["recipes"]))
        self.assertEqual(len({r["original_recipe"] for r in inventory["recipes"]}), inventory["recipe_count"])
        for row in inventory["recipes"]:
            with self.subTest(recipe=row["original_recipe"]):
                self.assertEqual(hashlib.sha256((ROOT / row["original_recipe"]).read_bytes()).hexdigest(),
                                 row["original_sha256"])

    def test_inventory_covers_existing_recipe_tree(self):
        inventory = json.loads((STACK / "inventory.json").read_text())
        found = set()
        for folder in (ROOT / "containers", ROOT / "twins"):
            for path in folder.rglob("*"):
                if STACK in path.parents or not path.is_file():
                    continue
                if path.name in {"Dockerfile", "Dockerfile.native"} or path.name.endswith(".Dockerfile"):
                    found.add(str(path.relative_to(ROOT)))
        self.assertEqual(found, {r["original_recipe"] for r in inventory["recipes"]})

    def test_copied_topology_program_only_changes_numpy_contract(self):
        original = ROOT / "twins/reference-917-engine/source/build_topology_context_f26.py"
        self.assertEqual((STACK / "build_topology_context_f26.py").read_text(),
                         original.read_text().replace("2.2.6", "2.5.4"))

    def test_python_migration_retains_existing_smoke_assertions(self):
        for name in ("obj-metrology-f15", "boundary-review-f23"):
            with self.subTest(image=name):
                original = (ROOT / "containers" / f"{name}-smoke.py").read_text()
                expected = original.replace("(3, 12)", "(3, 15)").replace("Python 3.12", "Python 3.15")
                self.assertEqual((STACK / f"{name}-smoke.py").read_text(), expected)


if __name__ == "__main__":
    unittest.main()
