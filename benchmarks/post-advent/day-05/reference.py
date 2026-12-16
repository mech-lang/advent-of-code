"""Evaluate the example and timing inputs with an independent breadth-first search."""

from collections import deque
import re


def microwave(data):
    buttons = re.findall(rb"\[([0-9]|[*][0-9]|/[1-9]|[0-9]->[0-9]|oct|bksp)\]", data)
    if not buttons or b" ".join(b"[" + key + b"]" for key in buttons) != b" ".join(data.split()):
        raise ValueError("Malformed button list")

    def press(value, key):
        if len(key) == 1:
            return value * 10 + int(key)
        if key[0] == ord("*"):
            return value * int(key[1:])
        if key[0] == ord("/"):
            return value // int(key[1:])
        if key == b"oct":
            return int(format(value, "o"))
        if key == b"bksp":
            return value // 10
        before, after = key.decode("ascii").split("->")
        return int(str(value).replace(before, after))

    queue = deque([(0, 0)])
    seen = {0}
    short_total = total = 0
    while queue:
        value, depth = queue.popleft()
        total += value
        if depth <= 3:
            short_total += value
        for key in buttons:
            result = press(value, key)
            if result <= 9999 and result not in seen:
                seen.add(result)
                queue.append((result, depth + 1))
    return short_total, total, len(buttons)
