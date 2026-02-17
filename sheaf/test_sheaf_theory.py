#!/usr/bin/env python3
"""Unit tests for the sheaf theory module."""

import unittest

from sheaf_theory import (
    TopologicalSpace,
    Presheaf,
    ConstantPresheaf,
    make_function_sheaf,
    make_constant_presheaf,
    make_locally_constant_sheaf,
    make_skyscraper_sheaf,
    compute_stalk,
    check_equalizer,
    two_point_discrete,
    sierpinski_space,
)


class TestTopologicalSpace(unittest.TestCase):
    """Tests for TopologicalSpace construction and validation."""

    def test_valid_discrete_topology(self) -> None:
        """two_point_discrete() constructs without error."""
        space = two_point_discrete()
        self.assertEqual(len(space.open_sets), 4)

    def test_valid_sierpinski_topology(self) -> None:
        """sierpinski_space() constructs without error."""
        space = sierpinski_space()
        self.assertEqual(len(space.open_sets), 3)

    def test_missing_empty_set_raises(self) -> None:
        """ValueError if ∅ not in open_sets."""
        points = frozenset({"a"})
        open_sets = frozenset({points})  # missing frozenset()
        with self.assertRaises(ValueError):
            TopologicalSpace(points, open_sets)

    def test_missing_full_set_raises(self) -> None:
        """ValueError if points not in open_sets."""
        points = frozenset({"a", "b"})
        open_sets = frozenset({frozenset(), frozenset({"a"})})
        with self.assertRaises(ValueError):
            TopologicalSpace(points, open_sets)

    def test_not_closed_under_union_raises(self) -> None:
        """ValueError for topology not closed under union."""
        points = frozenset({"a", "b"})
        # {∅, {a}, {b}, {a,b}} minus {a,b} ⟹ {a} ∪ {b} = {a,b} missing
        # But we need points in open_sets, so we have to be creative.
        # Use three points: {∅, {a}, {b}, {a,b,c}} — missing {a,b}
        points = frozenset({"a", "b", "c"})
        open_sets = frozenset({
            frozenset(),
            frozenset({"a"}),
            frozenset({"b"}),
            frozenset({"a", "b", "c"}),
        })
        with self.assertRaises(ValueError):
            TopologicalSpace(points, open_sets)

    def test_not_closed_under_intersection_raises(self) -> None:
        """ValueError for topology missing an intersection."""
        points = frozenset({"a", "b", "c"})
        open_sets = frozenset({
            frozenset(),
            frozenset({"a", "b"}),
            frozenset({"b", "c"}),
            frozenset({"a", "b", "c"}),
        })
        # {a,b} ∩ {b,c} = {b} which is not in open_sets
        with self.assertRaises(ValueError):
            TopologicalSpace(points, open_sets)

    def test_is_open(self) -> None:
        """is_open returns correct booleans."""
        space = two_point_discrete()
        self.assertTrue(space.is_open(frozenset()))
        self.assertTrue(space.is_open(frozenset({"p"})))
        self.assertTrue(space.is_open(frozenset({"q"})))
        self.assertTrue(space.is_open(frozenset({"p", "q"})))
        self.assertFalse(space.is_open(frozenset({"r"})))

    def test_minimal_open_neighborhood_discrete(self) -> None:
        """On discrete space, minimal neighborhood of p = {p}."""
        space = two_point_discrete()
        self.assertEqual(space.minimal_open_neighborhood("p"),
                         frozenset({"p"}))
        self.assertEqual(space.minimal_open_neighborhood("q"),
                         frozenset({"q"}))

    def test_minimal_open_neighborhood_sierpinski(self) -> None:
        """On Sierpiński space, minimal neighborhood of 0 = {0,1}."""
        space = sierpinski_space()
        # 0 is only in {0,1}
        self.assertEqual(space.minimal_open_neighborhood(0),
                         frozenset({0, 1}))
        # 1 is in {1} and {0,1}; minimal is {1}
        self.assertEqual(space.minimal_open_neighborhood(1),
                         frozenset({1}))

    def test_connected_components_discrete(self) -> None:
        """{p,q} in discrete topology has components [{p}, {q}]."""
        space = two_point_discrete()
        comps = space.connected_components(frozenset({"p", "q"}))
        comp_sets = {c for c in comps}
        self.assertEqual(comp_sets,
                         {frozenset({"p"}), frozenset({"q"})})

    def test_connected_components_connected(self) -> None:
        """{0,1} in Sierpiński space has 1 component (connected)."""
        space = sierpinski_space()
        comps = space.connected_components(frozenset({0, 1}))
        self.assertEqual(len(comps), 1)
        self.assertEqual(comps[0], frozenset({0, 1}))

    def test_connected_components_singleton(self) -> None:
        """{p} always has 1 component."""
        space = two_point_discrete()
        comps = space.connected_components(frozenset({"p"}))
        self.assertEqual(len(comps), 1)
        self.assertEqual(comps[0], frozenset({"p"}))

    def test_connected_components_empty(self) -> None:
        """∅ has 0 components."""
        space = two_point_discrete()
        comps = space.connected_components(frozenset())
        self.assertEqual(len(comps), 0)


