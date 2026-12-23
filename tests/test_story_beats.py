import io
import json
import os
from unittest import TestCase
from unittest.mock import patch
from contextlib import redirect_stdout
from ifx import qwen
from scripts import telegram_doctor


class StoryBeats(TestCase):
    def test_repeated_screens_and_lost_explanation(self):
        from ifx.brief import check_story
        source=('Show why a moving bicycle spoke blurs. Same wheel, same speed. '
                'The camera records light while its shutter stays open. '
                'A quick exposure catches a sharp spoke. A longer exposure records an arc.')
        lines=['Spoke blurs differently with exposure.', 'Same wheel, same speed, different blur.',
               'Light records motion in two ways.', 'Exposure time changes blur pattern.',
               'Adjust exposure to see blur change.']
        shots=[dict(line=line,first='Spoke moves.',second='Shutter opens.') for line in lines]
        with self.assertRaisesRegex(ValueError,'different concrete detail'):
            check_story(shots,source)
        for shot,first in zip(shots,['Bicycle','Speed','Light','Shutter','Exposure']):
            shot['first']=first
        with self.assertRaisesRegex(ValueError,'concrete cause'):
            check_story(shots,source)
        shots[2]['line']='A quick exposure catches a sharp spoke.'
        shots[3]['line']='Light traces an arc while the shutter stays open.'
        check_story(shots,source)

    def test_numbers_must_come_from_the_subject_or_an_explicit_hypothetical(self):
        from ifx.brief import check_figures
        shot=dict(line='Watch the spokes.',first='Wheel',second='Motion',hero='18')
        with self.assertRaisesRegex(ValueError,'unsupported numbers'):
            check_figures([shot],'A spinning wheel in 18 seconds')
        check_figures([shot],'A wheel with 18 spokes in 20 seconds')
        check_figures([shot],'Use a hypothetical example')

    def test_roles_restore_shot_order(self):
        for n in range(5,17):
            roles=qwen.beats(n)
            self.assertEqual(len(set(roles)),n)
            self.assertEqual(qwen.schemas(n)['draft']['required'][2:],roles)
            reply={k:{'line':k} for k in reversed(roles)}
            with patch.object(qwen,'_request',return_value=reply):
                result=qwen.ask('draft','system','subject',n)
                self.assertEqual([x['line'] for x in result['shots']],roles)
                del reply['answer']
                with self.assertRaises(ValueError):
                    qwen.ask('draft','system','subject',n)

    def test_public_diagnostic_contains_only_states(self):
        url='https://private.invalid'
        reply=dict(url=url,last_error_message='private',allowed_updates=['message'])
        output=io.StringIO()
        with patch.dict(os.environ,TELEGRAM_BOT_TOKEN='private',CINEMA_WORKER_URL=url), \
                patch.object(telegram_doctor,'telegram_api',side_effect=[{'username':'private'},reply]), \
                patch.object(telegram_doctor,'urlopen') as open_url,redirect_stdout(output):
            response=open_url.return_value.__enter__.return_value
            response.read.return_value=b'{"status":"ready","details":"private"}'
            response.status=200
            self.assertEqual(telegram_doctor.main(),0)
        self.assertNotIn('private',output.getvalue())
        self.assertTrue(json.loads(output.getvalue())['webhook_matches_worker'])
