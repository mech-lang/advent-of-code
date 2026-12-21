import unittest
from exact_answers import parse


class AdditionalTypedRecords(unittest.TestCase):
    def test_known_record_shapes(self):
        records = [
            ('Part1: 12 Part2: 34', 2, (12, 34)),
            ('Total distance in phase one: -12\nTotal distance in phase two: 34', 2, (-12, 34)),
            ('Part 1:\n12\nPart 2:\n34', 2, (12, 34)),
            ('Part 1: 12, Part 2 34 in 10.090584ms', 3, (12, 34)),
            ('--- Day 4: Pier ---\nPart 1: 12\nPart 2: 34', 4, (12, 34)),
            ('Part 1: 12\nPart 2: 34\nTime: 40.91ms', 3, (12, 34)),
            ('Part 1: 12\n-3,4', 6, (12, '-3,4')),
            ('12\n(x:-3, y:4)', 6, (12, '-3,4')),
            ('Location of SHOVEL: location{x = -3, y = 4}\nLocation of X: location{x = 5, y = -6}', 7, ('-3,4', '5,-6')),
            ('Password: abc\nPassword of LONG string: def', 8, ('abc', 'def')),
            ('"abc"\n"def"', 8, ('abc', 'def')),
        ]
        for output, day, expected in records:
            with self.subTest(output=output):
                self.assertEqual(parse(output, day), expected)

    def test_reject_diagnostics_as_answers_or_duplicates(self):
        for output, day in [
            ('Part1: 12 Part2: 34\n99\n99', 2),
            ('Part 1: 12\nPart 2: 34\nPart 1: 99', 2),
            ('Part 1:\nPart 2:\n34', 2),
            ('Day 3:\n12\n34', 4),
            ('12\n(x:-3.5, y:4)', 6),
            ('Password: abc\nPassword of LONG string: def\nwrong: hij', 8),
            ('Part 1: 12\nPart 2: 34\nUnstructured diagnostic: 12 34', 5),
        ]:
            with self.subTest(output=output):
                self.assertEqual(parse(output, day), ())
        self.assertNotEqual(parse('Part1: -12 Part2: -34', 2), (12, 34))
        self.assertNotEqual(parse('Part1: 12 Part2: 34 in 2ms, 99', 2), (12, 34))


if __name__ == '__main__':
    unittest.main()