class TestPresheafFunctoriality(unittest.TestCase):
    """Tests for presheaf functor laws."""

    def setUp(self) -> None:
        self.space = two_point_discrete()
        self.val = frozenset({0, 1})
        self.func_sheaf = make_function_sheaf(self.space, self.val)
        self.const_pre = make_constant_presheaf(self.space, self.val)

    def test_function_sheaf_identity(self) -> None:
        """res(U,U)(s) = s for all U, s."""
        F = self.func_sheaf
        for U in self.space.open_sets:
            for s in F.sections[U]:
                with self.subTest(U=set(U), s=s):
                    self.assertEqual(F.restrict(U, U, s), s)

    def test_function_sheaf_composition(self) -> None:
        """res(U,W) = res(V,W) ∘ res(U,V) for W ⊆ V ⊆ U."""
        F = self.func_sheaf
        opens = list(self.space.open_sets)
        for U in opens:
            for V in opens:
                if not V <= U:
                    continue
                for W in opens:
                    if not W <= V:
                        continue
                    for s in F.sections[U]:
                        direct = F.restrict(U, W, s)
                        composed = F.restrict(V, W, F.restrict(U, V, s))
                        with self.subTest(U=set(U), V=set(V), W=set(W)):
                            self.assertEqual(direct, composed)

    def test_constant_presheaf_identity(self) -> None:
        """Identity holds (trivially) for constant presheaf."""
        C = self.const_pre
        for U in self.space.open_sets:
            for s in C.sections[U]:
                self.assertEqual(C.restrict(U, U, s), s)

    def test_constant_presheaf_composition(self) -> None:
        """Composition holds (trivially) for constant presheaf."""
        C = self.const_pre
        opens = list(self.space.open_sets)
        for U in opens:
            for V in opens:
                if not V <= U:
                    continue
                for W in opens:
                    if not W <= V:
                        continue
                    for s in C.sections[U]:
                        direct = C.restrict(U, W, s)
                        composed = C.restrict(V, W, C.restrict(U, V, s))
                        self.assertEqual(direct, composed)

    def test_restriction_target_correct(self) -> None:
        """res(U,V)(s) ∈ F(V) for all valid inputs."""
        F = self.func_sheaf
        opens = list(self.space.open_sets)
        for U in opens:
            for V in opens:
                if not V <= U:
                    continue
                for s in F.sections[U]:
                    result = F.restrict(U, V, s)
                    with self.subTest(U=set(U), V=set(V)):
                        self.assertIn(result, F.sections[V])


