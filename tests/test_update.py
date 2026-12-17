"""Offline updater tests. No real GPU, user installation or GitHub token needed."""
import io
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import basalt_update as u


class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'Basalt Test'
        self.binary = self.root / u.EXE
        self.files = {u.EXE: b'old', 'serve/server.py': b'server', 'tools/old': b'old',
                      'bin/cudart64_13.dll': b'cuda', 'models/demo.basalt': b'pack',
                      'Start-Qwen4.bat': b'--kv k8v4', '.basalt-config': b'PORT=8000',
                      'start_qwen4.sh': b'--max-context 32768'}
        for name, data in self.files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.archive = Path(tmp.name) / 'mock.zip'
        with zipfile.ZipFile(self.archive, 'w') as z:
            for name in (u.EXE, 'serve/server.py', 'tools/new', 'requirements.txt'):
                z.writestr('package/' + name, b'new')
        self.sha = u.digest(self.archive)
        def mock_run(cmd, cwd=None):
            if cmd[0] == 'nvidia-smi':
                return '12.0\n'
            if '--version' in cmd:
                return 'v0.7.4' if Path(cmd[0]).read_bytes() == b'new' else 'v0.7.3'
            return '--kv k8v4 --max-context'
        self.enterContext(patch.object(u, 'run', side_effect=mock_run))
        self.enterContext(patch.object(u.subprocess, 'run'))
        self.stop = self.enterContext(patch.object(u, 'ensure_stopped'))
        self.fetch = self.enterContext(patch.object(u, 'curl', side_effect=lambda url, path: shutil.copyfile(self.archive, path)))
        self.real_latest = u.latest
        self.latest = self.enterContext(patch.object(u, 'latest', return_value=('v0.7.4', 'url', self.sha)))

    def original(self):
        for name, data in self.files.items():
            self.assertEqual((self.root / name).read_bytes(), data)
        self.assertFalse((self.root / u.META).exists())

    def test_startup_yes(self):
        with patch.object(sys.stdin, 'isatty', return_value=True), \
             patch.object(sys.stdout, 'isatty', return_value=True), \
             patch('builtins.input', return_value=' Y ') as prompt:
            u.update(self.root, startup=True)
        prompt.assert_called_once()
        self.assertEqual(self.binary.read_bytes(), b'new')
        self.fetch.assert_called_once()

    def test_startup_decline_or_enter(self):
        with patch.object(sys.stdin, 'isatty', return_value=True), \
             patch.object(sys.stdout, 'isatty', return_value=True), \
             patch('builtins.input', side_effect=['n', '', 'other', EOFError]) as prompt:
            for _ in range(4):
                u.update(self.root, startup=True)
        self.assertEqual(prompt.call_count, 4)
        self.fetch.assert_not_called()
        self.original()

    def test_startup_noninteractive(self):
        with patch.object(sys.stdin, 'isatty', return_value=False), patch('builtins.input') as prompt:
            u.update(self.root, startup=True)
        prompt.assert_not_called()
        self.fetch.assert_not_called()
        self.original()

    def test_startup_equal_and_older(self):
        with patch.object(u, 'confirm_update') as prompt:
            for tag in ('v0.7.3', 'v0.7.2'):
                self.latest.return_value = (tag, 'url', self.sha)
                u.update(self.root, startup=True)
        prompt.assert_not_called()
        self.fetch.assert_not_called()

    def test_startup_offline(self):
        self.latest.side_effect = OSError('offline')
        with patch.object(u, 'confirm_update') as prompt:
            u.update(self.root, startup=True)
        prompt.assert_not_called()
        self.fetch.assert_not_called()
        self.original()

    def test_startup_opt_out(self):
        with patch.dict(u.os.environ, {'BASALT_CHECK_UPDATES': '0'}):
            u.update(self.root, startup=True)
        self.latest.assert_not_called()
        self.original()

    def test_update_repeat_offline_rollback(self):
        u.update(self.root, preview=True)
        self.fetch.assert_not_called()
        self.assertFalse((self.root / '.basalt-updates').exists())
        u.update(self.root)
        self.assertEqual(self.binary.read_bytes(), b'new')
        for name in ('models/demo.basalt', '.basalt-config', 'Start-Qwen4.bat', 'start_qwen4.sh'):
            self.assertEqual((self.root / name).read_bytes(), self.files[name])
        if u.WINDOWS:
            self.assertEqual((self.root / 'bin/cudart64_13.dll').read_bytes(), b'cuda')
        u.update(self.root)
        self.fetch.assert_called_once()
        self.latest.side_effect = AssertionError('network during rollback')
        u.update(self.root, rollback=True)
        self.original()

    def test_failed_postcheck_restores(self):
        with patch.object(u,'validate',side_effect=[None, RuntimeError('postcheck')]):
            with self.assertRaisesRegex(RuntimeError,'postcheck'):
                u.update(self.root)
        self.original()

    def test_interrupted_swap(self):
        store = self.root / '.basalt-updates'
        ident = 'f' * 32
        backup = store / ident
        backup.mkdir(parents=True)
        u.write_json(store/'previous.json', dict(id=ident, original=['bin','serve','tools'],
                                                engine=u.digest(self.binary), pending=True))
        (self.root / 'bin').rename(backup / 'bin')
        with self.assertRaisesRegex(RuntimeError, 'Interrupted'):
            u.update(self.root)
        u.update(self.root, rollback=True)
        self.original()

    def test_checksum(self):
        self.latest.return_value = ('v0.7.4','url','0'*64)
        with self.assertRaisesRegex(RuntimeError,'SHA-256'):
            u.update(self.root)
        self.original()

    def test_incompatible_flag(self):
        self.files['Start-Qwen4.bat' if u.WINDOWS else 'start_qwen4.sh'] = b'--unknown-flag x'
        for name, data in self.files.items():
            (self.root / name).write_bytes(data)
        with self.assertRaisesRegex(RuntimeError, 'Unsupported flags'):
            u.update(self.root)
        self.original()

    def test_running(self):
        self.stop.side_effect = RuntimeError('running')
        with self.assertRaisesRegex(RuntimeError, 'running'):
            u.update(self.root)
        self.fetch.assert_not_called()
        self.original()

    def test_no_downgrade(self):
        self.latest.return_value = ('v0.7.2','url',self.sha)
        u.update(self.root)
        self.fetch.assert_not_called()
        self.original()

    def test_ada_release(self):
        (self.root / '.basalt-compute').write_text('8.9')
        with patch.object(u, 'run', side_effect=['8.9\n', 'v0.7.3-ada.5']):
            repo = u.probe_release(self.root, False)[0]
        self.assertEqual(repo, 'KurrynDev13/Basalt-Ada')
        self.latest.assert_called_once_with(repo, startup=False)

    def test_managed_architecture_mismatch(self):
        (self.root / '.basalt-compute').write_text('8.6')
        with self.assertRaisesRegex(RuntimeError, 'GPU mismatch'):
            u.update(self.root)
        self.fetch.assert_not_called()
        self.original()

    def test_missing_release_digest(self):
        self.fetch.side_effect = None
        self.fetch.return_value = dict(tag_name='v0.7.4', assets=[dict(name='basalt-v0.7.4-' + u.SUFFIX)])
        with self.assertRaisesRegex(RuntimeError, 'SHA-256'):
            self.real_latest('jesdga95/basalt')

    def test_tar(self):
        with tarfile.open(self.archive, 'w:gz') as tar:
            for name in [u.EXE, 'serve/server.py']:
                info = tarfile.TarInfo('basalt/' + name)
                info.size = 3
                tar.addfile(info, io.BytesIO(b'new'))
        folder = u.unpack(self.archive, self.root / 'extracted')
        self.assertEqual((folder / u.EXE).read_bytes(), b'new')

    def test_invalid_archive(self):
        with zipfile.ZipFile(self.archive,'w') as z:
            z.writestr('../outside', b'bad')
        with self.assertRaisesRegex(RuntimeError,'Unsafe'):
            u.unpack(self.archive, self.root / 'unpack')


if __name__ == '__main__':
    unittest.main()
