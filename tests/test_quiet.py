"""Verify worker control offline with no credentials or Windows API calls."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from ifx import login,device


class Quiet(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        for m in (login,device):
            p=patch.object(m,'ROOT',self.home)
            p.start()
            self.addCleanup(p.stop)
        (self.home/'device.dat').write_bytes(b'dummy')

    def test_shortcut_honors_pause(self):
        with patch.dict(os.environ,LOCALAPPDATA=str(self.home)),patch.dict(sys.modules,{'win32com':Mock(),'win32com.client':Mock()}),patch.object(subprocess,'Popen') as launch:
            spec=importlib.util.spec_from_file_location('installer','windows/setup.py')
            mod=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.HOME=self.home
            shell=Mock()
            shell.SpecialFolders.return_value=str(self.home)
            mod.start_worker(shell)
            self.assertTrue(shell.CreateShortcut.return_value.TargetPath.endswith('pythonw.exe'))
            self.assertEqual(launch.call_args.args[0][0],shell.CreateShortcut.return_value.TargetPath)
            (self.home/'worker-paused').touch()
            mod.start_worker(shell)
            self.assertEqual(launch.call_count,1)
            self.assertEqual((self.home/'device.dat').read_bytes(),b'dummy')

    def test_stop_before_claim(self):
        with patch.object(device,'request') as req,patch.object(device.sys,'platform','win32'):
            req.return_value=Mock(status_code=200,content=b'{}')
            req.return_value.json.return_value={'id':'23','brief':'secret'}
            (self.home/'worker-paused').touch()
            self.assertEqual(device.once('url','key',login.report),'stopped')
            req.assert_called_once()

    def test_paused_does_not_poll(self):
        with patch.dict(os.environ,IFX_DEVICE='url#key'),patch.object(device,'once') as poll:
            (self.home/'worker-paused').touch()
            device.run(login.report)
            poll.assert_not_called()

    def test_stale_status(self):
        login.report('Rendering job 2')
        with patch.object(login,'running',return_value=False):
            self.assertTrue(login.describe()[0].startswith('Offline'))
        with patch.object(login,'running',return_value=True):
            self.assertTrue(login.describe()[0].startswith('Running'))
            (self.home/'worker-paused').touch()
            self.assertIn('Stopping',login.describe()[0])

    def test_thread_budget_and_hidden_console(self):
        with patch.object(os,'process_cpu_count',create=True,return_value=24),patch.dict(os.environ,IFX_CPU_THREADS='bad'),patch.object(sys,'executable','pythonw.exe'):
            self.assertEqual(device.renderer_python(),'python.exe')
            self.assertEqual(device.cpu_threads(),'21')
            os.environ['IFX_CPU_THREADS']='5'
            self.assertEqual(device.cpu_threads(),'5')
