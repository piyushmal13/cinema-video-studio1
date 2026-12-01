import unittest
from unittest.mock import Mock, patch

from scripts.word_semantics import analyze_words, is_visual_word, resolve_meaning


class WordSemanticsTests(unittest.TestCase):
    def test_every_word_is_analyzed_but_function_words_are_not_visual(self):
        result = analyze_words(
            "The gold vault contains digital claims.",
            resolve_online=False,
        )

        self.assertEqual(
            [item["word"] for item in result],
            ["The", "gold", "vault", "contains", "digital", "claims"],
        )
        self.assertFalse(is_visual_word("the"))
        self.assertFalse(is_visual_word("and"))
        self.assertTrue(is_visual_word("gold"))
        self.assertTrue(is_visual_word("vault"))
        self.assertFalse(next(item for item in result if item["word"] == "The")["necessary"])
        self.assertTrue(next(item for item in result if item["word"] == "gold")["necessary"])
        self.assertTrue(next(item for item in result if item["word"] == "vault")["necessary"])
        self.assertFalse(next(item for item in result if item["word"] == "digital")["necessary"])

    def test_word_timings_are_used_when_supplied(self):
        words = [
            {"word": "gold", "start": 0.0, "end": 0.2},
            {"word": "vault", "start": 0.2, "end": 0.5},
        ]

        result = analyze_words("ignored text", words, resolve_online=False)

        self.assertEqual([item["word"] for item in result], ["gold", "vault"])

    def test_resolve_meaning_reads_public_reference_and_photo(self):
        response = Mock()
        response.raise_for_status = Mock()
        response.json.return_value = {
            "extract": "A gold vault stores bullion.",
            "content_urls": {"desktop": {"page": "https://en.wikipedia.org/wiki/Vault"}},
            "thumbnail": {"source": "https://example.com/vault.jpg"},
        }

        with patch("scripts.word_semantics.requests.get", return_value=response) as get:
            result = resolve_meaning("vault", cache={})

        self.assertEqual(result["meaning"], "A gold vault stores bullion.")
        self.assertEqual(result["source"], "https://en.wikipedia.org/wiki/Vault")
        self.assertEqual(result["photoUrl"], "https://example.com/vault.jpg")
        self.assertTrue(result["necessary"])
        self.assertIn("https://en.wikipedia.org/api/rest_v1/page/summary/vault", get.call_args.args[0])

    def test_resolve_meaning_fails_soft(self):
        import requests

        with patch("scripts.word_semantics.requests.get", side_effect=requests.RequestException("no")):
            result = resolve_meaning("gold", cache={})

        self.assertEqual(result["word"], "gold")
        self.assertEqual(result["meaning"], "")
        self.assertTrue(result["necessary"])


if __name__ == "__main__":
    unittest.main()
