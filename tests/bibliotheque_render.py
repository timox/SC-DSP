"""Measure the EFFETS.md processors with SuperCollider NRT. No audio device required."""
import json
import math
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sync import effects, function

catalogue = {fx['id']: fx for fx in effects}
# (effet, entrée gauche, entrée droite, réglages, mesure, attendu en dB, tolérance en dB)
# Une entrée est (fréquence en Hz, amplitude crête). None : canal absent (mono).
# Mesure : canal 0, canal 1 ou somme des deux. Les niveaux sont relatifs à l'entrée 0.
tests = [
    ('scmixer.delay', (440, .1), None, {'mix': 0}, 'left', 0, .15),
    ('scmixer.delay', (440, .1), None, {'feedback': 0, 'mix': 1}, 'left', 0, .15),
    ('scmixer.delay', (500, .1), None, {'delaySec': .001, 'feedback': 0, 'mix': .5}, 'left', -120, 60),
    ('scmixer.reverb', (440, .1), None, {'mix': 0}, 'left', 0, .15),
    ('scmixer.chorus', (440, .1), None, {'mix': 0}, 'left', 0, .15),
    ('scmixer.chorus', (440, .1), None, {'depthMs': 0, 'mix': 1}, 'left', 0, .15),
    ('scmixer.chorus', (100, .1), None, {'baseMs': 5, 'depthMs': 0, 'mix': .5}, 'left', -120, 60),
    ('scmixer.phaser', (1000, .1), None, {'mix': 1}, 'left', 0, .15),
    ('scmixer.phaser', (1000, .1), None, {'centerHz': 1000, 'depthOct': 0, 'mix': .5}, 'left', -120, 60),
    ('scmixer.autopan', (440, .1), (440, .1), {'depth': 0}, 'left', 0, .15),
    ('scmixer.autopan', (440, .1), (440, .1), {'depth': 1, 'rateHz': 20 / 9}, 'left', -4.26, .15),
    ('scmixer.autopan', (440, .1), (440, .1), {'depth': 1, 'rateHz': 20 / 9}, 'right', -4.26, .15),
    ('scmixer.autopan', (440, .1), (440, .1), {'depth': 1, 'rateHz': 20 / 9}, 'sum', -6.02, .15),
    ('scmixer.gate', (440, .1), None, {'thresholdDb': -40}, 'left', 0, .15),
    ('scmixer.gate', (440, .1), None, {'thresholdDb': -10, 'floorDb': -40}, 'left', -40, .15),
    ('scmixer.deesser', (200, .1), None, {'ratio': 20}, 'left', 0, .15),
    ('scmixer.deesser', (10000, .1), None, {'ratio': 1}, 'left', 0, .15),
    ('scmixer.deesser', (1000, .1), None, {'ratio': 20}, 'left', 0, .15),
    ('scmixer.deesser', (10000, .1), None, {'ratio': 20}, 'left', -7.7, .6),
    ('scmixer.deesser', (10000, .1), None, {'ratio': 20, 'thresholdDb': -40}, 'left', -14.4, .6),
    ('scmixer.freqshift', (1000, .1), None, {'mix': 0}, 'left', 0, .15),
    ('scmixer.freqshift', (1000, .1), None, {'shiftHz': 200}, 'left', 0, .15),
    ('scmixer.resonz', (1000, .1), None, {}, 'left', 0, .15),
    ('scmixer.resonz', (1000, .1), None, {'levelDb': -6}, 'left', -6, .15),
    ('scmixer.resonz', (4000, .1), None, {}, 'left', -31.5, .5),
    ('scmixer.width', (440, .1), (440, -.1), {'width': 0}, 'left', -120, 60),
    ('scmixer.width', (440, .1), (440, -.1), {'width': 1}, 'left', 0, .15),
    ('scmixer.width', (440, .1), (440, .1), {'width': 2}, 'left', 0, .15),
    ('scmixer.width', (440, .1), (220, .1), {'width': 0}, 'left', -3.01, .15),
]


def tone(spec):
    hz, peak = spec
    return 'SinOsc.ar(%s, 0, %s)' % (hz, peak)


def measure(folder, index, name, left, right, settings, probe, expected, tolerance):
    fx = catalogue[name]
    values = [settings.get(p['name'], p['default']) for p in fx['parameters']]
    channels = [tone(left)] + ([tone(right)] if right else [])
    # Controls, as in the hosts (do not constant-fold the controls).
    path = folder / 'measure.scd'
    path.write_text('''(
    try {
        var fx = %s;
        var def = SynthDef(\\test, {
            var signal = [%s];
            var parameters = NamedControl.kr(\\params, [%s]);
            Out.ar(0, fx.valueArray([signal] ++ parameters));
        });
        Score([[0, [\\d_recv, def.asBytes, [\\s_new, \\test, 1000, 0, 0]]],
               [1, [\\n_free, 1000]]]).write(%s);
        0.exit;
    } { |e| e.reportError; 1.exit };
    )''' % (function(fx), ', '.join(channels), ', '.join(map(str, values)),
            json.dumps((folder/'score.osc').as_posix())))
    subprocess.run(['sclang', '-D', str(path)], cwd=folder, check=True, timeout=30,
                   stdout=subprocess.DEVNULL)
    subprocess.run(['scsynth', '-o', str(len(channels)), '-i', '0', '-N', 'score.osc', '_',
                    'signal.wav', '48000', 'WAV', 'int24'], cwd=folder, check=True, timeout=15,
                   stdout=subprocess.DEVNULL)
    with wave.open(str(folder/'signal.wav'), 'rb') as wav:
        width = wav.getnchannels()
        wav.setpos(24000)
        data = wav.readframes(21600)
    frames = [int.from_bytes(b, 'little', signed=True)/8388608 for b, in struct.iter_unpack('3s', data)]
    frames = [frames[i:i+width] for i in range(0, len(frames), width)]
    pick = {'left': lambda f: f[0], 'right': lambda f: f[1], 'sum': lambda f: sum(f) / len(f)}[probe]
    samples = [pick(f) for f in frames]
    rms = math.sqrt(sum(x*x for x in samples)/len(samples))
    db = 20 * math.log10(max(1e-6, rms * math.sqrt(2) / abs(left[1])))
    print(index, name, probe, settings, round(db, 3), 'dB')
    assert abs(db - expected) < tolerance, (db, expected)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        for i, test in enumerate(tests):
            measure(Path(tmp), i, *test)
