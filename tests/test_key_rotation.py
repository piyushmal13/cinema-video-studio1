import os
import unittest
from unittest.mock import patch

from scripts.key_rotation import KeyPool, keys_from_env, mask_key, split_keys


class KeyRotationTests(unittest.TestCase):
    def test_split_keys_accepts_common_separators(self):
        self.assertEqual(
            split_keys(" one, two ; three\nfour "),
            ["one", "two", "three", "four"],
        )

    def test_keys_from_env_reads_plural_suffixed_and_comma_lists(self):
        with patch.dict(
            os.environ,
            {
                "TESTPROVIDER_API_KEY": "one,two",
                "TESTPROVIDER_API_KEYS": " three ",
                "TESTPROVIDER_API_KEY_1": "four",
                "TESTPROVIDER_API_KEY_2": "one",
            },
            clear=False,
        ):
            keys = keys_from_env("TESTPROVIDER_API_KEY")

        self.assertEqual(keys, ["one", "two", "three", "four"])

    def test_rotation_uses_each_key_before_repeating(self):
        now = [100.0]
        pool = KeyPool(["a", "b", "c"], cooldown_seconds=10, clock=lambda: now[0])

        self.assertEqual(pool.candidates()[:1], ["a"])
        self.assertEqual(pool.candidates()[:1], ["b"])
        self.assertEqual(pool.candidates()[:1], ["c"])

    def test_rate_limited_key_cools_down_then_recovers(self):
        now = [100.0]
        pool = KeyPool(["a", "b"], cooldown_seconds=10, clock=lambda: now[0])

        pool.mark_failure("a", 429)
        self.assertEqual(pool.candidates(), ["b"])
        now[0] += 11
        self.assertEqual(pool.candidates()[:2], ["b", "a"])

    def test_auth_failure_disables_key_permanently(self):
        now = [100.0]
        pool = KeyPool(["a", "b"], clock=lambda: now[0])

        pool.mark_failure("a", 401)
        now[0] += 10000
        self.assertEqual(pool.all_keys(), ["b"])

    def test_success_clears_cooldown_and_counts(self):
        now = [100.0]
        pool = KeyPool(["a", "b"], cooldown_seconds=10, clock=lambda: now[0])

        pool.mark_failure("a", 503)
        pool.mark_success("a")
        self.assertEqual(pool.candidates()[:2], ["a", "b"])
        snapshot = {row["key"]: row for row in pool.snapshot()}
        self.assertEqual(snapshot["a***"]["successes"], 1)

    def test_mask_key_never_returns_full_secret(self):
        self.assertNotIn("supersecretapikey", mask_key("supersecretapikey"))


if __name__ == "__main__":
    unittest.main()
