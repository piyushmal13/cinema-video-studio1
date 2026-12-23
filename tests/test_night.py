import unittest
from unittest.mock import patch
from ifx import night,editor,finishing

class DocumentaryTest(unittest.TestCase):
    def test_twenty_edits(self):
        recent=[]
        for seed in range(20):
            p=night.story()
            night.direct_cut(p,recent,seed)
            self.assertNotIn(p['blocking'],[x['blocking'] for x in recent])
            recent.append(p)
            self.assertEqual(p['cues'][-1]['style'],'sign')
            self.assertTrue(all(c['clip'] and 0<=c['offset']<1 for c in p['cues']))
            self.assertTrue(all(a['style']!=b['style'] for a,b in zip(p['cues'],p['cues'][1:])))
    def test_alternate_scripts(self):
        hooks=set()
        for i in range(4):
            p=night.schedule(night.story(i),seed=3)
            hooks.add(p['cues'][0]['line'])
            finishing.review(p['cues'])
            self.assertEqual(p['cues'][-1]['visual'],'brand')
            self.assertEqual(len({c['shot'] for c in p['cues']}),len(p['cues']))
        self.assertEqual(len(hooks),4)
    def test_no_planning_model(self):
        with patch('ifx.editor.plan_brief',side_effect=AssertionError),patch('ifx.direction.choose',return_value=({},'',[])):
            p=editor.edit('next click')
            self.assertEqual(p['edit_seed'],191)
    def test_stock_not_brief_url(self):
        with self.assertRaises(KeyError):
            night.source('https://example.invalid')
