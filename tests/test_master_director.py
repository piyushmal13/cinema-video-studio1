import json
import unittest
from unittest.mock import patch

from scripts.master_director import (
    apply_master_direction,
    build_master_direction,
    direction_instruction,
)
from scripts.post_production import build_social_package


class _Identity:
    editing_style = 'kinetic_editorial'
    story_shape = 'myth_bust'
    motion_signature = 'financial_ticker'
    motifs = ('grid_perspective', 'light_sweep')
    topic_kind = 'explainer'


class _Plan:
    hook_type = 'contradiction'
    archetype = 'explainer'
    scene_count = 3
    duration_sec = 31

    @property
    def hook_instruction(self):
        return 'Open with a specific contradiction.'


class MasterDirectorTests(unittest.TestCase):
    def test_local_direction_covers_every_discipline(self):
        direction = build_master_direction(
            'Explain how a shipping port moves cargo', _Identity(), _Plan(),
            3, allow_gemini=False,
        )
        self.assertEqual(direction['source'], 'local-master-director')
        self.assertEqual(direction['durationSec'], 31)
        for key in ('concept', 'script', 'visualSystem', 'camera', 'lighting',
                    'effects', 'editing', 'audio', 'scenes', 'marketing'):
            self.assertIn(key, direction)
        self.assertEqual(len(direction['scenes']), 3)
        self.assertIn('MASTER DIRECTOR BRIEF', direction_instruction(direction))
        self.assertIn('31 seconds total', direction_instruction(direction))
        self.assertIn('SCENE-BY-SCENE PREVIS', direction_instruction(direction))

    def test_local_direction_analyzes_audience_and_avoids_decorative_defaults(self):
        direction = build_master_direction(
            'Create a 30-second vertical Hinglish explainer about how forex spreads work. Explain bid ask mechanics for beginner traders.',
            _Identity(), _Plan(), 7, allow_gemini=False,
        )
        self.assertIn('beginner traders', direction['directorAnalysis']['audience'])
        self.assertEqual(direction['directorAnalysis']['viewerQuestion'], 'How do forex spreads work?')
        self.assertEqual(direction['visualSystem']['medium'], 'hybrid')
        self.assertIn('verified values', direction['visualSystem']['mediumReason'])
        self.assertEqual(direction['effects'], [])
        self.assertTrue(all(scene['effects'] == [] for scene in direction['scenes']))
        self.assertEqual(
            len({scene['visualAction'] for scene in direction['scenes']}), 7,
        )
        self.assertTrue(all(scene['proofObject'] for scene in direction['scenes']))
        risk = next(scene for scene in direction['scenes'] if scene['storyRole'] == 'risk')
        self.assertIn('no unsourced market', risk['proofObject'])

    def test_visual_medium_follows_the_subject_or_explicit_style_request(self):
        story_identity = type('StoryIdentity', (), {
            'topic_kind': 'story', 'editing_style': 'documentary',
            'story_shape': 'field_notes', 'motion_signature': 'quiet', 'motifs': (),
        })()
        story = build_master_direction(
            'A short documentary about a Jaipur craft worker', story_identity,
            _Plan(), 3, allow_gemini=False,
        )
        self.assertEqual(story['visualSystem']['medium'], 'live')

        requested_3d = build_master_direction(
            'Create an explicit 3D animation explaining how an engine works',
            _Identity(), _Plan(), 3, allow_gemini=False,
        )
        self.assertEqual(requested_3d['visualSystem']['medium'], '3d')

    def test_brand_and_production_constraints_reach_the_director_analysis(self):
        direction = build_master_direction(
            'Write the supplied narration about execution costs', _Identity(), _Plan(), 3,
            allow_gemini=False, format_hint='landscape', input_mode='script',
            brand='IFXTRADES', brand_color='#D4AF37',
        )
        analysis = direction['directorAnalysis']
        self.assertEqual(analysis['format'], 'landscape')
        self.assertEqual(analysis['inputMode'], 'script')
        self.assertEqual(analysis['brand'], 'IFXTRADES')
        self.assertIn('16:9', analysis['platform'])
        self.assertIn('#D4AF37', direction['visualSystem']['palette'])
        self.assertIn('supplied/researched context', analysis['evidencePlan'])

    def test_gemini_direction_is_bounded_to_usable_fields(self):
        payload = {
            'concept': {}, 'script': {}, 'visualSystem': {}, 'camera': {},
            'lighting': {}, 'editing': {}, 'audio': {}, 'marketing': {},
            'scenes': [{'index': 0, 'lens': '35mm', 'headline': 'not allowed', 'effects': ['grain']}],
        }
        response = type('R', (), {
            'status_code': 200,
            'json': lambda self: {'candidates': [{'content': {'parts': [{'text': json.dumps(payload)}]}}]},
        })()
        with (
            patch.dict('os.environ', {'GEMINI_API_KEY': 'test-key'}),
            patch('scripts.master_director.requests.post', return_value=response),
        ):
            direction = build_master_direction('A film about ports', _Identity(), _Plan(), 1)
        self.assertTrue(direction['source'].startswith('gemini'))
        storyboard = {'scenes': [{'headline': 'Keep me'}]}
        apply_master_direction(storyboard, direction)
        self.assertEqual(storyboard['scenes'][0]['headline'], 'Keep me')
        self.assertEqual(storyboard['scenes'][0]['lens'], '35mm')
        self.assertEqual(storyboard['scenes'][0]['effects'], ['grain'])

    def test_master_director_marks_sfx_only_for_meaningful_story_events(self):
        identity = type("ProductIdentity", (), {
            "topic_kind": "commercial", "editing_style": "product_film",
            "story_shape": "integration_reveal", "motion_signature": "panel_reveal",
            "motifs": (),
        })()
        plan = type("ProductPlan", (), {
            "hook_type": "contradiction", "archetype": "product_demo",
            "scene_count": 7, "hook_instruction": "Show the fragmented workflow.",
        })()
        direction = build_master_direction("A brokerage software product commercial", identity, plan, 7,
                                           allow_gemini=False)
        beats = direction["editorialBlueprint"]["beats"]
        self.assertEqual(len(beats), 7)
        self.assertLess(sum(1 for beat in beats if beat["sfxRequired"]), 7)
        storyboard = {"scenes": [{"headline": f"Beat {index}"} for index in range(7)]}
        apply_master_direction(storyboard, direction)
        cues = [scene["sfxCue"] for scene in storyboard["scenes"]]
        self.assertEqual(cues[1], "pulse")
        self.assertEqual(storyboard["scenes"][1]["sfxRequired"], False)
        self.assertEqual(storyboard["scenes"][6]["sfxRequired"], True)

    def test_marketing_direction_is_used_by_social_package(self):
        data = {
            'title': 'Port film',
            'narration': ' '.join(['A short explanation about cargo movement.'] * 8),
            'topicKind': 'explainer',
            'format': 'vertical',
            'masterDirection': {
                'marketing': {
                    'caption': 'See the exact mechanism that moves a container.',
                    'hashtags': ['Ports', 'Logistics'],
                    'cta': '',
                }
            },
        }
        package = build_social_package(data)
        self.assertIn('See the exact mechanism', package['caption'])
        self.assertEqual(package['hashtags'], ['#Ports', '#Logistics'])


if __name__ == '__main__':
    unittest.main()
