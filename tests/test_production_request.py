import json
import tempfile
import unittest
from pathlib import Path

from scripts.production_request import (
    REQUEST_PATH,
    RequestError,
    parse_request,
    resolve,
)


def _request(**overrides):
    payload = {
        "request": "production",
        "prompt": "A short film about lighthouse keepers before satellites.",
        "format": "vertical",
    }
    payload.update(overrides)
    return json.dumps(payload)


class ProductionRequestTests(unittest.TestCase):
    def test_accepts_a_valid_request(self):
        resolved = parse_request(_request(format="landscape"))
        self.assertEqual(resolved["format"], "landscape")
        self.assertEqual(
            resolved["prompt"], "A short film about lighthouse keepers before satellites."
        )

    def test_collapses_line_breaks_into_one_line(self):
        resolved = parse_request(_request(prompt="line one\nline two\tline three"))
        self.assertEqual(resolved["prompt"], "line one line two line three")

    def test_pushed_request_keeps_a_word_for_word_script(self):
        from scripts.creative_director import detect_supplied_script, infer_creative_intent

        script = "Har reel ek kahani hai. Write brief se shuru karo."
        resolved = parse_request(_request(
            prompt=f"Make a vertical Hinglish product promo. SCRIPT: {script} END SCRIPT"
        ))
        mode, extracted = detect_supplied_script(resolved["prompt"])
        self.assertEqual(mode, "script")
        self.assertEqual(extracted, script)
        intent = infer_creative_intent(resolved["prompt"])
        self.assertEqual(intent.input_mode, "script")
        self.assertEqual(intent.script_text, script)

    def test_rejects_a_missing_marker(self):
        with self.assertRaises(RequestError):
            parse_request(_request(request="video"))

    def test_rejects_short_and_long_prompts(self):
        with self.assertRaises(RequestError):
            parse_request(_request(prompt="short"))
        with self.assertRaises(RequestError):
            parse_request(_request(prompt="x" * 3501))

    def test_rejects_unknown_format_and_bad_json(self):
        with self.assertRaises(RequestError):
            parse_request(_request(format="square"))
        with self.assertRaises(RequestError):
            parse_request("{not json")

    def test_missing_file_is_an_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(RequestError):
                resolve(Path(directory) / "absent.json")

    def test_repository_request_file_is_valid(self):
        resolved = resolve(REQUEST_PATH)
        self.assertEqual(resolved["format"], "vertical")
        self.assertGreaterEqual(len(resolved["prompt"]), 8)


if __name__ == "__main__":
    unittest.main()