class TestFunctionSheaf(unittest.TestCase):
    """Tests for the function sheaf constructor."""

    def setUp(self) -> None:
        self.space = two_point_discrete()
        self.val = frozenset({0, 1})
        self.F = make_function_sheaf(self.space, self.val)

    def test_section_counts(self) -> None:
        """|F(U)| = |value_set|^|U| for each open U."""
        for U in self.space.open_sets:
            expected = len(self.val) ** len(U)
            with self.subTest(U=set(U)):
                self.assertEqual(len(self.F.sections[U]), expected)

    def test_empty_set_singleton(self) -> None:
        """|F(∅)| = 1 (one empty function)."""
        self.assertEqual(len(self.F.sections[frozenset()]), 1)
        self.assertIn(frozenset(), self.F.sections[frozenset()])

    def test_is_sheaf(self) -> None:
        """is_sheaf() returns (True, [])."""
        ok, failures = self.F.is_sheaf()
        self.assertTrue(ok, f"Function sheaf should be a sheaf: {failures}")
        self.assertEqual(failures, [])

    def test_locality_all_covers(self) -> None:
        """Locality passes on every open set with every cover."""
        for U in self.space.open_sets:
            for cover in self.space.open_covers(U):
                ok, msg = self.F.check_locality(U, cover)
                with self.subTest(U=set(U), cover=[set(c) for c in cover]):
                    self.assertTrue(ok, msg)

    def test_gluing_all_covers(self) -> None:
        """Gluing passes on every open set with every cover."""
        for U in self.space.open_sets:
            for cover in self.space.open_covers(U):
                ok, msg = self.F.check_gluing(U, cover)
                with self.subTest(U=set(U), cover=[set(c) for c in cover]):
                    self.assertTrue(ok, msg)


class TestConstantPresheaf(unittest.TestCase):
    """Tests for the constant presheaf."""

    def setUp(self) -> None:
        self.space = two_point_discrete()
        self.A = frozenset({0, 1})
        self.C = make_constant_presheaf(self.space, self.A)

    def test_is_valid_presheaf(self) -> None:
        """verify_functoriality() passes."""
        ok, msg = self.C.verify_functoriality()
        self.assertTrue(ok, msg)

    def test_locality_fails_on_empty_set(self) -> None:
        """check_locality(∅, []) returns (False, ...) because |F(∅)| > 1."""
        ok, msg = self.C.check_locality(frozenset(), [])
        self.assertFalse(ok)
        self.assertIn("Locality fails", msg)

    def test_is_not_sheaf(self) -> None:
        """is_sheaf() returns (False, [...])."""
        ok, failures = self.C.is_sheaf()
        self.assertFalse(ok)
        self.assertGreater(len(failures), 0)

    def test_gluing_on_disconnected(self) -> None:
        """check_gluing({p,q}, [{p},{q}]) passes vacuously for the constant
        presheaf because incompatible families (picking different values)
        are filtered out — identity restriction forces compatible families
        to pick the *same* value on each piece.  The real pathology is in
        locality (F(∅) too large), not gluing."""
        cover = [frozenset({"p"}), frozenset({"q"})]
        ok, msg = self.C.check_gluing(frozenset({"p", "q"}), cover)
        # Compatible families with identity restriction require s_p = s_q,
        # and those do glue, so gluing passes here.
        self.assertTrue(ok)


