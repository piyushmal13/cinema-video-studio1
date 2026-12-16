import json
import tempfile
import unittest
from pathlib import Path

from scripts.production_request import (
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

    def test_placeholder_request_fixture_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            request_path = Path(directory) / "request.json"
            request_path.write_text(
                _request(request="__FULL__"),
                encoding="utf-8",
            )
            with self.assertRaises(RequestError):
                resolve(request_path)


if __name__ == "__main__":
    unittest.main()
