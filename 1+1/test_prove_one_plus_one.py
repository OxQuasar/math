#!/usr/bin/env python3
"""Unit tests for the Peano-axiom proof that 1 + 1 ≠ 3."""

import unittest

from prove_one_plus_one import (
    ZERO, ONE, TWO, THREE,
    PeanoNumber,
    peano_add,
    prove_one_plus_one_is_not_three,
    prove_two_neq_three,
    successor_is_injective,
    successor_never_zero,
)


class TestPeanoNumber(unittest.TestCase):
    """Tests for the PeanoNumber representation."""

    def test_zero_is_zero(self) -> None:
        self.assertTrue(ZERO.is_zero())

    def test_one_is_not_zero(self) -> None:
        self.assertFalse(ONE.is_zero())

    def test_successor_increases_value(self) -> None:
        self.assertEqual(ZERO.successor().value, 1)
        self.assertEqual(ONE.successor().value, 2)

    def test_predecessor_of_successor_is_identity(self) -> None:
        for n in (ZERO, ONE, TWO, THREE):
            self.assertEqual(n.successor().predecessor(), n)

    def test_predecessor_of_zero_raises(self) -> None:
        with self.assertRaises(ValueError):
            ZERO.predecessor()

    def test_negative_depth_raises(self) -> None:
        with self.assertRaises(ValueError):
            PeanoNumber(-1)

    def test_equality(self) -> None:
        self.assertEqual(PeanoNumber(0), ZERO)
        self.assertEqual(PeanoNumber(1), ONE)
        self.assertNotEqual(ONE, TWO)

    def test_repr_and_str(self) -> None:
        self.assertEqual(repr(ZERO), "Peano(0)")
        self.assertEqual(str(THREE), "3")


class TestPeanoAddition(unittest.TestCase):
    """Tests for recursive Peano addition."""

    def test_add_zero_identity(self) -> None:
        """a + 0 = a (Rule 1)."""
        for n in (ZERO, ONE, TWO, THREE):
            self.assertEqual(peano_add(n, ZERO), n)

    def test_zero_plus_a(self) -> None:
        """0 + a = a."""
        for n in (ZERO, ONE, TWO, THREE):
            self.assertEqual(peano_add(ZERO, n), n)

    def test_one_plus_one_equals_two(self) -> None:
        """The central computation: 1 + 1 = 2."""
        self.assertEqual(peano_add(ONE, ONE), TWO)

    def test_one_plus_one_not_three(self) -> None:
        """1 + 1 ≠ 3."""
        self.assertNotEqual(peano_add(ONE, ONE), THREE)

    def test_commutativity_small(self) -> None:
        """a + b = b + a for small values."""
        for a in range(5):
            for b in range(5):
                pa, pb = PeanoNumber(a), PeanoNumber(b)
                self.assertEqual(peano_add(pa, pb), peano_add(pb, pa))

    def test_associativity_small(self) -> None:
        """(a + b) + c = a + (b + c) for small values."""
        for a in range(4):
            for b in range(4):
                for c in range(4):
                    pa, pb, pc = PeanoNumber(a), PeanoNumber(b), PeanoNumber(c)
                    lhs = peano_add(peano_add(pa, pb), pc)
                    rhs = peano_add(pa, peano_add(pb, pc))
                    self.assertEqual(lhs, rhs)

    def test_known_sums(self) -> None:
        """Spot-check a few sums."""
        cases = [(0, 0, 0), (1, 0, 1), (0, 1, 1), (1, 1, 2),
                 (2, 1, 3), (1, 2, 3), (2, 3, 5), (3, 3, 6)]
        for a, b, expected in cases:
            with self.subTest(a=a, b=b):
                result = peano_add(PeanoNumber(a), PeanoNumber(b))
                self.assertEqual(result.value, expected)


class TestPeanoAxioms(unittest.TestCase):
    """Directly test the Peano axiom helpers."""

    def test_successor_injective_same(self) -> None:
        self.assertTrue(successor_is_injective(ONE, ONE))

    def test_successor_injective_different(self) -> None:
        self.assertTrue(successor_is_injective(ONE, TWO))

    def test_successor_never_zero_holds(self) -> None:
        for n in (ZERO, ONE, TWO, THREE):
            self.assertTrue(successor_never_zero(n))


class TestProofs(unittest.TestCase):
    """Integration tests for the proof functions."""

    def test_prove_two_neq_three(self) -> None:
        steps = prove_two_neq_three()
        self.assertIsInstance(steps, list)
        self.assertGreater(len(steps), 0)
        # Final step should mention contradiction / ≠
        self.assertIn("≠", steps[-1])

    def test_prove_one_plus_one_is_not_three(self) -> None:
        self.assertTrue(prove_one_plus_one_is_not_three())

    def test_contradiction_chain_explicit(self) -> None:
        """Verify the contradiction chain: 2=3 → 1=2 → 0=1 → 0=S(0) → P8 violated."""
        # If 2=3, then S(1)=S(2), so by P7: 1 must equal 2
        # But 1 ≠ 2 in our model — contradiction already at step 1
        self.assertNotEqual(ONE, TWO)
        # Continuing: if 1=2, then S(0)=S(1), so by P7: 0 must equal 1
        self.assertNotEqual(ZERO, ONE)
        # Final: 0=1 means 0=S(0), but P8 says S(n) ≠ 0
        self.assertTrue(successor_never_zero(ZERO))
        # The whole chain: 1+1=2 and 2≠3, so 1+1≠3
        result = peano_add(ONE, ONE)
        self.assertEqual(result, TWO)
        self.assertNotEqual(result, THREE)


if __name__ == "__main__":
    unittest.main()
