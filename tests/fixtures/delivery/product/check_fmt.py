import unittest

from product import fmt


class ShowTest(unittest.TestCase):
    def test_show(self) -> None:
        self.assertEqual(fmt.show(1, 2), "1 + 2 = 3 (tổng)")
