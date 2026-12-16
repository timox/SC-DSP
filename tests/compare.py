"""Cross-host offline regression test. Run only on trusted, reviewed checkouts."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from scipy.io import wavfile

base = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(base))
from sync import effects, function

mixer = base.parent / 'SCMixer'
vst = base.parent / 'SC-VST'


def run(*cmd, cwd=base):
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, timeout=60, cwd=cwd)
    if result.returncode or 'FAILURE IN SERVER' in result.stdout or 'ERROR:' in result.stdout:
        raise RuntimeError(result.stdout)


def literal(path):
    return json.dumps(path.as_posix(), ensure_ascii=False)


run(sys.executable, 'sync.py', '--check', '--mixer', mixer, '--vst', vst)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    # Emit the actual SCMixer expressions via the session snapshot and grammar.
    run('node', '--input-type=module', '-e', '''
import {laneEffects,laneEffect} from './src/contract/sc-dsp.js';
import {buildVariant} from './src/sc/variant-code.js';
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';
for (const [i,entry] of laneEffects().entries())
    writeFileSync(join(process.argv[1], i+'.scd'), buildVariant(laneEffect(entry.id),2));
''', root, cwd=mixer/'engine')

    t = np.arange(48000)/48000
    signal = np.stack([.12*np.sin(t*2*np.pi*f)+.03 for f in (220,3800)],1).astype('f')
    wavfile.write(root/'input.wav', 48000, signal)
    graph = mixer/'engine/sc/graph.scd'
    config = root/'sclang.yaml'
    config.write_text('includePaths:\n  - '+literal(mixer/'engine/sc/plugins')+
                      '\nexcludePaths: []\npostInlineWarnings: false\n')
    for i, effect in enumerate(effects):
        folder = root / str(i)
        folder.mkdir()
        (folder/'effect.scd').write_text(function(effect))
        run('sclang','-D',vst/'direct/compile.scd',folder,'16')
        pairs = [value for j,p in enumerate(effect['parameters']) for value in (j,p['default'])]
        script = folder/'scores.scd'
        script.write_text(r'''(
var src = SynthDef(\source, { Out.ar(0, In.ar(2,2)) });
var def, controls = %s, dir = %s;
try {
    %s.load;
    def = %s.load;
    Score.write([[0,[\d_recv,src.asBytes]],[0,[\d_recv,def.asBytes]],
      [0,[\s_new,\source,1000,0,0]],[0,[\s_new,def.name,1001,1,0,\enabled,1]],
      [1,[0]]],dir +/+ "mx.osc");
    Score.write([[0,[\d_load,dir +/+ "timoxDirect.scsyndef"]],[0,[\c_set]++controls],
      [0,[\s_new,\timoxDirect,1002,0,0]],[1,[0]]],dir +/+ "vst.osc");
    0.exit
} {|e|e.reportError;1.exit};
)''' % (json.dumps(pairs),literal(folder),literal(graph),literal(root/f'{i}.scd')))
        run('sclang','-D','-l',config,script)
        audio = []
        for host in ('mx','vst'):
            output = folder/(host+'.wav')
            run('scsynth','-i','2','-o','2','-z','64','-N',folder/(host+'.osc'),
                root/'input.wav',output,'48000','WAV','float')
            rate, samples = wavfile.read(output)
            samples = samples[:len(t)]
            assert rate == 48000 and samples.shape == signal.shape
            assert np.isfinite(samples).all() and np.max(np.abs(samples)) > 1e-4
            audio.append(samples)
        error = np.max(np.abs(audio[0]-audio[1]))
        print(effect['id'],error)
        assert error < 1e-5
