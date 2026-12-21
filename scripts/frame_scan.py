"""Measure constant-frame-rate masters with audio starting at video time zero."""
import csv
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np


def scan(path, dest):
    info = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=avg_frame_rate', '-of', 'json', path])
    fps = float(Fraction(json.loads(info)['streams'][0]['avg_frame_rate']))

    def decode(*args):
        return subprocess.check_output(['ffmpeg', '-v', 'error', '-i', path, *args, '-'])

    audio = np.frombuffer(decode('-ac', '1', '-ar', '24000', '-f', 'f32le'), '<f4')
    frames = np.frombuffer(decode('-vf', 'scale=160:90', '-vsync', '0',
                                  '-pix_fmt', 'gray', '-f', 'rawvideo'), np.uint8).reshape(-1, 90, 160)
    prev = frames[0].astype(float)
    with Path(dest).open('w', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(['frame', 'seconds', 'luma', 'mean_abs_change', 'rms_dbfs', 'peak_dbfs'])
        for i, frame in enumerate(frames):
            a = audio[round(i*24000/fps):round((i+1)*24000/fps)]
            rms = np.sqrt(np.mean(a*a)) if a.size else 0
            peak = np.max(np.abs(a), initial=0)
            writer.writerow([i, round(i/fps, 5), round(frame.mean(), 2),
                             round(np.abs(frame-prev).mean(), 3),
                             *[round(20*np.log10(max(1e-6, v)), 2) for v in (rms, peak)]])
            prev = frame.astype(float)


if __name__ == '__main__':
    scan(*sys.argv[1:])
