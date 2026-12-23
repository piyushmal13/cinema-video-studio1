import os
from unittest import TestCase
from unittest.mock import patch,Mock
from ifx import runtime,brief


class WindowsRuntime(TestCase):
    def test_preview_fallback_and_master(self):
        with patch.object(runtime.sys,'platform','win32'), patch.dict(os.environ,IFX_PREVIEW_ENCODER='auto'), \
                patch.object(runtime.subprocess,'run') as run:
            self.assertIn('h264_amf',runtime.video_encoder('ffmpeg',False,True))
            self.assertEqual(run.call_args.kwargs['creationflags'],runtime.HIDDEN)
            run.side_effect=OSError
            self.assertIn('libx264',runtime.video_encoder('ffmpeg',False,True))
            self.assertIn('libx264',runtime.video_encoder('ffmpeg',True,True))
            self.assertIn('libx264',runtime.video_encoder('ffmpeg',False,False))
            self.assertEqual(run.call_count,2)

    def test_wait_and_release_on_error(self):
        event=Mock(WAIT_TIMEOUT=258,INFINITE=-1)
        event.WaitForSingleObject.side_effect=[258,0]
        with patch.object(runtime.sys,'platform','win32'),patch.dict('sys.modules',win32event=event):
            with self.assertRaises(ValueError),runtime.render_slot():
                raise ValueError
        event.ReleaseMutex.assert_called_once_with(event.CreateMutex.return_value)
        event.CreateMutex.return_value.Close.assert_called_once()

    def test_schema_fillers_blocked_before_render(self):
        for field,value in [('line','line1'),('first','first 2'),('second','second3'),('hero','hero_4')]:
            shots=[dict(visual=v,first='A wheel',second='Spinning',hero='Spoke',voice='af_bella',
                        line='Watch the wheel turn '+str(i)) for i,v in enumerate(['type','focus','ticket','brand'])]
            shots[0][field]=value
            with self.assertRaisesRegex(ValueError,'placeholder'):
                brief.validate_shots(dict(shots=shots))
