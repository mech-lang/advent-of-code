import unittest
from exact_answers import parse

class AdditionalDeclaredFormats(unittest.TestCase):
    def test_numeric_labels(self):
        cases = [
            ('Answer for part 1: 12\nSolution for part 2: 34', 1),
            ('Part one: 12\nPart two: 34', 1),
            ('Day 1 Part 1: 12\nDay 1 Part 2: 34', 1),
            ('Part 1 (6.5 ms): 12\nPart 2 (2 us): 34', 1),
            ('Total squares part 1: 12\nTotal squares part 2: 34', 3),
            ('Sum of unique numbers after 3 button presses: 12\nSum of every possible number: 34', 5),
            ('Output for 2026: 12\nReverse lookup count for 2026: 34', 11),
        ]
        for output, day in cases:
            with self.subTest(day=day, output=output):
                self.assertEqual(parse(output, day), (12, 34))

    def test_quoted_coordinates(self):
        self.assertEqual(parse('101\n"-2, 3"', 6), (101, '-2,3'))
        self.assertEqual(parse('SHOVEL: "-2, 3"\nX: "4,-5"', 7), ('-2,3', '4,-5'))

    def test_reject_extra_and_wrong_labels(self):
        for output, day in [
            ('Day 2 Part 1: 12\nDay 1 Part 2: 34', 1),
            ('Part one: 12\nPart one: 34', 1),
            ('Part 1: 12\nPart 2: 34\nUnexpected 12 34', 1),
            ('Output for 2026: 12\nReverse lookup count for 2025: 34', 11),
            ('Total squares part 1: 12\nTotal squares part 2: 34', 1),
            ('Sum of unique numbers after 3 button presses: 12\nSum of every possible number: 34\n99', 5),
        ]:
            with self.subTest(day=day, output=output):
                self.assertEqual(parse(output, day), ())
        self.assertNotEqual(parse('Part one: -12\nPart two: -34', 1), (12, 34))
        self.assertNotEqual(parse('Part two: 34\nPart one: 12', 1), (12, 34))
        self.assertNotEqual(parse('Part one: 12', 1), (12, 34))

if __name__ == '__main__':
    unittest.main()
