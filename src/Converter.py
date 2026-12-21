import unittest


class Converter:
    @staticmethod
    def do(x: float) -> int:
        if x>=100.7:
            return 1000
        if x>0:
            return int(x)
        if x ==0.0:
            raise ValueError("х не может быть нулем")
        if x >=-30.4:
            return int(x)-5
        if x<=-30.5:
            return -2000
class TestConverter(unittest.TestCase):

    def test_upper_boundary_100_7(self):
        self.assertEqual(Converter.do(100.7),1000)

    def test_above_upper_boundary(self):
        self.assertEqual(Converter.do(150.0),1000)

    def test_just_below_upper_boundary(self):
        self.assertEqual(Converter.do(100.6),100)


    def test_positive_small(self):
        self.assertEqual(Converter.do(0.5), 0)

    def test_positive_small_2(self):
        self.assertEqual(Converter.do(1.9), 1)

    def test_positive_mid(self):
        self.assertEqual(Converter.do(65.7), 65)

    def test_positive_just_below_upper(self):
        self.assertEqual(Converter.do(100.6), 100)

    def test_zero_raises(self):
        with self.assertRaises(ValueError):
            Converter.do(0.0)

    def test_negative_small(self):
        self.assertEqual(Converter.do(-0.1),-5)

    def test_negative_small_2(self):
        self.assertEqual(Converter.do(-1.9), -6)

    def test_negative_mid(self):
        self.assertEqual(Converter.do(-15.5), -20)

    def test_lower_boundary_neg_30_4(self):
        self.assertEqual(Converter.do(-30.4), -35)

    def test_just_below_lower_boundary(self):
        self.assertEqual(Converter.do(-30.5),-2000)

    def test_far_below(self):
        self.assertEqual(Converter.do(-1000.0),-2000)


    def test_1_am_am_am_am(self):
        self.assertEqual(Converter.do(160.0),1000)

if __name__ == "__main__":
    unittest.main()

