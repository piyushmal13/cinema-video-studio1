import unittest

from scripts.product_motion import direct_product_motion


class PrecisionTests(unittest.TestCase):
    def direct(self, prompt):
        return direct_product_motion([{} for _ in range(6)],
                                     prompt + " app launch. Workflow: Find -> Review",
                                     "commercial")

    def test_formats(self):
        for brief, expected in [('iPhone', 'mobile'), ('backtesting', 'loop'),
                                ('price chart', 'signal'), ('Reel style: loop. Android', 'loop')]:
            motion = [scene['productMotion'] for scene in self.direct(brief)]
            self.assertEqual({m['look'] for m in motion}, {expected})
            self.assertEqual([m['impactFraction'] for m in motion],
                             [.18, .18, .44, .18, .44, .18])

    def test_legacy_and_override(self):
        for prompt in ['Notebook', 'Reel style: classic. iPhone']:
            self.assertNotIn('look', self.direct(prompt)[0]['productMotion'])
