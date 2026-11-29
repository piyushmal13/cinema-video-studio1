from __future__ import annotations

import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from scripts.stock_video_engine import (
    fetch_best_real_video,
    fetch_pexels_video,
    fetch_pixabay_video,
    resolve_concrete_subject,
    trim_and_scale_clip,
)


class TestStockVideoEngine(unittest.TestCase):
    def test_resolve_concrete_subject_maps_abstract_terms(self):
        self.assertIn("semiconductor", resolve_concrete_subject("ai intelligence"))
        self.assertIn("gold", resolve_concrete_subject("xauusd market"))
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


if __name__ == "__main__":
    unittest.main()
