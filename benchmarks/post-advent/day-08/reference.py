"""Read the two passwords by tracing requested positions through the copies."""

from math import isqrt

OFFSET = 100_000_000_000_000


def parameters(raw):
    lines = [line.split(": ", 1)[1] for line in raw.decode("ascii").strip().splitlines()]
    seed, first, length = lines
    assert len(seed) >= 2 and seed.isalpha()
    return seed, int(first), int(length)


def character(seed, index):
    while index > len(seed):
        distance = index - len(seed)
        step = (isqrt(8 * distance + 1) - 1) // 2
        if step * (step + 1) // 2 < distance:
            step += 1
        previous_length = len(seed) + (step - 1) * step // 2
        index = 2 * step - (index - previous_length)
    return seed[index - 1]


def password(seed, start, length):
    return "".join(character(seed, index) for index in range(start, start + length))


def solve(raw):
    seed, start, length = parameters(raw)
    return tuple(password(seed, start + offset, length) for offset in (0, OFFSET))


def check_reference():
    for seed in ("ab", "abcde", "smqnhbjc"):
        built = seed
        for step in range(1, 33):
            built += built[step - 1:2 * step - 1][::-1]
        assert password(seed, 1, len(built)) == built
