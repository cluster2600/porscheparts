"""Exercise receipt boundaries without building an image or using a registry."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parents[1] / "containers/stack-20261105/build-one-v2.sh"
IMAGE_ID = "sha256:" + "a" * 64


class StackBuildRunnerTests(unittest.TestCase):
    def test_original_runner_matches_both_native_receipts(self):
        original = RUNNER.with_name("build-one.sh")
        digest = hashlib.sha256(original.read_bytes()).hexdigest()
        for image in ("recon", "cad-recode"):
            receipt = RUNNER.with_name(f"{image}-native-validation.json")
            pins = json.loads(receipt.read_text())["source_sha256"]
            self.assertEqual(digest, pins["containers/stack-20261105/build-one.sh"])

    def test_copy_and_from_parents_are_recorded_before_failed_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            recipe = root / "containers/stack-20261105/cad-recode-cad.Dockerfile"
            recipe.parent.mkdir(parents=True)
            recipe.write_text("FROM porscheparts/first:fixture\n"
                              "COPY --from=porscheparts/second:fixture /input /output\n"
                              "COPY --from=porscheparts/first:fixture /input /again\n")
            binaries = root / "bin"
            binaries.mkdir()
            (binaries / "docker").write_text(
                '#!/bin/sh\nif [ "$1 $2" = "image inspect" ]; then\n'
                '  for arg; do :; done\n  printf "%s []\\n" "$arg"\n'
                'else\n  exit 42\nfi\n')
            (binaries / "timeout").write_text('#!/bin/sh\nshift\nexec "$@"\n')
            for path in binaries.iterdir():
                path.chmod(0o755)
            receipts = root / "receipts"
            result = subprocess.run(["bash", str(RUNNER), "cad-recode-cad"], cwd=root,
                                    env={**os.environ, "PATH": f"{binaries}:{os.environ['PATH']}",
                                         "STACK_RECEIPTS": str(receipts),
                                         "STACK_PYTHON_BASE": "porscheparts/python:fixture"},
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 42, result.stderr)
            receipt, = receipts.iterdir()
            self.assertEqual((receipt / "local-parent-images.txt").read_text().splitlines(),
                             ["porscheparts/first:fixture []", "porscheparts/second:fixture []"])
            self.assertEqual((receipt / "build-exit-code.txt").read_text().strip(), "42")
            self.assertEqual((receipt / "base-image.txt").read_text().strip(),
                             "porscheparts/python:fixture []")
            self.assertFalse((receipt / "smoke-exit-code.txt").exists())
            self.assertTrue((receipt / "finished.txt").is_file())

    def run_fake_build(self, name, *, built_id=IMAGE_ID, inspected_id=IMAGE_ID,
                       platform_size="linux/amd64 123", blender_error=False, prepare=None):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        recipe = root / f"containers/stack-20261105/{name}.Dockerfile"
        recipe.parent.mkdir(parents=True)
        recipe.write_text("FROM scratch\n")
        if prepare:
            prepare(root, recipe.parent)
        binaries = root / "bin"
        binaries.mkdir()
        (binaries / "timeout").write_text('#!/bin/sh\nshift\nexec "$@"\n')
        (binaries / "docker").write_text(r"""#!/bin/sh
set -eu
case "$1" in
  build)
    touch build-called
    while [ "$1" != --iidfile ]; do shift; done
    if [ -n "$BUILT_ID" ]; then printf '%s' "$BUILT_ID" > "$2"; fi ;;
  image)
    test "$2" = inspect
    if [ "$5" = porscheparts/python:fixture ]; then
      printf '%s linux/amd64\n' "$BUILT_ID"
      exit 0
    fi
    test -n "$INSPECTED_ID"
    printf '%s %s\n' "$INSPECTED_ID" "$PLATFORM_SIZE" ;;
  run)
    printf '%s\n' "$@" > smoke-args.txt
    # Simulate a Python exception in Blender. Its default exit code is zero.
    if [ "$BLENDER_ERROR" = yes ]; then
      case "$*" in
        *"blender "*"--python-exit-code 1 "*"--python-expr "*) exit 1 ;;
      esac
    fi ;;
  *) exit 43 ;;
