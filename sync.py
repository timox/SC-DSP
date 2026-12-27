"""Generate offline snapshots from the reviewed catalogue. No SC code is evaluated."""
import argparse
import hashlib
import json
import math
import re
import uuid
from pathlib import Path

root = Path(__file__).resolve().parent
catalog = json.loads((root / 'catalog.json').read_text())
effects = catalog['effects']


def validate():
    for key in ('id', 'uuid', 'name'):
        assert len({fx[key] for fx in effects}) == len(effects)
    for fx in effects:
        assert uuid.UUID(fx['uuid']).version == 4
        assert re.fullmatch(r'[a-z]+\.[a-z0-9]+', fx['id'])
        assert re.fullmatch(r'[A-Za-z0-9 .-]{1,50}', fx['name'])
        assert fx['source'].startswith('https://') and fx['author'] and fx['license']
        expr = fx['expression']
        assert re.fullmatch(r'[a-zA-Z0-9 .,()+*/-]+', expr) and 'input' in expr
        params = fx['parameters']
        # Decimal point everywhere: hosts show these texts as they are.
        for text in [fx['description']] + [p['help'] for p in params]:
            assert not re.search(r'\d,\d', text), f"{fx['id']}: decimal comma in {text!r}"
        assert 1 <= len(params) <= 16 and len({p['name'] for p in params}) == len(params)
        for p in params:
            assert re.fullmatch('[a-z][a-zA-Z0-9]*', p['name']) and p['name'] != 'input'
            assert re.search(r'\b' + p['name'] + r'\b', expr) and p['help']
            assert all(math.isfinite(p[k]) for k in ('min','max','default'))
            assert p['min'] < p['max'] and p['min'] <= p['default'] <= p['max']


def faust_snapshot(current=None):
    """Generated offline snapshot for the same SCMixer catalogue sync.
    The metadata comes from Faust's own JSON UI; never hand-copy slider bounds.
    """
    entries = []
    for fx in catalog.get('faustEffects', []):
        source = (root / fx['source']).read_bytes()
        descriptor = json.loads((root / fx['descriptor']).read_text())
        bank = json.loads((root / fx['profiles']).read_text())
        assert descriptor['sourceSha256'] == hashlib.sha256(source).hexdigest()
        assert all(type(descriptor[key]) is int and descriptor[key] > 0 for key in ('inputs', 'outputs'))
        controls = {p['id']: p for p in descriptor['parameters']}
        assert len(controls) == len(descriptor['parameters']) and controls
        for values in bank['profiles'].values():
            assert set(values['parameters']) == set(controls)
            assert all(math.isfinite(value) and controls[key]['min'] <= value <= controls[key]['max']
                       for key, value in values['parameters'].items())
        entries.append(dict(id=fx['id'], name=fx['name'], category=fx['category'],
                            descriptor=descriptor, sourcePath=fx['source'],
                            source=source.decode('utf-8'), profiles=bank['profiles']))
    # Only the owning catalogue is refreshed here. Foreign admissions were
    # already validated at their import boundary; keep them byte-for-byte as data.
    previous = current['effects'] if current is not None else []
    if current is not None and current['schema'] != 1:
        raise ValueError('Unknown native Faust snapshot schema')
    for key in ('id', 'name'):
        if len({fx[key] for fx in previous}) != len(previous):
            raise ValueError(f'Duplicate {key} in native Faust snapshot')
    entries.extend(fx for fx in previous
                   if fx.get('provenance', {}).get('repository') == 'timox/SC-VST')
    for key in ('id', 'name'):
        if len({fx[key] for fx in entries}) != len(entries):
            raise ValueError(f'Native Faust catalogue collision on {key}')
    return dict(schema=1, effects=entries)


def mixer_snapshot(current):
    """Refresh upstream entries without changing SCMixer-owned admissions or DSP."""
    previous = current['effects'] if current is not None else []
    for key in ('id', 'uuid', 'name'):
        if len({fx[key] for fx in previous}) != len(previous):
            raise ValueError(f'Duplicate {key} in SCMixer snapshot')

    def mixer_owned(fx):
        source = fx['source']
        return source == 'SCMixer' or source.startswith('SCMixer · ')

    local = [fx for fx in previous if mixer_owned(fx)]
    upstream = {fx['id']: fx for fx in previous if not mixer_owned(fx)}
    merged = []
    for fx in effects:
        old = upstream.get(fx['id'])
        if old is not None and old['uuid'] != fx['uuid']:
            raise ValueError(f"Changed UUID for {fx['id']}")
        entry = dict(fx)
        if old is not None and 'vst3' in old:
            if type(old['vst3']) is not bool:
                raise ValueError(f"Invalid VST3 admission for {fx['id']}")
            # Keep the host's explicit admission in its existing canonical position.
            entry = {}
            for key, value in fx.items():
                entry[key] = value
                if key == 'category':
                    entry['vst3'] = old['vst3']
        merged.append(entry)
    merged.extend(local)
    for key in ('id', 'uuid', 'name'):
        if len({fx[key] for fx in merged}) != len(merged):
            raise ValueError(f'Upstream/SCMixer collision on {key}')
    return dict(version=catalog['version'], effects=merged)


def function(fx):
    params = fx['parameters']
    header = ''.join("// @range {name} {min} {max}\n".format(**p) for p in params)
    args = ', '.join(['input'] + [p['name'] for p in params])
    return header + '{ |' + args + '| ' + fx['expression'] + ' }'


def cpp():
    yield '// Generated by timox/SC-DSP sync.py. UTF-8. Do not edit.'
    quote = lambda x: json.dumps(x, ensure_ascii=False)
    for fx in effects:
        notes = (f"{fx['description']} SC-DSP {catalog['version']} / {fx['id']} / "
                 f"{fx['author']} / {fx['license']} / {fx['source']}")
        yield '{' + ', '.join(map(quote, ['SC-DSP - '+fx['name'],function(fx),notes])) + ', {'
        for p in fx['parameters']:
            norm = (p['default']-p['min'])/(p['max']-p['min'])
            info = '{help} [{min}, {max}] {unit} · défaut {default}'.format(**p)
            yield '    {' + ', '.join([quote(p['name']),quote(p['unit']),quote(info),str(norm)+'f']) + '},'
        yield '}},'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mixer', type=Path)
    parser.add_argument('--vst', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    validate()
    def emit(file, text):
        if args.check:
            if file.read_text(encoding='utf-8') != text:
                raise SystemExit(f'Stale snapshot: {file}')
        else:
            file.write_text(text, encoding='utf-8')
    if args.mixer:
        snapshot = args.mixer/'engine/src/contract/sc-dsp.json'
        current = json.loads(snapshot.read_text(encoding='utf-8')) if snapshot.exists() else None
        mixer = mixer_snapshot(current)
        native_path = args.mixer/'engine/src/contract/faust-dsp.json'
        native = faust_snapshot(json.loads(native_path.read_text(encoding='utf-8')) if native_path.exists() else None)
        emit(snapshot, json.dumps(mixer,ensure_ascii=False,indent=2)+'\n')
        emit(native_path, json.dumps(native,ensure_ascii=False,indent=2)+'\n')
    if not args.mixer:
        faust_snapshot()
    if args.vst:
        emit(args.vst/'dsp/ScDsp.inc', '\n'.join(cpp())+'\n')
    print(len(effects), 'SC-DSP effects', catalog['version'])


if __name__ == '__main__':
    main()
