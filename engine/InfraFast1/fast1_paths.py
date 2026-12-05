import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
ASSET = REPO.parent / 'sts2-assets'
RUN = os.environ.get('FAST1_RUN', 'first')
if not RUN.isascii() or not RUN.replace('-', '').isalnum():
    raise ValueError('Invalid run ID')
OUT = REPO / 'experiments/m1-infra-fast-1' / RUN
RAW = ASSET / 'experiment-logs/infra-fast-1' / RUN
BUILD = ASSET / 'engine-builds/infra-fast-1' / RUN
PANEL = list(range(4294800000, 4294800032))
WARM = list(range(4294810000, 4294810016))
PINS = json.loads((REPO / 'experiments/m1-rep-12h-night/protocol.json').read_bytes())
ARMS = {'A32': ('rep12a1-default-v1', 'rep12a1_default', PINS['assets']['open']),
        'O64': ('rep12f-v1', 'rep12f', PINS['native_future']['executable'])}
ARMS['O96'] = ARMS['O64']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.partial')
    tmp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')), encoding='utf8')
    tmp.replace(path)
