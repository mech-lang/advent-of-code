"""Find coordinates with exact rational arithmetic and a sparse equation table."""

from fractions import Fraction


def rules(raw):
    for line in raw.decode().splitlines():
        if not line.strip():
            continue
        name, verb, kind, *arguments = line.split()
        assert verb == "is"
        terms = {name: Fraction(1)}
        if kind == "at":
            x, y = map(Fraction, arguments[0].split(","))
        elif kind == "between":
            left, conjunction, right = arguments
            assert conjunction == "and"
            terms[name] = Fraction(2)
            for other in (left, right):
                terms[other] = terms.get(other, Fraction(0)) - 1
            x = y = Fraction(0)
        else:
            origin, other = arguments
            assert origin == "from"
            terms[other] = terms.get(other, Fraction(0)) - 1
            x, y = map(Fraction, kind.split(","))
        yield name, {name: c for name, c in terms.items() if c}, x, y


def subtract(target, equation, factor):
    for name, coefficient in equation.items():
        updated = target.get(name, 0) - factor * coefficient
        if updated:
            target[name] = updated
        else:
            target.pop(name, None)


def solve(raw, targets=("SHOVEL", "X")):
    rows = {}
    for subject, terms, x, y in rules(raw):
        for pivot, (equation, px, py) in rows.items():
            coefficient = terms.get(pivot, 0)
            if coefficient:
                subtract(terms, equation, coefficient)
                x -= coefficient * px
                y -= coefficient * py
        if not terms:
            assert not x and not y, "Inconsistent instruction manual"
            continue
        pivot = subject if subject in terms else max(terms, key=lambda v: abs(terms[v]))
        leading = terms[pivot]
        rows[pivot] = ({v: c / leading for v, c in terms.items()}, x / leading, y / leading)

    points = []
    for name in targets:
        weights = {name: Fraction(1)}
        x = y = Fraction(0)
        for pivot, (equation, px, py) in rows.items():
            coefficient = weights.get(pivot, 0)
            if coefficient:
                subtract(weights, equation, coefficient)
                x += coefficient * px
                y += coefficient * py
            if not weights:
                break
        assert not weights, f"{name} has an undetermined coordinate"
        points.append((x, y))
    return tuple(points)
