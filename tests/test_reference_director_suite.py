import unittest

from scripts.reference_director_suite import SUITE_PROMPTS


class ReferenceDirectorSuiteTests(unittest.TestCase):
    def test_suite_contains_four_distinct_genres(self):
        self.assertEqual(len(SUITE_PROMPTS), 4)
        self.assertEqual(len({item["genre"] for item in SUITE_PROMPTS}), 4)

    def test_prompts_keep_reference_craft_without_copying_source_expression(self):
        prompts = [item["prompt"].casefold() for item in SUITE_PROMPTS]
        self.assertTrue(all("no stick figures" in prompt for prompt in prompts))
        self.assertIn("do not invent prices", prompts[1])
        self.assertIn("do not invent a real person's identity", prompts[2])
        self.assertIn("do not claim every broker uses the same architecture", prompts[3])


if __name__ == "__main__":
    unittest.main()
