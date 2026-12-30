import unittest
from calc import average, clamp


class T(unittest.TestCase):
    def test_average(self):
        self.assertEqual(average([2, 4, 6]), 4)

    def test_clamp(self):
        self.assertEqual(clamp(9, 0, 5), 5)


if __name__ == "__main__":
    unittest.main()
