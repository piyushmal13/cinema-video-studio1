import os
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from scripts.smart_framing import frame_image, target_size


class SmartFramingTests(unittest.TestCase):
    @staticmethod
    def _sample(width: int, height: int) -> Image.Image:
        return Image.effect_noise((width, height), 24).convert("RGB")

    def test_target_sizes_cover_both_delivery_formats(self):
        self.assertEqual(target_size("vertical"), (1080, 1920))
        self.assertEqual(target_size("shorts"), (1080, 1920))
        self.assertEqual(target_size("landscape"), (1920, 1080))

    def test_wide_still_is_reframed_to_vertical(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "wide.jpg")
            self._sample(1600, 900).save(path, quality=88)
            before = os.path.getsize(path)

            changed = frame_image(path, "vertical")
            with Image.open(path) as image:
                self.assertEqual(image.size, (1080, 1920))
            self.assertTrue(changed)
            self.assertGreater(os.path.getsize(path), 1000)
            self.assertLess(before, 2_000_000)

    def test_tall_still_is_reframed_to_landscape(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "tall.png")
            self._sample(900, 1600).save(path)

            changed = frame_image(path, "landscape")
            with Image.open(path) as image:
                self.assertEqual(image.size, (1920, 1080))
            self.assertTrue(changed)

    def test_matching_aspect_is_left_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "vertical.jpg")
            original = self._sample(1080, 1920)
            original.save(path, quality=90)
            digest = Path(path).read_bytes()

            self.assertFalse(frame_image(path, "vertical"))
            self.assertEqual(Path(path).read_bytes(), digest)

    def test_missing_file_is_a_no_op(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertFalse(frame_image(os.path.join(directory, "missing.jpg"), "vertical"))


if __name__ == "__main__":
    unittest.main()
