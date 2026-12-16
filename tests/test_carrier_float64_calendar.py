"""Check the published 993 carrier recipes without the private slicing runtime."""
import json
from pathlib import Path
import unittest

from scripts import run_part_workflow_v3 as workflow


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'parts/993-eng-carrier-0001/source'
WORKFLOWS = ROOT / 'manufacturing/workflows'


class CarrierCalendarTests(unittest.TestCase):
    def test_layer_517_recipe_matches_its_recorded_inputs(self):
        path = WORKFLOWS / '993-carrier-float64-layer-v1.json'
        receipt = SOURCE / 'process-float64-20261107/validation.json'
        pins = json.loads(receipt.read_text())['repository_sources_sha256']
        self.assertEqual(workflow.sha(path), pins[path.relative_to(ROOT).as_posix()])
        workflow.validate(json.loads(path.read_text()))

    def test_full_recipes_match_the_recorded_bundles(self):
        validation = json.loads((SOURCE / 'process-float64-full-20261107-v4/validation.json').read_text())
        manifests = {row['attempt']: row['source_manifest_sha256']
                     for row in validation['prior_refusals_retained']}
        manifests[4] = validation['source_manifest_sha256']
        for version in range(1, 5):
            with self.subTest(version=version):
                path = WORKFLOWS / f'993-carrier-float64-full-v{version}.json'
                recipe = json.loads(path.read_text())
                workflow.validate(recipe)
                suffix = '' if version == 1 else f'-v{version}'
                bundle = SOURCE / f'process-float64-full-20261107{suffix}'
                manifest = bundle / 'source-manifest.json'
                self.assertEqual(workflow.sha(manifest), manifests[version])
                for stage in recipe['stages']:
                    argv = stage['argv']
                    self.assertEqual(argv[argv.index('--source-manifest-sha256') + 1], manifests[version])
                data = json.loads(manifest.read_text())
                expected = dict(data['repository_sources_sha256'])
                expected[manifest.relative_to(ROOT).as_posix()] = manifests[version]
                for name, digest in data['bundle_sources_sha256'].items():
                    expected[(bundle / name).relative_to(ROOT).as_posix()] = digest
                self.assertEqual(recipe['inputs_sha256'], expected)

    def test_v4_recipe_matches_the_completed_replay(self):
        receipt = ROOT / 'docs/reports/carrier-current-am-full-20261107/public-replay.json'
        recipe = WORKFLOWS / '993-carrier-float64-full-v4.json'
        self.assertEqual(workflow.sha(recipe), json.loads(receipt.read_text())['hashes']['recipe'])
