from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import tempfile
import wave

import numpy as np


TRACKS = (
    "phonk_bed.mp3",
    "cinema_bed.mp3",
    "sfx_whoosh.mp3",
    "sfx_whoosh_2.mp3",
    "sfx_whoosh_3.mp3",
    "sfx_boom.mp3",
    "sfx_boom_2.mp3",
    "sfx_boom_3.mp3",
    "sfx_pop.mp3",
    "sfx_pop_2.mp3",
    "sfx_pop_3.mp3",
)

SFX_VARIANTS = {
    "boom": ("sfx_boom.mp3", "sfx_boom_2.mp3", "sfx_boom_3.mp3"),
    "whoosh": ("sfx_whoosh.mp3", "sfx_whoosh_2.mp3", "sfx_whoosh_3.mp3"),
    "pulse": ("sfx_pop.mp3", "sfx_pop_2.mp3", "sfx_pop_3.mp3"),
}


def _ffmpeg_executable() -> str:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as error:
        raise RuntimeError(
            "FFmpeg is required. Install ffmpeg or imageio-ffmpeg."
        ) from error


def _run_track(ffmpeg: str, output_path: str, inputs: list[str], filters: str, duration: float) -> None:
    subprocess.run(
        [
            ffmpeg,
            "-y",
            *inputs,
            "-filter_complex",
            filters,
            "-map",
            "[mix]",
            "-t",
            str(duration),
            "-c:a",
            "libmp3lame",
            "-b:a",
            "128k",
            output_path,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=90,
    )
    if not os.path.isfile(output_path) or os.path.getsize(output_path) == 0:
        raise RuntimeError(f"FFmpeg did not produce the audio track: {output_path}")


def _write_musical_bed(path: str, duration: float, style: str) -> None:
    """Original instrumental underscore with discrete notes and quiet transients."""
    sample_rate = 44100
    time = np.arange(round(duration * sample_rate), dtype=np.float64) / sample_rate
    beat = 60 / (128 if style == "phonk" else 112)
    step = beat / 2
    local = np.mod(time, step)
    step_index = np.floor(time / step).astype(np.int64)
    # A-minor, F-major, C-major, G-major, each held for two bars.
    roots = np.array([45, 41, 48, 43])
    root = roots[(step_index // 16) % len(roots)]
    intervals = np.array([12, 19, 24, 19, 15, 19, 22, 19])
    # The major chord thirds differ from the first A-minor chord.
    third = np.where((step_index // 16) % 4 == 0, 3, 4)
    interval = intervals[step_index % len(intervals)]
    interval = np.where(step_index % len(intervals) == 4, third + 12, interval)
    pitch = 440 * np.power(2, (root + interval - 69) / 12)
    attack = 1 - np.exp(-local / 0.008)
    envelope = attack * np.exp(-local * (11 if style == "phonk" else 8))
    release = np.minimum(1, (step - local) / 0.018)
    pluck = (np.sin(2 * np.pi * pitch * local)
             + 0.2 * np.sin(4 * np.pi * pitch * local)) * envelope * release
    bass_pitch = 440 * np.power(2, (root - 69) / 12)
    bass_time = np.mod(time, beat * 2)
    bass = np.sin(2 * np.pi * bass_pitch * bass_time) * (
        1 - np.exp(-bass_time / 0.015)
    ) * np.exp(-bass_time * 3) * np.minimum(1, (beat * 2 - bass_time) / 0.03)
    kick_time = np.mod(time, beat * 2)
    kick = np.sin(2 * np.pi * (48 * kick_time + 5 * (1 - np.exp(-kick_time * 25))))
    kick *= (1 - np.exp(-kick_time / 0.003)) * np.exp(-kick_time * 20)
    pulse = np.sin(2 * np.pi * 1500 * local) * (1 - np.exp(-local / 0.001)) * np.exp(-local * 115)
    left = 0.13 * pluck + 0.09 * bass + 0.09 * kick + 0.012 * pulse
    right = 0.11 * pluck + 0.09 * bass + 0.09 * kick + 0.009 * pulse
    fade = np.minimum(1, time / 0.12) * np.minimum(1, (duration - time) / 0.4)
    stereo = np.column_stack((left * fade, right * fade))
    pcm = (np.clip(stereo, -0.95, 0.95) * 32767).astype("<i2")
    with wave.open(path, "wb") as audio:
        audio.setnchannels(2)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)
        audio.writeframes(pcm.tobytes())


def generate_audio_assets(output_dir: str = "assets/audio", duration: float = 45) -> list[str]:
    if duration < 10 or duration > 60:
        raise ValueError("Audio vault bed duration must be between 10 and 60 seconds.")
    os.makedirs(output_dir, exist_ok=True)
    ffmpeg = _ffmpeg_executable()
    for style in ("phonk", "cinema"):
        with tempfile.TemporaryDirectory(prefix="cinema-score-") as temporary:
            source = os.path.join(temporary, "score.wav")
            _write_musical_bed(source, duration, style)
            _run_track(
                ffmpeg, os.path.join(output_dir, f"{style}_bed.mp3"),
                ["-i", source],
                "[0:a]highpass=f=38,lowpass=f=6500,"
                "loudnorm=I=-21:TP=-3:LRA=7,aresample=44100[mix]",
                duration,
            )

    effects = {
        "sfx_whoosh.mp3": (
            "aevalsrc=0.15*sin(2*PI*(720*t-460*t*t))*sin(PI*t/0.24)^2:s=44100:d=0.24",
            "highpass=f=180,lowpass=f=2200,afade=t=in:d=0.015,"
            "afade=t=out:st=0.16:d=0.08,alimiter=limit=0.7[mix]",
            0.24,
        ),
        "sfx_whoosh_2.mp3": (
            "aevalsrc=0.14*sin(2*PI*(470*t+650*t*t))*sin(PI*t/0.28)^2:s=44100:d=0.28",
            "highpass=f=180,lowpass=f=2400,afade=t=in:d=0.02,"
            "afade=t=out:st=0.18:d=0.10,alimiter=limit=0.7[mix]",
            0.28,
        ),
        "sfx_whoosh_3.mp3": (
            "aevalsrc=0.13*sin(2*PI*(950*t-1100*t*t))*sin(PI*t/0.20)^2:s=44100:d=0.20",
            "highpass=f=300,lowpass=f=2600,afade=t=in:d=0.01,"
            "afade=t=out:st=0.12:d=0.08,alimiter=limit=0.7[mix]",
            0.20,
        ),
        "sfx_boom.mp3": (
            "aevalsrc=0.32*sin(2*PI*48*t)*exp(-3.2*t)"
            "+0.09*sin(2*PI*96*t)*exp(-5*t):s=44100:d=1.5",
            "lowpass=f=260,aecho=0.65:0.55:65:0.24,"
            "afade=t=in:st=0:d=0.015,afade=t=out:st=0.72:d=0.78,"
            "alimiter=limit=0.9[mix]",
            1.5,
        ),
        "sfx_boom_2.mp3": (
            "aevalsrc=0.29*sin(2*PI*38*t)*exp(-2.8*t)"
            "+0.11*sin(2*PI*76*t)*exp(-4.4*t):s=44100:d=1.5",
            "lowpass=f=210,aecho=0.68:0.6:92:0.28,"
            "afade=t=in:st=0:d=0.02,afade=t=out:st=0.68:d=0.82,"
            "alimiter=limit=0.9[mix]",
            1.5,
        ),
        "sfx_boom_3.mp3": (
            "aevalsrc=0.27*sin(2*PI*62*t)*exp(-3.6*t)"
            "+0.08*sin(2*PI*124*t)*exp(-5.4*t):s=44100:d=1.2",
            "lowpass=f=340,aecho=0.66:0.48:48:0.2,"
            "afade=t=in:st=0:d=0.012,afade=t=out:st=0.56:d=0.64,"
            "alimiter=limit=0.9[mix]",
            1.2,
        ),
        "sfx_pop.mp3": (
            "aevalsrc=0.14*(sin(2*PI*660*t)+0.45*sin(2*PI*990*t))"
            "*exp(-8*t):s=44100:d=0.42",
            "lowpass=f=3200,afade=t=in:st=0:d=0.01,"
            "afade=t=out:st=0.18:d=0.24,alimiter=limit=0.88[mix]",
            0.42,
        ),
        "sfx_pop_2.mp3": (
            "aevalsrc=0.12*(sin(2*PI*520*t)+0.38*sin(2*PI*780*t))"
            "*exp(-7*t):s=44100:d=0.5",
            "lowpass=f=2600,aecho=0.7:0.35:38:0.12,"
            "afade=t=in:st=0:d=0.01,afade=t=out:st=0.22:d=0.28,"
            "alimiter=limit=0.88[mix]",
            0.5,
        ),
        "sfx_pop_3.mp3": (
            "aevalsrc=0.13*(sin(2*PI*740*t)+0.32*sin(2*PI*1110*t))"
            "*exp(-9*t):s=44100:d=0.38",
            "lowpass=f=3800,afade=t=in:st=0:d=0.008,"
            "afade=t=out:st=0.16:d=0.22,alimiter=limit=0.88[mix]",
            0.38,
        ),
    }
    for name, (source, filters, effect_duration) in effects.items():
        _run_track(
            ffmpeg,
            os.path.join(output_dir, name),
            ["-f", "lavfi", "-i", source],
            filters,
            effect_duration,
        )

    total_bytes = sum(os.path.getsize(os.path.join(output_dir, name)) for name in TRACKS)
    if total_bytes >= 5 * 1024 * 1024:
        raise RuntimeError(f"Audio vault exceeds 5 MiB ({total_bytes} bytes).")
    return [os.path.join(output_dir, name) for name in TRACKS]


def ensure_audio_assets(output_dir: str = "assets/audio") -> list[str]:
    paths = [os.path.join(output_dir, name) for name in TRACKS]
    if all(os.path.isfile(path) and os.path.getsize(path) > 0 for path in paths):
        return paths
    return generate_audio_assets(output_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate compact, keyless audio stems.")
    parser.add_argument("--output-dir", default="assets/audio")
    parser.add_argument("--duration", type=float, default=45)
    args = parser.parse_args()
    tracks = generate_audio_assets(args.output_dir, args.duration)
    total_bytes = sum(os.path.getsize(path) for path in tracks)
    print(f"Generated {len(tracks)} audio stems ({total_bytes} bytes) in {args.output_dir}.")


if __name__ == "__main__":
    main()
