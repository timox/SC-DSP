"""Verify the free stereo boost against its declared gain and the actual Faust UI."""
import json
from pathlib import Path
import tempfile

import numpy as np

from lowend_profiles import ROOT, build, render

SOURCE = ROOT/"LowEndBoostExtended"
FIELDS = ["Frequency", "Boost", "Focus"]


def main():
    with tempfile.TemporaryDirectory() as directory:
        lib, descriptor = build(Path(directory), SOURCE/"LowEndBoostExtended.dsp",
                                "LowEndBoostExtended", FIELDS)
        assert descriptor == json.loads((SOURCE/"descriptor.json").read_text()), "Stale Faust descriptor"
        for sr in [44100, 48000, 96000]:
            t = np.arange(4*sr)/sr
            tail = slice(3*sr, None)
            tone = np.sin(2*np.pi*80*t)
            # A large signal on the other channel must not cancel the gain.
            a, b = render(lib, sr, [80, 12, 1.4], .1*tone, 4*tone)
            independent, _ = render(lib, sr, [80, 12, 1.4], .1*tone, np.zeros_like(tone))
            np.testing.assert_array_equal(a, independent)
            assert .395 < np.max(np.abs(a[tail])) < .401
            assert 15.8 < np.max(np.abs(b[tail])) < 16.1
            neutral, _ = render(lib, sr, [80, 0, 1.4], 4*tone)
            np.testing.assert_allclose(neutral, (4*tone).astype(np.float32), atol=1e-5, rtol=0)
            for freq in [20, 80, 500]:
                sine = np.sin(2*np.pi*freq*t)
                for q in [.5, 4]:
                    left, right = render(lib, sr, [freq, 36, q], .1*sine, .4*sine)
                    peak_l, peak_r = np.max(np.abs(left[tail])), np.max(np.abs(right[tail]))
                    assert 6.25 < peak_l < 6.36 and 25 < peak_r < 25.5
                    print(f"{sr} Hz, {freq} Hz, Q={q}: +36 dB peaks {peak_l:.6f}, {peak_r:.6f}")
            # Automation at an exact sample, including both endpoints of all controls.
            change = sr//2 + 17
            first, last = [20, 36, 4], [500, 0, .5]
            l, r = .5*tone + .3*np.sin(2*np.pi*500*t), 1.7*np.sin(2*np.pi*40*t)
            a, b = render(lib, sr, first, l, r, 64, change, last)
            c, d = render(lib, sr, first, l, r, 511, change, last)
            np.testing.assert_array_equal(a, c)
            np.testing.assert_array_equal(b, d)
            print(f"{sr} Hz: independent channels, unity gain and exact automation partition")


if __name__ == "__main__":
    main()
