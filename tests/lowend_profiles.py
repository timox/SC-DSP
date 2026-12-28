"""Offline profile fit and regression checks against the actual Faust code."""
import argparse
import ctypes
import hashlib
import itertools
import json
import os
import shutil
from pathlib import Path
import subprocess
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["crossover", "punch", "sustain", "threshold", "ratio",
          "detectorAttack", "detectorRelease", "mix"]
# Target RMS changes in dB relative to the neutral crossover:
# onset (40 ms), quiet continuous tone, loud continuous tone.
TARGETS = {
    "Tight Kick": (120, 45, 120, (3, -2, -4)),
    "Deep Bass": (100, 65, 180, (0, 3, 0)),
    "Acid": (180, 25, 85, (2, 1, -3)),
    "Punch & Sustain": (140, 65, 150, (4, 2, 0)),
    "Clean Low End": (120, 45, 120, (0, 0, -3)),
    "Warm Low End": (150, 80, 200, (0, 2, 1)),
}
F32 = np.ctypeslib.ndpointer(dtype=np.float32, flags="C_CONTIGUOUS")


def build(tmp, source_path=ROOT/"LowEnd/LowEnd.dsp", class_name="LowEnd", fields=FIELDS):
    faust = os.environ.get("FAUST", "faust")
    flags = ["-I", os.environ["FAUST_LIBS"]] if "FAUST_LIBS" in os.environ else []
    source = tmp/source_path.name
    shutil.copyfile(source_path, source)
    subprocess.run([faust, *flags, "-lang", "cpp", "-cn", class_name, "-json",
                    "-o", str(tmp/"generated.hpp"), str(source)], check=True)
    metadata = json.loads(source.with_suffix(".dsp.json").read_text())
    controls = []
    def visit(items):
        for item in items:
            if "items" in item:
                visit(item["items"])
            else:
                assert item["type"] == "hslider"
                meta = {k:v for m in item.get("meta",[]) for k,v in m.items()}
                controls.append(dict(id=item["shortname"], address=item["address"],
                                     min=item["min"], max=item["max"], default=item["init"],
                                     step=item["step"], unit=meta.get("unit",""),
                                     scale=meta.get("scale","linear")))
    visit(metadata["ui"])
    assert {p["id"] for p in controls} == set(fields)
    assert metadata["inputs"] == metadata["outputs"] == 2
    descriptor = dict(schema=1, sourceSha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                      inputs=metadata["inputs"], outputs=metadata["outputs"], parameters=controls)
    (tmp/"controls.hpp").write_text(
        "using Effect = " + class_name + ";\n"
        + "constexpr const char* names[] = {" + ", ".join(json.dumps(name) for name in fields) + "};\n")
    subprocess.run([os.environ.get("CXX", "c++"), "-std=c++17", "-O2", "-shared",
                    "-fPIC", "-I", str(tmp), "-I", os.environ.get("FAUST_INCLUDE", "/usr/include"),
                    str(ROOT/"tests/lowend_render.cpp"), "-o", str(tmp/"render.so")], check=True)
    lib = ctypes.CDLL(str(tmp/"render.so"))
    lib.render.argtypes = [ctypes.c_int]*3 + [F32]*5 + [ctypes.c_int, F32]
    lib.render.restype = ctypes.c_int
    return lib, descriptor


def render(lib, sr, p, left, right=None, block=64, change=-1, next_profile=None):
    left = np.ascontiguousarray(left, dtype=np.float32)
    right = left.copy() if right is None else np.ascontiguousarray(right, dtype=np.float32)
    a, b = np.empty_like(left), np.empty_like(right)
    next_values = np.array(p if next_profile is None else next_profile, np.float32)
    assert lib.render(sr, len(left), block, np.array(p, np.float32), left, right,
                      a, b, change, next_values) == 0
    assert np.isfinite(a).all() and np.isfinite(b).all()
    return a, b


def corpus(sr, f):
    t = np.arange(int(sr*1.6))/sr
    x = np.sin(2*np.pi*f*t)
    env = np.where(t < .2, 0, np.where(t < .4, .45*np.exp(-(t-.2)/.07),
                   np.where(t < .95, .065, .55)))
    return t, (x*env).astype(np.float32)


def rms(x):
    return np.sqrt(np.mean(np.square(x, dtype=np.float64)))


def measurement(lib, sr, p, freq=55):
    t, x = corpus(sr, freq)
    neutral = [p[0],0,0,0,1,p[5],p[6],100]
    ref, _ = render(lib, sr, neutral, x)
    out, _ = render(lib, sr, p, x)
    windows = [(0.21,0.25),(.82,.94),(1.45,1.59)]
    return np.array([20*np.log10(rms(out[(t>=a)&(t<b)]) /
                                 rms(ref[(t>=a)&(t<b)])) for a,b in windows])


