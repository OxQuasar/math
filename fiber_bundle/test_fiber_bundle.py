#!/usr/bin/env python3
"""Unit tests for the fiber bundle module."""

import unittest

from fiber_bundle import (
    DiscreteCircle,
    TransitionData,
    FiberBundle,
    Section,
    find_all_global_sections,
    find_nonvanishing_sections,
    parallel_transport,
    compute_holonomy,
    holonomy_group,
    make_cylinder,
    make_mobius_strip,
    make_principal_cylinder,
    make_principal_mobius,
    make_double_cover,
    make_klein_bottle_bundle,
    verify_bundle,
    compare_bundles,
)


class TestDiscreteCircle(unittest.TestCase):
    """Tests for DiscreteCircle construction and methods."""

    def test_construction_default(self) -> None:
        """DiscreteCircle(8) has 8 points."""
        c = DiscreteCircle(8)
        self.assertEqual(len(c.points), 8)
        self.assertEqual(c.n, 8)

    def test_construction_minimum(self) -> None:
        """DiscreteCircle(6) works (minimum allowed)."""
        c = DiscreteCircle(6)
        self.assertEqual(len(c.points), 6)

    def test_too_small_raises(self) -> None:
        """DiscreteCircle(4) raises ValueError."""
        with self.assertRaises(ValueError):
            DiscreteCircle(4)

    def test_cover_union_is_full(self) -> None:
        """U₀ ∪ U₁ = all points."""
        c = DiscreteCircle(8)
        self.assertEqual(c.u0 | c.u1, c.points)

    def test_overlap_has_two_components(self) -> None:
        """|overlap| = 2, comp_a and comp_b disjoint."""
        c = DiscreteCircle(8)
        self.assertEqual(len(c.overlap), 2)
        self.assertEqual(c.comp_a & c.comp_b, frozenset())
        self.assertEqual(c.comp_a | c.comp_b, c.overlap)

    def test_overlap_components_correct(self) -> None:
        """comp_a = {0}, comp_b = {n//2}."""
        for n in (6, 8, 10, 12):
            with self.subTest(n=n):
                c = DiscreteCircle(n)
                self.assertEqual(c.comp_a, frozenset({0}))
                self.assertEqual(c.comp_b, frozenset({n // 2}))

    def test_adjacency(self) -> None:
        """is_adjacent(0,1) True, is_adjacent(0,2) False."""
        c = DiscreteCircle(8)
        self.assertTrue(c.is_adjacent(0, 1))
        self.assertTrue(c.is_adjacent(7, 0))
        self.assertFalse(c.is_adjacent(0, 2))
        self.assertFalse(c.is_adjacent(0, 4))

    def test_full_loop(self) -> None:
        """full_loop(0) starts and ends at 0, length n+1."""
        c = DiscreteCircle(8)
        loop = c.full_loop(0)
        self.assertEqual(len(loop), 9)
        self.assertEqual(loop[0], 0)
        self.assertEqual(loop[-1], 0)

    def test_full_loop_other_start(self) -> None:
        """full_loop(3) starts and ends at 3."""
        c = DiscreteCircle(8)
        loop = c.full_loop(3)
        self.assertEqual(loop[0], 3)
        self.assertEqual(loop[-1], 3)
        self.assertEqual(len(loop), 9)

    def test_path(self) -> None:
        """path(0, 4, +1) goes 0→1→2→3→4."""
        c = DiscreteCircle(8)
        p = c.path(0, 4, +1)
        self.assertEqual(p, [0, 1, 2, 3, 4])

    def test_path_reverse(self) -> None:
        """path(0, 4, -1) goes 0→7→6→5→4."""
        c = DiscreteCircle(8)
        p = c.path(0, 4, -1)
        self.assertEqual(p, [0, 7, 6, 5, 4])


class TestTransitionData(unittest.TestCase):
    """Tests for TransitionData construction and verification."""

    def setUp(self) -> None:
        self.circle = DiscreteCircle(8)
        self.fiber = (-2, -1, 0, 1, 2)

    def test_trivial_transitions(self) -> None:
        """All identity: cocycle passes, is_trivial=True."""
        g_01 = {p: lambda f: f for p in self.circle.overlap}
        td = TransitionData(self.circle, self.fiber, g_01)
        self.assertTrue(td.is_trivial())

    def test_mobius_transitions(self) -> None:
        """Identity on comp_a, flip on comp_b: cocycle passes."""
        g_01 = {0: lambda f: f, 4: lambda f: -f}
        td = TransitionData(self.circle, self.fiber, g_01)
        self.assertFalse(td.is_trivial())

    def test_cocycle_condition_passes(self) -> None:
        """verify_cocycle returns (True, ...) for valid transitions."""
        for g_01 in [
            {0: lambda f: f, 4: lambda f: f},
            {0: lambda f: f, 4: lambda f: -f},
        ]:
            with self.subTest():
                td = TransitionData(self.circle, self.fiber, g_01)
                ok, msg = td.verify_cocycle()
                self.assertTrue(ok, msg)

    def test_invalid_transition_raises(self) -> None:
        """Non-bijective transition raises ValueError."""
        # Map everything to 0 — not a bijection
        g_01 = {0: lambda f: f, 4: lambda f: 0}
        with self.assertRaises(ValueError):
            TransitionData(self.circle, self.fiber, g_01)

    def test_holonomy_trivial(self) -> None:
        """Cylinder holonomy is identity."""
        g_01 = {p: lambda f: f for p in self.circle.overlap}
        td = TransitionData(self.circle, self.fiber, g_01)
        hol = td.holonomy()
        for f in self.fiber:
            self.assertEqual(hol(f), f)

    def test_holonomy_nontrivial(self) -> None:
        """Möbius holonomy maps f → -f."""
        g_01 = {0: lambda f: f, 4: lambda f: -f}
        td = TransitionData(self.circle, self.fiber, g_01)
        hol = td.holonomy()
        for f in self.fiber:
            self.assertEqual(hol(f), -f)


class TestFiberBundle(unittest.TestCase):
    """Tests for FiberBundle construction and properties."""

    def test_cylinder_construction(self) -> None:
        """make_cylinder() constructs without error."""
        bundle = make_cylinder()
        self.assertIsInstance(bundle, FiberBundle)

    def test_mobius_construction(self) -> None:
        """make_mobius_strip() constructs without error."""
        bundle = make_mobius_strip()
        self.assertIsInstance(bundle, FiberBundle)

    def test_total_space_size(self) -> None:
        """|E| = |B| × |F| for both bundles."""
        for factory, name in [(make_cylinder, "cylinder"),
                              (make_mobius_strip, "Möbius")]:
            with self.subTest(name=name):
                b = factory()
                expected = len(b.circle.points) * len(b.fiber)
                self.assertEqual(len(b.total_space), expected)

    def test_projection_surjective(self) -> None:
        """Every base point has a non-empty fiber."""
        for factory in [make_cylinder, make_mobius_strip]:
            with self.subTest(factory=factory.__name__):
                b = factory()
                bases = {b.projection(pt) for pt in b.total_space}
                self.assertEqual(bases, set(b.circle.points))

    def test_fiber_over_correct(self) -> None:
        """fiber_over(b) has |F| elements for each b."""
        bundle = make_cylinder()
        for b in bundle.circle.points:
            fib = bundle.fiber_over(b)
            self.assertEqual(len(fib), len(bundle.fiber))

    def test_local_triviality(self) -> None:
        """verify_local_triviality passes for both bundles."""
        for factory, name in [(make_cylinder, "cylinder"),
                              (make_mobius_strip, "Möbius")]:
            with self.subTest(name=name):
                b = factory()
                ok, msg = b.verify_local_triviality()
                self.assertTrue(ok, msg)

    def test_cylinder_is_trivial(self) -> None:
        """is_trivial returns (True, ...) for cylinder."""
        b = make_cylinder()
        ok, msg = b.is_trivial()
        self.assertTrue(ok, msg)

    def test_mobius_is_nontrivial(self) -> None:
        """is_trivial returns (False, ...) for Möbius strip."""
        b = make_mobius_strip()
        ok, msg = b.is_trivial()
        self.assertFalse(ok, msg)


class TestSections(unittest.TestCase):
    """Tests for sections and section enumeration."""

    def test_cylinder_has_global_sections(self) -> None:
        """find_all_global_sections returns non-empty list for cylinder."""
        b = make_cylinder()
        secs = find_all_global_sections(b)
        self.assertGreater(len(secs), 0)

    def test_cylinder_nonvanishing_exist(self) -> None:
        """find_nonvanishing_sections returns non-empty for cylinder."""
        b = make_cylinder()
        nv = find_nonvanishing_sections(b)
        self.assertGreater(len(nv), 0)

    def test_mobius_line_has_sections(self) -> None:
        """Line bundle Möbius has global sections (through 0)."""
        b = make_mobius_strip()
        secs = find_all_global_sections(b)
        self.assertGreater(len(secs), 0)

    def test_mobius_line_no_nonvanishing(self) -> None:
        """find_nonvanishing_sections returns empty list for Möbius."""
        b = make_mobius_strip()
        nv = find_nonvanishing_sections(b)
        self.assertEqual(len(nv), 0)

    def test_principal_cylinder_two_sections(self) -> None:
        """Exactly 2 global sections for principal Z₂ cylinder."""
        b = make_principal_cylinder()
        secs = find_all_global_sections(b)
        self.assertEqual(len(secs), 2)

    def test_principal_mobius_no_sections(self) -> None:
        """find_all_global_sections returns empty for principal Möbius."""
        b = make_principal_mobius()
        secs = find_all_global_sections(b)
        self.assertEqual(len(secs), 0)

    def test_section_consistency(self) -> None:
        """All found sections pass is_consistent."""
        for factory in [make_cylinder, make_mobius_strip]:
            with self.subTest(factory=factory.__name__):
                b = factory()
                secs = find_all_global_sections(b)
                for sec in secs:
                    ok, msg = sec.is_consistent()
                    self.assertTrue(ok, msg)

    def test_section_is_global(self) -> None:
        """All returned sections have is_global=True."""
        b = make_cylinder()
        secs = find_all_global_sections(b)
        for sec in secs:
            self.assertTrue(sec.is_global())


class TestParallelTransport(unittest.TestCase):
    """Tests for parallel transport."""

    def test_cylinder_transport_identity(self) -> None:
        """Transport around full cylinder loop returns to original."""
        b = make_cylinder()
        loop = b.circle.full_loop(0)
        for f in b.fiber:
            with self.subTest(f=f):
                result = parallel_transport(b, 0, f, loop)
                self.assertEqual(result[-1][1], f)

    def test_mobius_transport_flip(self) -> None:
        """Transport around full Möbius loop flips sign."""
        b = make_mobius_strip()
        loop = b.circle.full_loop(0)
        for f in b.fiber:
            with self.subTest(f=f):
                result = parallel_transport(b, 0, f, loop)
                self.assertEqual(result[-1][1], -f)

    def test_transport_path_length(self) -> None:
        """Output list has correct length (same as path)."""
        b = make_cylinder()
        loop = b.circle.full_loop(0)
        result = parallel_transport(b, 0, 1, loop)
        self.assertEqual(len(result), len(loop))

    def test_transport_single_step(self) -> None:
        """Transport one step in the same chart doesn't change fiber."""
        b = make_mobius_strip()
        path = [1, 2]  # Both in chart 0, no transition
        result = parallel_transport(b, 1, 1, path)
        self.assertEqual(result[0][1], 1)
        self.assertEqual(result[1][1], 1)

    def test_transport_across_overlap(self) -> None:
        """Crossing overlap at the twist point applies transition."""
        b = make_mobius_strip()
        # Walk from 3 to 5: crosses overlap at 4 (the twist point)
        path = [3, 4, 5]
        result = parallel_transport(b, 3, 1, path)
        # At point 4 (overlap, chart 0→1 transition with flip at 4)
        # Should apply g_01(4) = negate at the crossing
        self.assertEqual(result[-1][1], -1)


class TestHolonomy(unittest.TestCase):
    """Tests for holonomy computation."""

    def test_cylinder_holonomy_trivial(self) -> None:
        """compute_holonomy returns identity map for cylinder."""
        b = make_cylinder()
        hol = compute_holonomy(b)
        for f in b.fiber:
            self.assertEqual(hol[f], f)

    def test_mobius_holonomy_nontrivial(self) -> None:
        """compute_holonomy returns f ↦ -f for Möbius."""
        b = make_mobius_strip()
        hol = compute_holonomy(b)
        for f in b.fiber:
            self.assertEqual(hol[f], -f)

    def test_holonomy_group_trivial(self) -> None:
        """holonomy_group has 1 element for cylinder."""
        b = make_cylinder()
        hg = holonomy_group(b)
        self.assertEqual(len(hg), 1)

    def test_holonomy_group_z2(self) -> None:
        """holonomy_group has 2 elements for Möbius."""
        b = make_mobius_strip()
        hg = holonomy_group(b)
        self.assertEqual(len(hg), 2)

    def test_double_loop_holonomy(self) -> None:
        """Going around twice: Möbius returns to identity."""
        b = make_mobius_strip()
        loop = b.circle.full_loop(0)
        # Go around once
        result1 = parallel_transport(b, 0, 1, loop)
        val_after_1 = result1[-1][1]
        self.assertEqual(val_after_1, -1)
        # Go around again
        result2 = parallel_transport(b, 0, val_after_1, loop)
        val_after_2 = result2[-1][1]
        self.assertEqual(val_after_2, 1)  # back to +1


class TestFactoryFunctions(unittest.TestCase):
    """Tests for factory functions and bundle verification."""

    def test_make_cylinder(self) -> None:
        """Constructs, verify_bundle passes."""
        b = make_cylinder()
        ok, msgs = verify_bundle(b)
        self.assertTrue(ok, "\n".join(msgs))

    def test_make_mobius_strip(self) -> None:
        """Constructs, verify_bundle passes."""
        b = make_mobius_strip()
        ok, msgs = verify_bundle(b)
        self.assertTrue(ok, "\n".join(msgs))

    def test_make_principal_cylinder(self) -> None:
        """Constructs, 2 sections."""
        b = make_principal_cylinder()
        ok, msgs = verify_bundle(b)
        self.assertTrue(ok, "\n".join(msgs))
        secs = find_all_global_sections(b)
        self.assertEqual(len(secs), 2)

    def test_make_principal_mobius(self) -> None:
        """Constructs, 0 sections."""
        b = make_principal_mobius()
        ok, msgs = verify_bundle(b)
        self.assertTrue(ok, "\n".join(msgs))
        secs = find_all_global_sections(b)
        self.assertEqual(len(secs), 0)

    def test_make_double_cover(self) -> None:
        """Constructs, verify_bundle passes."""
        b = make_double_cover()
        ok, msgs = verify_bundle(b)
        self.assertTrue(ok, "\n".join(msgs))

    def test_make_klein_bottle_bundle(self) -> None:
        """Constructs, verify_bundle passes."""
        b = make_klein_bottle_bundle()
        ok, msgs = verify_bundle(b)
        self.assertTrue(ok, "\n".join(msgs))


class TestBundleVerification(unittest.TestCase):
    """Tests for verification and comparison utilities."""

    def test_verify_cylinder(self) -> None:
        """All checks pass for cylinder."""
        b = make_cylinder()
        ok, msgs = verify_bundle(b)
        self.assertTrue(ok)
        self.assertTrue(all("✓" in m for m in msgs))

    def test_verify_mobius(self) -> None:
        """All checks pass for Möbius strip."""
        b = make_mobius_strip()
        ok, msgs = verify_bundle(b)
        self.assertTrue(ok)
        self.assertTrue(all("✓" in m for m in msgs))

    def test_compare_bundles(self) -> None:
        """Returns non-empty comparison string."""
        b1 = make_cylinder()
        b2 = make_mobius_strip()
        result = compare_bundles(b1, b2)
        self.assertIsInstance(result, str)
        self.assertGreater(len(result), 0)
        self.assertIn("Cylinder", result)
        self.assertIn("Möbius", result)


class TestIntegration(unittest.TestCase):
    """Integration tests comparing bundles end-to-end."""

    def test_cylinder_vs_mobius_complete(self) -> None:
        """Full comparison: same local structure, different global."""
        cyl = make_cylinder()
        mob = make_mobius_strip()

        # Same fiber
        self.assertEqual(cyl.fiber, mob.fiber)
        # Same number of base points
        self.assertEqual(cyl.circle.n, mob.circle.n)
        # Same total space size
        self.assertEqual(len(cyl.total_space), len(mob.total_space))
        # Different triviality
        self.assertTrue(cyl.is_trivial()[0])
        self.assertFalse(mob.is_trivial()[0])

    def test_triviality_iff_trivial_holonomy(self) -> None:
        """Bundle is trivial iff holonomy is identity."""
        for factory in [make_cylinder, make_mobius_strip,
                        make_principal_cylinder, make_principal_mobius]:
            with self.subTest(factory=factory.__name__):
                b = factory()
                trivial, _ = b.is_trivial()
                hol = compute_holonomy(b)
                hol_trivial = all(hol[f] == f for f in b.fiber)
                self.assertEqual(trivial, hol_trivial)

    def test_principal_section_iff_trivial(self) -> None:
        """Principal bundle: has global section iff trivial."""
        for factory, expect_trivial in [
            (make_principal_cylinder, True),
            (make_principal_mobius, False),
        ]:
            with self.subTest(factory=factory.__name__):
                b = factory()
                secs = find_all_global_sections(b)
                trivial, _ = b.is_trivial()
                self.assertEqual(trivial, len(secs) > 0)


if __name__ == "__main__":
    unittest.main()
