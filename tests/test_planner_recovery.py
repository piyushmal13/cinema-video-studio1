"""Windows fallback tests with no inference, service, credentials or network."""
import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from ifx import compat, qwen


class PlannerRecovery(unittest.TestCase):
    def setUp(self):
        for fn in (compat.native,compat.ready):
            fn.cache_clear()
            self.addCleanup(fn.cache_clear)
        self.marker=Mock()
        self.marker.is_file.return_value=True
        self.exe=str(Path.cwd().parent/'ollama.exe')
        for p in (patch.object(sys,'platform','win32'),
                  patch.object(compat,'CONNECTED',self.marker),
                  patch.object(compat.shutil,'which',return_value=self.exe),
                  patch.dict(os.environ,IFX_DEVICE='private',IFX_PAIR='private',PROMPT='private',
                             IFX_PLANNER='auto',OLLAMA_HOST='',IFX_CPU_THREADS='3',IFX_QWEN_CONTEXT='5120')):
            p.start()
            self.addCleanup(p.stop)
        self.info={'details':{'format':'gguf'}}
        self.answer={'done':True,'response':'{"approved":true}'}

    def test_ctypes_cpu_error_recovers_on_demand_without_console_or_prompt_leak(self):
        fault=Mock(returncode=1,stderr=b'private OSError: WinError 0xc000001d')
        responses=[ConnectionRefusedError(),ConnectionRefusedError(),self.info,self.answer]
        output=io.StringIO()
        with patch.object(subprocess,'run',return_value=fault) as probe, \
             patch.object(subprocess,'Popen') as launch,patch.object(compat.time,'sleep'), \
             patch.object(os,'process_cpu_count',create=True,return_value=12), \
             patch.object(compat,'post',side_effect=responses) as post, \
             contextlib.redirect_stdout(output):
            launch.return_value.poll.return_value=None
            self.assertTrue(qwen.ask('review','system','private',5)['approved'])
        self.assertIn('0xC000001D',output.getvalue())
        self.assertNotIn('private',output.getvalue())
        launch.assert_called_once()
        self.assertEqual(launch.call_args.args[0],[self.exe,'serve'])
        for child in (probe,launch):
            options=child.call_args.kwargs
            self.assertEqual(options['creationflags'],getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.assertFalse(set(options['env']) & {'IFX_DEVICE','IFX_PAIR','PROMPT'})
        env=launch.call_args.kwargs['env']
        self.assertEqual(env['OLLAMA_HOST'],'127.0.0.1:11434')
        self.assertEqual(env['OLLAMA_NO_CLOUD'],'1')
        self.assertEqual([c.args[0] for c in post.call_args_list],['show','show','show','generate'])
        request=post.call_args.args[1]
        self.assertTrue(request['raw'])
        self.assertIn('<|im_start|>system',request['prompt'])
        self.assertIn('<|im_start|>user',request['prompt'])
        self.assertFalse(request['model'].endswith(':local'))
        self.assertEqual(request['options']['num_thread'],3)
        self.assertEqual(request['options']['num_ctx'],5120)
        self.assertEqual(request['keep_alive'],0)

    def test_no_service_launch_for_probe_unconfigured_or_custom_host(self):
        with patch.object(subprocess,'Popen') as launch, \
             patch.object(compat,'post',side_effect=ConnectionRefusedError):
            with self.assertRaisesRegex(RuntimeError,'Local planner unavailable'):
                compat.ready()
            self.marker.is_file.return_value=False
            with self.assertRaises(RuntimeError):
                compat.ready(autostart=True)
            self.marker.is_file.return_value=True
            os.environ['OLLAMA_HOST']='127.0.0.1:11435'
            with self.assertRaises(RuntimeError):
                compat.ready(autostart=True)
            launch.assert_not_called()

    def test_existing_service_is_never_replaced(self):
        with patch.object(subprocess,'Popen') as launch, \
             patch.object(compat,'post',side_effect=[ValueError('404'),self.info,self.answer]) as post:
            with self.assertRaises(RuntimeError):
                compat.ready(autostart=True)
            compat.local_chat('intent','system','brief',{})
            self.assertEqual(post.call_args.args[1]['keep_alive'],'1m')
            launch.assert_not_called()

    def test_failed_start_stops_retrying_without_sending_prompt(self):
        with patch.object(subprocess,'Popen') as launch,patch.object(compat.time,'sleep'), \
             patch.object(compat,'post',side_effect=ConnectionRefusedError) as post:
            launch.return_value.poll.return_value=1
            with self.assertRaisesRegex(RuntimeError,'Local planner unavailable'):
                compat.local_chat('intent','system','private',{})
            launch.assert_called_once()
            self.assertEqual([c.args[0] for c in post.call_args_list],['show','show'])

    def test_caps_survive_invalid_settings_and_small_cpu(self):
        with patch.object(os,'process_cpu_count',create=True,return_value=2):
            os.environ.update(IFX_CPU_THREADS='bad',IFX_QWEN_CONTEXT='bad')
            self.assertEqual(qwen.limits(),(1,7168))
            os.environ.update(IFX_CPU_THREADS='0',IFX_QWEN_CONTEXT='99999')
            self.assertEqual(qwen.limits(),(1,8192))