def fit(lib):
    results = {}
    sr = 48000
    for name,(cutoff,attack,release,target) in TARGETS.items():
        best = None
        for punch,sustain,threshold,ratio in itertools.product(
                [-3,0,3,6,9], [-3,0,2,4,6], [-30,-24,-18,-12], [1,2,4]):
            p = [cutoff,punch,sustain,threshold,ratio,attack,release,100]
            actual = measurement(lib,sr,p)
            error = float(np.sum((actual-target)**2))
            if best is None or error < best[0]:
                best = (error,p,actual)
        error,p,actual = best
        results[name] = {"parameters": dict(zip(FIELDS,p)), "target_db": list(target),
                         "measured_db": actual.round(3).tolist(),
                         "rmse_db": round((error/3)**.5,3)}
        print(name, results[name], flush=True)
    return results


def validate(lib, profiles):
    checks = []
    for sr in [44100,48000,96000]:
        t = np.arange(sr)/sr
        high = .3*np.sin(2*np.pi*2000*t)
        low = .4*np.sin(2*np.pi*57*t)
        for name, cfg in profiles.items():
            p = [cfg["parameters"][k] for k in FIELDS]
            neutral = [p[0],0,0,0,1,p[5],p[6],100]
            # High-only isolation; crossover residual is finite, not brick-wall.
            h, _ = render(lib,sr,p,high)
            hn, _ = render(lib,sr,neutral,high)
            hi_error = 20*np.log10(max(1e-12,rms((h-hn)[sr//2:]))/rms(hn[sr//2:]))
            assert hi_error < -65, (name,sr,hi_error)
            # Neutral LR4 recombination is magnitude-flat, not phase-flat.
            for f in (20, p[0], 1000):
                sine = .25*np.sin(2*np.pi*f*t)
                flat, _ = render(lib,sr,neutral,sine)
                assert abs(20*np.log10(rms(flat[sr//2:])/rms(sine[sr//2:]))) < .05
            dry = p.copy()
            dry[-1] = 0
            ref, _ = render(lib,sr,neutral,low+high)
            unmixed, _ = render(lib,sr,dry,low+high)
            assert np.max(np.abs(ref-unmixed)) < 1e-6
            # Identical input stereo image, block continuity and silence.
            a,b = render(lib,sr,p,low+high, -(low+high), 64)
            c,d = render(lib,sr,p,low+high, -(low+high), 511)
            assert np.max(np.abs(a+b)) < 1e-6
            assert np.max(np.abs(a-c)) < 1e-6 and np.max(np.abs(b-d)) < 1e-6
            # A common gain must preserve a non-unity stereo level ratio too.
            a,b = render(lib,sr,p,low+high, .37*(low+high))
            np.testing.assert_allclose(b, .37*a, atol=2e-5, rtol=0)
            z,_ = render(lib,sr,p,np.zeros(sr))
            assert np.max(np.abs(z)) == 0
            checks.append({"profile":name,"sample_rate":sr,"high_residual_db":round(float(hi_error),2),
                           "holdout_73hz_db":measurement(lib,sr,p,73).round(3).tolist()})
        # Change all profile values on an exact sample of a sustained bass signal.
        # Neither reset DSP history nor quantize the event to the host block.
        first = [profiles["Tight Kick"]["parameters"][k] for k in FIELDS]
        last = [profiles["Deep Bass"]["parameters"][k] for k in FIELDS]
        change = sr//2 + 17
        baseline, _ = render(lib,sr,first,low)
        a,b = render(lib,sr,first,low,block=64,change=change,next_profile=last)
        c,d = render(lib,sr,first,low,block=511,change=change,next_profile=last)
        np.testing.assert_allclose(a[:change], baseline[:change], atol=1e-6, rtol=0)
        np.testing.assert_allclose(a,c,atol=1e-6,rtol=0)
        np.testing.assert_allclose(b,d,atol=1e-6,rtol=0)
        assert rms(a[change:]-baseline[change:]) > 0
    return checks


def validate_extremes(lib):
    # A sustained sub well inside the low band, not a barely audible crossover residual.
    # No output clipping/limiting: floating-point samples may deliberately exceed unity.
    for sr in [44100,48000,96000]:
        t = np.arange(2*sr)/sr
        x = .1*np.sin(2*np.pi*40*t)
        p = [300,0,0,-24,1,45,120,100]
        dry, _ = render(lib,sr,p,x)
        tail = slice(sr,None)
        for sustain, sign in ((-36,-1),(36,1)):
            extreme = p.copy()
            extreme[2] = sustain
            a,b = render(lib,sr,extreme,x,.37*x,64)
            c,d = render(lib,sr,extreme,x,.37*x,511)
            np.testing.assert_array_equal(a,c)
            np.testing.assert_array_equal(b,d)
            np.testing.assert_allclose(b,.37*a,atol=2e-5,rtol=0)
            gain = 20*np.log10(rms(a[tail])/rms(dry[tail]))
            # The varying onset weight can reduce the effective Sustain.
            # Sustain alone must still exceed 30 dB; setting both terms
            # equally proves the full 36 dB range independently of the detector.
            assert sign*gain > 30, (sr,sustain,gain)
            fixed = extreme.copy()
            fixed[1] = sustain
            f,_ = render(lib,sr,fixed,x)
            fixed_gain = 20*np.log10(rms(f[tail])/rms(dry[tail]))
            assert abs(fixed_gain-sustain) < .5, (sr,sustain,fixed_gain)
            if sign > 0:
                assert np.max(np.abs(a[tail])) > 1 and np.max(np.abs(f[tail])) > 5
            print(f"{sr} Hz sustain {sustain:+} dB: {gain:+.3f} dB, peak {np.max(np.abs(a[tail])):.3f}; equal Punch/Sustain {fixed_gain:+.3f} dB")
        # Mix=0 stays the reference crossover even with the most aggressive controls.
        strong = [300,36,36,-72,100,45,120,0]
        a,_ = render(lib,sr,strong,x)
        np.testing.assert_array_equal(a,dry)
        # Verify that the former fixed 12 dB compression ceiling is gone.
        loud = .8*np.sin(2*np.pi*30*t)
        ref,_ = render(lib,sr,p,loud)
        compressed = [300,0,0,-72,100,45,120,100]
        a,_ = render(lib,sr,compressed,loud)
        gain = 20*np.log10(rms(a[tail])/rms(ref[tail]))
        assert gain < -45, (sr,gain)
        print(f"{sr} Hz compression 100:1, -72 dB: {gain:+.3f} dB")
        # Strong attack shaping on the existing synthetic kick-like envelope.
        time, kick = corpus(sr,55)
        mask = (time>=.21)&(time<.25)
        cut = p.copy()
        boost = p.copy()
        cut[1], boost[1] = -36,36
        a,_ = render(lib,sr,cut,kick)
        b,_ = render(lib,sr,boost,kick)
        contrast=20*np.log10(rms(b[mask])/rms(a[mask]))
        assert contrast>30, (sr,contrast)
        print(f"{sr} Hz punch ±36 dB, onset contrast {contrast:.3f} dB")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fit", action="store_true", help="Regenerate profiles from target search")
    parser.add_argument("--descriptor", action="store_true", help="Refresh metadata from the actual Faust UI")
    args = parser.parse_args()
    path = ROOT/"LowEnd/profiles.json"
    with tempfile.TemporaryDirectory() as directory:
        lib, descriptor = build(Path(directory))
        descriptor_path = ROOT/"LowEnd/descriptor.json"
        if args.descriptor or args.fit:
            descriptor_path.write_text(json.dumps(descriptor,indent=2)+"\n")
        else:
            assert descriptor == json.loads(descriptor_path.read_text()), "Stale Faust descriptor"
        if args.fit:
            profiles = fit(lib)
            data = {"schema":1,"law":"LowEnd/1","method":"deterministic grid search; synthetic signals only",
                    "fit_sample_rate":48000,"fit_frequency_hz":55,"profiles":profiles}
        else:
            data = json.loads(path.read_text())
            profiles = data["profiles"]
            for name,cfg in profiles.items():
                p = [cfg["parameters"][k] for k in FIELDS]
                np.testing.assert_allclose(measurement(lib,48000,p),cfg["measured_db"],atol=.03)
        checks = validate(lib,profiles)
        validate_extremes(lib)
        if not args.fit:
            recorded = json.loads((ROOT/"LowEnd/measurements.json").read_text())
            assert [(r["profile"],r["sample_rate"]) for r in recorded] == [
                (r["profile"],r["sample_rate"]) for r in checks]
            for expected, actual in zip(recorded, checks):
                np.testing.assert_allclose(actual["holdout_73hz_db"],
                                           expected["holdout_73hz_db"], atol=.03)
        if args.fit:
            path.write_text(json.dumps(data,indent=2)+"\n")
            (ROOT/"LowEnd/measurements.json").write_text(json.dumps(checks,indent=2)+"\n")
        print(f"PASS: {len(checks)} profile/sample-rate combinations")
if __name__ == "__main__":
    main()
