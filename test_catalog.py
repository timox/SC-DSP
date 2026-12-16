"""Run static checks or compile every effect with a local SuperCollider installation."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path
from sync import effects, function, validate

parser = argparse.ArgumentParser()
parser.add_argument('--sclang')
args = parser.parse_args()
validate()
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    script = ['(', 'try {']
    for fx in effects:
        source = path / (fx['id'] + '.scd')
        source.write_text(function(fx))
        script.append('{' + 'var fx = ' + json.dumps(source.as_posix()) + '.load;')
        script.append(r"""
        [1,2,3].do { |n|
            SynthDef(\probe, {
                var out = fx.valueArray([In.ar(n,n).asArray] ++ In.kr(0,16));
                if(out.asArray.size != n or: {out.asArray.any{|v| v.rate != \audio}}) {
                    Error("Unexpected channel layout").throw
                };
                Out.ar(0, out);
            }).asBytes;
        };
        }.value;""")
    script.extend(['"SC-DSP-OK".postln;', '0.exit;', '} { |e| e.reportError; 1.exit };', ')'])
    if args.sclang:
        check = path/'check.scd'
        check.write_text('\n'.join(script))
        result = subprocess.run([args.sclang,'-D',str(check)],stdout=subprocess.PIPE,
                                text=True, timeout=40)
        print(result.stdout)
        if result.returncode or 'SC-DSP-OK' not in result.stdout:
            raise SystemExit(1)
print(f'{len(effects)} effects checked')
