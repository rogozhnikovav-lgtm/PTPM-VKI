import sys
import os
import unittest
from selenium import webdriver
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.calculator_page import CalculatorPage


class TestSimpleCalculator(unittest.TestCase):

    def setUp(self):
        self.driver = webdriver.Chrome()
        self.page = CalculatorPage(self.driver)
        self.page.open()

    def tearDown(self):
        self.driver.quit()

    # ---------- Сложение ----------
    def test_addition_integers(self):
        result = self.page.calculate(5, 3, "+")
        self.assertEqual(result, "8")

    def test_addition_zero(self):
        result = self.page.calculate(0, 0, "+")
        self.assertEqual(result, "0")

    # ---------- Вычитание ----------
    def test_subtraction_positive(self):
        result = self.page.calculate(10, 4, "-")
        self.assertEqual(result, "6")

    def test_subtraction_negative_result(self):
        result = self.page.calculate(3, 10, "-")
        self.assertEqual(result, "-7")

    # ---------- Умножение ----------
    def test_multiplication(self):
        result = self.page.calculate(6, 7, "*")
        self.assertEqual(result, "42")

    def test_multiplication_by_zero(self):
        result = self.page.calculate(100, 0, "*")
        self.assertEqual(result, "0")

    # ---------- Деление ----------
    def test_division_exact(self):
        result = self.page.calculate(20, 5, "/")
        self.assertEqual(result, "4")

    def test_division_float(self):
        result = self.page.calculate(7, 2, "/")
        # AngularJS может вывести 3.5 или 3.500000...
        self.assertTrue(result.startswith("3.5"))

    def test_division_by_zero(self):
        """Деление на ноль не должно приводить к падению страницы;
        результат должен быть - null"""
        result = self.page.calculate(10, 0, "/")
        # Ключевая проверка: страница не зависла, поле результата доступно
        self.assertEqual(result, "null")


    # ---------- Граничные значения ----------
    def test_large_numbers(self):
        result = self.page.calculate(1000000, 1000000, "+")
        self.assertEqual(result, "2000000")

    def test_negative_plus_positive(self):
        result = self.page.calculate(-5, 10, "+")
        self.assertEqual(result, "5")


if __name__ == "__main__":
    unittest.main()