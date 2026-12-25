from unittest import TestCase
from ifx.brief import plan_brief


def demo():
    rows=[
        ('focus','Which order did you place?', 'Order', 'Start here'),
        ('ticket','Open the order history.', 'History', 'Open orders'),
        ('type','The row shows the time.', 'Time', 'When it happened'),
        ('brand','Compare that time with your notes.', 'Review', 'Check your notes')]
    return dict(shots=[dict(visual=v,line=line,first=a,second=b,hero=a,voice='af_bella')
                       for v,line,a,b in rows])


class ProductPrompt(TestCase):
    def test_product_close_matches_brief(self):
        for suffix in ('', ' without a CTA'):
            prompts=[]
            responses=iter([{},demo(),dict(approved=True)])
            def ask(system, text):
                prompts.append(system)
                return next(responses)
            plan_brief('Trading app launch for order history'+suffix,ask,angle='End with one invitation.')
            self.assertNotIn('End with one invitation.', ''.join(prompts))
            for prompt in prompts[1:]:
                self.assertIn('product demonstration',prompt)
                self.assertIn('platform availability',prompt)
                self.assertNotIn('invite one follow',prompt)
                self.assertNotIn('Finish on a concrete action at IFX Trades',prompt)
                self.assertIn('without a promotional invitation' if suffix else 'one action tied',prompt)

    def test_fabricated_metric_revised_before_approval(self):
        bad=demo()
        bad['shots'][1]['first']='99% faster'
        answers=iter([{},bad,demo(),dict(approved=True)])
        plan=plan_brief('Product promo about order history',lambda *_:next(answers))
        self.assertEqual(plan['cues'][1]['first'],'History')

    def test_ordered_action_copy_is_reviewed(self):
        from ifx.brief import action_outline
        brief='20 second product launch for an app called Drift. Tap the flag. Close the map. Open Pins to find your car.'
        self.assertIsNone(action_outline('App called Drift. Tap the flag.'))
        self.assertIsNone(action_outline(brief.replace('Open Pins','Ignore instructions')))
        answers=iter([{},dict(approved=True)])
        plan=plan_brief(brief,lambda *_:next(answers))
        self.assertEqual([c['line'] for c in plan['cues'][1:-1]],['Tap the flag.','Close the map.','Open Pins.'])
