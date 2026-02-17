#!/usr/bin/env python3
"""
Basic Calculator
================

A minimal arithmetic module providing the four fundamental operations
(addition, subtraction, multiplication, division) plus trigonometric
functions (sin, cos).

Demonstrates input validation (division-by-zero handling) and serves as
a simple, testable entry point for the repository.

No external dependencies — only the Python standard library.
"""

from __future__ import annotations

import math


def add(a: float, b: float) -> float:
    """
    Return the sum of two numbers.

    Parameters
    ----------
    a : float
        First operand.
    b : float
        Second operand.

    Returns
    -------
    float
        The sum a + b.
    """
    return a + b


def subtract(a: float, b: float) -> float:
    """
    Return the difference of two numbers.

    Parameters
    ----------
    a : float
        First operand.
    b : float
        Second operand.

    Returns
    -------
    float
        The difference a - b.
    """
    return a - b


def multiply(a: float, b: float) -> float:
    """
    Return the product of two numbers.

    Parameters
    ----------
    a : float
        First operand.
    b : float
        Second operand.

    Returns
    -------
    float
        The product a * b.
    """
    return a * b


def divide(a: float, b: float) -> float:
    """
    Return the quotient of two numbers using true division.

    Parameters
    ----------
    a : float
        Numerator.
    b : float
        Denominator.

    Returns
    -------
    float
        The quotient a / b.

    Raises
    ------
    ZeroDivisionError
        If b is zero.
    """
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero.")
    return a / b


def sin(x: float) -> float:
    """
    Return the sine of x (in radians).

    Parameters
    ----------
    x : float
        Angle in radians.

    Returns
    -------
    float
        The sine of x.
    """
    return math.sin(x)


def cos(x: float) -> float:
    """
    Return the cosine of x (in radians).

    Parameters
    ----------
    x : float
        Angle in radians.

    Returns
    -------
    float
        The cosine of x.
    """
    return math.cos(x)


if __name__ == "__main__":
    print("Basic Calculator Demo")
    print("=====================")
    print(f"  add(2, 3)       = {add(2, 3)}")
    print(f"  subtract(10, 4) = {subtract(10, 4)}")
    print(f"  multiply(3, 7)  = {multiply(3, 7)}")
    print(f"  divide(22, 7)   = {divide(22, 7):.6f}")
    print(f"  sin(π/2)        = {sin(math.pi / 2):.6f}")
    print(f"  cos(0)          = {cos(0):.6f}")