esac
""")
        for path in binaries.iterdir():
            path.chmod(0o755)
        receipts = root / "receipts"
        env = {"PATH": f"{binaries}:{os.environ['PATH']}", "STACK_RECEIPTS": str(receipts),
               "STACK_PYTHON_BASE": "porscheparts/python:fixture",
               "BUILT_ID": built_id, "INSPECTED_ID": inspected_id, "PLATFORM_SIZE": platform_size,
               "BLENDER_ERROR": "yes" if blender_error else "no"}
        result = subprocess.run(["bash", str(RUNNER), name], cwd=root, env=env,
                                capture_output=True, text=True)
        receipt, = receipts.iterdir()
        return result, receipt, root / "smoke-args.txt"

    def test_debian_receipt_covers_only_the_selected_packages(self):
        for name, source in (("cad-author-f28", "cad-author"), ("gmsh-mesh-f35", "gmsh"),
                             ("ov-libraries-cpu", "common"), ("scan-mesh-f17", "common")):
            with self.subTest(name=name):
                lines = [f"{hashlib.sha256(pkg.encode()).hexdigest()}  {pkg}\n"
                         for pkg in ("a.deb", "z.deb")]

                def prepare(root, stack):
                    folder = root / "debhouse" / source
                    folder.mkdir(parents=True)
                    for pkg in ("z.deb", "a.deb", "notes.txt"):
                        (folder / pkg).write_bytes(pkg.encode())
                    if source != "common":
                        (stack / f"{source}-system-packages.sha256").write_text("".join(reversed(lines)))

                result, receipt, args = self.run_fake_build(name, prepare=prepare)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((receipt / "debian-packages.sha256").read_text(), "".join(lines))
                self.assertTrue(args.is_file())

    def test_bad_debian_inputs_never_reach_build_or_smoke(self):
        for name, source in (("cad-author-f28", "cad-author"), ("gmsh-mesh-f35", "gmsh"),
                             ("ov-libraries-cpu", "common"), ("scan-mesh-f17", "common")):
            failures = ["empty", "directory", "symlink", "linked-source", "linked-debhouse"]
            if source != "common":
                failures += ["missing", "extra", "changed", "missing-lock"]
            for failure in failures:
                with self.subTest(name=name, failure=failure):
                    def prepare(root, stack):
                        folder = root / "debhouse" / source
                        folder.mkdir(parents=True)
                        for pkg in ("a.deb", "b.deb"):
                            (folder / pkg).write_bytes(b"original")
                        if source != "common" and failure != "missing-lock":
                            digest = hashlib.sha256(b"original").hexdigest()
                            (stack / f"{source}-system-packages.sha256").write_text(
                                f"{digest}  a.deb\n{digest}  b.deb\n")
                        package = folder / "a.deb"
                        if failure in ("empty", "missing", "directory", "symlink"):
                            package.unlink()
                        if failure == "empty":
                            (folder / "b.deb").unlink()
                        elif failure == "directory":
                            package.mkdir()
                        elif failure == "symlink":
                            package.symlink_to("b.deb")
                        elif failure in ("linked-source", "linked-debhouse"):
                            target = folder if failure == "linked-source" else folder.parent
                            target.rename(root / "original")
                            target.symlink_to(root / "original")
                        elif failure == "extra":
                            (folder / "other.deb").write_bytes(b"other")
                        elif failure == "changed":
                            package.write_bytes(b"changed")

                    result, receipt, args = self.run_fake_build(name, prepare=prepare)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse((args.parent / "build-called").exists())
                    self.assertFalse(args.exists())
                    self.assertFalse((receipt / "smoke-exit-code.txt").exists())

    def test_each_smoke_runs_offline_by_immutable_build_id(self):
        for name in ("cad-recode-openclaw", "picogk-m64", "cae-integrated-f33",
                     "free-tools-cloudcompare", "free-tools-salome", "mesh-cfd", "recon",
                     "simready", "cadsim", "warp-geometry", "usd-brep", "jax-fem"):
            with self.subTest(name=name):
                result, receipt, args = self.run_fake_build(name)
                self.assertEqual(result.returncode, 0, result.stderr)
                command = args.read_text().splitlines()
                self.assertIn((receipt / "image-id.txt").read_text(), command)
                self.assertNotIn((receipt / "tag.txt").read_text().strip(), command)
                self.assertIn("--pull=never", command)
                self.assertEqual(command[command.index("--network") + 1], "none")
                self.assertEqual((receipt / "smoke-exit-code.txt").read_text().strip(), "0")

    def test_unverified_build_never_reaches_smoke(self):
        for built, inspected in (("", IMAGE_ID), (IMAGE_ID, ""), ("sha256:short", "sha256:short"),
                                 (IMAGE_ID, "sha256:" + "b" * 64)):
            with self.subTest(built=built, inspected=inspected):
                result, receipt, args = self.run_fake_build("recon", built_id=built, inspected_id=inspected)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(args.exists())
                self.assertFalse((receipt / "smoke-exit-code.txt").exists())
                self.assertTrue((receipt / "finished.txt").is_file())

    def test_unqualified_platform_or_size_never_reaches_smoke(self):
        for details in ("linux/arm64 123", "linux/amd64 0", "linux/amd64", "linux/amd64 1 extra"):
            with self.subTest(details=details):
                result, receipt, args = self.run_fake_build("recon", platform_size=details)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(args.exists())
                self.assertFalse((receipt / "smoke-exit-code.txt").exists())
                self.assertTrue((receipt / "finished.txt").is_file())

    def test_blender_python_error_fails_the_smoke(self):
        for name in ("mesh-cfd", "recon"):
            with self.subTest(name=name):
                result, receipt, _ = self.run_fake_build(name, blender_error=True)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual((receipt / "smoke-exit-code.txt").read_text().strip(), "1")

    def test_unadmitted_image_is_rejected_before_receipts(self):
        with tempfile.TemporaryDirectory() as directory:
            receipts = Path(directory) / "receipts"
            result = subprocess.run(["bash", str(RUNNER), "unadmitted-image"],
                                    env={**os.environ, "STACK_RECEIPTS": str(receipts)},
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse(receipts.exists())
