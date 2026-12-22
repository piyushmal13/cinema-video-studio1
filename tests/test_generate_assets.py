import asyncio
import json
import os
import subprocess
import tempfile
import time
import unittest
import urllib.parse
from pathlib import Path
from unittest.mock import Mock, patch

from edge_tts.exceptions import NoAudioReceived

from scripts import generate_assets
from scripts import setup_real_audio

VALID_NARRATION = (
    "Across this short film, viewers get clear context before reaching the conclusion. "
    "The opening frames the question, then separates known information from assumptions. "
    "Each section explains one step and shows how the ideas connect. "
    "A practical example makes the process easier to follow without inventing statistics. "
    "The ending highlights the main takeaway and a careful next question. "
    "The script avoids unsupported claims and keeps the reasoning direct, understandable, "
    "and specific to the requested topic."
)


class GenerateAssetsTests(unittest.TestCase):
    def setUp(self):
        # Provider cooldowns are process state. Reset them so one network
        # failure in a test cannot silently change the next test's route.
        generate_assets._AI_IMAGE_COOLDOWN_UNTIL = 0.0
        generate_assets._AI_VIDEO_COOLDOWN_UNTIL = 0.0
        generate_assets._WIKIMEDIA_COOLDOWN_UNTIL = 0.0
        generate_assets._WIKIMEDIA_UPLOAD_COOLDOWN_UNTIL = 0.0
        generate_assets._GEMINI_MODEL_COOLDOWN.clear()
        generate_assets.SCENE_MEDIA_FILES.clear()
        generate_assets.SCENE_MEDIA_CREDITS.clear()

    @staticmethod
    def _scenes(count):
        return [
            {
                "type": "cinema_hero",
                "weight": 1,
                "kicker": f"BEAT {index}",
                "headline": f"Scene {index}",
                "visualQuery": "cinematic ocean waves at night",
                "cameraMotion": "zoom_in",
                "sfxCue": "whoosh",
            }
            for index in range(count)
        ]

    def test_ffmpeg_synthesizes_decodable_phonk_and_cinema_scores(self):
        ffmpeg = generate_assets._ffmpeg_executable()
        with tempfile.TemporaryDirectory() as temp_dir:
            for style in ("phonk", "cinema"):
                path = os.path.join(temp_dir, f"{style}.mp3")
                generate_assets.synthesize_ambient_cinema_score(8, path, [], style)
                self.assertGreater(os.path.getsize(path), 1000)
                subprocess.run(
                    [ffmpeg, "-v", "error", "-i", path, "-f", "null", "-"],
                    check=True,
                    capture_output=True,
                )

    def test_ffmpeg_synthesizes_decodable_transition_sfx(self):
        ffmpeg = generate_assets._ffmpeg_executable()
        with tempfile.TemporaryDirectory() as temp_dir:
            assets_dir = os.path.join(temp_dir, "assets")
            output_dir = os.path.join(temp_dir, "public")
            with patch.dict(
                os.environ,
                {"CINEMA_AUDIO_ASSET_DIR": assets_dir},
            ):
                generate_assets.synthesize_transition_sfx(output_dir)
            for variants in setup_real_audio.SFX_VARIANTS.values():
                for filename in variants:
                    path = os.path.join(output_dir, filename)
                    self.assertGreater(os.path.getsize(path), 1000)
                    subprocess.run(
                        [ffmpeg, "-v", "error", "-i", path, "-f", "null", "-"],
                        check=True,
                        capture_output=True,
                    )

    def test_sfx_cue_variants_cycle_without_repeating_the_same_file(self):
        scene = {"sfxCue": "whoosh", "headline": "A changing market"}
        selected = {
            generate_assets._sfx_variant_filename(scene, index)
            for index in range(3)
        }
        self.assertEqual(selected, set(setup_real_audio.SFX_VARIANTS["whoosh"]))

    def test_explicitly_silent_story_beats_do_not_get_an_automatic_whoosh(self):
        self.assertIsNone(generate_assets._sfx_variant_filename({
            "sfxCue": "whoosh", "sfxRequired": False, "headline": "A quiet beat"
        }, 2))
        self.assertIsNone(generate_assets._sfx_variant_filename({
            "sfxCue": "none", "headline": "No sound accent"
        }, 3))

    def test_master_mix_omits_sfx_for_non_event_scenes(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_dir = os.path.join(temp_dir, "assets")
            output_path = os.path.join(temp_dir, "master.mp3")
            setup_real_audio.generate_audio_assets(asset_dir, duration=12)

            def fake_ffmpeg(command, **kwargs):
                with open(output_path, "wb") as audio_file:
                    audio_file.write(b"mixed audio")
                return Mock(returncode=0)

            with (
                patch.dict(os.environ, {"CINEMA_AUDIO_ASSET_DIR": asset_dir}),
                patch.object(generate_assets.subprocess, "run", side_effect=fake_ffmpeg) as run,
            ):
                generate_assets.mix_final_audio(
                    "voice.mp3", "score.mp3", output_path,
                    [
                        {"startSec": 0, "sfxCue": "boom", "sfxRequired": True, "headline": "Reveal"},
                        {"startSec": 2, "sfxCue": "whoosh", "sfxRequired": False, "headline": "Quiet hold"},
                        {"startSec": 4, "sfxCue": "pulse", "sfxRequired": True, "headline": "Feature proof"},
                    ],
                    8,
                )

        command = run.call_args.args[0]
        effect_files = [
            os.path.basename(command[index + 1])
            for index, value in enumerate(command[:-1])
            if value == "-i" and os.path.basename(command[index + 1]).startswith("sfx_")
        ]
        self.assertEqual(len(effect_files), 2)

    def test_master_mix_uses_different_sfx_variants_for_repeated_cues(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_dir = os.path.join(temp_dir, "assets")
            output_path = os.path.join(temp_dir, "master.mp3")
            setup_real_audio.generate_audio_assets(asset_dir, duration=12)

            def fake_ffmpeg(command, **kwargs):
                with open(output_path, "wb") as audio_file:
                    audio_file.write(b"mixed audio")
                return Mock(returncode=0)

            with (
                patch.dict(os.environ, {"CINEMA_AUDIO_ASSET_DIR": asset_dir}),
                patch.object(generate_assets.subprocess, "run", side_effect=fake_ffmpeg) as run,
            ):
                generate_assets.mix_final_audio(
                    "voice.mp3",
                    "score.mp3",
                    output_path,
                    [
                        {"startSec": 0, "sfxCue": "whoosh", "headline": "Opening"},
                        {"startSec": 2, "sfxCue": "whoosh", "headline": "Same cue"},
                        {"startSec": 4, "sfxCue": "whoosh", "headline": "Same cue"},
                        {"startSec": 6, "sfxCue": "whoosh", "headline": "Same cue"},
                    ],
                    8,
                )

        command = run.call_args.args[0]
        effect_files = [
            os.path.basename(command[index + 1])
            for index, value in enumerate(command[:-1])
            if value == "-i" and os.path.basename(command[index + 1]).startswith("sfx_whoosh")
        ]
        self.assertEqual(len(setup_real_audio.SFX_VARIANTS["whoosh"]), len(set(effect_files)))

    def test_reveal_ducks_are_applied_to_music_before_the_final_voice_mix(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_dir = os.path.join(temp_dir, "assets")
            output_path = os.path.join(temp_dir, "master.mp3")
            setup_real_audio.generate_audio_assets(asset_dir, duration=12)

            def fake_ffmpeg(command, **kwargs):
                with open(output_path, "wb") as audio_file:
                    audio_file.write(b"mixed audio")
                return Mock(returncode=0)

            with (
                patch.dict(os.environ, {"CINEMA_AUDIO_ASSET_DIR": asset_dir}),
                patch.object(generate_assets.subprocess, "run", side_effect=fake_ffmpeg) as run,
            ):
                generate_assets.mix_final_audio(
                    "voice.mp3", "score.mp3", output_path, [], 8,
                    reveal_times=[3.0],
                )

        command = run.call_args.args[0]
        graph = command[command.index("-filter_complex") + 1]
        duck = "volume='if(between(t,2.840,3.100),0.45,1)':eval=frame"
        self.assertIn(duck, graph)
        self.assertLess(graph.index(duck), graph.index("[bg][control]sidechaincompress"))
        self.assertLess(graph.index("[0:a]highpass=f=75"), graph.index("amix=inputs="))
        self.assertNotIn(duck, graph[graph.index("amix=inputs="):])

    def test_voiceover_silence_trim_shortens_audio_and_retimes_words(self):
        ffmpeg = generate_assets._ffmpeg_executable()
        with tempfile.TemporaryDirectory() as temp_dir:
            path = os.path.join(temp_dir, "voiceover.mp3")
            subprocess.run(
                [
                    ffmpeg, "-y",
                    "-f", "lavfi", "-t", "0.5", "-i",
                    "anullsrc=channel_layout=mono:sample_rate=44100",
                    "-f", "lavfi", "-t", "2", "-i",
                    "sine=frequency=440:sample_rate=44100",
                    "-f", "lavfi", "-t", "0.5", "-i",
                    "anullsrc=channel_layout=mono:sample_rate=44100",
                    "-filter_complex", "[0:a][1:a][2:a]concat=n=3:v=0:a=1[a]",
                    "-map", "[a]", "-c:a", "libmp3lame", "-b:a", "96k", path,
                ],
                check=True,
                capture_output=True,
            )
            initial_duration = generate_assets._audio_duration_seconds(path)
            source_words = [
                {"word": f"word{index}", "start": index * 0.3, "end": (index + 1) * 0.3}
                for index in range(8)
            ]

            words, trimmed_duration = generate_assets.trim_voiceover_silence(
                path, source_words
            )

        self.assertLess(trimmed_duration, initial_duration - 0.25)
        self.assertGreater(trimmed_duration, 1.5)
        self.assertEqual(len(words), len(source_words))
        self.assertLessEqual(words[-1]["end"], trimmed_duration)

    def test_pollinations_requests_json_mode(self):
        scenes = [
            {
                "type": "cinema_hero",
                "weight": 0.2,
                "kicker": "OPENING",
                "headline": f"Scene {index}",
                "visualQuery": "cinematic ocean waves at night",
                "cameraMotion": "zoom_in",
                "sfxCue": "whoosh",
            }
            for index in range(5)
        ]
        storyboard = {
            "narration": VALID_NARRATION,
            "scenes": scenes,
        }
        response = Mock(
            status_code=200,
            json=lambda: {
                "choices": [{"message": {"content": json.dumps(storyboard)}}]
            },
        )

        with (
            patch.object(generate_assets, "GEMINI_API_KEY", "test-gemini-key"),
            patch.dict(os.environ, {"PREFER_GEMINI": "0"}),
            patch.object(generate_assets.requests, "post", return_value=response) as post,
        ):
            result = generate_assets.generate_storyboard("A test prompt", "A test system prompt", 5)

        self.assertEqual(result["narration"], storyboard["narration"])
        self.assertEqual(result["scenes"], storyboard["scenes"])
        self.assertEqual(result["storyboardProvider"], "pollinations:openai")
        self.assertEqual(post.call_args.args[0], "https://text.pollinations.ai/openai")
        self.assertEqual(post.call_args.kwargs["json"]["response_format"], {"type": "json_object"})
        self.assertEqual(post.call_args.kwargs["json"]["max_tokens"], 8192)

    def test_pollinations_accepts_sixteen_scenes_and_trims_to_fourteen(self):
        storyboard = {
            "narration": VALID_NARRATION,
            "scenes": self._scenes(16),
        }
        response = Mock(
            status_code=200,
            json=lambda: {
                "choices": [{"message": {"content": json.dumps(storyboard)}}]
            },
        )

        with (
            patch.object(generate_assets, "GEMINI_API_KEY", ""),
            patch.object(generate_assets.requests, "post", return_value=response),
        ):
            result = generate_assets.generate_storyboard(
                "A focused film about gold-market liquidity", "system", 5
            )

        self.assertEqual(len(result["scenes"]), 14)
        self.assertAlmostEqual(sum(scene["weight"] for scene in result["scenes"]), 1.0)

    def test_provider_errors_use_deterministic_storyboard_fallback(self):
        malformed = Mock(
            status_code=200,
            json=lambda: {"choices": [{"message": {"content": "not valid JSON"}}]},
        )
        service_unavailable = Mock(status_code=503, text="temporarily unavailable")
        rate_limited = Mock(status_code=429, text="try again later")

        with (
            patch.object(generate_assets, "GEMINI_API_KEY", "test-gemini-key"),
            patch.dict(os.environ, {"PREFER_GEMINI": "0"}),
            patch.object(
                generate_assets.requests,
                "post",
                side_effect=[
                    malformed,
                    malformed,
                    service_unavailable,
                    rate_limited,
                    service_unavailable,
                ],
            ),
            patch.object(generate_assets.time, "sleep"),
        ):
            result = generate_assets.generate_storyboard(
                "Explain how gold-market liquidity works",
                "system",
                75,
                brand="IFXTRADES",
                color="#D4AF37",
                mode="shorts",
                is_hinglish=False,
            )

        self.assertGreaterEqual(len(result["narration"].split()), 75)
        self.assertGreaterEqual(len(result["scenes"]), 5)
        self.assertLessEqual(len(result["scenes"]), 6)
        self.assertAlmostEqual(sum(scene["weight"] for scene in result["scenes"]), 1.0)
        self.assertIn("XAU/USD", result["narration"])
        self.assertIn("COMEX futures", result["narration"])
        self.assertIn("US real yields", result["narration"])
        self.assertTrue(result.get("degradedMode"))
        self.assertEqual(len({scene["visualQuery"] for scene in result["scenes"]}), len(result["scenes"]))

    def test_deterministic_fallback_supports_hinglish_and_runtime_word_target(self):
        result = generate_assets.build_fallback_storyboard(
            "Aaj gold market ko samjhao",
            "IFXTRADES",
            "#D4AF37",
            "shorts",
            True,
            min_words=150,
        )

        self.assertGreaterEqual(len(result["narration"].split()), 150)
        self.assertIn("Aaj ka market brief", result["narration"])
        self.assertGreaterEqual(len(result["scenes"]), 5)
        self.assertLessEqual(len(result["scenes"]), 6)

    def test_market_fallback_strips_style_words_and_writes_a_specific_hinglish_script(self):
        result = generate_assets.build_fallback_storyboard(
            "Premium 30-second cinematic Hindi gold-market reel",
            "IFXTRADES",
            "#D4AF37",
            "shorts",
            True,
            min_words=150,
        )

        self.assertEqual(result["title"], "Gold Market | Market Explainer")
        self.assertNotIn("premium", result["title"].casefold())
        self.assertNotIn("cinematic", result["title"].casefold())
        self.assertIn("XAU/USD", result["narration"])
        self.assertIn("COMEX futures", result["narration"])
        self.assertIn("US real yields", result["narration"])
        self.assertLess(result["narration"].casefold().count("gold market"), 4)
        self.assertEqual(result["storyboardProvider"], "subject-led-fallback")
        self.assertGreaterEqual(len(result["narration"].split()), 150)
        self.assertTrue(any(scene["kicker"] == "SPOT VS FUTURES" for scene in result["scenes"]))
        self.assertTrue(all(4 <= len(scene["visualQuery"].split()) <= 7 for scene in result["scenes"]))

    def test_edge_no_audio_retries_voices_then_uses_gtts_with_word_timings(self):
        class NoAudioCommunicate:
            async def stream(self):
                raise NoAudioReceived()
                yield {}

        class FakeGTTS:
            def __init__(self, text, lang):
                self.text = text
                self.lang = lang

            def save(self, path):
                with open(path, "wb") as audio_file:
                    audio_file.write(b"mock mp3 bytes")

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "voiceover.mp3")
            with (
                patch.object(
                    generate_assets.edge_tts,
                    "Communicate",
                    side_effect=lambda *args, **kwargs: NoAudioCommunicate(),
                ) as communicate,
                patch.object(generate_assets, "gTTS", side_effect=FakeGTTS) as gtts,
                patch.object(generate_assets, "_audio_duration_seconds", return_value=3.0),
            ):
                words, duration = asyncio.run(
                    generate_assets.synthesize_voice_and_timings(
                        "**Clear process** [pause] turns 🚀 noise into signal.",
                        "en-US-AndrewMultilingualNeural",
                        output_path,
                    )
                )
                self.assertTrue(os.path.isfile(output_path))

        self.assertEqual(
            [call.args[1] for call in communicate.call_args_list],
            [
                "en-US-AndrewMultilingualNeural",
                "en-US-GuyNeural",
                "en-US-ChristopherNeural",
                "en-GB-RyanNeural",
            ],
        )
        self.assertEqual(gtts.call_args.kwargs, {
            "text": "Clear process turns noise into signal.",
            "lang": "en",
        })
        self.assertEqual(len(words), 6)
        self.assertEqual(duration, 3.0)

    def test_hindi_edge_voice_fallbacks_reach_gtts_in_hindi_mode(self):
        class NoAudioCommunicate:
            async def stream(self):
                raise NoAudioReceived()
                yield {}

        class FakeGTTS:
            def __init__(self, text, lang):
                self.language = lang

            def save(self, path):
                with open(path, "wb") as audio_file:
                    audio_file.write(b"mock mp3 bytes")

        with tempfile.TemporaryDirectory() as temp_dir:
            with (
                patch.object(
                    generate_assets.edge_tts,
                    "Communicate",
                    side_effect=lambda *args, **kwargs: NoAudioCommunicate(),
                ) as communicate,
                patch.object(generate_assets, "gTTS", side_effect=FakeGTTS) as gtts,
                patch.object(generate_assets, "_audio_duration_seconds", return_value=2.0),
            ):
                words, _ = asyncio.run(
                    generate_assets.synthesize_voice_and_timings(
                        "Namaste duniya, aaj seekhte hain.",
                        "hi-IN-SwaraNeural",
                        os.path.join(temp_dir, "hindi.mp3"),
                    )
                )

        self.assertEqual(
            [call.args[1] for call in communicate.call_args_list],
            ["hi-IN-SwaraNeural", "hi-IN-MadhurNeural", "en-IN-PrabhatNeural"],
        )
        self.assertEqual(gtts.call_args.kwargs["lang"], "hi")
        self.assertEqual(len(words), 5)

    def test_video_generation_uses_pollinations_for_high_impact_scenes(self):
        response = Mock(
            status_code=200,
            content=b"\x00\x00\x00\x20ftyp" + b"x" * 60_000,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "scene.mp4")
            with (
                patch.dict(
                    os.environ,
                    {"CINEMA_MEDIA_CACHE_DIR": os.path.join(temp_dir, "cache")},
                ),
                patch.object(generate_assets.requests, "get", return_value=response) as get,
                patch.object(generate_assets, "_is_valid_mp4", return_value=True),
            ):
                generated = generate_assets.try_generate_ai_video_clip(
                    "A dramatic gold-market visual", 0, "vertical", output_path
                )

            self.assertTrue(generated)
            self.assertTrue(os.path.isfile(output_path))
            self.assertIn("model=wan", get.call_args.args[0])
            self.assertIn("width=480&height=832", get.call_args.args[0])

    def test_video_generation_attempts_any_selected_scene_position(self):
        response = Mock(
            status_code=200,
            content=b"ftyp" + b"x" * 60_000,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "scene.mp4")
            with (
                patch.dict(os.environ, {
                    "CINEMA_MEDIA_CACHE_DIR": os.path.join(temp_dir, "cache"),
                    "CINEMA_VIDEO_CLIP_TIMEOUT": "20",
                }),
                patch.object(generate_assets.requests, "get", return_value=response) as get,
                patch.object(generate_assets, "_is_valid_mp4", return_value=True),
            ):
                generated = generate_assets.try_generate_ai_video_clip(
                    "A meaningful visual for a middle scene", 4, "landscape", output_path
                )
                self.assertTrue(os.path.isfile(output_path))
        self.assertTrue(generated)
        self.assertIn("width=832&height=480", get.call_args.args[0])

    def test_video_generation_uses_zero_gpu_after_pollinations_fails(self):
        response = Mock(status_code=429, content=b"")
        child_result = Mock(returncode=1, stderr="Space unavailable", stdout="")
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "scene.mp4")
            with (
                patch.dict(
                    os.environ,
                    {"CINEMA_MEDIA_CACHE_DIR": os.path.join(temp_dir, "cache")},
                ),
                patch.object(generate_assets.requests, "get", return_value=response),
                patch.object(generate_assets.subprocess, "run", return_value=child_result) as run,
            ):
                generated = generate_assets.try_generate_ai_video_clip(
                    "A dramatic gold-market visual", 2, "landscape", output_path
                )

        self.assertFalse(generated)
        self.assertFalse(os.path.exists(output_path))
        self.assertEqual(run.call_args.kwargs["timeout"] <= 45, True)
        self.assertIn("Lightricks/ltx-video-distilled", run.call_args.args[0])

    def test_zero_gpu_output_is_rejected_if_not_a_valid_mp4(self):
        response = Mock(status_code=429, content=b"")
        child_result = Mock(returncode=0, stderr="", stdout="")
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "scene.mp4")

            def create_invalid_output(*args, **kwargs):
                with open(output_path, "wb") as file:
                    file.write(b"not an mp4")
                return child_result

            with (
                patch.dict(
                    os.environ,
                    {"CINEMA_MEDIA_CACHE_DIR": os.path.join(temp_dir, "cache")},
                ),
                patch.object(generate_assets.requests, "get", return_value=response),
                patch.object(generate_assets.subprocess, "run", side_effect=create_invalid_output),
                patch.object(generate_assets, "_is_valid_mp4", return_value=False),
            ):
                generated = generate_assets.try_generate_ai_video_clip(
                    "A dramatic gold-market visual", 0, "vertical", output_path
                )

        self.assertFalse(generated)
        self.assertFalse(os.path.exists(output_path))

    def test_wikimedia_uses_only_topic_matched_public_domain_or_cc0_photos(self):
        pages = {
            "1": {
                "title": "File:Gold bars in a vault.jpg",
                "imageinfo": [{
                    "thumburl": "https://commons.example/gold.jpg",
                    "extmetadata": {"LicenseShortName": {"value": "CC0"}},
                }],
            },
            "2": {
                "title": "File:Gold market illustration.jpg",
                "imageinfo": [{
                    "thumburl": "https://commons.example/illustration.jpg",
                    "extmetadata": {"LicenseShortName": {"value": "Public domain"}},
                }],
            },
        }
        photo = Mock(
            content=b"\xff\xd8" + b"x" * 6000,
            headers={"Content-Type": "image/jpeg"},
        )
        photo.raise_for_status = Mock()
        with tempfile.TemporaryDirectory() as temp_dir:
            original_dir = os.getcwd()
            os.chdir(temp_dir)
            try:
                with (
                    patch.object(generate_assets, "_commons_pages", return_value=pages),
                    patch.object(generate_assets.requests, "get", return_value=photo),
                ):
                    result = generate_assets._fetch_wikimedia_photo(
                        "gold bars in a vault", 1, "vertical"
                    )
                self.assertEqual(result, ("media/scene_1_photo.jpg", "image"))
                self.assertTrue(os.path.isfile("public/media/scene_1_photo.jpg"))
            finally:
                os.chdir(original_dir)

    def test_generic_opening_headline_is_replaced_by_the_short_hook(self):
        scenes = [
            {"headline": "Introduction"},
            {"headline": "The second beat"},
        ]

        result = generate_assets.apply_hook_opening(
            scenes,
            "Gold just broke the rule everyone trusts.",
        )

        self.assertEqual(result[0]["headline"], "Gold just broke the rule everyone trusts")
        self.assertEqual(result[0]["hook"], "Gold just broke the rule everyone trusts.")
        self.assertEqual(result[1]["headline"], "The second beat")

    def test_visual_subject_terms_keep_the_tail_noun(self):
        terms = generate_assets._visual_subject_terms(
            "grocery receipts rent bill fuel pump"
        )

        self.assertIn("grocery", terms)
        self.assertIn("pump", terms)

    def test_openverse_fallback_uses_a_related_real_family(self):
        queries = generate_assets._openverse_fallback_queries(
            "bank treasury desk funding papers", 2
        )

        self.assertTrue(queries)
        self.assertTrue(
            any(
                marker in query
                for query in queries
                for marker in ("stock exchange", "currency", "bank building", "financial district")
            )
        )

    def test_openverse_rejects_non_photographic_postcard_for_trader_query(self):
        score = generate_assets._openverse_score(
            "Postcard: Trader Vic's, Vancouver, BC, c.1961",
            ["postcard", "restaurant"],
            "trader hands bond papers desk",
        )

        self.assertLess(score, 0)

    def test_wikimedia_upload_host_check_rejects_lookalike_urls(self):
        self.assertTrue(
            generate_assets._is_wikimedia_upload_url(
                "https://upload.wikimedia.org/wikipedia/commons/a/ab/photo.jpg"
            )
        )
        self.assertFalse(
            generate_assets._is_wikimedia_upload_url(
                "https://upload.wikimedia.org.evil.example/photo.jpg"
            )
        )
        self.assertFalse(
            generate_assets._is_wikimedia_upload_url(
                "https://notupload.wikimedia.org/photo.jpg"
            )
        )

    def test_openverse_strict_scoring_rejects_one_incidental_subject_word(self):
        score = generate_assets._openverse_score(
            "Parliament building, lower house chamber",
            ["government", "architecture"],
            "equity indexes were lower",
            strict=True,
        )

        self.assertLess(score, 0)

    def test_public_photo_search_preserves_sport_and_core_subject(self):
        self.assertEqual(
            generate_assets._best_public_search_query(
                "Formula 1 pit crew tyre change closeup"
            ),
            "Formula One pit stop",
        )
        self.assertEqual(
            generate_assets._best_public_search_query(
                "pneumatic wheel gun removing wheel nut closeup"
            ),
            "Formula One wheel gun",
        )
        self.assertEqual(
            generate_assets._best_public_search_query(
                "Formula 1 garage mechanics working closeup"
            ),
            "Formula One pit crew",
        )
        self.assertEqual(
            generate_assets._best_public_search_query(
                "Formula 1 mechanics team working closeup"
            ),
            "Formula One pit crew",
        )
        self.assertEqual(
            generate_assets._best_public_search_query(
                "Formula 1 race car speeding closeup"
            ),
            "Formula One car",
        )
        self.assertEqual(
            generate_assets._best_public_search_query(
                "wide Formula 1 race start pit lane"
            ),
            "Formula One race",
        )

    def test_formula_one_query_rejects_non_f1_photos(self):
        for title, query in (
            ("C002654 General Motors Marching Girls Team - The Mechanics", "Formula One pit crew"),
            ("focus mk3 race car", "Formula One car"),
            ("1931-04-12 Mille Miglia tyre change Alfa Romeo", "Formula One pit stop"),
            ("2019 DXC Technology 600", "Formula One race"),
            ("Ralph DePalma at the 1921 French Grand Prix", "Formula One race"),
        ):
            self.assertLess(
                generate_assets._openverse_score(title, [], query),
                0,
                title,
            )
        self.assertGreater(
            generate_assets._openverse_score(
                "Pit crew at the 2019 British Grand Prix", [], "Formula One pit crew"
            ),
            0,
        )
        self.assertGreater(
            generate_assets._openverse_score(
                "2018 Austrian Grand Prix turn 1", [], "Formula One car"
            ),
            0,
        )
        self.assertGreater(
            generate_assets._openverse_score(
                "Pit lane exit Monza", [], "Formula One race"
            ),
            0,
        )

    def test_openverse_rejects_antique_firearm_for_wheel_gun_query(self):
        score = generate_assets._openverse_score(
            "Monogramist HLF Wheel-lock gun 13",
            ["gun", "antique"],
            "Formula One wheel gun",
        )
        self.assertLess(score, 0)

    def test_script_media_plan_survives_explainer_mode_enforcement(self):
        scenes = [
            {"type": "process_diagram", "visualQuery": "pit crew marks", "mediaMode": "video"},
            {"type": "cinema_outro", "visualQuery": "race finish", "mediaMode": "image"},
        ]
        preserved = generate_assets.enforce_explainer_visuals(
            [dict(scene) for scene in scenes], "explainer", preserve_media=True
        )
        self.assertEqual([scene["mediaMode"] for scene in preserved], ["video", "image"])
        defaulted = generate_assets.enforce_explainer_visuals(
            [dict(scene) for scene in scenes], "explainer"
        )
        self.assertEqual(defaulted[0]["mediaMode"], "graphic")

    def test_openverse_rejects_tail_words_from_an_unrelated_meeting(self):
        score = generate_assets._openverse_score(
            "489 Entiat Fire, Wenatchee Nat'l Forest, overhead strategy meeting 1970",
            ["fire", "forest", "meeting"],
            "macro Formula 1 garage engineers strategy meeting",
        )

        self.assertLess(score, 0)

    def test_openverse_unrelated_cc0_photo_scores_zero(self):
        score = generate_assets._openverse_score(
            "Mountain lake at sunrise",
            ["landscape", "nature"],
            "trader hands bond papers desk",
        )

        self.assertLessEqual(score, 0)

    def test_finance_gate_rejects_generic_data_photo_without_a_finance_subject(self):
        generate_assets.set_active_topic_kind("market_update")
        try:
            score = generate_assets._openverse_score(
                "Language Categories · cogblog",
                ["data", "language", "design"],
                "financial data",
            )
        finally:
            generate_assets.set_active_topic_kind("")

        self.assertLess(score, 0)

    def test_finance_gate_accepts_a_photo_that_proves_the_finance_subject(self):
        generate_assets.set_active_topic_kind("market_update")
        try:
            score = generate_assets._openverse_score(
                "Traders on the New York Stock Exchange floor",
                ["stock exchange", "trading"],
                "stock exchange trading floor",
            )
        finally:
            generate_assets.set_active_topic_kind("")

        self.assertGreater(score, 0)

    def test_real_media_is_preferred_before_generative_image(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            original_dir = os.getcwd()
            os.chdir(temp_dir)
            try:
                with (
                    patch.object(generate_assets, "try_archive_org_video", return_value=False),
                    patch.object(generate_assets, "try_wikimedia_video", return_value=False),
                    patch.object(generate_assets, "_fetch_wikimedia_photo", return_value=("", "none")),
                    patch.object(
                        generate_assets,
                        "_fetch_openverse_photo",
                        return_value=("media/scene_9_openverse.jpg", "image"),
                    ) as openverse,
                    patch.object(generate_assets.requests, "get") as get,
                ):
                    result = generate_assets._fetch_broll_or_ai_visual_uncached(
                        "trader hands bond papers desk", 9, "vertical"
                    )
            finally:
                os.chdir(original_dir)

        self.assertEqual(result, ("media/scene_9_openverse.jpg", "image"))
        openverse.assert_called_once()
        get.assert_not_called()

    def test_licensed_only_fetch_does_not_request_synthetic_artwork(self):
        with (
            patch.object(generate_assets, "has_stock_video_keys", return_value=False),
            patch.object(generate_assets, "try_archive_org_video", return_value=False),
            patch.object(generate_assets, "try_wikimedia_video", return_value=False),
            patch.object(generate_assets, "_fetch_wikimedia_photo", return_value=("", "none")),
            patch.object(generate_assets, "_fetch_openverse_photo", return_value=("", "none")),
            patch.object(generate_assets, "generate_from_environment") as comfy,
            patch.object(generate_assets.requests, "get") as get,
        ):
            result = generate_assets._fetch_broll_or_ai_visual_uncached(
                "trader at a desk", 0, "vertical", allow_generated=False
            )
        self.assertEqual(result, ("", "none"))
        comfy.assert_not_called()
        get.assert_not_called()

    def test_generative_image_cooldown_skips_repeated_provider_calls(self):
        generate_assets._AI_IMAGE_COOLDOWN_UNTIL = time.time() + 600
        with tempfile.TemporaryDirectory() as temp_dir:
            original_dir = os.getcwd()
            os.chdir(temp_dir)
            try:
                with (
                    patch.object(generate_assets, "try_archive_org_video", return_value=False),
                    patch.object(generate_assets, "try_wikimedia_video", return_value=False),
                    patch.object(generate_assets, "_fetch_wikimedia_photo", return_value=("", "none")),
                    patch.object(generate_assets, "_fetch_openverse_photo", return_value=("", "none")),
                    patch.object(generate_assets.requests, "get") as get,
                ):
                    result = generate_assets._fetch_broll_or_ai_visual_uncached(
                        "printed inflation release marked calendar", 8, "vertical"
                    )
            finally:
                os.chdir(original_dir)

        self.assertEqual(result, ("", "none"))
        get.assert_not_called()

    def test_openverse_query_ladder_reaches_physical_bigrams(self):
        queries = generate_assets._openverse_queries(
            "bank teller counting cash machine"
        )

        self.assertIn("bank teller", queries)
        self.assertIn("cash machine", queries)
        self.assertEqual(queries[0], "bank teller counting cash machine")

    def test_openverse_scoring_allows_one_relevant_subject_word(self):
        score = generate_assets._openverse_score(
            "Supermarket shelf with price tags",
            ["grocery", "retail"],
            "supermarket shelf price labels macro",
        )

        self.assertGreater(score, 0)

    def test_openverse_fallback_accepts_only_cc0_or_public_domain_photos(self):
        search = Mock(status_code=200)
        search.json.return_value = {
            "results": [
                {
                    "title": "Gold bars in a vault",
                    "license": "by-sa",
                    "url": "https://images.example/by-sa.jpg",
                },
                {
                    "title": "Gold bars inside a vault",
                    "license": "cc0",
                    "url": "https://images.example/gold.jpg",
                    "creator": "Test Photographer",
                },
            ]
        }
        search.raise_for_status = Mock()
        photo = Mock(
            content=b"\xff\xd8" + b"x" * 6000,
            headers={"Content-Type": "image/jpeg"},
        )
        photo.raise_for_status = Mock()
        generate_assets.SCENE_MEDIA_CREDITS.clear()
        with tempfile.TemporaryDirectory() as temp_dir:
            original_dir = os.getcwd()
            os.chdir(temp_dir)
            try:
                with patch.object(
                    generate_assets.requests,
                    "get",
                    side_effect=[search, photo],
                ) as get:
                    result = generate_assets._fetch_openverse_photo(
                        "gold bars vault", 3, "vertical"
                    )
                self.assertEqual(result, ("media/scene_3_openverse.jpg", "image"))
                self.assertTrue(os.path.isfile("public/media/scene_3_openverse.jpg"))
                self.assertIn("Openverse", generate_assets.SCENE_MEDIA_CREDITS[3])
                self.assertEqual(get.call_count, 2)
                self.assertEqual(
                    get.call_args_list[0].kwargs["params"]["license"],
                    "cc0,pdm",
                )
            finally:
                os.chdir(original_dir)
                generate_assets.SCENE_MEDIA_CREDITS.clear()

    def test_archive_video_requires_reusable_rights_and_trims_bounded_file(self):
        search = Mock()
        search.json.return_value = {"response": {"docs": [{"identifier": "gold-film"}]}}
        search.raise_for_status = Mock()
        metadata = Mock()
        metadata.json.return_value = {
            "metadata": {
                "licenseurl": "https://creativecommons.org/publicdomain/zero/1.0/"
            },
            "files": [{"name": "gold-market.mp4", "size": "1200000"}],
        }
        metadata.raise_for_status = Mock()
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "scene.mp4")
            with (
                patch.object(generate_assets.requests, "get", side_effect=[search, metadata]),
                patch.object(generate_assets, "_download_bounded", return_value=True),
                patch.object(generate_assets, "_trim_video_clip", return_value=True) as trim,
            ):
                result = generate_assets.try_archive_org_video(
                    "gold market at night", 0, "vertical", output_path
                )

        self.assertTrue(result)
        trim.assert_called_once()

    def test_flux_prompt_locks_topic_and_rejects_non_photographic_outputs(self):
        image = Mock(
            status_code=200,
            content=b"\xff\xd8" + b"x" * 6000,
            headers={"Content-Type": "image/jpeg"},
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            original_dir = os.getcwd()
            os.chdir(temp_dir)
            try:
                with (
                    patch.object(generate_assets, "try_archive_org_video", return_value=False),
                    patch.object(generate_assets, "try_wikimedia_video", return_value=False),
                    patch.object(generate_assets, "_fetch_wikimedia_photo", return_value=("", "none")),
                    patch.object(generate_assets, "_fetch_openverse_photo", return_value=("", "none")),
                    patch.object(generate_assets.requests, "get", return_value=image) as get,
                ):
                    result = generate_assets.fetch_broll_or_ai_visual(
                        "gold bars vault", 2, "vertical"
                    )
            finally:
                os.chdir(original_dir)

        self.assertEqual(result, ("media/scene_2.jpg", "image"))
        prompt = urllib.parse.unquote(get.call_args.args[0])
        self.assertIn("gold, bars, vault", prompt)
        self.assertIn("NO anime", prompt)
        self.assertIn("NO random portrait", prompt)

    def test_visual_fetch_reuses_cached_image_without_calling_providers(self):
        image = Mock(
            status_code=200,
            content=b"\xff\xd8" + b"x" * 6000,
            headers={"Content-Type": "image/jpeg"},
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            original_dir = os.getcwd()
            os.chdir(temp_dir)
            try:
                with (
                    patch.dict(
                        os.environ,
                        {
                            "CINEMA_MEDIA_CACHE_DIR": os.path.join(temp_dir, "cache"),
                            "CINEMA_OFFLINE": "",
                        },
                    ),
                    patch.object(generate_assets, "try_archive_org_video", return_value=False),
                    patch.object(generate_assets, "try_wikimedia_video", return_value=False),
                    patch.object(generate_assets, "_fetch_wikimedia_photo", return_value=("", "none")),
                    patch.object(generate_assets, "_fetch_openverse_photo", return_value=("", "none")),
                    patch.object(generate_assets.requests, "get", return_value=image) as get,
                ):
                    first = generate_assets.fetch_broll_or_ai_visual(
                        "cinematic gold bars in a vault", 1, "vertical"
                    )
                    second = generate_assets.fetch_broll_or_ai_visual(
                        "CINEMATIC gold bars in a vault", 4, "vertical"
                    )
            finally:
                os.chdir(original_dir)

        self.assertEqual(first, ("media/scene_1.jpg", "image"))
        self.assertEqual(second, ("media/scene_4_cached.jpg", "image"))
        get.assert_called_once()

    def test_audio_vault_is_small_and_all_stems_decode(self):
        ffmpeg = generate_assets._ffmpeg_executable()
        with tempfile.TemporaryDirectory() as temp_dir:
            tracks = setup_real_audio.generate_audio_assets(temp_dir, duration=12)
            self.assertLess(
                sum(os.path.getsize(path) for path in tracks),
                5 * 1024 * 1024,
            )
            for path in tracks:
                subprocess.run(
                    [ffmpeg, "-v", "error", "-i", path, "-f", "null", "-"],
                    check=True,
                    capture_output=True,
                )

    def test_pollinations_free_limit_is_reported_without_retrying_other_models(self):
        response = Mock(
            status_code=402,
            text='{"error":{"code":"FREE_LIMIT","message":"Retry after 35s"}}',
        )

        with (
            patch.object(generate_assets, "GEMINI_API_KEY", ""),
            patch.object(generate_assets.requests, "post", side_effect=[response, response]) as post,
            patch.object(generate_assets.time, "sleep") as sleep,
        ):
            result = generate_assets.generate_storyboard(
                "A test prompt", "A test system prompt", 5
            )

        self.assertEqual(post.call_count, 1)
        sleep.assert_not_called()
        self.assertGreaterEqual(len(result["narration"].split()), 60)
        self.assertTrue(result.get("degradedMode"))
        self.assertEqual(len(result["scenes"]), 6)

    def test_short_storyboard_is_retried_with_an_explicit_minimum(self):
        scenes = [
            {
                "type": "cinema_hero",
                "weight": 0.2,
                "kicker": "OPENING",
                "headline": f"Scene {index}",
                "visualQuery": "cinematic ocean waves at night",
                "cameraMotion": "zoom_in",
                "sfxCue": "whoosh",
            }
            for index in range(5)
        ]
        short_response = Mock(
            status_code=200,
            json=lambda: {
                "choices": [{
                    "message": {
                        "content": json.dumps({"narration": "Too short.", "scenes": scenes})
                    }
                }]
            },
        )
        valid_storyboard = {
            "narration": VALID_NARRATION,
            "scenes": scenes,
        }
        valid_response = Mock(
            status_code=200,
            json=lambda: {
                "choices": [{
                    "message": {"content": json.dumps(valid_storyboard)}
                }]
            },
        )

        with (
            patch.object(generate_assets, "GEMINI_API_KEY", ""),
            patch.object(generate_assets.requests, "post", side_effect=[short_response, valid_response]) as post,
            patch.object(generate_assets.time, "sleep") as sleep,
        ):
            result = generate_assets.generate_storyboard("A test prompt", "A test system prompt", 5)

        self.assertEqual(result["narration"], valid_storyboard["narration"])
        self.assertEqual(result["scenes"], valid_storyboard["scenes"])
        self.assertEqual(result["storyboardProvider"], "pollinations:openai")
        self.assertEqual(post.call_count, 2)
        self.assertIn("at least 60 narration words", post.call_args_list[1].kwargs["json"]["messages"][1]["content"])
        sleep.assert_not_called()

    def test_gemini_falls_through_model_variants_when_free_tier_limited(self):
        scenes = [
            {
                "type": "cinema_hero",
                "weight": 0.2,
                "kicker": "OPENING",
                "headline": f"Scene {index}",
                "visualQuery": "cinematic ocean waves at night",
                "cameraMotion": "zoom_in",
                "sfxCue": "whoosh",
            }
            for index in range(5)
        ]
        storyboard = {
            "narration": VALID_NARRATION,
            "scenes": scenes,
        }
        limited = Mock(
            status_code=402,
            text='{"error":{"code":"FREE_LIMIT","message":"Retry after 35s"}}',
        )
        gemini = Mock(
            status_code=200,
            json=lambda: {
                "candidates": [{
                    "content": {"parts": [{"text": json.dumps(storyboard)}]}
                }]
            },
        )

        with (
            patch.object(generate_assets, "GEMINI_API_KEY", "test-gemini-key"),
            patch.object(generate_assets.requests, "post", side_effect=[limited, limited, gemini]) as post,
            patch.object(generate_assets.time, "sleep"),
        ):
            result = generate_assets.generate_storyboard("A test prompt", "A test system prompt", 5)

        self.assertEqual(result["narration"], storyboard["narration"])
        self.assertEqual(result["scenes"], storyboard["scenes"])
        self.assertEqual(result["storyboardProvider"], "gemini:gemini-3.6-flash")
        self.assertEqual(
            [call.args[0] for call in post.call_args_list],
            [
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent",
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent",
            ],
        )
        self.assertEqual(
            post.call_args_list[2].kwargs["headers"]["x-goog-api-key"],
            "test-gemini-key",
        )


    def test_gemini_rotates_to_second_key_after_rate_limit(self):
        storyboard = {
            "narration": VALID_NARRATION,
            "scenes": self._scenes(5),
        }
        limited = Mock(status_code=429, text="rate limited")
        success = Mock(
            status_code=200,
            json=lambda: {
                "candidates": [{
                    "content": {"parts": [{"text": json.dumps(storyboard)}]}
                }]
            },
        )
        with (
            patch.object(generate_assets, "GEMINI_API_KEY", "first-key"),
            patch.dict(
                os.environ,
                {
                    "GEMINI_API_KEY_1": "second-key",
                    "PREFER_GEMINI": "1",
                },
                clear=False,
            ),
            patch.object(generate_assets.requests, "post", side_effect=[limited, success]) as post,
        ):
            result = generate_assets.generate_storyboard("A test prompt", "A test system prompt", 5)

        self.assertEqual(result["storyboardProvider"], "gemini:gemini-3.8-flash")
        self.assertEqual(
            [call.kwargs["headers"]["x-goog-api-key"] for call in post.call_args_list],
            ["first-key", "second-key"],
        )

    def test_free_llm_chain_can_direct_the_storyboard(self):
        storyboard = {
            "narration": VALID_NARRATION,
            "scenes": self._scenes(5),
        }
        with (
            patch.object(generate_assets, "GEMINI_API_KEY", ""),
            patch.object(generate_assets, "free_llm_providers", return_value=["Groq"]),
            patch.object(
                generate_assets,
                "generate_free_llm_json",
                return_value=(json.dumps(storyboard), "groq:llama-3.3-70b-versatile"),
            ),
            patch.object(generate_assets.requests, "post") as post,
        ):
            result = generate_assets.generate_storyboard("A test prompt", "A test system prompt", 5)

        self.assertEqual(
            result["storyboardProvider"], "free-llm:groq:llama-3.3-70b-versatile"
        )
        post.assert_not_called()

    def test_free_llm_refines_only_compatible_visual_queries(self):
        scenes = [
            {"headline": "Shelves", "visualQuery": "supermarket shelves price labels"},
            {"headline": "Cash", "visualQuery": "bank teller counting cash"},
            {"headline": "Floor", "visualQuery": "trading desk bond papers"},
        ]
        response = json.dumps({
            "scenes": [
                {"index": 0, "visualQuery": "supermarket checkout counter receipt"},
                {"index": 1, "visualQuery": "bank vault cash counting machine"},
                # Duplicate of scene 0: must be rejected.
                {"index": 2, "visualQuery": "supermarket checkout counter receipt"},
            ]
        })
        with (
            patch.object(generate_assets, "free_llm_providers", return_value=["Groq"]),
            patch.object(
                generate_assets,
                "generate_free_llm_json",
                return_value=(response, "groq:llama-3.3-70b-versatile"),
            ),
        ):
            result = generate_assets._refine_visual_queries(scenes, "inflation and rent")

        self.assertEqual(result[0]["visualQuery"], "supermarket checkout counter receipt")
        self.assertEqual(result[1]["visualQuery"], "bank vault cash counting machine")
        self.assertEqual(result[2]["visualQuery"], "trading desk bond papers")
        self.assertEqual(
            result[0]["visualQuerySource"], "free-llm:groq:llama-3.3-70b-versatile"
        )


    def test_rate_limited_gemini_models_are_skipped_instead_of_retried(self):
        storyboard = {
            "narration": VALID_NARRATION,
            "scenes": self._scenes(5),
        }
        pollinations = Mock(
            status_code=200,
            json=lambda: {
                "choices": [{"message": {"content": json.dumps(storyboard)}}]
            },
        )
        cooldown = time.time() + 60
        with (
            patch.object(generate_assets, "GEMINI_API_KEY", "test-key"),
            patch.dict(os.environ, {"PREFER_GEMINI": "1"}, clear=False),
            patch.object(
                generate_assets,
                "_GEMINI_MODEL_COOLDOWN",
                {
                    "gemini-3.8-flash": cooldown,
                    "gemini-3.5-flash-lite": cooldown,
                    "gemini-3.6-flash": cooldown,
                },
            ),
            patch.object(generate_assets, "free_llm_providers", return_value=[]),
            patch.object(generate_assets.requests, "post", return_value=pollinations) as post,
        ):
            result = generate_assets.generate_storyboard(
                "A test prompt", "A test system prompt", 5
            )

        self.assertEqual(result["storyboardProvider"], "pollinations:openai")
        self.assertEqual(post.call_count, 1)
        self.assertIn("text.pollinations.ai", post.call_args.args[0])


    def test_scene_cuts_snap_to_nearby_beats(self):
        scenes = [
            {"startSec": 0.0, "endSec": 5.1},
            {"startSec": 5.1, "endSec": 10.2},
            {"startSec": 10.2, "endSec": 15.0},
        ]

        snapped = generate_assets.snap_scene_boundaries_to_beats(
            scenes, [1.0, 4.9, 10.05, 14.8]
        )

        self.assertEqual(snapped, 2)
        self.assertEqual(scenes[0]["endSec"], 4.9)
        self.assertEqual(scenes[1]["startSec"], 4.9)
        self.assertEqual(scenes[1]["endSec"], 10.05)
        self.assertEqual(scenes[2]["startSec"], 10.05)
        self.assertEqual(scenes[2]["endSec"], 15.0)

    def test_distant_beats_do_not_move_a_cut(self):
        scenes = [
            {"startSec": 0.0, "endSec": 5.0},
            {"startSec": 5.0, "endSec": 10.0},
        ]

        snapped = generate_assets.snap_scene_boundaries_to_beats(
            scenes, [1.0, 2.0, 8.0, 9.0]
        )

        self.assertEqual(snapped, 0)
        self.assertEqual(scenes[0]["endSec"], 5.0)


    def test_keyless_licensed_video_waterfall_runs_without_stock_api_keys(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "scene.mp4")
            def write_clip(prompt, target, orientation, **kwargs):
                Path(target).write_bytes(b"licensed-footage")
                return True
            with (
                patch.dict(os.environ, {
                    "CINEMA_MEDIA_CACHE_DIR": os.path.join(temp_dir, "cache"),
                    "PEXELS_API_KEY": "",
                    "PIXABAY_API_KEY": "",
                }),
                patch.object(generate_assets, "generate_from_environment", return_value=[]),
                patch.object(generate_assets, "fetch_best_real_video", side_effect=write_clip) as waterfall,
                patch.object(generate_assets, "_media_memory_enabled", return_value=False),
                patch.object(generate_assets, "_is_valid_mp4", return_value=True),
            ):
                generated = generate_assets.try_generate_ai_video_clip(
                    "Gold bullion vault documentary footage", 1, "vertical", output_path
                )
            self.assertTrue(generated)
            self.assertTrue(os.path.isfile(output_path))
            waterfall.assert_called_once()
            self.assertEqual(waterfall.call_args.kwargs["variation"], generate_assets.JOB_ID)

    def test_script_storyboard_replaces_all_graphic_model_plan(self):
        script = (
            "Ek Formula 1 car sirf 2.2 second mein rukti hai, aur chaar tyre badal jaate hain. "
            "Yeh magic nahi, ek drilled team ka system hai. "
            "Pehle, gunman signal par wait karta hai; car aate hi har wheel ke paas ek athlete pahunchta hai. "
            "Phir, pneumatic wheel gun ek hi second mein purane nut ko kholta hai. "
            "Naya tyre pehle se ready hota hai, sahi temperature aur sahi direction mein. "
            "Team ka ek hi goal hota hai: har move pehle se practice kiya hua ho. "
            "Isliye twenty mechanics ek body ki tarah kaam karte hain. "
            "Race mein har tenth of a second matter karta hai. "
            "Aur yahi discipline race jeetne aur haarne ka farq banati hai."
        )
        weak = {
            "title": "The 2.2-Second Pit Stop",
            "narration": script,
            "storyboardProvider": "gemini:test",
            "scenes": [
                {
                    "type": "process_diagram", "weight": 1.0,
                    "kicker": f"STEP {index}", "headline": f"Generic {index}",
                    "visualQuery": "abstract racing graphic closeup",
                    "cameraMotion": "zoom_in", "sfxCue": "pulse",
                    "mediaMode": "graphic",
                }
                for index in range(12)
            ],
        }
        repaired = generate_assets.harden_script_storyboard(
            weak, script, job_id="pit-repair-test"
        )
        self.assertIn("script-scene-repair", repaired["storyboardProvider"])
        self.assertEqual(repaired["scriptScenePlan"], "script-derived-repair")
        self.assertEqual(len(repaired["scenes"]), 6)
        self.assertEqual(
            {scene["mediaMode"] for scene in repaired["scenes"]},
            {"image", "video"},
        )
        for scene in repaired["scenes"]:
            self.assertTrue(scene.get("bullets"))
            self.assertNotIn("Generic", scene["headline"])


if __name__ == "__main__":
    unittest.main()
