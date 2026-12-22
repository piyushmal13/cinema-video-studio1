"""Offline visual checks. Neither a GL context nor downloaded fonts are required."""
import unittest
from unittest.mock import patch,Mock
from PIL import Image,ImageDraw
from ifx import journal_cut,art


class VisualUpgrade(unittest.TestCase):
    def test_ledger_frames(self):
        cues=journal_cut.plan()['cues']
        self.assertEqual([c['ledger'] for c in cues],list(range(9)))
        self.assertEqual(cues[-1]['visual'],'brand')
        for cue in cues[:-1]:
            images=[]
            for t in (0.,.88):
                layer=Image.new('RGBA',(1080,1920))
                with patch.object(art,'label') as labels:
                    journal_cut.draw(ImageDraw.Draw(layer),cue,t)
                images.append(layer.crop((0,550,1080,1510)).tobytes())
                for call in labels.call_args_list:
                    x,y=call.args[1]
                    self.assertTrue(75<x<950 and 155<y<1560)
            self.assertNotEqual(*images)

    def test_comparison_math(self):
        with patch.object(art,'label') as labels:
            journal_cut._comparison(Mock(),6,.95)
            self.assertTrue({'$70','$90','$20 gap','-$20'} <= {c.args[2] for c in labels.call_args_list})

    def test_keyword_motion_and_brand(self):
        from ifx import film
        f=film.Film.__new__(film.Film)
        f.plan={'cut':'clock'}
        f.stage=Mock()
        f.tint=(1.,1.,1.)
        f.accent='#66eeff'
        cue=dict(first='A',second='B',hero='TEST',visual='type')
        with patch.object(film,'label'):
            f.custom(Mock(),cue,.1,1)
            self.assertEqual(f.stage.draw.call_count,32)
            first=f.stage.draw.call_args_list[0]
            f.stage.reset_mock()
            f.custom(Mock(),cue,.8,2)
            self.assertNotEqual(first,f.stage.draw.call_args_list[0])
            f.stage.reset_mock()
            f.custom(Mock(),dict(cue,visual='brand'),.8,2)
            self.assertEqual(f.stage.draw.call_args.args[:2],('badge','logo'))


if __name__=='__main__':
    unittest.main()
