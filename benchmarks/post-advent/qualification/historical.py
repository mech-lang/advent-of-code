"""Freeze old submissions as a survey. No inference of past program identity."""
from functools import lru_cache
import json
from pathlib import Path
from .protocol import file_digest, require, seal

HERE = Path(__file__).resolve().parent
PIN = "fef05b2a5e8bff97f3153b2aa8baf2e324da6923ad3ee81b7b31a35d34329d4b"


@lru_cache(maxsize=1)
def snapshot():
    path = HERE / 'historical.json'
    require(file_digest(path) == PIN, 'changed historical inventory')
    return json.loads(path.read_text())


def frozen_join(sample, measurement):
    key = sample['key']
    require(snapshot()['pairs'].get(key) == seal([sample, measurement]),
            'Unrecognized historical timing or selection for ' + key)


def check_inventory(root, keys):
    locked = snapshot()
    require(locked['pairs'] and locked['pairs'].keys() == set(keys), 'incomplete survey')
    for path, expected in locked['batches'].items():
        require(file_digest(root / path) == expected, 'historical batch changed ' + path)


def labels(key, m):
    values = []
    if key.endswith('/cmontella/mech'):
        values.append('Tuned compiler campaign')
    if m.get('adaptation'):
        values.append(m['adaptation'])
    if key in snapshot()['overrides']:
        values.append('Example override')
    return values
