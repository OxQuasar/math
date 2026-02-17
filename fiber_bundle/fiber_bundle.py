#!/usr/bin/env python3
"""
Fiber Bundles — Local Products, Global Twists
==============================================

A pure-Python educational module on fiber bundles and fibrations, built
from first principles using discretized spaces.

A *fiber bundle* is a tuple (E, B, F, π) where π : E → B is a surjection
such that every point in B has a neighborhood U where π⁻¹(U) ≅ U × F
(local triviality).  The key insight: spaces that look identical locally
can have profoundly different global topology due to "twisting" in how
the local pieces are glued together.

  1. **Local triviality** — around every point, the bundle looks like a
     product space B × F.
  2. **Transition functions** — on overlaps of local patches, an element
     of the structure group G describes how to identify the fibers.
  3. **Cocycle condition** — g_ij · g_jk = g_ik on triple overlaps,
     ensuring consistency of the gluing.

The cylinder and Möbius strip are the prototypical pair: both are locally
S¹ × I, but the Möbius strip has a Z₂ twist that makes it globally
different. This module constructs both, computes their transition functions,
sections, and holonomy — making the abstract definitions tangible.

Roadmap
-------
  §1  Discrete circle and base spaces
  §2  Transition functions and the cocycle condition
  §3  Fiber bundles — constructing the total space
  §4  Sections — consistent global choices
  §5  Parallel transport and holonomy
  §6  Factory functions: cylinder, Möbius strip, covering spaces
  §7  Bundle verification and triviality tests
  §8  Main demo

No external dependencies — only the Python standard library.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# 1. Discrete Circle and Base Spaces
# ---------------------------------------------------------------------------

class DiscreteCircle:
    """A discretized circle S¹ with N points and a two-arc open cover.

    The circle is represented as {0, 1, ..., N-1} with cyclic adjacency.
    Two overlapping arcs U₀ and U₁ cover the circle, with their intersection
    having two connected components — this is essential for constructing
    non-trivial bundles.

    For N=8 (default):
      U₀ = {0, 1, 2, 3, 4}       (the "top" arc)
      U₁ = {4, 5, 6, 7, 0}       (the "bottom" arc)
      U₀ ∩ U₁ = {0, 4}           — two components: {0} and {4}
      Component A = {0}  (the "right" overlap)
      Component B = {4}  (the "left" overlap)

    The two-component overlap is what makes the Möbius strip possible:
    on one component the transition function is the identity, and on the
    other it is a reflection.
    """

    __slots__ = ("n", "points", "u0", "u1", "overlap", "comp_a", "comp_b")

    def __init__(self, n: int = 8) -> None:
        """Build a discrete circle with *n* points (n >= 6 required).

        The cover is:
          U₀ = {0, 1, ..., n//2}
          U₁ = {n//2, n//2+1, ..., n-1, 0}
          overlap = {0, n//2}
          comp_a = frozenset({0})
          comp_b = frozenset({n//2})
        """
        if n < 6:
            raise ValueError("Need n >= 6 for a proper two-arc cover")
        self.n = n
        self.points = frozenset(range(n))
        half = n // 2
        self.u0 = frozenset(range(0, half + 1))
        self.u1 = frozenset(list(range(half, n)) + [0])
        self.overlap = self.u0 & self.u1
        self.comp_a = frozenset({0})
        self.comp_b = frozenset({half})

    def is_adjacent(self, a: int, b: int) -> bool:
        """True if *a* and *b* are adjacent on the circle (differ by 1 mod n)."""
        return (a - b) % self.n == 1 or (b - a) % self.n == 1

    def path(self, start: int, end: int, direction: int = 1) -> list[int]:
        """Return a path from *start* to *end* going in *direction* (+1=CCW, -1=CW)."""
        result = [start]
        current = start
        while current != end:
            current = (current + direction) % self.n
            result.append(current)
        return result

    def full_loop(self, start: int = 0) -> list[int]:
        """Return a full loop starting and ending at *start* (n+1 elements)."""
        return [((start + i) % self.n) for i in range(self.n + 1)]


# ---------------------------------------------------------------------------
# 2. Transition Functions and the Cocycle Condition
# ---------------------------------------------------------------------------

class TransitionData:
    """Transition functions for a fiber bundle over a discrete circle.

    Given a two-arc cover {U₀, U₁} of S¹, the transition function
    g₀₁ : U₀ ∩ U₁ → Aut(F) describes how to re-identify fibers when
    passing from the U₁ chart to the U₀ chart.

    For a Z₂ structure group acting on fiber F = {-k, ..., -1, 0, 1, ..., k}:
      - identity:   f ↦ f        (trivial bundle = cylinder)
      - reflection:  f ↦ -f       (non-trivial bundle = Möbius strip)

    The transition data stores:
      g_01: dict mapping each point in U₀∩U₁ to a callable Aut(F)
      g_10: automatically computed as the inverse (g_01⁻¹)

    The cocycle condition g_01(x) · g_10(x) = id is verified automatically.
    """

    __slots__ = ("circle", "fiber", "g_01", "g_10")

    def __init__(self, circle: DiscreteCircle, fiber: tuple,
                 g_01: dict[int, callable]) -> None:
        """
        Parameters
        ----------
        circle : DiscreteCircle
        fiber : tuple of fiber elements (e.g., (-2,-1,0,1,2) or (+1,-1))
        g_01 : dict mapping each point p in overlap to a function F → F

        Automatically computes g_10 as the inverse of g_01 at each point.
        Validates that each g_01(p) is a bijection on the fiber.
        """
        self.circle = circle
        self.fiber = fiber
        self.g_01 = dict(g_01)

        # Validate: g_01 must be defined on every overlap point
        for p in circle.overlap:
            if p not in self.g_01:
                raise ValueError(
                    f"Transition g_01 must be defined at overlap point {p}"
                )

        # Validate: each g_01(p) must be a bijection on the fiber
        for p in circle.overlap:
            images = [self.g_01[p](f) for f in fiber]
            if set(images) != set(fiber):
                raise ValueError(
                    f"g_01 at point {p} is not a bijection on the fiber: "
                    f"maps {list(fiber)} to {images}"
                )

        # Compute g_10 as the inverse of g_01 at each overlap point
        self.g_10: dict[int, callable] = {}
        for p in circle.overlap:
            # Build inverse map
            forward = {f: self.g_01[p](f) for f in fiber}
            inverse_map = {v: k for k, v in forward.items()}
            self.g_10[p] = (lambda inv=inverse_map: lambda f: inv[f])()

    def verify_cocycle(self) -> tuple[bool, str]:
        """Verify g_01 · g_10 = id on the overlap.

        For a 2-patch cover, this is the only cocycle condition needed.
        For 3+ patches, we'd also need g_ij · g_jk = g_ik on triple overlaps.
        Returns (passed, explanation_string).
        """
        for p in self.circle.overlap:
            for f in self.fiber:
                composed = self.g_01[p](self.g_10[p](f))
                if composed != f:
                    return False, (
                        f"Cocycle fails at point {p}: "
                        f"g_01(g_10({f})) = {composed} ≠ {f}"
                    )
        return True, "Cocycle condition g_01 · g_10 = id verified ✓"

    def is_trivial(self) -> bool:
        """True if all transition functions are the identity."""
        for p in self.circle.overlap:
            for f in self.fiber:
                if self.g_01[p](f) != f:
                    return False
        return True

    def holonomy(self, start: int = 0) -> callable:
        """Compute the holonomy around a full loop starting at *start*.

        Walk around the circle. Each time we cross from one chart to
        the other (i.e., pass through an overlap point), compose the
        transition function. The total composition is the holonomy.

        For the cylinder: holonomy = identity.
        For the Möbius strip: holonomy = reflection (f ↦ -f).

        Returns the composed automorphism as a callable.
        """
        loop = self.circle.full_loop(start)
        chart = _chart_assignment(self.circle)

        # Start composing: identity
        composed = {f: f for f in self.fiber}

        for i in range(len(loop) - 1):
            curr = loop[i]
            nxt = loop[i + 1]
            c_curr = chart[curr]
            c_nxt = chart[nxt]

            # Crossing from chart 0 to chart 1 at an overlap point
            if c_curr == 0 and c_nxt == 1 and curr in self.circle.overlap:
                # Apply g_01(curr)
                composed = {
                    f: self.g_01[curr](composed[f]) for f in self.fiber
                }
            elif c_curr == 1 and c_nxt == 0 and nxt in self.circle.overlap:
                # Arriving at an overlap point from chart 1
                composed = {
                    f: self.g_10[nxt](composed[f]) for f in self.fiber
                }

        return lambda f, c=composed: c[f]


def _chart_assignment(circle: DiscreteCircle) -> dict[int, int]:
    """Assign each base point to a primary chart.

    Points exclusively in U₀ → chart 0.
    Points exclusively in U₁ → chart 1.
    Overlap points → chart 0 (by convention).
    """
    chart: dict[int, int] = {}
    for p in circle.points:
        if p in circle.u0:
            chart[p] = 0
        else:
            chart[p] = 1
    return chart


# ---------------------------------------------------------------------------
# 3. Fiber Bundles — Constructing the Total Space
# ---------------------------------------------------------------------------

class FiberBundle:
    """A fiber bundle over a discrete circle with explicit total space.

    The total space E is constructed from the transition data:
      E = (U₀ × F) ⊔ (U₁ × F) / ~
    where (p, f) in U₀×F is identified with (p, g₀₁(p)(f)) in U₁×F
    for each p in U₀ ∩ U₁.

    We represent E canonically: for each base point b, the fiber π⁻¹(b) is
    a copy of F.  The total space is {(b, f) : b ∈ B, f ∈ F}.
    The *meaning* of (b, f) depends on which chart we're reading it in.

    This class stores:
      - The base circle, fiber, and transition data
      - The total space as a frozenset of (base, fiber) pairs
      - Local trivializations as explicit maps
    """

    __slots__ = ("circle", "fiber", "transitions", "total_space", "name")

    def __init__(self, circle: DiscreteCircle, fiber: tuple,
                 transitions: TransitionData, name: str = "E") -> None:
        """Build the total space and verify local triviality."""
        self.circle = circle
        self.fiber = fiber
        self.transitions = transitions
        self.name = name
        self.total_space = frozenset(
            (b, f) for b in circle.points for f in fiber
        )

    def projection(self, point: tuple) -> int:
        """π(b, f) = b — project onto the base."""
        return point[0]

    def fiber_over(self, b: int) -> frozenset:
        """Return π⁻¹(b) — the fiber over base point b."""
        return frozenset((b, f) for f in self.fiber)

    def local_trivialization(self, chart: int) -> dict:
        """Return the local trivialization φ_i: π⁻¹(U_i) → U_i × F.

        This is a dict mapping (b, f) pairs in π⁻¹(U_i) to (b, f') pairs
        in the product U_i × F, where f' is the fiber coordinate in chart i.

        In chart 0 (the canonical chart), f' = f.
        In chart 1, for overlap points, f' = g_01(b)(f); elsewhere f' = f.
        """
        U = self.circle.u0 if chart == 0 else self.circle.u1
        triv: dict[tuple, tuple] = {}
        for b in U:
            for f in self.fiber:
                if chart == 1 and b in self.circle.overlap:
                    # In chart 1, the fiber coordinate is g_01(b)(f)
                    f_prime = self.transitions.g_01[b](f)
                    triv[(b, f)] = (b, f_prime)
                else:
                    triv[(b, f)] = (b, f)
        return triv

    def verify_local_triviality(self) -> tuple[bool, str]:
        """Verify that each local trivialization is a valid bijection
        from π⁻¹(U_i) to U_i × F, and that the transition functions
        on overlaps match the stored TransitionData."""
        for chart_idx in (0, 1):
            U = self.circle.u0 if chart_idx == 0 else self.circle.u1
            triv = self.local_trivialization(chart_idx)
            expected_domain = frozenset((b, f) for b in U for f in self.fiber)
            expected_range = frozenset((b, f) for b in U for f in self.fiber)

            # Check domain
            if set(triv.keys()) != expected_domain:
                return False, (
                    f"Chart {chart_idx}: domain mismatch"
                )

            # Check range — must be a bijection onto U × F
            images = set(triv.values())
            if images != expected_range:
                return False, (
                    f"Chart {chart_idx}: range mismatch — "
                    f"expected {len(expected_range)} images, "
                    f"got {len(images)}"
                )

        # Check transition functions on overlap
        triv0 = self.local_trivialization(0)
        triv1 = self.local_trivialization(1)
        for b in self.circle.overlap:
            for f in self.fiber:
                # In chart 0: (b, f) → (b, f)
                # In chart 1: (b, f) → (b, g_01(b)(f))
                # So g_01(b)(f) should relate the two chart readings
                img0 = triv0[(b, f)]
                img1 = triv1[(b, f)]
                expected_1 = (b, self.transitions.g_01[b](f))
                if img1 != expected_1:
                    return False, (
                        f"Transition mismatch at point {b}: "
                        f"chart 1 gives {img1}, expected {expected_1}"
                    )

        return True, "Local triviality verified for both charts ✓"

    def is_trivial(self) -> tuple[bool, str]:
        """Check if the bundle is isomorphic to B × F.

        A bundle is trivial iff there exists a global trivialization,
        which is equivalent to all transition functions being trivializable
        (conjugable to identity). For our 2-patch cover over S¹, the bundle
        is trivial iff the holonomy is the identity.
        """
        hol = self.transitions.holonomy()
        for f in self.fiber:
            if hol(f) != f:
                return False, (
                    f"Non-trivial: holonomy maps {f} → {hol(f)}. "
                    f"Bundle is twisted."
                )
        return True, "Bundle is trivial (holonomy = identity) ✓"


# ---------------------------------------------------------------------------
# 4. Sections — Consistent Global Choices
# ---------------------------------------------------------------------------

class Section:
    """A section s : B → E of a fiber bundle, with π(s(b)) = b for all b.

    A section assigns to each base point b a specific element of the fiber
    over b.  The section must be 'continuous' in the discrete sense: in each
    chart, the fiber coordinate must be consistent with the transition
    functions on overlaps.

    For a local section over a subset U ⊆ B, we only need s defined on U.
    """

    __slots__ = ("bundle", "values", "domain")

    def __init__(self, bundle: FiberBundle, values: dict[int, object],
                 domain: frozenset | None = None) -> None:
        """
        Parameters
        ----------
        values : dict mapping base point → fiber element.
        domain : the subset of B where the section is defined.
                 None means global (all of B).
        """
        self.bundle = bundle
        self.values = dict(values)
        self.domain = domain if domain is not None else bundle.circle.points

    def is_global(self) -> bool:
        """True if the section is defined on all of B."""
        return self.domain == self.bundle.circle.points

    def is_consistent(self) -> tuple[bool, str]:
        """Check that the section respects transition functions.

        A section is *flat* (parallel-transported) if its fiber coordinate
        is constant within each chart, and the transition functions
        correctly relate the chart-0 and chart-1 values at overlap points.

        Walking around the circle:
          - Within chart 0 (points 0,1,...,half): all must have the same
            fiber value v₀.
          - At the chart boundary (half → half+1): apply g_01(half) to
            get the chart-1 fiber value v₁.
          - Within chart 1 (points half+1,...,n-1): all must equal v₁.
          - At the return boundary (n-1 → 0): apply g_10(0) to get
            back to chart-0; must recover v₀.

        This enforces both flatness and the holonomy constraint.
        """
        circle = self.bundle.circle
        half = circle.n // 2

        # Chart-0 value: the section value at point 0
        v0 = self.values[0]

        # All chart-0 points (0, 1, ..., half) must have value v0
        for p in range(half + 1):
            if self.values[p] != v0:
                return False, (
                    f"Not flat in chart 0: s({p}) = {self.values[p]} ≠ "
                    f"s(0) = {v0}"
                )

        # Cross to chart 1 at point half: apply g_01(half)
        v1 = self.bundle.transitions.g_01[half](v0)

        # All chart-1 points (half+1, ..., n-1) must have value v1
        for p in range(half + 1, circle.n):
            if self.values[p] != v1:
                return False, (
                    f"Not flat in chart 1: s({p}) = {self.values[p]} ≠ "
                    f"expected {v1}"
                )

        # Return to chart 0 at point 0: apply g_10(0)
        v0_return = self.bundle.transitions.g_10[0](v1)
        if v0_return != v0:
            return False, (
                f"Holonomy inconsistency: started with {v0}, "
                f"returned with {v0_return}"
            )

        return True, "Section is consistent with transition functions ✓"

    def is_nonvanishing(self) -> bool:
        """True if s(b) ≠ 0 for all b in the domain (for line bundles)."""
        return all(self.values[b] != 0 for b in self.domain)


def find_all_global_sections(bundle: FiberBundle) -> list[Section]:
    """Enumerate all global sections of the bundle.

    A global section is *flat*: the fiber coordinate is constant within
    each chart, and the transition functions relate the values at the
    chart boundaries.

    For a flat section:
      1. Choose a fiber value v₀ for chart 0.
      2. All chart-0 points (0, 1, ..., half) get value v₀.
      3. At the chart boundary, g_01(half) maps v₀ to v₁.
      4. All chart-1 points (half+1, ..., n-1) get value v₁.
      5. Returning to chart 0: g_10(0)(v₁) must equal v₀ (holonomy).

    So a global section exists for each fiber element v₀ that is a
    fixed point of the holonomy: hol(v₀) = v₀.

    For the cylinder: every fiber element works (|F| sections).
    For the Möbius strip line bundle: only 0 is fixed by reflection
      → sections exist but all pass through 0 (none non-vanishing).
    For the Möbius strip principal Z₂-bundle: reflection has no
      fixed points in {+1, -1} → NO global sections.
    """
    circle = bundle.circle
    fiber = bundle.fiber
    half = circle.n // 2

    hol = bundle.transitions.holonomy()
    fixed_points = [f for f in fiber if hol(f) == f]

    if not fixed_points:
        return []

    sections = []
    for v0 in fixed_points:
        # Chart-1 value is determined by the transition at half
        v1 = bundle.transitions.g_01[half](v0)
        values = {}
        for p in range(half + 1):
            values[p] = v0
        for p in range(half + 1, circle.n):
            values[p] = v1
        sections.append(Section(bundle, values))

    return sections


def find_nonvanishing_sections(bundle: FiberBundle) -> list[Section]:
    """Find all global sections that are nowhere zero (for line bundles).

    The cylinder has many; the Möbius strip has none.
    This is the "aha moment" — the discrete intermediate value theorem:
    the twist forces any section to pass through zero.
    """
    all_secs = find_all_global_sections(bundle)
    return [s for s in all_secs if s.is_nonvanishing()]


# ---------------------------------------------------------------------------
# 5. Parallel Transport and Holonomy
# ---------------------------------------------------------------------------

def parallel_transport(bundle: FiberBundle, start_base: int, start_fiber,
                       path: list[int]) -> list[tuple[int, object]]:
    """Transport a fiber element along a path in the base space.

    At each step from base point b_i to b_{i+1}:
      - If both are in the same chart, the fiber value is unchanged.
      - If we cross a chart boundary (one of the overlap points),
        apply the appropriate transition function.

    Returns the list of (base_point, fiber_value) pairs along the path.

    This makes the "twist" of the Möbius strip visible: starting at
    fiber value +1 and going around the full circle, you arrive back
    at -1 (the holonomy flip).
    """
    chart = _chart_assignment(bundle.circle)
    circle = bundle.circle
    result = [(path[0], start_fiber)]
    val = start_fiber

    for i in range(len(path) - 1):
        curr = path[i]
        nxt = path[i + 1]
        c_curr = chart[curr]
        c_nxt = chart[nxt]

        if c_curr == 0 and c_nxt == 1 and curr in circle.overlap:
            # Leaving chart 0 at overlap point → apply g_01
            val = bundle.transitions.g_01[curr](val)
        elif c_curr == 1 and c_nxt == 0 and nxt in circle.overlap:
            # Entering chart 0 at overlap point → apply g_10
            val = bundle.transitions.g_10[nxt](val)

        result.append((nxt, val))

    return result


def compute_holonomy(bundle: FiberBundle, start: int = 0) -> dict:
    """Compute the holonomy map for a full loop starting at *start*.

    Returns a dict mapping each fiber element f to the fiber element
    it gets transported to after going around the full loop.

    Cylinder: {f: f for all f} (identity — trivial holonomy)
    Möbius:  {f: -f for all f} (reflection — Z₂ holonomy)
    """
    loop = bundle.circle.full_loop(start)
    result = {}
    for f in bundle.fiber:
        transported = parallel_transport(bundle, start, f, loop)
        result[f] = transported[-1][1]
    return result


def holonomy_group(bundle: FiberBundle) -> list:
    """Compute the holonomy group of the bundle.

    For the cylinder: [id] — trivial group.
    For the Möbius strip: [id, reflection] ≅ Z₂.

    We compute by iterating the holonomy map until we return to identity.
    """
    hol_map = compute_holonomy(bundle)
    fiber = bundle.fiber

    # Build the identity map
    identity = {f: f for f in fiber}

    # Iterate: hol^1, hol^2, ... until we get identity
    group = [identity]
    current = dict(hol_map)
    max_iter = len(fiber) * 2 + 2  # safety bound

    for _ in range(max_iter):
        if current == identity:
            break
        group.append(dict(current))
        # Compose: current ∘ hol
        current = {f: hol_map[current[f]] for f in fiber}

    return group


# ---------------------------------------------------------------------------
# 6. Factory Functions
# ---------------------------------------------------------------------------

def _identity(f):
    """The identity automorphism."""
    return f


def _negate(f):
    """The reflection automorphism f ↦ -f."""
    return -f


def make_cylinder(n: int = 8, fiber_size: int = 2) -> FiberBundle:
    """The trivial bundle: S¹ × F (a cylinder).

    All transition functions are the identity.
    fiber = tuple(range(-fiber_size, fiber_size+1)) for line bundle.

    Properties:
      - Trivial holonomy
      - Many global sections
      - Non-vanishing sections exist (for line bundle)
    """
    circle = DiscreteCircle(n)
    fiber = tuple(range(-fiber_size, fiber_size + 1))
    g_01 = {p: _identity for p in circle.overlap}
    transitions = TransitionData(circle, fiber, g_01)
    return FiberBundle(circle, fiber, transitions, name="Cylinder")


def make_mobius_strip(n: int = 8, fiber_size: int = 2) -> FiberBundle:
    """The Möbius strip: non-trivial Z₂-bundle over S¹.

    The transition function is identity on one overlap component,
    and reflection (f ↦ -f) on the other.

    Properties:
      - Non-trivial holonomy (reflection)
      - Global sections exist (for line bundle) but NONE are non-vanishing
      - For principal bundle (fiber = {+1,-1}): NO global sections at all
    """
    circle = DiscreteCircle(n)
    fiber = tuple(range(-fiber_size, fiber_size + 1))
    comp_a_pt = next(iter(circle.comp_a))
    comp_b_pt = next(iter(circle.comp_b))
    g_01 = {
        comp_a_pt: _identity,     # identity on component A ({0})
        comp_b_pt: _negate,       # reflection on component B ({n//2})
    }
    transitions = TransitionData(circle, fiber, g_01)
    return FiberBundle(circle, fiber, transitions, name="Möbius strip")


def make_principal_cylinder(n: int = 8) -> FiberBundle:
    """Trivial principal Z₂-bundle: S¹ × Z₂.

    fiber = (+1, -1), all transitions = identity.
    Has exactly 2 global sections (the two constant sections).
    """
    circle = DiscreteCircle(n)
    fiber = (1, -1)
    g_01 = {p: _identity for p in circle.overlap}
    transitions = TransitionData(circle, fiber, g_01)
    return FiberBundle(circle, fiber, transitions,
                       name="Principal Z₂ cylinder")


def make_principal_mobius(n: int = 8) -> FiberBundle:
    """Non-trivial principal Z₂-bundle over S¹ (connected double cover).

    fiber = (+1, -1), transition = identity on comp_a, flip on comp_b.
    Has NO global sections — this proves non-triviality.
    """
    circle = DiscreteCircle(n)
    fiber = (1, -1)
    comp_a_pt = next(iter(circle.comp_a))
    comp_b_pt = next(iter(circle.comp_b))
    g_01 = {
        comp_a_pt: _identity,
        comp_b_pt: _negate,
    }
    transitions = TransitionData(circle, fiber, g_01)
    return FiberBundle(circle, fiber, transitions,
                       name="Principal Z₂ Möbius")


def make_double_cover(n: int = 8) -> FiberBundle:
    """The connected double cover of S¹ (same as principal Möbius).

    A covering space is a fiber bundle with discrete fiber.
    The double cover z ↦ z² of S¹ is the simplest non-trivial covering.
    Over a discrete circle, this means the total space is a cycle of
    length 2n that maps 2-to-1 onto the base cycle of length n.
    """
    return make_principal_mobius(n)


def make_klein_bottle_bundle(n: int = 8) -> FiberBundle:
    """A circle bundle over S¹ that is non-orientable (Klein bottle).

    Base = S¹ (n points), Fiber = discrete circle of m points.
    Transition function on one overlap = identity, other = reflection.
    The Klein bottle is a "twisted" circle bundle, analogous to how
    the Möbius strip is a "twisted" line bundle.

    Here, the fiber is ℤ_m with m=5 (odd, so reflection f ↦ -f mod m
    has a fixed point at 0 and the bundle admits sections through 0).
    """
    circle = DiscreteCircle(n)
    m = 5
    fiber = tuple(range(m))
    comp_a_pt = next(iter(circle.comp_a))
    comp_b_pt = next(iter(circle.comp_b))

    def reflect_mod(f, mod=m):
        return (-f) % mod

    g_01 = {
        comp_a_pt: _identity,
        comp_b_pt: reflect_mod,
    }
    transitions = TransitionData(circle, fiber, g_01)
    return FiberBundle(circle, fiber, transitions,
                       name="Klein bottle bundle")


# ---------------------------------------------------------------------------
# 7. Bundle Verification and Triviality Tests
# ---------------------------------------------------------------------------

def verify_bundle(bundle: FiberBundle) -> tuple[bool, list[str]]:
    """Run all verification checks on a fiber bundle.

    Checks:
    1. Projection is surjective
    2. Every fiber is isomorphic to the typical fiber F
    3. Local trivializations are valid bijections
    4. Transition functions satisfy the cocycle condition
    5. Transition functions are consistent with the local trivializations
    Returns (all_passed, list_of_messages).
    """
    messages: list[str] = []
    all_passed = True

    # 1. Projection is surjective
    base_images = {bundle.projection(pt) for pt in bundle.total_space}
    if base_images == set(bundle.circle.points):
        messages.append("1. Projection π is surjective ✓")
    else:
        messages.append("1. Projection π is NOT surjective ✗")
        all_passed = False

    # 2. Every fiber is isomorphic to F
    for b in bundle.circle.points:
        fib = bundle.fiber_over(b)
        fiber_values = {f for _, f in fib}
        if fiber_values != set(bundle.fiber):
            messages.append(
                f"2. Fiber over {b} is NOT isomorphic to F ✗"
            )
            all_passed = False
            break
    else:
        messages.append("2. All fibers isomorphic to F ✓")

    # 3. Local trivializations are valid
    ok, msg = bundle.verify_local_triviality()
    if ok:
        messages.append(f"3. {msg}")
    else:
        messages.append(f"3. Local triviality FAILED: {msg} ✗")
        all_passed = False

    # 4. Cocycle condition
    ok, msg = bundle.transitions.verify_cocycle()
    if ok:
        messages.append(f"4. {msg}")
    else:
        messages.append(f"4. Cocycle FAILED: {msg} ✗")
        all_passed = False

    # 5. Total space size
    expected = len(bundle.circle.points) * len(bundle.fiber)
    actual = len(bundle.total_space)
    if actual == expected:
        messages.append(
            f"5. Total space size |E| = {actual} = "
            f"|B|×|F| = {len(bundle.circle.points)}×{len(bundle.fiber)} ✓"
        )
    else:
        messages.append(
            f"5. Total space size |E| = {actual} ≠ "
            f"|B|×|F| = {expected} ✗"
        )
        all_passed = False

    return all_passed, messages


def compare_bundles(b1: FiberBundle, b2: FiberBundle) -> str:
    """Compare two bundles: total space size, section counts,
    holonomy, triviality.  Returns a formatted comparison string."""
    lines = []
    lines.append(f"{'Property':<35s} {'│ ' + b1.name:<20s} {'│ ' + b2.name}")
    lines.append("─" * 35 + "┼" + "─" * 20 + "┼" + "─" * 20)

    # Total space size
    s1 = len(b1.total_space)
    s2 = len(b2.total_space)
    lines.append(f"{'|E| (total space size)':<35s} │ {str(s1):<18s} │ {s2}")

    # Triviality
    t1, _ = b1.is_trivial()
    t2, _ = b2.is_trivial()
    lines.append(
        f"{'Trivial?':<35s} │ {'Yes ✓' if t1 else 'No ✗':<18s} "
        f"│ {'Yes ✓' if t2 else 'No ✗'}"
    )

    # Holonomy
    h1 = compute_holonomy(b1)
    h2 = compute_holonomy(b2)
    id1 = all(h1[f] == f for f in b1.fiber)
    id2 = all(h2[f] == f for f in b2.fiber)
    lines.append(
        f"{'Holonomy':<35s} │ {'identity' if id1 else 'non-trivial':<18s} "
        f"│ {'identity' if id2 else 'non-trivial'}"
    )

    # Global sections
    sec1 = find_all_global_sections(b1)
    sec2 = find_all_global_sections(b2)
    lines.append(
        f"{'# global sections':<35s} │ {str(len(sec1)):<18s} │ {len(sec2)}"
    )

    # Non-vanishing sections
    nv1 = find_nonvanishing_sections(b1)
    nv2 = find_nonvanishing_sections(b2)
    lines.append(
        f"{'# non-vanishing sections':<35s} │ {str(len(nv1)):<18s} │ {len(nv2)}"
    )

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 8. Main Demo
# ---------------------------------------------------------------------------

def _fmt_fiber(f) -> str:
    """Format a fiber element with explicit sign."""
    if isinstance(f, int):
        return f"+{f}" if f > 0 else str(f)
    return str(f)


def main() -> None:
    """Step-by-step educational demonstration of fiber bundle theory."""

    W = 68

    print("═" * W)
    print("  FIBER BUNDLES — Local Products, Global Twists")
    print("═" * W)

    # ── §1 The Discrete Circle ─────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  1. The Discrete Circle: A Base Space" +
          " " * (W - 41) + "│")
    print("│     \"Where do our fibers live?\"" +
          " " * (W - 35) + "│")
    print("└" + "─" * (W - 2) + "┘")

    circle = DiscreteCircle(8)
    print(f"\n  Points: {set(circle.points)}")
    print(f"  U₀ = {set(circle.u0)}  (top arc)")
    print(f"  U₁ = {set(circle.u1)}  (bottom arc)")
    print(f"  U₀ ∩ U₁ = {set(circle.overlap)}")
    print(f"    Component A = {set(circle.comp_a)} (right overlap)")
    print(f"    Component B = {set(circle.comp_b)} (left overlap)")

    print("""
        0
      7   1
    6       2
      5   3
        4

    U₀ = {0,1,2,3,4}  (top arc, solid)
    U₁ = {4,5,6,7,0}  (bottom arc, dashed)
    Overlap = {0} ∪ {4} (two components)""")

    # ── §2 Transition Functions ────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  2. Transition Functions: The Gluing Instructions" +
          " " * (W - 53) + "│")
    print("│     \"Same pieces, different assembly\"" +
          " " * (W - 42) + "│")
    print("└" + "─" * (W - 2) + "┘")

    cyl = make_cylinder(8, 2)
    mob = make_mobius_strip(8, 2)
    fiber = cyl.fiber

    print(f"\n  Fiber F = {fiber}")
    print(f"\n  Cylinder transitions (all identity):")
    for p in sorted(circle.overlap):
        vals = [f"{_fmt_fiber(f)} ↦ {_fmt_fiber(cyl.transitions.g_01[p](f))}"
                for f in fiber]
        print(f"    g₀₁({p}): {', '.join(vals)}")

    print(f"\n  Möbius strip transitions (identity on {{0}}, reflection on {{4}}):")
    for p in sorted(circle.overlap):
        vals = [f"{_fmt_fiber(f)} ↦ {_fmt_fiber(mob.transitions.g_01[p](f))}"
                for f in fiber]
        print(f"    g₀₁({p}): {', '.join(vals)}")

    ok_c, msg_c = cyl.transitions.verify_cocycle()
    ok_m, msg_m = mob.transitions.verify_cocycle()
    print(f"\n  Cocycle condition:")
    print(f"    Cylinder: {msg_c}")
    print(f"    Möbius:   {msg_m}")
    print(f"\n  Key insight: locally identical, but the gluing is different.")

    # ── §3 Building the Total Space ────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  3. Building the Total Space" +
          " " * (W - 32) + "│")
    print("│     \"Assembling the bundle from local patches\"" +
          " " * (W - 50) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print(f"\n  Cylinder |E| = {len(cyl.total_space)} = "
          f"|B|×|F| = {len(cyl.circle.points)}×{len(cyl.fiber)}")
    print(f"  Möbius   |E| = {len(mob.total_space)} = "
          f"|B|×|F| = {len(mob.circle.points)}×{len(mob.fiber)}")

    ok_c, msg_c = cyl.verify_local_triviality()
    ok_m, msg_m = mob.verify_local_triviality()
    print(f"\n  Local triviality:")
    print(f"    Cylinder: {msg_c}")
    print(f"    Möbius:   {msg_m}")

    print("""
  Cylinder:            Möbius strip:
   ─── +2               ─── +2
   ─── +1               ─── +1
   ───  0  ───  0       ───  0  ───  0
   ─── -1               ─── -1
   ─── -2               ─── -2
   (same on both sides)  (flipped on one side!)""")

    # ── §4 Sections ────────────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  4. Sections: Can You Make a Consistent Global Choice?" +
          " " * (W - 57) + "│")
    print("│     \"Pick one point in each fiber — coherently\"" +
          " " * (W - 51) + "│")
    print("└" + "─" * (W - 2) + "┘")

    # Cylinder line bundle
    cyl_secs = find_all_global_sections(cyl)
    cyl_nv = find_nonvanishing_sections(cyl)
    print(f"\n  Cylinder (line bundle, fiber {fiber}):")
    print(f"    Global sections: {len(cyl_secs)}")
    print(f"    Non-vanishing:   {len(cyl_nv)}  ✓")
    if cyl_secs:
        example = cyl_secs[0]
        vals = [example.values[i] for i in range(8)]
        print(f"    Example: {vals}")

    # Möbius line bundle
    mob_secs = find_all_global_sections(mob)
    mob_nv = find_nonvanishing_sections(mob)
    print(f"\n  Möbius strip (line bundle, fiber {fiber}):")
    print(f"    Global sections: {len(mob_secs)}")
    print(f"    Non-vanishing:   {len(mob_nv)}  ✗")
    if mob_secs:
        example = mob_secs[0]
        vals = [example.values[i] for i in range(8)]
        print(f"    Example: {vals}")
    print(f"    Every section must pass through 0 — the twist forces it!")

    # Principal Z₂ bundles
    pcyl = make_principal_cylinder(8)
    pmob = make_principal_mobius(8)
    pcyl_secs = find_all_global_sections(pcyl)
    pmob_secs = find_all_global_sections(pmob)
    print(f"\n  Principal Z₂ cylinder (fiber {{+1, -1}}):")
    print(f"    Global sections: {len(pcyl_secs)}  ✓  (constant +1, constant -1)")
    print(f"\n  Principal Z₂ Möbius (fiber {{+1, -1}}):")
    print(f"    Global sections: {len(pmob_secs)}  ✗  (NO sections at all!)")

    print(f"\n  ★ The twist forces the section to pass through zero.")
    print(f"    For the principal bundle, there IS no zero — so no section exists.")

    # ── §5 Parallel Transport and Holonomy ─────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  5. Parallel Transport and Holonomy" +
          " " * (W - 39) + "│")
    print("│     \"Walk around the loop — what happens to your fiber?\"" +
          " " * (W - 57) + "│")
    print("└" + "─" * (W - 2) + "┘")

    loop = circle.full_loop(0)

    # Cylinder transport
    cyl_transport = parallel_transport(cyl, 0, 1, loop)
    cyl_vals = [_fmt_fiber(v) for _, v in cyl_transport]
    print(f"\n  Cylinder:  {' → '.join(cyl_vals)}  (back to +1)")

    # Möbius transport
    mob_transport = parallel_transport(mob, 0, 1, loop)
    mob_vals = [_fmt_fiber(v) for _, v in mob_transport]
    print(f"  Möbius:    {' → '.join(mob_vals)}  (flipped!)")

    # Find the twist point
    for i in range(len(mob_transport) - 1):
        if mob_transport[i][1] != mob_transport[i + 1][1]:
            twist_pt = mob_transport[i][0]
            # Align arrow under the transition gap
            prefix = "  Möbius:    "
            arrow_pos = len(prefix) + sum(
                len(_fmt_fiber(mob_transport[j][1])) + 4
                for j in range(i + 1)
            ) - 3
            print(" " * arrow_pos + f"↑ crossed the twist at point {twist_pt}")
            break

    # Holonomy
    hol_cyl = compute_holonomy(cyl)
    hol_mob = compute_holonomy(mob)
    print(f"\n  Holonomy (full loop):")
    print(f"    Cylinder: {{{', '.join(f'{_fmt_fiber(f)}↦{_fmt_fiber(hol_cyl[f])}' for f in fiber)}}}")
    print(f"    Möbius:   {{{', '.join(f'{_fmt_fiber(f)}↦{_fmt_fiber(hol_mob[f])}' for f in fiber)}}}")

    hg_cyl = holonomy_group(cyl)
    hg_mob = holonomy_group(mob)
    print(f"\n  Holonomy group:")
    print(f"    Cylinder: {{id}} — trivial group (order {len(hg_cyl)})")
    print(f"    Möbius:   {{id, reflection}} ≅ Z₂ (order {len(hg_mob)})")

    print(f"\n  The holonomy is the global fingerprint of the twist.")
    print(f"  It is invisible locally but revealed by walking the full loop.")

    # ── §6 Structure Group ─────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  6. The Structure Group" +
          " " * (W - 27) + "│")
    print("│     \"The symmetries that govern the twisting\"" +
          " " * (W - 49) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print("""
  Z₂ = {identity, reflection} is the structure group for both bundles.

  • Trivial cocycle (all identity) → trivial bundle (cylinder)
  • Non-trivial cocycle (flip on one overlap) → twisted bundle (Möbius)

  Bundles over S¹ with structure group G are classified by π₀(G).
  For G = Z₂: exactly 2 isomorphism classes — the cylinder and Möbius strip.
  This is a discrete version of the classification of real line bundles
  by H¹(B; Z₂).""")

    # ── §7 More Examples ───────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  7. More Examples: Covering Spaces and Beyond" +
          " " * (W - 50) + "│")
    print("│     \"The family tree of fiber bundles\"" +
          " " * (W - 43) + "│")
    print("└" + "─" * (W - 2) + "┘")

    dc = make_double_cover(8)
    dc_secs = find_all_global_sections(dc)
    print(f"\n  Double cover of S¹:")
    print(f"    Fiber = {{+1, -1}}, |E| = {len(dc.total_space)}")
    print(f"    Global sections: {len(dc_secs)} (no global section — "
          f"proves non-triviality)")

    print(f"\n  The Hopf fibration S¹ → S³ → S² is the next level:")
    print(f"    base = S², fiber = S¹, total space = S³.")
    print(f"    It cannot be constructed discretely in this module,")
    print(f"    but the principles (transition functions, holonomy) extend.")

    print(f"\n  Connection to sheaf theory:")
    print(f"    Sections of a fiber bundle form a sheaf on the base space.")
    print(f"    Local sections always exist (local triviality).")
    print(f"    Global sections may not — exactly when the bundle is twisted.")

    # ── §8 The Big Picture ─────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  8. The Big Picture: Why Fiber Bundles Matter" +
          " " * (W - 49) + "│")
    print("│     \"From topology to physics to data science\"" +
          " " * (W - 49) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print(f"\n  Summary comparison:")
    print()
    print(f"  {compare_bundles(cyl, mob)}")

    print("""
  Applications:
    • Gauge theory (physics) — connections on principal bundles
    • Robotics — configuration spaces as fiber bundles
    • Machine learning — fiber bundle models for data with symmetry
    • Synchronization — clock sync as a principal bundle problem
    • Topology — characteristic classes classify bundles

  Fiber bundles reveal that global structure is not determined by
  local structure — the twist is everything.""")

    print()
    print("═" * W)
    print("  Demo complete.  All constructions use pure Python mathematics.")
    print("═" * W)


if __name__ == "__main__":
    main()
