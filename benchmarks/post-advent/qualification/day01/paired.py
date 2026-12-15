"""Combine each mirrored pair of rounds before computing uncertainty."""
from verify_day import PINS, ROOT, WINDOWS, admit, interval
import json
from math import sqrt


def report():
    for series, labels in [('short', ['v05']), ('repo-compare', ['both'])]:
        root = ROOT / series
        plan = json.loads((root / 'daily.json').read_text())
        values = admit(plan, PINS[series][0], map(json.loads, (root / 'raw.ndjson').read_text().splitlines()))
        for label in labels:
            for window in WINDOWS:
                for peer in ['p02', 'p01']:
                    ratios = [x/y for x,y in zip(values[label,window], values[peer,window])]
                    blocks = [sqrt(a*b) for a,b in zip(ratios[::2], ratios[1::2])]
                    band = interval(blocks, 4)
                    print(series, label, window, peer, len(blocks), *(round(v,5) for v in band))


if __name__ == '__main__':
    report()
