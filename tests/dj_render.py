"""Measure the catalogue itself with SuperCollider NRT. No audio device required."""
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

catalogue = {fx['id'].split('scmixer.dj')[-1]: fx for fx in effects}
tests = [
    ('eq', 350, {}, 0),
    ('eq', 350, {'bodyDb': 6}, 6),
    ('eq', 2000, {'presenceDb': -30}, -30),
    ('eq', 250, {'bassDb': -30}, -3.01),
    ('eq', 2500, {'airDb': -30}, -3.01),
    ('cross', 440, {'crossPos': .5}, -4),
    ('cross', 440, {'crossPos': 1}, -120),
    ('cross', 440, {'sideX': 0, 'crossPos': 1}, 0),
    ('monitor', 440, {'listenMix': 1}, -120),
    ('monitor', 440, {'listenMix': .5, 'cueSide': 0}, -6.02),
    ('vcf', 1000, {}, -3.01),
    ('vcf', 1000, {'lowMix': 0, 'bandMix': 1}, 0),
    ('vcf', 1000, {'lowMix': 0, 'bandMix': 0, 'highMix': 1}, -3.01),
    ('vcf', 1000, {'highMix': 1, 'bandMix': 1, 'sweepOct': 3}, 0),
]


def measure(folder, index, name, hz, settings, expected):
    fx = catalogue[name]
    values = [settings.get(p['name'], p['default']) for p in fx['parameters']]
    args = ', '.join(map(str, values))
    # Controls, as in the hosts (do not constant-fold the filter controls).
    path = folder / 'measure.scd'
    path.write_text('''(
    try {
        var fx = %s;
        var def = SynthDef(\\test, {
            var signal = SinOsc.ar(%s, 0, 0.1);
            var parameters = NamedControl.kr(\\params, [%s]);
            Out.ar(0, fx.valueArray([signal] ++ parameters));
        });
        Score([[0, [\\d_recv, def.asBytes, [\\s_new, \\test, 1000, 0, 0]]],
               [1, [\\n_free, 1000]]]).write(%s);
        0.exit;
    } { |e| e.reportError; 1.exit };
    )''' % (function(fx), hz, args, json.dumps((folder/'score.osc').as_posix())))
    subprocess.run(['sclang', '-D', str(path)], cwd=folder, check=True, timeout=30,
                   stdout=subprocess.DEVNULL)
    subprocess.run(['scsynth', '-o', '1', '-i', '0', '-N', 'score.osc', '_', 'signal.wav',
                    '48000', 'WAV', 'int24'], cwd=folder, check=True, timeout=15,
                   stdout=subprocess.DEVNULL)
    with wave.open(str(folder/'signal.wav'), 'rb') as wav:
        wav.setpos(24000)
        data = wav.readframes(21600)
    samples = [int.from_bytes(b, 'little', signed=True)/8388608 for b, in struct.iter_unpack('3s', data)]
    rms = math.sqrt(sum(x*x for x in samples)/len(samples))
    db = 20 * math.log10(max(1e-6, rms * math.sqrt(2) / .1))
    print(index, name, hz, settings, round(db, 3), 'dB')
    assert abs(db - expected) < .15, (db, expected)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        for i, test in enumerate(tests):
            measure(Path(tmp), i, *test)
