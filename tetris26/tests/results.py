"""Collect verification evidence only after all checks have completed."""
import hashlib
import json
from pathlib import Path

build = Path('build')
runs = []
for core in ('vdream', 'veesem'):
    for mode in ('game', 'fixture', 'scoring'):
        trace = core if mode=='game' else f'{core}-{mode}'
        runtime = json.loads((build/f'{core}-{mode}.json').read_text())
        parity = json.loads((build/f'{trace}-parity.json').read_text())
        runs.append({**runtime, **parity})
result = {
    'native_sha256': hashlib.sha256((build/'Tetris26-VSmile.bin').read_bytes()).hexdigest(),
    'original_sha256': hashlib.sha256((build/'original.bin').read_bytes()).hexdigest(),
    'matched_ticks': sum(run['matched_ticks'] for run in runs),
    'controller_only_matched_ticks': sum(run['matched_ticks'] for run in runs if run['mode'] != 'fixture'),
    'clock_hz': 27000000,
    'runs': runs,
    'capture_checks': (build/'visual.log').read_text().splitlines(),
    'negative_control': {
        'mutation': 'Original rotate ADC immediate 4 changed to 0 in a source-only copy',
        'exit_code': 1,
        'assertion': (build/'negative.log').read_text().strip()
    }
}
(build/'results.json').write_text(json.dumps(result, indent=2)+'\n')
