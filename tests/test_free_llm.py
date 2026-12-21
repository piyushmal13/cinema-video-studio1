import os
import unittest
from unittest.mock import Mock, patch

from scripts import free_llm


def _completion(content: str) -> Mock:
    return Mock(
        status_code=200,
        json=lambda: {"choices": [{"message": {"content": content}}]},
    )


class FreeLlmTests(unittest.TestCase):
    def setUp(self):
        free_llm._POOLS.clear()

    def test_plain_text_success_cannot_abort_fallback(self):
        invalid = Mock(status_code=200)
        invalid.json.side_effect = ValueError("not JSON")
        with (
            patch.dict(os.environ, {"FREE_LLM_PROVIDERS":"groq","GROQ_API_KEY":"first,second"}, clear=True),
            patch.object(free_llm.requests,"post",side_effect=[invalid, _completion('{"ok":true}')]),
        ):
            self.assertEqual(free_llm.generate_json("plan","film")[0], '{"ok":true}')

    def test_no_provider_is_a_no_op(self):
        with patch.dict(
            os.environ,
            {
                "FREE_LLM_PROVIDERS": "",
                "GITHUB_TOKEN": "",
                "GITHUB_MODELS_TOKEN": "",
                "CINEMA_USE_GITHUB_MODELS": "",
                "GROQ_API_KEY": "",
                "OPENROUTER_API_KEY": "",
                "MISTRAL_API_KEY": "",
                "CEREBRAS_API_KEY": "",
                "OPENAI_COMPATIBLE_BASE_URL": "",
            },
            clear=False,
        ):
            self.assertEqual(free_llm.available_providers(), [])
            self.assertIsNone(free_llm.generate_json("system", "user"))

    def test_rate_limited_key_rotates_to_the_next_one(self):
        limited = Mock(status_code=429, text="rate limited")
        success = _completion('{"narration": "ok"}')
        with (
            patch.dict(
                os.environ,
                {"FREE_LLM_PROVIDERS": "groq", "GROQ_API_KEY": "key-one,key-two"},
                clear=False,
            ),
            patch.object(free_llm.requests, "post", side_effect=[limited, success]) as post,
        ):
            result = free_llm.generate_json("system", "user", timeout=2)

        self.assertEqual(result, ('{"narration": "ok"}', "groq:llama-3.3-70b-versatile"))
        self.assertEqual(post.call_count, 2)
        headers = [call.kwargs["headers"]["Authorization"] for call in post.call_args_list]
        self.assertEqual(headers, ["Bearer key-one", "Bearer key-two"])

    def test_github_models_requires_an_explicit_opt_in_for_actions_token(self):
        config = {"GITHUB_TOKEN": "actions-token", "GITHUB_MODELS_TOKEN": ""}
        with (
            patch.dict(os.environ, {**config, "CINEMA_USE_GITHUB_MODELS": ""}, clear=False),
        ):
            self.assertNotIn("GitHub Models", free_llm.available_providers())
        with (
            patch.dict(
                os.environ,
                {**config, "CINEMA_USE_GITHUB_MODELS": "1", "FREE_LLM_PROVIDERS": "github"},
                clear=False,
            ),
        ):
            self.assertEqual(free_llm.available_providers(), ["GitHub Models"])

    def test_json_payload_handles_markdown_fences_and_surrounding_text(self):
        payload = free_llm.json_payload(
            'Here you go:\n```json\n{"scenes": [{"index": 0}]}\n```\nDone.'
        )
        self.assertEqual(payload, {"scenes": [{"index": 0}]})

    def test_provider_diagnostics_masks_keys(self):
        with patch.dict(
            os.environ,
            {"FREE_LLM_PROVIDERS": "groq", "GROQ_API_KEY": "abcdefghijklmnop"},
            clear=False,
        ):
            rows = free_llm.provider_diagnostics()

        self.assertEqual(len(rows), 1)
        self.assertNotIn("abcdefghijklmnop", str(rows))
        self.assertIn("abcd…mnop", str(rows))


if __name__ == "__main__":
    unittest.main()
