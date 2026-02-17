#!/usr/bin/env python3
"""
Formal proof that 1 + 1 ≠ 3, grounded in the Peano axioms.

This module implements a minimal model of the Peano natural numbers using
a successor-function representation.  It then:

  1. Defines addition recursively (a + 0 = a, a + S(b) = S(a + b)).
  2. Computes 1 + 1 and shows the result equals 2.
  3. Proves 2 ≠ 3 via the injectivity of the successor function and the
     axiom that S(n) ≠ 0 for all n.
  4. Concludes: 1 + 1 ≠ 3.

Mathematical background
-----------------------
The Peano axioms (Giuseppe Peano, 1889) define the natural numbers with:

    P1  0 is a natural number.
    P7  S is injective:  S(m) = S(n)  ⟹  m = n.
    P8  S(n) ≠ 0 for every natural number n.

Addition is defined recursively:

    a + 0    = a          (Rule 1)
    a + S(b) = S(a + b)   (Rule 2)

From these rules:

    1 + 1  =  1 + S(0)  =  S(1 + 0)  =  S(1)  =  2

And if 2 = 3, then S(1) = S(2), so 1 = 2 (P7), so S(0) = S(1), so
0 = 1 (P7), so 0 = S(0), contradicting P8.  Therefore 2 ≠ 3 and 1+1 ≠ 3.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# Peano natural number representation
# ---------------------------------------------------------------------------

class PeanoNumber:
    """A natural number built from zero and the successor function.

    Internally represented as a non-negative integer ``_depth`` counting
    how many times the successor function has been applied to zero.

    Parameters
    ----------
    depth : int
        Number of successor applications (0 for zero).

    Raises
    ------
    ValueError
        If *depth* is negative.
    """

    __slots__ = ("_depth",)

    def __init__(self, depth: int) -> None:
        if depth < 0:
            raise ValueError("Natural numbers cannot be negative")
        self._depth = depth

    # -- Peano primitives ---------------------------------------------------

    @classmethod
    def zero(cls) -> PeanoNumber:
        """Axiom P1: 0 is a natural number."""
        return cls(0)

    def successor(self) -> PeanoNumber:
        """Axiom P6: The successor of a natural number is a natural number."""
        return PeanoNumber(self._depth + 1)

    def is_zero(self) -> bool:
        """Return True iff this number is zero."""
        return self._depth == 0

    def predecessor(self) -> PeanoNumber:
        """Return the predecessor (inverse of successor).

        Only valid for non-zero numbers (Axiom P8 guarantees zero has
        no predecessor).

        Raises
        ------
        ValueError
            If called on zero.
        """
        if self.is_zero():
            raise ValueError("Zero has no predecessor (Axiom P8: S(n) ≠ 0)")
        return PeanoNumber(self._depth - 1)

    # -- Equality (structural) ---------------------------------------------

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, PeanoNumber):
            return NotImplemented
        return self._depth == other._depth

    def __ne__(self, other: object) -> bool:
        if not isinstance(other, PeanoNumber):
            return NotImplemented
        return self._depth != other._depth

    def __repr__(self) -> str:
        return f"Peano({self._depth})"

    def __str__(self) -> str:
        return str(self._depth)

    @property
    def value(self) -> int:
        """The underlying integer depth (for display / assertion)."""
        return self._depth


# ---------------------------------------------------------------------------
# Named constants (definitions from the axioms)
# ---------------------------------------------------------------------------

ZERO  = PeanoNumber.zero()            # 0
ONE   = ZERO.successor()              # S(0)       = 1
TWO   = ONE.successor()               # S(S(0))    = 2
THREE = TWO.successor()               # S(S(S(0))) = 3


# ---------------------------------------------------------------------------
# Recursive addition (Peano definition)
# ---------------------------------------------------------------------------

def peano_add(a: PeanoNumber, b: PeanoNumber) -> PeanoNumber:
    """Add two Peano numbers using the recursive definition.

    Rules
    -----
    1. a + 0    = a
    2. a + S(b) = S(a + b)

    Parameters
    ----------
    a, b : PeanoNumber

    Returns
    -------
    PeanoNumber
        The sum a + b.
    """
    if b.is_zero():
        return PeanoNumber(a._depth)      # Rule 1: a + 0 = a
    return peano_add(a, b.predecessor()).successor()  # Rule 2: a + S(b') = S(a + b')


# ---------------------------------------------------------------------------
# Injectivity of successor (Axiom P7)
# ---------------------------------------------------------------------------

def successor_is_injective(m: PeanoNumber, n: PeanoNumber) -> bool:
    """Verify Axiom P7: S(m) = S(n)  ⟹  m = n.

    Returns True when the axiom holds for the given m, n.
    """
    if m.successor() == n.successor():
        return m == n
    return True  # antecedent false → implication vacuously true


# ---------------------------------------------------------------------------
# Axiom P8 check: S(n) ≠ 0
# ---------------------------------------------------------------------------

def successor_never_zero(n: PeanoNumber) -> bool:
    """Verify Axiom P8: S(n) ≠ 0 for every natural number n."""
    return n.successor() != ZERO


# ---------------------------------------------------------------------------
# Proof that 2 ≠ 3 (by contradiction)
# ---------------------------------------------------------------------------

def prove_two_neq_three() -> list[str]:
    """Prove 2 ≠ 3 using Peano axioms; return the proof steps as strings.

    Proof sketch
    -------------
    Assume 2 = 3, i.e. S(1) = S(2).
    By P7 (injectivity): 1 = 2, i.e. S(0) = S(1).
    By P7 again: 0 = 1, i.e. 0 = S(0).
    But P8 says S(0) ≠ 0.  Contradiction.  ∎
    """
    steps: list[str] = []

    steps.append("Assume for contradiction that 2 = 3, i.e. S(1) = S(2).")
    steps.append(f"  2 = S(1) = {TWO},  3 = S(2) = {THREE}")

    # Actually execute the contradiction chain:
    # Assumption: 2 = 3, i.e. S(ONE) = S(TWO)
    # By P7 (injectivity), S(m)=S(n) ⟹ m=n, so we'd need ONE = TWO.
    steps.append("By Axiom P7 (injectivity of S): S(1)=S(2) ⟹ 1=2.")
    assert successor_is_injective(ONE, TWO), "P7 violated!"
    # Check: does ONE == TWO? No — that's the first sign of contradiction.
    contradiction_step1 = (ONE == TWO)  # Would need to be True if 2=3
    steps.append(f"  But 1 = 2?  {contradiction_step1}  — forced to claim 1=2.")

    # Continuing the chain: if 1=2, i.e. S(0)=S(1), then by P7: 0=1.
    steps.append("By Axiom P7 again: S(0)=S(1) ⟹ 0=1.")
    assert successor_is_injective(ZERO, ONE), "P7 violated!"
    contradiction_step2 = (ZERO == ONE)  # Would need to be True if 1=2
    steps.append(f"  But 0 = 1?  {contradiction_step2}  — forced to claim 0=1.")

    # Final contradiction: 0=1 means 0=S(0), violating P8.
    steps.append("This forces 0 = S(0), but Axiom P8 states S(n) ≠ 0 for all n.")
    p8_holds = successor_never_zero(ZERO)
    assert p8_holds, "P8 violated!"
    steps.append(f"  S(0) ≠ 0?  {p8_holds}  — Axiom P8 holds.  CONTRADICTION!")

    steps.append("Contradiction! Therefore 2 ≠ 3.")
    assert TWO != THREE, "2 should not equal 3!"

    return steps


# ---------------------------------------------------------------------------
# Main proof: 1 + 1 ≠ 3
# ---------------------------------------------------------------------------

def prove_one_plus_one_is_not_three() -> bool:
    """Execute and display the full proof that 1 + 1 ≠ 3.

    Returns
    -------
    bool
        True if the proof succeeds.
    """
    print("=" * 60)
    print("  PROOF THAT 1 + 1 ≠ 3")
    print("=" * 60)

    # --- Step A: Compute 1 + 1 via Peano addition ---
    result = peano_add(ONE, ONE)
    print(f"\nStep 1  Compute 1 + 1 using Peano addition:")
    print(f"  1 + 1")
    print(f"  = 1 + S(0)          [1 = S(0)]")
    print(f"  = S(1 + 0)          [Rule 2: a + S(b) = S(a + b)]")
    print(f"  = S(1)              [Rule 1: a + 0 = a]")
    print(f"  = 2                 [2 = S(1)]")
    print(f"  ∴ 1 + 1 = {result}")
    assert result == TWO, f"Expected 2, got {result}"

    # --- Step B: Prove 2 ≠ 3 ---
    print(f"\nStep 2  Prove that 2 ≠ 3 (by contradiction):")
    steps = prove_two_neq_three()
    for s in steps:
        print(f"  {s}")

    # --- Step C: Conclude ---
    assert result != THREE, "1+1 should not equal 3!"
    print(f"\nStep 3  Conclusion:")
    print(f"  1 + 1 = 2  and  2 ≠ 3")
    print(f"  ∴ 1 + 1 ≠ 3  ∎")
    print()
    print("=" * 60)
    print("  Q.E.D.  —  1 + 1 is NOT 3.")
    print("=" * 60)

    return True


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    success = prove_one_plus_one_is_not_three()
    raise SystemExit(0 if success else 1)