class TestLocallyConstantSheaf(unittest.TestCase):
    """Tests for the locally constant sheaf."""

    def setUp(self) -> None:
        self.space = two_point_discrete()
        self.A = frozenset({0, 1})
        self.F = make_locally_constant_sheaf(self.space, self.A)

    def test_is_sheaf(self) -> None:
        """is_sheaf() returns (True, [])."""
        ok, failures = self.F.is_sheaf()
        self.assertTrue(ok, f"Locally constant sheaf should be a sheaf: {failures}")
        self.assertEqual(failures, [])

    def test_empty_set_singleton(self) -> None:
        """|F(∅)| = 1."""
        self.assertEqual(len(self.F.sections[frozenset()]), 1)

    def test_sections_on_connected_set(self) -> None:
        """On Sierpiński's {0,1} (connected): |F({0,1})| = |A|."""
        space_s = sierpinski_space()
        A = frozenset({0, 1})
        F = make_locally_constant_sheaf(space_s, A)
        full = frozenset({0, 1})
        self.assertEqual(len(F.sections[full]), len(A))

    def test_sections_on_disconnected_set(self) -> None:
        """On discrete {p,q}: |F({p,q})| = |A|²."""
        pq = frozenset({"p", "q"})
        self.assertEqual(len(self.F.sections[pq]), len(self.A) ** 2)

    def test_locality_holds(self) -> None:
        """Explicit check on ∅ and on {p,q}."""
        ok_empty, _ = self.F.check_locality(frozenset(), [])
        self.assertTrue(ok_empty)

        cover = [frozenset({"p"}), frozenset({"q"})]
        ok_pq, _ = self.F.check_locality(frozenset({"p", "q"}), cover)
        self.assertTrue(ok_pq)

    def test_gluing_holds(self) -> None:
        """0 on {p}, 1 on {q} glues to (p↦0, q↦1)."""
        cover = [frozenset({"p"}), frozenset({"q"})]
        ok, msg = self.F.check_gluing(frozenset({"p", "q"}), cover)
        self.assertTrue(ok, msg)

        # Verify the specific gluing explicitly
        sec_p0 = frozenset({("p", 0)})
        sec_q1 = frozenset({("q", 1)})
        expected_global = frozenset({("p", 0), ("q", 1)})
        self.assertIn(expected_global, self.F.sections[frozenset({"p", "q"})])
        # Check restriction
        self.assertEqual(
            self.F.restrict(frozenset({"p", "q"}), frozenset({"p"}), expected_global),
            sec_p0,
        )
        self.assertEqual(
            self.F.restrict(frozenset({"p", "q"}), frozenset({"q"}), expected_global),
            sec_q1,
        )


class TestSkyscraperSheaf(unittest.TestCase):
    """Tests for the skyscraper sheaf."""

    def setUp(self) -> None:
        self.space = two_point_discrete()
        self.A = frozenset({0, 1})
        self.F = make_skyscraper_sheaf(self.space, "p", self.A)

    def test_is_sheaf(self) -> None:
        """is_sheaf() returns (True, [])."""
        ok, failures = self.F.is_sheaf()
        self.assertTrue(ok, f"Skyscraper sheaf should be a sheaf: {failures}")
        self.assertEqual(failures, [])

    def test_sections_at_point(self) -> None:
        """F(U) = A if point ∈ U."""
        for U in self.space.open_sets:
            if "p" in U:
                with self.subTest(U=set(U)):
                    self.assertEqual(len(self.F.sections[U]), len(self.A))

    def test_sections_away_from_point(self) -> None:
        """F(U) = singleton if point ∉ U."""
        for U in self.space.open_sets:
            if "p" not in U:
                with self.subTest(U=set(U)):
                    self.assertEqual(len(self.F.sections[U]), 1)

    def test_stalk_at_point(self) -> None:
        """Stalk at the special point = A (up to bijection)."""
        stalk = compute_stalk(self.F, "p")
        self.assertEqual(len(stalk), len(self.A))

    def test_stalk_away_from_point(self) -> None:
        """Stalk at other points = singleton."""
        stalk = compute_stalk(self.F, "q")
        self.assertEqual(len(stalk), 1)


