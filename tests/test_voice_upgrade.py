"""Offline audio regressions. Test tones exercise DSP, never claim speech quality."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from scipy.io import wavfile
from ifx import sound


class VoiceTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.cache=self.root/'models'
        self.cache.mkdir()
        cache_patch=patch.object(sound,'CACHE',self.cache)
        cache_patch.start()
        self.addCleanup(cache_patch.stop)
        self.plan=dict(kind='custom',cut='macro',bpm=120,cues=[
            dict(line=line,minimum=1.2,shot=str(i),role=role,visual=visual)
            for i,(line,role,visual) in enumerate([
                ('Did you check?','hook','focus'),('Here is why.','payoff','ticket'),
                ('Follow IFX Trades.','close','brand')])])
        script='\n'.join(c['line'] for c in self.plan['cues'])
        self.folder=self.root/'narration'/hashlib.sha256(script.encode()).hexdigest()

    def test_pronunciation(self):
        self.assertEqual(sound.spoken_text('IFXTrades and the CPI.'),'I F X Trades and the C P I.')

    def test_cache_repair(self):
        path=self.cache/'bad.npy'
        path.write_bytes(b'bad')
        data=np.sin(np.arange(24000)*.08)*.15
        actual=sound.neural_take(path,lambda:(data,24000))
        np.testing.assert_array_equal(sound.neural_take(path,lambda:self.fail('cache miss')),actual)
        self.assertEqual(list(self.cache.iterdir()),[path])

    def test_bad_takes(self):
        for data in [np.zeros(24000),np.ones(24000),np.full(24000,np.nan),np.zeros((24000,2))]:
            with self.assertRaises(ValueError):
                sound.clean_take(data,24000)

    def test_recorded_only(self):
        with patch.dict(os.environ,IFX_REQUIRE_RECORDING='1'):
            with self.assertRaisesRegex(ValueError,'Human narration required'):
                sound.synthesize(self.plan)
            self.folder.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError,'Incomplete'):
                sound.synthesize(self.plan)

    def test_real_mix(self):
        self.folder.mkdir(parents=True)
        for i,sr in enumerate([24000,44100,48000]):
            waveform=.25*np.sin(2*np.pi*(190+i*60)*np.arange(sr)/sr)
            wavfile.write(self.folder/f'{i+1:02d}.wav',sr,np.int16(32767*waveform))
        takes=sound.synthesize(self.plan,60)
        self.assertEqual(self.plan['narration_source'],'recorded')
        def render():
            path=self.root/'mix.wav'
            sound.mix(self.plan,takes,path)
            rate,data=wavfile.read(path)
            self.assertEqual(rate,48000)
            self.assertEqual(data.shape,(self.plan['frames']*800,2))
            self.assertLess(np.abs(data).max(),31000)
            for cue in self.plan['cues']:
                a=cue['start']*800+6000
                sample=data[a:a+47000].astype(float)/32768
                self.assertGreater(sample.mean(axis=1).std(),.08)
            return data
        audio=render()
        np.testing.assert_array_equal(audio,render())
        self.plan['cues'][0]['line']='Another topic.'
        self.assertFalse(np.array_equal(audio,render()))
        with self.assertRaisesRegex(ValueError,'Missing dialogue'):
            sound.mix(self.plan,takes[:-1],self.root/'bad.wav')
        takes[-1][:]=0
        with self.assertRaisesRegex(ValueError,'Silent'):
            sound.mix(self.plan,takes,self.root/'bad.wav')


if __name__=='__main__':
    unittest.main()
