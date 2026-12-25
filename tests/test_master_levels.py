from unittest import TestCase, skipUnless
from importlib.util import find_spec


@skipUnless(all(find_spec(name) for name in ('numpy','cv2','scipy','PIL','moderngl')),
            'Requires IFX renderer dependencies')
class MasterLevels(TestCase):
    def test_center_and_range(self):
        import numpy as np
        from ifx.render import dialogue_levels
        rows=np.array([[.1,.1],[-.1,-.1]])
        level,corr=dialogue_levels(rows,'sample')
        self.assertAlmostEqual(level,-20)
        self.assertAlmostEqual(corr,1)
        self.assertAlmostEqual(dialogue_levels(rows*2,'sample')[0]-level,6.0206,places=4)

    def test_invalid_decode_and_phase(self):
        import numpy as np
        from ifx.render import dialogue_levels,validate_pcm
        for bad in (np.empty((0,2)),np.array([[np.nan,0]]),np.array([[0,np.inf]])):
            with self.assertRaises(ValueError):
                validate_pcm(bad)
        with self.assertRaises(ValueError):
            dialogue_levels(np.array([[.1,-.1],[-.1,.1]]),'sample')
        with self.assertRaises(ValueError):
            dialogue_levels(np.empty((0,2)),'sample')
