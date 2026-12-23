import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from ifx import direction, editor


def shots(*lines):
    return [dict(line=line, first='Lens', second='Aperture', hero='Light',
                 visual=visual, voice='af_bella')
            for line,visual in zip(lines, ('focus','ticket','type','brand'), strict=True)]


class StoryHistory(TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, IFX_LOCAL_ONLY='1'))
        self.enterContext(patch.object(direction, 'research', side_effect=AssertionError))
        choose=direction.choose
        self.enterContext(patch.object(direction, 'choose', lambda text: choose(text, self.root)))
        self.history=self.root/'out'/'edits.jsonl'
        self.brief='Aperture cut=macro research=off'
        self.original=shots('Where did the light go?', 'The iris closes.', 'Less light enters.', 'Try it.')

    def test_recut_body_requires_new_demonstration_even_after_critic_approval(self):
        decision,_,_=direction.choose(self.brief)
        direction.remember(decision, dict(cues=self.original), self.root)
        before=self.history.read_text()
        self.assertNotIn('iris', before)
        self.assertNotIn('Where', before)
        recut=shots('What makes this darker?', 'The iris', 'closes, LESS light enters!', 'Check the dial.')
        fresh=shots('Look at the lamp.', 'Keep the shutter speed fixed.',
                    'Open the aperture and the lamp looks brighter.', 'Compare the two frames.')
        ask=Mock(side_effect=[{},dict(shots=recut),dict(approved=True),dict(shots=fresh),dict(approved=True)])
        plan=editor.edit(self.brief, ask)
        self.assertEqual(plan['cues'][1]['line'], fresh[1]['line'])
        self.assertIn('different example', ask.call_args_list[3].args[0])
        self.assertNotIn(json.loads(before)['body'], str(ask.call_args_list))
        self.assertEqual(before, self.history.read_text())  # A draft is not a completed export.

    def test_rotate_proof_under_fixed_cut_and_legacy_history(self):
        self.history.parent.mkdir()
        self.history.write_text('{"cut":"macro","hook":"old"}\n')
        used=[]
        for _ in range(12):
            choice,_,_=direction.choose(self.brief)
            self.assertEqual(choice['cut'],'macro')
            self.assertNotIn(choice['structure'],used[-3:])
            self.assertIn(direction.STRUCTURES[choice['structure']],choice['angle'])
            direction.remember(choice,dict(cues=self.original),self.root)
            used.append(choice['structure'])

    def test_existing_presets_still_work_without_a_model(self):
        ask=Mock(side_effect=AssertionError)
        for i in range(5):
            plan=editor.edit('next click voice=duet',ask)
            self.assertEqual(plan['edition'],i%4)
            self.assertEqual(plan['performance'],'duet')
            direction.remember(plan,plan,self.root)
        for _ in range(2):
            plan=editor.edit('seven wins cut=clock research=off', ask)
            self.assertEqual(plan['cut'],'clock')
            self.assertIn('ledger', plan['cues'][0])
            direction.remember(plan,plan,self.root)
        self.assertNotIn('structure', self.history.read_text())
