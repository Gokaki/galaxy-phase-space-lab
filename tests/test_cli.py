"""Check simulation previews, early input errors and verifier allocation limits."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
import h5py

ROOT = Path(__file__).resolve().parents[1]


class EntryTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory(prefix='cli-test-', dir=ROOT / 'runs')
        self.base = Path(self.scratch.name)
        self.relative = self.base.relative_to(ROOT)

    def tearDown(self):
        self.scratch.cleanup()

    def command(self, script, *args):
        return subprocess.run([sys.executable, '-B', str(ROOT / 'scripts' / script), *map(str, args)],
                              cwd=ROOT, capture_output=True, text=True, timeout=20)

    def test_disk_preview_shows_effective_schedule(self):
        output = self.relative / 'new-parent' / 'disk'
        result = self.command('run_small.py', 'disk', '--particles', 8, '--orbits', .21,
                              '--self-gravity', '--output', output, '--dry-run')
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan['integration_steps'], 17)
        self.assertEqual(plan['effective_inner_orbits'], .2125)
        self.assertEqual(plan['archive_budget']['full_snapshot_count'], 6)
        self.assertFalse((ROOT / output).parent.exists())

    def test_invalid_inputs_leave_no_parent(self):
        for flags in [('--orbits', 'nan'), ('--orbits', '.00001'), ('--particles', '0'),
                      ('--steps-per-orbit', '19'), ('--softening-au', '-1'),
                      ('--save-every-orbits', '0'), ('--save-every-orbits', '1'),
                      ('--max-output-gib', '1e-20'), ('--particles', '1000000')]:
            with self.subTest(flags=flags):
                output = self.relative / 'not-created' / 'disk'
                result = self.command('run_small.py', 'disk', *flags, '--output', output)
                self.assertEqual(result.returncode, 2)
                self.assertFalse((ROOT / output).parent.exists())

    def test_existing_and_symbolic_destinations(self):
        for name, symlink in [('existing', False), ('link', True)]:
            output = self.relative / name
            absolute = ROOT / output
            if symlink:
                absolute.symlink_to(self.base / 'missing', target_is_directory=True)
            else:
                absolute.mkdir()
                (absolute / 'keep.txt').write_text('keep')
            result = self.command('run_small.py', 'disk', '--output', output, '--dry-run')
            self.assertEqual(result.returncode, 2)
            if not symlink:
                self.assertEqual((absolute / 'keep.txt').read_text(), 'keep')

    def test_optional_dependency_preview_and_missing_dependency(self):
        output = self.relative / 'hernquist'
        result = self.command('run_small.py', 'hernquist', '--output', output, '--dry-run')
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan['required_dependency'], 'AGAMA')
        self.assertFalse((ROOT / output).exists())
        if not plan['dependency_available']:
            result = self.command('run_small.py', 'hernquist', '--output', output)
            self.assertEqual(result.returncode, 2)
            self.assertIn('AGAMA', result.stderr)
            self.assertFalse((ROOT / output).exists())

    def test_verifier_rejects_large_shape_before_loading_arrays(self):
        archive = self.base / 'large-shape.h5'
        with h5py.File(archive, 'w') as handle:
            handle.create_dataset('particles/mass', shape=(100000,), dtype='f8', chunks=True)
            handle.create_dataset('snapshots/full/position', shape=(1, 100000, 3), dtype='f8', chunks=True)
        result = self.command('verify_run.py', archive, '--dry-run')
        self.assertEqual(result.returncode, 2)
        self.assertIn('100000 particles', result.stderr)
        self.assertLess(archive.stat().st_size, 100000)

    def test_verifier_reports_missing_dataset(self):
        archive = self.base / 'incomplete.h5'
        with h5py.File(archive, 'w'):
            pass
        result = self.command('verify_run.py', archive, '--dry-run')
        self.assertEqual(result.returncode, 2)
        self.assertIn('error:', result.stderr)


if __name__ == '__main__':
    unittest.main()
