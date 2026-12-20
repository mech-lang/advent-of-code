import unittest
from exact_answers import parse

class AnswerFormats(unittest.TestCase):
    def test_accept_exact_typed_answers(self):
        self.assertEqual(parse('12\n34\n',1),(12,34))
        self.assertEqual(parse('Part 1: 12\nPart 2: 34\n',1),(12,34))
        self.assertEqual(parse('Answer = 101\nAnswer = 2,3',6),(101,'2,3'))
        self.assertEqual(parse('SHOVEL: 1,2\nX: 3,4',7),('1,2','3,4'))
        self.assertEqual(parse('abcdef\nxyzabc\n',8),('abcdef','xyzabc'))
        self.assertEqual(parse('123\nMerry Christmas!\n',12),(123,))

    def test_reject_wrong_order_sign_count_and_diagnostics(self):
        expected=(12,34)
        for text in ('-12\n-34\n','34\n12\n','12\n','12\n34\n99\n100\n',
                     'Expected 12 34\n99\n100\n','Part 1: 12\nPart 1: 34\n'):
            with self.subTest(text=text):self.assertNotEqual(parse(text,1),expected)
        self.assertEqual(parse('Part 2 - light 123 coordinates: (2,3)',6),())

if __name__=='__main__':unittest.main()
