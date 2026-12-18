"""Guard against placeholder sync files reaching production.

A botched sync once replaced the render component with the literal text
``__FULL__``. TypeScript could not catch it because the token is valid syntax,
and the failure only appeared when Remotion loaded the composition. This test
fails fast on any core production file that is only a placeholder.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CORE_FILES = (
    "src/components/ProductMotionStage.tsx",
    "src/components/VfxOverlay.tsx",
    "src/MainVideo.tsx",
    "scripts/generate_assets.py",
    "scripts/deep_research.py",
    "scripts/cinematic_studio.py",
    "scripts/agent_system.py",
    "tests/test_kokoro_tts.py",
)


class SourceIntegrityTests(unittest.TestCase):
    def test_core_files_are_real_implementations_not_placeholders(self):
        for relative in CORE_FILES:
            path = ROOT / relative
            self.assertTrue(path.is_file(), f"missing core file: {relative}")
            text = path.read_text(encoding="utf-8")
            self.assertNotEqual(text.strip(), "__FULL__", f"placeholder text in {relative}")
            self.assertNotIn("__FULL__", text, f"placeholder token in {relative}")
            self.assertGreater(len(text.splitlines()), 10, f"core file is unexpectedly tiny: {relative}")

    def test_render_component_exports_a_component(self):
        text = (ROOT / "src/components/ProductMotionStage.tsx").read_text(encoding="utf-8")
        self.assertIn("export", text)
        self.assertIn("ProductMotionStage", text)


if __name__ == "__main__":
    unittest.main()
