import unittest
from unittest.mock import patch

from scripts.senior_editor_pass import apply_editor_pass, _local_critique


def _storyboard():
    return {
        "title": "Test",
        "hook": "What actually changes when a port moves cargo?",
        "scenes": [
            {"headline": "Introduction", "kicker": "", "visualQuery": "idea process"},
            {"headline": "Introduction", "kicker": "DETAIL", "visualQuery": "cargo crane at dusk"},
        ],
    }


class SeniorEditorPassTests(unittest.TestCase):
    def test_local_pass_repairs_generic_and_repeated_headlines(self):
        storyboard = _storyboard()
        result = apply_editor_pass(storyboard, allow_gemini=False)
        self.assertEqual(result["editorSource"], "local-editor")
        self.assertNotEqual(result["scenes"][0]["headline"], "Introduction")
        self.assertNotEqual(result["scenes"][1]["headline"], result["scenes"][0]["headline"])
        self.assertTrue(result["scenes"][0]["kicker"])
        self.assertGreater(len(result["visualQuery"] if "visualQuery" in result else result["scenes"][0]["visualQuery"]), 5)
        self.assertTrue(result["editorNotes"])

    def test_local_critique_flags_long_hook(self):
        storyboard = _storyboard()
        storyboard["hook"] = " ".join(["word"] * 20)
        notes = _local_critique(storyboard)["notes"]
        self.assertTrue(any("12 words" in note for note in notes))

    def test_gemini_repair_is_bounded_to_known_scene_fields(self):
        storyboard = _storyboard()
        fake_response = type("R", (), {
            "status_code": 200,
            "json": lambda self: {
                "candidates": [{"content": {"parts": [{"text":
                    '{"notes":["tighten hook"],"repairs":[{"index":0,"headline":"Real port moment","unknown":"x"}],"score":8}'
                }]}}]
            },
        })()
        with (
            patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}),
            patch("scripts.senior_editor_pass.requests.post", return_value=fake_response),
        ):
            result = apply_editor_pass(storyboard, allow_gemini=True)
        self.assertEqual(result["editorSource"].split(":")[0], "gemini")
        self.assertEqual(result["scenes"][0]["headline"], "Real port moment")
        self.assertNotIn("unknown", result["scenes"][0])


    def test_script_mode_protects_filmable_visual_query_from_editor_rewrite(self):
        storyboard = _storyboard()
        critique = {
            "notes": ["tighten"],
            "repairs": [{
                "index": 0,
                "headline": "Improved headline",
                "kicker": "HOOK",
                "visualQuery": "overhead view abstract marks",
            }],
            "score": 8,
            "source": "gemini",
        }
        with patch(
            "scripts.senior_editor_pass._gemini_critique", return_value=critique
        ):
            protected = apply_editor_pass(
                storyboard, allow_gemini=True, protect_visual_queries=True
            )
            open_edit = apply_editor_pass(
                _storyboard(), allow_gemini=True, protect_visual_queries=False
            )
        self.assertEqual(protected["scenes"][0]["headline"], "Improved headline")
        self.assertEqual(protected["scenes"][0]["visualQuery"], "idea process")
        self.assertEqual(open_edit["scenes"][0]["visualQuery"], "overhead view abstract marks")


if __name__ == "__main__":
    unittest.main()
