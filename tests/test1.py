import unittest

from src.TriangleValid import TriangleCalculator
from src.Database import TriangleDatabase
from src.user_io import ConsoleUserInterface
from src.notifier import MockEmailNotifier
from src.controller import Controller


class TestOld(unittest.TestCase):
    def setUp(self):
        self.calc = TriangleCalculator()

    def test_parse_side_valid(self):
        self.assertAlmostEqual(self.calc.parse_side("3.5", "A"), 3.5)

    def test_not_triangle(self):
        self.assertEqual(self.calc.determine_triangle_type(1, 2, 10), "не треугольник")

    def test_vertices_valid_triangle(self):
        result = self.calc.calculate_vertices(3,4,5,width=100,height=100)
        self.assertEqual(len(result),3)
        for x,y in result:
            self.assertTrue(0<=x<=100)
            self.assertTrue(0<=y<=100)

