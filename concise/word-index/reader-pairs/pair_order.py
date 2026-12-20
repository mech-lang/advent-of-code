"""Matched four-run blocks, changing the schedule only. Runs inside protocol.py."""

def schedule(plan):
    require(plan['protocol'] == PROTOCOL, 'wrong protocol')
    groups = {}
    for d in (1, 8):
        groups[d] = [[f'{d:02}-{version}-{lang}' for lang in 'mc'] for version in 'ab']
    require(set(plan['cases']) == {k for pairs in groups.values() for pair in pairs for k in pair},
            'wrong program list')
    rng = random.Random(plan['seed'])
    n, w = plan['rounds'], plan['warmups']
    require(n == 256 and w == 4, 'wrong count')
    cells = [(d, window) for d in groups for window in WINDOWS]
    for start in range(-w, n, 4):
        initial = {cell: rng.randrange(4) for cell in cells}
        for side in range(4):
            rng.shuffle(cells)
            for day, window in cells:
                choice = initial[day, window] ^ side
                pairs = groups[day]
                if choice & 2:
                    pairs = pairs[::-1]
                for i, pair in enumerate(pairs):
                    for j, key in enumerate(pair if not choice & 1 else pair[::-1]):
                        yield [start + side, day, window, i*2 + j, key]
