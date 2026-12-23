from unittest import TestCase
from unittest.mock import patch
from ifx import editor,night,product
from ifx.stock import CLIPS


class ProductMotion(TestCase):
    def test_generic_product_memory(self):
        recent=[]
        for _ in range(12):
            style=product.approach(recent)
            self.assertNotIn(style,[x['product_style'] for x in recent[-2:]])
            recent.append(dict(product_style=style))

    def test_two_directed_edits_without_remote_planning(self):
        with patch('ifx.direction.choose',return_value=({},'',[])),patch('ifx.editor.plan_brief',side_effect=AssertionError):
            first=editor.edit('Tradebook Pro promo voice=male research=off')
        second=product.plan([{'product_cut':first['product_cut']}],'female')
        self.assertEqual(first['performance'],'male')
        self.assertNotEqual(first['cut'],second['cut'])
        self.assertNotIn('comparison',first['cues'][2])
        self.assertEqual(second['cues'][2]['comparison'],'bars')
        self.assertFalse(set(c['line'] for c in first['cues']) & set(c['line'] for c in second['cues']))
        for p in (first,second):
            self.assertEqual(len({c['clip'] for c in p['cues']}),7)
            self.assertEqual([c['style'] for c in p['cues'][2:6]],['overview','pathA','pathB','compare'])
            self.assertIn('Tradebook Pro',' '.join(c['line'] for c in p['cues']))

    def test_footage_variety_and_repeatability(self):
        for seed in range(100):
            for edition in range(4):
                p=night.schedule(night.story(edition),seed)
                clips=[c['clip'] for c in p['cues']]
                self.assertTrue(set(clips)<=CLIPS.keys())
                self.assertEqual(len(set(clips)),min(11,len(clips)))
                self.assertTrue(all(a!=b for a,b in zip(clips,clips[1:])))
                self.assertEqual(p,night.schedule(night.story(edition),seed))
