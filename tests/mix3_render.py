"""Render the Mix 3 EQs with SuperCollider NRT and compare them with their Faust sources.

Expected values come from Mix3/*.dsp compiled with Faust 2.70.3, same signal and window: sine at -20 dB peak,
48 kHz, RMS over 21,600 samples from 0.5 s. No audio device required.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tempfile
import dj_render
from dj_render import effects

dj_render.catalogue = {fx['id'].split('scmixer.mix')[-1]: fx for fx in effects if fx['id'].startswith('scmixer.mix')}
tests = [
    ("warmchannel", 40, {"bassDb": 10}, 9.768),
    ("warmchannel", 990, {"midDb": -25}, -19.202),
    ("warmchannel", 12000, {"trebleDb": 10}, 8.822),
    ("warmchannel", 6000, {"bassDb": -30, "trebleDb": -30, "levelDb": -6}, -10.685),
    ("warmmaster", 40, {"bassDb": 12}, 11.998),
    ("warmmaster", 990, {"midDb": -60}, -38.623),
    ("warmmaster", 12000, {"trebleDb": 12}, 11.966),
    ("warmmaster", 6000, {"bassDb": -60, "trebleDb": -60, "levelDb": -6}, -22.535),
    ("orbitmanual", 40, {"bassDb": 6}, 5.831),
    ("orbitmanual", 990, {"midDb": -60}, -12.883),
    ("orbitmanual", 12000, {"trebleDb": 6}, 5.925),
    ("orbitmanual", 990, {"hpHz": 700, "lpHz": 1400}, -1.931),
    ("orbitmanual", 100, {"hpHz": 700, "lpHz": 1400}, -33.822),
    ("orbitmanual", 6000, {"bassDb": -60, "trebleDb": -60, "levelDb": -6}, -26.757),
    ("orbitweb", 40, {"bassDb": 6}, 5.478),
    ("orbitweb", 990, {"midDb": -60}, -19.399),
    ("orbitweb", 12000, {"trebleDb": 6}, 5.833),
    ("orbitweb", 6000, {"bassDb": -60, "trebleDb": -60, "levelDb": -6}, -20.548),
    ("cr1604", 40, {"bassDb": 15}, 13.739),
    ("cr1604", 990, {"midDb": -15}, -3.29),
    ("cr1604", 12000, {"trebleDb": 15}, 7.5),
    ("cr1604", 6000, {"bassDb": -15, "trebleDb": -15, "levelDb": -6}, -6.643),
]

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        for i, test in enumerate(tests):
            dj_render.measure(Path(tmp), i, *test)
