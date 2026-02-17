#!/usr/bin/env python3
"""Unit tests for the basic calculator module."""

import math
import unittest

from calculator import add, subtract, multiply, divide, sin, cos


class TestAdd(unittest.TestCase):
    """Tests for the add function."""

    def test_positive_numbers(self):
        self.assertEqual(add(2, 3), 5)

    def test_negative_numbers(self):
        self.assertEqual(add(-1, -1), -2)

    def test_mixed_sign(self):
        self.assertEqual(add(-1, 3), 2)

    def test_zero_identity(self):
        for x in (0, 1, -1, 42, -100):
            self.assertEqual(add(x, 0), x)

    def test_floats(self):
        self.assertEqual(add(1.5, 2.5), 4.0)

    def test_commutativity(self):
        for a, b in ((1, 2), (-3, 7), (0, 5)):
            self.assertEqual(add(a, b), add(b, a))


class TestSubtract(unittest.TestCase):
    """Tests for the subtract function."""

    def test_positive_result(self):
        self.assertEqual(subtract(5, 3), 2)

    def test_negative_result(self):
        self.assertEqual(subtract(3, 5), -2)

    def test_zero_result(self):
        for x in (0, 7, -3):
            self.assertEqual(subtract(x, x), 0)

    def test_floats(self):
        self.assertEqual(subtract(5.5, 2.5), 3.0)


class TestMultiply(unittest.TestCase):
    """Tests for the multiply function."""

    def test_positive_numbers(self):
        self.assertEqual(multiply(3, 4), 12)

    def test_by_zero(self):
        for x in (0, 1, -5, 100):
            self.assertEqual(multiply(x, 0), 0)

    def test_by_one(self):
        for x in (0, 1, -5, 100):
            self.assertEqual(multiply(x, 1), x)

    def test_negative_numbers(self):
        self.assertEqual(multiply(-2, -3), 6)

    def test_mixed_sign(self):
        self.assertEqual(multiply(-2, 3), -6)

    def test_floats(self):
        self.assertEqual(multiply(2.5, 4.0), 10.0)


class TestDivide(unittest.TestCase):
    """Tests for the divide function."""

    def test_exact_division(self):
        self.assertEqual(divide(10, 2), 5.0)

    def test_float_division(self):
        self.assertEqual(divide(7, 2), 3.5)

    def test_divide_by_one(self):
        for x in (1, -5, 100, 0):
            self.assertEqual(divide(x, 1), x)

    def test_divide_negative(self):
        self.assertEqual(divide(-6, 3), -2.0)

    def test_divide_by_zero_raises(self):
        with self.assertRaises(ZeroDivisionError):
            divide(1, 0)

    def test_zero_divided_by_nonzero(self):
        self.assertEqual(divide(0, 5), 0)


class TestSin(unittest.TestCase):
    """Tests for the sin function."""

    def test_zero(self):
        self.assertAlmostEqual(sin(0), 0.0)

    def test_pi_half(self):
        self.assertAlmostEqual(sin(math.pi / 2), 1.0)

    def test_pi(self):
        self.assertAlmostEqual(sin(math.pi), 0.0)

    def test_negative(self):
        self.assertAlmostEqual(sin(-math.pi / 2), -1.0)


class TestCos(unittest.TestCase):
    """Tests for the cos function."""

    def test_zero(self):
        self.assertAlmostEqual(cos(0), 1.0)

    def test_pi_half(self):
        self.assertAlmostEqual(cos(math.pi / 2), 0.0)

    def test_pi(self):
        self.assertAlmostEqual(cos(math.pi), -1.0)

    def test_negative(self):
        self.assertAlmostEqual(cos(-math.pi), -1.0)


if __name__ == "__main__":
    unittest.main()
