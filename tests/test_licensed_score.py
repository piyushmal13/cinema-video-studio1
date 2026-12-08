"""Unit tests for the licensed background-score picker (no network)."""

import unittest
from unittest.mock import patch

from scripts import licensed_score


def _result(**overrides):
    base = {
        "title": "Slow Ambient Underscore",
        "license": "by",
        "license_version": "4.0",
        "duration": 180_000,
        "url": "https://prod-1.storage.jamendo.com/?trackid=1&format=mp3",
        "genres": ["ambient", "filmscore"],
        "tags": ["calm"],
        "creator": "A Maker",
        "foreign_landing_url": "https://example.org/track/1",
        "source": "jamendo",
    }
    base.update(overrides)
    return base


class LicenceFilterTests(unittest.TestCase):
    def test_only_commercially_usable_licences_survive(self):
        results = [
            _result(license="by-nc-nd"),
            _result(license="by-sa"),
            _result(license="cc0", title="Deep Cinema Bed", duration=120_000),
            _result(license="by", title="Wide Cinematic Score"),
        ]
        ranked = licensed_score.rank_candidates(results, "cinema")
        self.assertEqual(
            [item["title"] for item in ranked],
            ["Wide Cinematic Score", "Deep Cinema Bed"],
        )

    def test_sound_effects_and_short_clips_are_rejected(self):
        results = [
            _result(title="Cinematic Whoosh SFX"),
            _result(title="Notification Pop"),
            _result(title="Short Ambient Sting", duration=4_000),
            _result(title="Too Long For A Reel", duration=40 * 60_000),
        ]
        self.assertEqual(licensed_score.rank_candidates(results, "cinema"), [])

    def test_vocal_titles_rank_below_instrumentals_for_an_underscore(self):
        results = [
            _result(title="Cinematic Vocal Mix", genres=["cinematic"]),
            _result(title="Cinematic Instrumental Theme", genres=["cinematic"]),
        ]
        ranked = licensed_score.rank_candidates(results, "cinema")
        self.assertEqual(ranked[0]["title"], "Cinematic Instrumental Theme")

    def test_phonk_style_prefers_phonk_material(self):
        results = [
            _result(title="Quiet Ambient Bed", genres=["ambient"], duration=200_000),
            _result(title="Phonk Trap Beat", genres=["trap"], duration=150_000),
        ]
        ranked = licensed_score.rank_candidates(results, "phonk")
        self.assertEqual(ranked[0]["title"], "Phonk Trap Beat")


class CreditTests(unittest.TestCase):
    def test_credit_line_names_the_artist_and_licence(self):
        score = licensed_score.LicensedScore(
            path="public/ambient_score.mp3",
            title="Wide Cinematic Score",
            creator="A Maker",
            licence="by",
            landing_url="https://example.org/track/1",
            provider="jamendo",
        )
        self.assertEqual(
            score.credit,
            'Music: "Wide Cinematic Score" by A Maker (CC BY) — https://example.org/track/1',
        )

    def test_cc0_credit_is_labelled_without_version_noise(self):
        score = licensed_score.LicensedScore(
            path="", title="Deep Cinema Bed", creator="B Maker",
            licence="cc0", landing_url="", provider="freesound",
        )
        self.assertEqual(score.credit, 'Music: "Deep Cinema Bed" by B Maker (CC0)')


class FetchTests(unittest.TestCase):
    def test_empty_catalogue_falls_back_without_raising(self):
        with patch.object(licensed_score.requests, "get") as get:
            get.return_value.json.return_value = {"results": []}
            get.return_value.raise_for_status.return_value = None
            self.assertIsNone(
                licensed_score.fetch_licensed_score(30, "/tmp/unused.mp3", seed="job")
            )

    def test_switch_off_skips_the_network_entirely(self):
        with patch.dict("os.environ", {"CINEMA_LICENSED_SCORE": "0"}):
            with patch.object(licensed_score.requests, "get") as get:
                self.assertIsNone(licensed_score.fetch_licensed_score(30, "/tmp/unused.mp3"))
                get.assert_not_called()


if __name__ == "__main__":
    unittest.main()
