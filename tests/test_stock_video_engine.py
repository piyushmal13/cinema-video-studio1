from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts.stock_video_engine import (
    _archive_license,
    fetch_best_real_video,
    fetch_pexels_video,
    fetch_pixabay_video,
    fetch_wikimedia_commons_clip,
    resolve_concrete_subject,
)


class TestStockVideoEngine(unittest.TestCase):

    def test_archive_license_screen_accepts_cc0_and_cc_by(self):
        cc0 = _archive_license({"metadata": {
            "licenseurl": "https://creativecommons.org/publicdomain/zero/1.0/",
            "title": "Open film",
        }})
        cc_by = _archive_license({"metadata": {
            "licenseurl": "https://creativecommons.org/licenses/by/4.0/",
            "creator": "Film Maker",
        }})
        self.assertEqual(cc0["license"], "CC0")
        self.assertEqual(cc_by["license"], "CC BY")
        self.assertEqual(cc_by["attribution"], "Film Maker")

    def test_archive_license_screen_rejects_nc_nd_and_unknown_rights(self):
        for license_url in (
            "https://creativecommons.org/licenses/by-nc/4.0/",
            "https://creativecommons.org/licenses/by-nd/4.0/",
            "",
        ):
            self.assertIsNone(_archive_license({"metadata": {"licenseurl": license_url}}))

    def test_resolve_concrete_subject_maps_abstract_terms(self):
        self.assertIn("semiconductor", resolve_concrete_subject("ai intelligence"))
        self.assertIn("gold", resolve_concrete_subject("xauusd market"))
        self.assertIn("gold bullion", resolve_concrete_subject("gold market session"))
        self.assertIn("stock exchange", resolve_concrete_subject("market trading"))
        self.assertIn("datacenter", resolve_concrete_subject("cloud algorithm"))

    def test_resolve_concrete_subject_filters_portrait_terms(self):
        resolved = resolve_concrete_subject("girl posing with cryptocurrency phone")
        self.assertNotIn("girl", resolved)
        self.assertNotIn("posing", resolved)
        self.assertIn("hardware cryptocurrency mining rigs", resolved)

    @patch("scripts.stock_video_engine.requests.get")
    def test_fetch_pexels_video_handles_no_api_key(self, mock_get):
        with patch.dict(os.environ, {"PEXELS_API_KEY": ""}):
            result = fetch_pexels_video("gold bars", "out.mp4", api_key="")
            self.assertFalse(result)
            mock_get.assert_not_called()

    @patch("scripts.stock_video_engine.requests.get")
    def test_fetch_pixabay_video_handles_no_api_key(self, mock_get):
        with patch.dict(os.environ, {"PIXABAY_API_KEY": ""}):
            result = fetch_pixabay_video("server room", "out.mp4", api_key="")
            self.assertFalse(result)
            mock_get.assert_not_called()

    @patch("scripts.stock_video_engine.fetch_pexels_video", return_value=True)
    def test_fetch_best_real_video_waterfall_picks_first_available(self, mock_pex):
        result = fetch_best_real_video("datacenter servers", "out.mp4", "portrait")
        self.assertTrue(result)
        mock_pex.assert_called_once()

    @patch("scripts.stock_video_engine.fetch_archive_org_clip", return_value=False)
    @patch("scripts.stock_video_engine.fetch_wikimedia_commons_clip", return_value=True)
    @patch("scripts.stock_video_engine.fetch_pixabay_video", return_value=False)
    @patch("scripts.stock_video_engine.fetch_pexels_video", return_value=False)
    def test_waterfall_uses_commons_before_archive(self, pexels, pixabay, commons, archive):
        self.assertTrue(fetch_best_real_video("gold market", "out.mp4"))
        commons.assert_called_once()
        archive.assert_not_called()

    @patch("scripts.stock_video_engine.score_media_candidate", return_value={"accepted": True, "score": 1.0, "matched_terms": ["gold"]})
    @patch("scripts.stock_video_engine._remember")
    @patch("scripts.stock_video_engine._recently_used", return_value=False)
    @patch("scripts.stock_video_engine.trim_and_scale_clip")
    @patch("scripts.stock_video_engine.requests.get")
    def test_commons_download_preserves_license_and_attribution(self, mock_get, mock_trim, _recent, _remember, _score):
        page = {
            "title": "File:Gold bullion.webm",
            "imageinfo": [{
                "mime": "video/webm",
                "url": "https://upload.wikimedia.org/example/gold.webm",
                "size": 1200,
                "extmetadata": {
                    "LicenseShortName": {"value": "CC BY 4.0"},
                    "LicenseUrl": {"value": "https://creativecommons.org/licenses/by/4.0/"},
                    "Artist": {"value": "Example Author"},
                    "ImageDescription": {"value": "Gold bullion footage"},
                },
            }],
        }
        api_response = Mock(status_code=200)
        api_response.json.return_value = {"query": {"pages": {"1": page}}}
        download_response = Mock(status_code=200)
        download_response.iter_content.return_value = [b"video-bytes"]
        mock_get.side_effect = [api_response, download_response]

        with tempfile.TemporaryDirectory() as directory:
            output = str(Path(directory) / "clip.mp4")
            def fake_trim(source, target, orientation):
                Path(target).write_bytes(b"rendered-video")
                return True
            mock_trim.side_effect = fake_trim
            self.assertTrue(fetch_wikimedia_commons_clip("gold market", output))
            provenance = json.loads(Path(output + ".license.json").read_text(encoding="utf-8"))
            self.assertEqual(provenance["license"], "CC BY 4.0")
            self.assertEqual(provenance["attribution"], "Example Author")
            self.assertTrue(provenance["commercial_use_screened"])

    @patch("scripts.stock_video_engine.requests.get")
    def test_commons_rejects_noncommercial_license_before_download(self, mock_get):
        page = {
            "title": "File:Restricted footage.webm",
            "imageinfo": [{
                "mime": "video/webm",
                "url": "https://upload.wikimedia.org/example/restricted.webm",
                "size": 1200,
                "extmetadata": {
                    "LicenseShortName": {"value": "CC BY-NC 4.0"},
                    "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-nc/4.0/"},
                },
            }],
        }
        response = Mock(status_code=200)
        response.json.return_value = {"query": {"pages": {"1": page}}}
        mock_get.return_value = response
        with tempfile.TemporaryDirectory() as directory:
            self.assertFalse(fetch_wikimedia_commons_clip("gold market", str(Path(directory) / "clip.mp4")))
        mock_get.assert_called_once()


if __name__ == "__main__":
    unittest.main()
