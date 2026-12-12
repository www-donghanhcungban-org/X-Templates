import unittest

from product import calc


class AddTest(unittest.TestCase):
    def test_add(self) -> None:
        self.assertEqual(calc.add(1, 2), 3)

    def test_add_zero_and_negative(self) -> None:
        self.assertEqual(calc.add(0, 0), 0)
        self.assertEqual(calc.add(-1, 1), 0)
