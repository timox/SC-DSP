"""Test contributions in a temporary catalogue without executing submitted DSP."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]


class ContributionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        shutil.copy(ROOT / 'sync.py', self.root)
        self.catalog = json.loads((ROOT / 'catalog.json').read_text(encoding='utf-8'))
        for fx in self.catalog.get('faustEffects', []):
            for key in ('source', 'descriptor', 'profiles'):
                path = Path(fx[key])
                (self.root / path.parent).mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / path, self.root / path)
        self.mixer = self.root / 'engine/src/contract/sc-dsp.json'
        self.vst = self.root / 'dsp/ScDsp.inc'
        self.faust = self.root / 'engine/src/contract/faust-dsp.json'
        for file in (self.mixer, self.vst, self.faust):
            file.parent.mkdir(parents=True, exist_ok=True)
        self.effect = {
            'id': 'trial.trim', 'uuid': str(uuid.uuid4()), 'name': 'Trial Trim',
            'category': 'Gain', 'source': 'https://github.com/timox/SC-DSP',
            'author': 'Local test', 'license': 'GPL-3.0',
            'description': 'Réglage de niveau', 'expression': 'input * trimDb.dbamp',
            'parameters': [dict(name='trimDb', min=-60, max=0, default=-6,
                                unit='dB', help='Gain de sortie')],
        }
        self.catalog['effects'].append(self.effect)

    def sync(self, *args):
        (self.root / 'catalog.json').write_text(json.dumps(self.catalog), encoding='utf-8')
        return subprocess.run([sys.executable, 'sync.py', '--mixer', '.', '--vst', '.', *args],
                              cwd=self.root, capture_output=True, text=True)

    def test_new_entry_and_stale_snapshots(self):
        result = self.sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.mixer.read_text(encoding='utf-8')),
                         {key: self.catalog[key] for key in ('version', 'effects')})
        cpp = self.vst.read_text(encoding='utf-8')
        for part in ('SC-DSP - Trial Trim', '// @range trimDb -60 0',
                     '{ |input, trimDb| input * trimDb.dbamp }', '0.9f', 'Gain de sortie'):
            self.assertIn(part, cpp)
        native = json.loads(self.faust.read_text(encoding='utf-8'))
        low = native['effects'][0]
        self.assertEqual(low['id'], 'faust.lowend')
        self.assertEqual(low['source'], (ROOT / 'LowEnd/LowEnd.dsp').read_text())
        self.assertEqual(len(low['profiles']), 6)
        boost = next(fx for fx in native['effects'] if fx['id'] == 'faust.lowendboostextended')
        self.assertEqual(boost['source'], (ROOT / 'LowEndBoostExtended/LowEndBoostExtended.dsp').read_text())
        self.assertEqual(self.sync('--check').returncode, 0)
        for file in (self.mixer, self.vst, self.faust):
            original = file.read_bytes()
            file.write_bytes(b'stale')
            self.assertNotEqual(self.sync('--check').returncode, 0)
            self.assertEqual(file.read_bytes(), b'stale')
            file.write_bytes(original)

    def test_refresh_preserves_host_owned_entries_and_admissions(self):
        self.assertEqual(self.sync().returncode, 0)
        snapshot = json.loads(self.mixer.read_text())
        first, second = snapshot['effects'][:2]
        first['vst3'] = True
        second['vst3'] = False
        local = {**self.effect, 'id': 'scmixer.local', 'uuid': str(uuid.uuid4()),
                 'name': 'Local trim', 'source': 'SCMixer · commande de volume', 'vst3': True}
        snapshot['effects'].append(local)
        self.mixer.write_text(json.dumps(snapshot))
        self.catalog['effects'][0]['description'] = 'Description actualisée'
        self.catalog['effects'].remove(self.effect)
        new = {**self.effect, 'id': 'trial.new', 'uuid': str(uuid.uuid4()), 'name': 'New Trim'}
        self.catalog['effects'].append(new)
        self.assertEqual(self.sync().returncode, 0)
        result = json.loads(self.mixer.read_text())['effects']
        self.assertEqual(result[0], {**self.catalog['effects'][0], 'vst3': True})
        self.assertIs(result[1]['vst3'], False)
        self.assertEqual(result[-2], new)
        self.assertEqual(result[-1], local)
        self.assertNotIn(self.effect['id'], {fx['id'] for fx in result})
        self.assertEqual(self.sync('--check').returncode, 0)

    def test_refresh_rejects_identity_conflicts_before_writing(self):
        self.assertEqual(self.sync().returncode, 0)
        snapshot = json.loads(self.mixer.read_text())
        first = snapshot['effects'][0]
        for change in ({'uuid': str(uuid.uuid4())}, {'vst3': 'true'}, {'source': 'SCMixer'}):
            snapshot['effects'][0] = {**first, **change}
            self.mixer.write_text(json.dumps(snapshot))
            before = [file.read_bytes() for file in (self.mixer, self.vst, self.faust)]
            self.assertNotEqual(self.sync().returncode, 0)
            self.assertEqual([file.read_bytes() for file in (self.mixer, self.vst, self.faust)], before)

    def test_reject_invalid_entries_before_writing(self):
        existing = self.catalog['effects'][0]
        for changes in ({'id': existing['id']}, {'uuid': existing['uuid']},
                        {'name': existing['name']}, {'parameters': []},
                        {'expression': 'input * 0.5'}, {'expression': 'input; 0.exit'},
                        {'parameters': [dict(self.effect['parameters'][0], default=1)]}):
            with self.subTest(changes=changes):
                self.catalog['effects'][-1] = {**self.effect, **changes}
                self.assertNotEqual(self.sync().returncode, 0)
                self.assertFalse(self.mixer.exists())
                self.assertFalse(self.vst.exists())
                self.assertFalse(self.faust.exists())

    def test_refresh_preserves_foreign_native_admissions(self):
        self.assertEqual(self.sync().returncode, 0)
        snapshot = json.loads(self.faust.read_text())
        owned = snapshot['effects'].copy()
        low = owned[0]
        foreign = dict(id='scvst.acid01', name='Acid fixture',
                       provenance=dict(repository='timox/SC-VST'))
        snapshot['effects'].append(foreign)
        self.faust.write_text(json.dumps(snapshot))
        self.assertEqual(self.sync().returncode, 0)
        self.assertEqual(json.loads(self.faust.read_text())['effects'], [*owned, foreign])
        self.assertEqual(self.sync('--check').returncode, 0)
        for key in ('id', 'name'):
            snapshot['effects'][-1] = {**foreign, key: low[key]}
            self.faust.write_text(json.dumps(snapshot))
            before = [file.read_bytes() for file in (self.mixer, self.vst, self.faust)]
            self.assertNotEqual(self.sync().returncode, 0)
            self.assertEqual([file.read_bytes() for file in (self.mixer, self.vst, self.faust)], before)

    def test_stale_faust_metadata(self):
        source = self.root / 'LowEnd/LowEnd.dsp'
        source.write_text(source.read_text() + '\n')
        self.assertNotEqual(self.sync().returncode, 0)
        self.assertFalse(self.mixer.exists())
        self.assertFalse(self.faust.exists())
        self.assertFalse(self.vst.exists())


if __name__ == '__main__':
    unittest.main()
