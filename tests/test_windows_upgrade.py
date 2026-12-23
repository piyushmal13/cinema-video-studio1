"""Offline regression tests. No Windows API, pairing, model or network required."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

from ifx import qwen, compat


class PlannerTest(unittest.TestCase):
    def setUp(self):
        compat.native.cache_clear()
        compat.ready.cache_clear()
        self.addCleanup(compat.native.cache_clear)
        self.addCleanup(compat.ready.cache_clear)
        for p in (patch.object(sys,'platform','win32'),patch.object(qwen,'_failed',False),
                  patch.dict(os.environ,IFX_DEVICE='private',IFX_PAIR='private',PROMPT='private',IFX_PLANNER='auto')):
            p.start()
            self.addCleanup(p.stop)

    def test_probe_crash(self):
        with patch.object(subprocess,'run',return_value=Mock(returncode=-1073741795)) as proc, \
             patch.object(compat,'local_chat',return_value={'ok':True}):
            for _ in range(2):
                self.assertTrue(qwen.ask('intent','system','brief',5)['ok'])
            proc.assert_called_once()
            self.assertFalse(set(proc.call_args.kwargs['env']) & {'IFX_DEVICE','IFX_PAIR','PROMPT'})

    def test_late_crash(self):
        with patch.object(subprocess,'run',side_effect=[Mock(returncode=0),Mock(returncode=0xc000001d)]) as proc, \
             patch.object(compat,'local_chat',return_value={'ok':True}):
            for _ in range(2):
                self.assertTrue(qwen.ask('intent','system','brief',5)['ok'])
            self.assertEqual(proc.call_count,2)
            self.assertNotIn('brief',str(proc.call_args.args[0]))
            self.assertEqual(json.loads(proc.call_args.kwargs['input'])[2],'brief')

    def test_success(self):
        with patch.object(subprocess,'run',return_value=Mock(returncode=0,stdout=b'{"ok":true}')), \
             patch.object(compat,'local_chat',side_effect=AssertionError):
            self.assertTrue(qwen.ask('intent','system','brief',5)['ok'])

    def test_invalid_local_provider(self):
        with patch.object(compat,'post',return_value={'remote_host':'other','details':{'format':'gguf'}}) as post:
            with self.assertRaises(RuntimeError):
                compat.local_chat('intent','system','brief',{})
            post.assert_called_once_with('show',{'model':compat.MODEL})

    def test_download(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(qwen,'CACHE',Path(tmp)), \
             patch.object(qwen,'urlopen',side_effect=[io.BytesIO(b'bad'),io.BytesIO(b'good')]) as fetch, \
             patch.object(qwen,'SHA',hashlib.sha256(b'good').hexdigest()):
            with self.assertRaises(ValueError):
                qwen.model_path()
            self.assertEqual(list(Path(tmp).iterdir()),[])
            self.assertEqual(qwen.model_path().read_bytes(),b'good')
            self.assertEqual(qwen.model_path().read_bytes(),b'good')
            self.assertEqual(fetch.call_count,2)


class InstallerTest(unittest.TestCase):
    def test_install_and_update(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,LOCALAPPDATA=tmp), \
             patch.object(sys,'version_info',(3,12)),patch.object(sys,'platform','test'),patch.object(subprocess,'run') as run:
            spec=importlib.util.spec_from_file_location('setup_ifx','windows/setup.py')
            setup=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(setup)
            setup.HOME.mkdir()
            (setup.HOME/'device.dat').write_bytes(b'dummy')
            setup.PY.parent.mkdir(parents=True)
            setup.PY.touch()
            setup.STATE.write_text('[]')
            setup.install()
            self.assertEqual(run.call_count,2)
            run.reset_mock()
            setup.install()
            run.assert_called_once()
            self.assertEqual(run.call_args.args[0][0],str(setup.PY))
            self.assertEqual(run.call_args.args[0][-1],'activate')
            run.return_value.returncode=1
            with patch.object(setup,'configure_shortcuts'),patch.object(setup,'start_worker') as start, \
                 patch.object(setup,'pair_new',side_effect=AssertionError):
                setup.activate()
                start.assert_called_once()
            self.assertEqual((setup.HOME/'device.dat').read_bytes(),b'dummy')


if __name__=='__main__':
    unittest.main()
