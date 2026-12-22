import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from ifx import device,finishing,editor,prepare


class StudioFinish(unittest.TestCase):
    def test_private_journal(self):
        with patch.dict(os.environ,IFX_LOCAL_ONLY='1'),patch('ifx.direction.research') as net,patch('ifx.sources.lookup') as search:
            p=editor.edit('seven wins voice=female cut=friction research=off')
            net.assert_not_called()
            search.assert_not_called()
        self.assertEqual(p['performance'],'female')
        packed=prepare.portable(p)
        self.assertEqual(prepare.unpack(packed)['cues'][6]['ledger'],6)
        packed['shots'][0]['line']='Other story'
        with self.assertRaises(ValueError):
            prepare.unpack(packed)

    def test_intro(self):
        for lines in [('Hey everyone!', 'And more.'), ('Gold?', 'Gold!'), ('Follow us for more', 'Test.')]:
            with self.assertRaises(ValueError):
                finishing.review([dict(line=line) for line in lines])

    def test_timing(self):
        result=finishing.captions(dict(fps=60,cues=[dict(start=3597,frames=60,voice_seconds=.8,line='Seven.')]))
        self.assertIn('00:01:00,075 --> 00:01:00,950',result)

    def test_worker_error(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/'studio.log').write_text('Private content. Local planner unavailable.')
            self.assertEqual(device.failure_code(folder,ValueError()),'Run_Connect-Qwen')

    def test_media_limit(self):
        with self.assertRaises(ValueError):
            finishing.prepare_media(['one','two'],None,None,1)