class TestStalk(unittest.TestCase):
    """Tests for stalk computation."""

    def test_function_sheaf_stalk_equals_value_set(self) -> None:
        """Stalk at any point of function sheaf on discrete space ≅ value_set."""
        space = two_point_discrete()
        val = frozenset({0, 1})
        F = make_function_sheaf(space, val)
        for pt in space.points:
            stalk = compute_stalk(F, pt)
            with self.subTest(point=pt):
                self.assertEqual(len(stalk), len(val))

    def test_stalk_on_discrete_space(self) -> None:
        """Stalk at p = F({p}) since {p} is the minimal neighborhood."""
        space = two_point_discrete()
        val = frozenset({0, 1})
        F = make_function_sheaf(space, val)
        stalk_p = compute_stalk(F, "p")
        self.assertEqual(stalk_p, set(F.sections[frozenset({"p"})]))

    def test_stalk_on_sierpinski(self) -> None:
        """Stalk at 1 = F({1}); stalk at 0 = F({0,1})."""
        space = sierpinski_space()
        val = frozenset({0, 1})
        F = make_function_sheaf(space, val)

        stalk_1 = compute_stalk(F, 1)
        self.assertEqual(stalk_1, set(F.sections[frozenset({1})]))

        stalk_0 = compute_stalk(F, 0)
        self.assertEqual(stalk_0, set(F.sections[frozenset({0, 1})]))


class TestEqualizer(unittest.TestCase):
    """Tests for the equalizer diagram."""

    def test_function_sheaf_equalizer(self) -> None:
        """Equalizer holds for function sheaf on every cover."""
        space = two_point_discrete()
        val = frozenset({0, 1})
        F = make_function_sheaf(space, val)
        for U in space.open_sets:
            for cover in space.open_covers(U):
                ok, msg = check_equalizer(F, U, cover)
                with self.subTest(U=set(U), cover=[set(c) for c in cover]):
                    self.assertTrue(ok, msg)

    def test_constant_presheaf_equalizer_fails(self) -> None:
        """Equalizer fails for constant presheaf."""
        space = two_point_discrete()
        A = frozenset({0, 1})
        C = make_constant_presheaf(space, A)
        # Check on ∅ with empty cover — should fail
        ok, msg = check_equalizer(C, frozenset(), [])
        self.assertFalse(ok)


class TestSheafVerificationIntegration(unittest.TestCase):
    """Integration tests: full is_sheaf() checks."""

    def test_function_sheaf_passes(self) -> None:
        space = two_point_discrete()
        F = make_function_sheaf(space, frozenset({0, 1}))
        ok, failures = F.is_sheaf()
        self.assertTrue(ok, f"Failures: {failures}")

    def test_constant_presheaf_fails(self) -> None:
        space = two_point_discrete()
        C = make_constant_presheaf(space, frozenset({0, 1}))
        ok, failures = C.is_sheaf()
        self.assertFalse(ok)
        self.assertGreater(len(failures), 0)

    def test_locally_constant_passes(self) -> None:
        space = two_point_discrete()
        F = make_locally_constant_sheaf(space, frozenset({0, 1}))
        ok, failures = F.is_sheaf()
        self.assertTrue(ok, f"Failures: {failures}")

    def test_skyscraper_passes(self) -> None:
        space = two_point_discrete()
        F = make_skyscraper_sheaf(space, "p", frozenset({0, 1}))
        ok, failures = F.is_sheaf()
        self.assertTrue(ok, f"Failures: {failures}")

    def test_sierpinski_function_sheaf_passes(self) -> None:
        """Function sheaf on Sierpiński space is also a sheaf."""
        space = sierpinski_space()
        F = make_function_sheaf(space, frozenset({0, 1}))
        ok, failures = F.is_sheaf()
        self.assertTrue(ok, f"Failures: {failures}")

    def test_sierpinski_locally_constant_passes(self) -> None:
        """Locally constant sheaf on Sierpiński space is a sheaf."""
        space = sierpinski_space()
        F = make_locally_constant_sheaf(space, frozenset({0, 1}))
        ok, failures = F.is_sheaf()
        self.assertTrue(ok, f"Failures: {failures}")


if __name__ == "__main__":
    unittest.main()
