import unittest
from unittest.mock import patch


class AwayReels(unittest.TestCase):
    def test_stock_is_explicit(self):
        from ifx.editor import edit
        with patch('ifx.direction.choose', return_value=({}, '', [])):
            for brief in ('tradebook promo', 'next click'):
                self.assertTrue(edit(brief)['motion_only'])
                self.assertFalse(edit(brief+' footage=stock').get('motion_only'))
                self.assertTrue(edit(brief+' footage=stock footage=off')['motion_only'])

    def test_cloud_uses_recent_story(self):
        from ifx.editor import edit
        from os import environ
        decision=dict(angle='test',cut='clock')
        with patch.dict(environ, IFX_CLOUD='1', IFX_LOCAL_ONLY='0'), patch(
            'ifx.direction.choose', return_value=(decision,'a demo',[dict(hook='old',body='used')])
        ), patch('ifx.editor.plan_brief',return_value=dict(cues=[{}])) as planner:
            edit('a demo research=off')
            self.assertEqual(planner.call_args.kwargs['avoid'],['old'])
            self.assertEqual(planner.call_args.kwargs['avoid_bodies'],['used'])
