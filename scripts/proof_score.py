"""Synthesize a 10-second stereo cue for the Orbit reel proof."""
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np


def score():
    rate = 48000
    t = np.arange(rate * 10) / rate
    stereo = np.zeros((len(t), 2))
    rng = np.random.default_rng(77)

    def add(signal, pan=0):
        stereo[:] += signal[:, None] * np.sqrt([1-pan, 1+pan])

    for i, root in enumerate([110, 130.813, 87.307, 110]):
        u = np.maximum(t-i*2.5, 0)
        env = (1-np.exp(-12*u))*np.exp(-.95*u)
        for j, ratio in enumerate([.5, 1, 1.5, 2.25]):
            add(.09*env*np.sin(np.pi*2*root*ratio*u), (j-1.5)*.32)
        # Short filtered noise swell, then a pitched transient at the visual hit.
        hit = i*2.5 + round(74*(.44 if i in (1, 2) else .18))/30
        noise = np.convolve(rng.standard_normal(len(t)), np.ones(18)/18, 'same')
        add(.29*noise*np.exp(-((t-hit+.06)/.13)**2), .35*(-1)**i)
        v = np.maximum(t-hit, 0)
        add(.33*np.sin(2*np.pi*(54*v+4*(1-np.exp(-33*v))))*np.exp(-9*v))
        for k in range(4 if i != 3 else 1):
            x = np.maximum(t-hit-k*.3125, 0)
            freq = root*[4, 6, 9, 8][k]
            add(.12*np.sin(2*np.pi*freq*x)*(1-np.exp(-500*x))*np.exp(-6*x), .45*(-1)**k)
    return (np.tanh(stereo)*np.minimum(1,(10-t[:,None])*3)*31000).astype('<i2')


if __name__ == '__main__':
    video = Path(sys.argv[1])
    with wave.open(str(video.with_suffix('.wav')), 'wb') as wav:
        wav.setparams((2, 2, 48000, 0, 'NONE', ''))
        wav.writeframes(score().tobytes())
    subprocess.run(['ffmpeg', '-n', '-v', 'error', '-i', str(video), '-i',
                    str(video.with_suffix('.wav')), '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-af', 'loudnorm=I=-15:TP=-2:LRA=7',
                    '-ar', '48000', '-c:a', 'aac', '-b:a', '256k',
                    '-movflags', '+faststart', sys.argv[2]], check=True)
