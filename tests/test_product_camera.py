from importlib.util import find_spec
from unittest import TestCase, skipUnless


class Camera(TestCase):
    @skipUnless(all(find_spec(name) for name in ('numpy','cv2','PIL')), 'renderer dependencies')
    def test_safe_bounds_and_match_cuts(self):
        import numpy as np
        from ifx.device_shot import pose, EDGE
        for side in (-1,1):
            for t in np.linspace(0,4,161):
                for z in (0,46):
                    pts=pose(t,side)(EDGE,z)
                    self.assertTrue((pts>=[60,320]).all() and (pts<=[980,1700]).all())
            for k in (1,2,3):
                np.testing.assert_allclose(pose(k-.001,side)(EDGE,0),pose(k,side)(EDGE,0),atol=.01)

    def test_promo_voice_direction(self):
        from ifx.product import plan
        self.assertEqual(plan([], 'duet')['world'],'product')
