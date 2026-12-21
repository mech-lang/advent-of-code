import unittest
from exact_answers import parse


class KRecords(unittest.TestCase):
    def test_typed_two_row_coordinate_matrix(self):
        self.assertEqual(parse('(12 -3\n 4 56)\n',7), ('12,-3','4,56'))
        self.assertEqual(parse('(12 -3\n 4 56)\n9,9',7), ())
        self.assertEqual(parse('(12.5 -3\n 4 56)',7), ())

    def test_exact_integer_valued_decimal_coordinates(self):
        self.assertEqual(parse('1461\n(34.000000, 39.000000)\n', 6), (1461, '34,39'))
        self.assertEqual(parse('1461\n(-34.0, 39.00)\n', 6), (1461, '-34,39'))
        self.assertEqual(parse('1461\n(34.1, 39.0)\n', 6), ())
        self.assertNotEqual(parse('1461\n(34.0,39.0)\n42\n', 6), (1461, '34,39'))
        self.assertNotEqual(parse('1461\ndiagnostic (34.0,39.0)\n', 6), (1461, '34,39'))
        self.assertEqual(parse('1461\n34+39i\n', 6), (1461, '34,39'))

    def test_typed_two_password_record(self):
        self.assertEqual(parse('("abc"\n "def")',8), ('abc','def'))
        self.assertEqual(parse('("abc"\n "def"\n "xyz")',8), ())
        self.assertEqual(parse('("abc"\n "def")\nxyz',8), ())


if __name__ == '__main__':
    unittest.main()
