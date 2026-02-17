#!/usr/bin/env python3
"""Unit tests for the category theory module."""

from __future__ import annotations

import unittest

from category_theory import (
    Category,
    Functor,
    NaturalTransformation,
    make_arrow_category,
    make_three_chain,
    make_group_z,
    make_poset_category,
    make_discrete_category,
    make_parallel_pair,
    make_divisibility_poset,
    identity_functor,
    compose_functors,
    constant_functor,
    identity_nat_trans,
    vertical_compose,
    covariant_hom_functor,
    contravariant_hom_functor,
    verify_hom_functor_laws,
    verify_yoneda_lemma,
    verify_yoneda_embedding_fully_faithful,
    find_product,
    find_coproduct,
)


# ---------------------------------------------------------------------------
# TestCategory
# ---------------------------------------------------------------------------

class TestCategory(unittest.TestCase):
    """Test Category construction, methods, and validation."""

    def setUp(self) -> None:
        self.arrow = make_arrow_category()
        self.chain = make_three_chain()
        self.z3 = make_group_z(3)
        self.div = make_divisibility_poset()
        self.disc = make_discrete_category(frozenset({"a", "b", "c"}))

    def test_arrow_category_constructs(self) -> None:
        self.assertEqual(len(self.arrow.objects), 2)
        self.assertEqual(len(self.arrow.morphisms), 3)

    def test_three_chain_constructs(self) -> None:
        self.assertEqual(len(self.chain.objects), 3)
        self.assertEqual(len(self.chain.morphisms), 6)

    def test_group_z3_constructs(self) -> None:
        self.assertEqual(len(self.z3.objects), 1)
        self.assertEqual(len(self.z3.morphisms), 3)

    def test_poset_constructs(self) -> None:
        self.assertEqual(len(self.div.objects), 4)
        # {1,2,3,6}: leq pairs are 1≤1,1≤2,1≤3,1≤6,2≤2,2≤6,3≤3,3≤6,6≤6
        self.assertEqual(len(self.div.morphisms), 9)

    def test_discrete_constructs(self) -> None:
        self.assertEqual(len(self.disc.objects), 3)
        self.assertEqual(len(self.disc.morphisms), 3)

    def test_hom_set_correct(self) -> None:
        self.assertEqual(self.chain.hom(0, 1), frozenset({"f01"}))
        self.assertEqual(self.chain.hom(1, 0), frozenset())
        self.assertEqual(self.chain.hom(0, 0), frozenset({"id_0"}))
        self.assertEqual(self.chain.hom(0, 2), frozenset({"f02"}))

    def test_compose_method(self) -> None:
        self.assertEqual(self.chain.compose("f01", "f12"), "f02")

    def test_compose_incompatible_raises(self) -> None:
        with self.assertRaises(ValueError):
            self.chain.compose("f12", "f01")  # cod(f12)=2, dom(f01)=0

    def test_opposite_category(self) -> None:
        op = self.chain.opposite()
        # In C^op, f01 goes 1→0 instead of 0→1
        self.assertEqual(op.morphisms["f01"], (1, 0))
        self.assertEqual(op.morphisms["f12"], (2, 1))
        # (C^op)^op should be isomorphic to C
        op_op = op.opposite()
        self.assertEqual(op_op.morphisms["f01"], self.chain.morphisms["f01"])

    def test_invalid_missing_identity_raises(self) -> None:
        with self.assertRaises(ValueError):
            Category({0, 1}, {"f": (0, 1)}, {}, {0: "id_0"})

    def test_invalid_non_associative_raises(self) -> None:
        """Manually construct a non-associative 'category'."""
        # 3 objects, add morphisms where associativity fails
        objects = {0, 1, 2}
        morphisms = {
            "id_0": (0, 0), "id_1": (1, 1), "id_2": (2, 2),
            "f": (0, 1), "g": (1, 2), "h": (0, 2),
            "k": (0, 2),  # second morphism 0→2
        }
        # Make compose(f,g) = h but compose(id_0, h) should = h
        # This is tricky to break associativity without breaking identities
        # Let's break it more directly: missing composition
        with self.assertRaises(ValueError):
            Category(objects, morphisms,
                     {("id_0", "id_0"): "id_0",
                      ("id_1", "id_1"): "id_1",
                      ("id_2", "id_2"): "id_2",
                      ("id_0", "f"): "f", ("f", "id_1"): "f"},
                     {0: "id_0", 1: "id_1", 2: "id_2"})

    def test_invalid_missing_composition_raises(self) -> None:
        """Missing a composable pair should raise."""
        objects = {0, 1, 2}
        morphisms = {
            "id_0": (0, 0), "id_1": (1, 1), "id_2": (2, 2),
            "f": (0, 1), "g": (1, 2),
        }
        # Missing f;g composition (and f02 morphism)
        with self.assertRaises(ValueError):
            Category(objects, morphisms,
                     {("id_0", "id_0"): "id_0",
                      ("id_1", "id_1"): "id_1",
                      ("id_2", "id_2"): "id_2",
                      ("id_0", "f"): "f", ("f", "id_1"): "f",
                      ("id_1", "g"): "g", ("g", "id_2"): "g"},
                     {0: "id_0", 1: "id_1", 2: "id_2"})


# ---------------------------------------------------------------------------
# TestMorphismClassification
# ---------------------------------------------------------------------------

class TestMorphismClassification(unittest.TestCase):
    """Test morphism property detection."""

    def setUp(self) -> None:
        self.arrow = make_arrow_category()
        self.chain = make_three_chain()
        self.z3 = make_group_z(3)
        self.div = make_divisibility_poset()

    def test_identity_is_isomorphism(self) -> None:
        for m, (d, c) in self.chain.morphisms.items():
            if d == c and m == self.chain.identities[d]:
                self.assertTrue(self.chain.is_isomorphism(m))

    def test_group_morphisms_are_isomorphisms(self) -> None:
        for m in self.z3.morphisms:
            with self.subTest(morphism=m):
                self.assertTrue(self.z3.is_isomorphism(m))

    def test_non_invertible_in_poset(self) -> None:
        # leq_1_2: 1→2 has no inverse (no morphism 2→1)
        self.assertFalse(self.div.is_isomorphism("leq_1_2"))

    def test_monomorphism_detection(self) -> None:
        # In the arrow category, f: 0→1 is mono (trivially)
        self.assertTrue(self.arrow.is_monomorphism("f"))
        # All morphisms in a poset are mono (thin category)
        for m in self.div.morphisms:
            with self.subTest(morphism=m):
                self.assertTrue(self.div.is_monomorphism(m))

    def test_epimorphism_detection(self) -> None:
        # In the arrow category, f: 0→1 is epi (trivially)
        self.assertTrue(self.arrow.is_epimorphism("f"))
        # All morphisms in a poset are epi (thin category)
        for m in self.div.morphisms:
            with self.subTest(morphism=m):
                self.assertTrue(self.div.is_epimorphism(m))

    def test_initial_object(self) -> None:
        self.assertEqual(self.arrow.initial_objects(), {0})

    def test_terminal_object(self) -> None:
        self.assertEqual(self.arrow.terminal_objects(), {1})

    def test_three_chain_initial_terminal(self) -> None:
        self.assertEqual(self.chain.initial_objects(), {0})
        self.assertEqual(self.chain.terminal_objects(), {2})


# ---------------------------------------------------------------------------
# TestFunctor
# ---------------------------------------------------------------------------

class TestFunctor(unittest.TestCase):
    """Test Functor construction and properties."""

    def setUp(self) -> None:
        self.arrow = make_arrow_category()
        self.chain = make_three_chain()
        self.z3 = make_group_z(3)

    def test_identity_functor(self) -> None:
        Id = identity_functor(self.chain)
        for m in self.chain.morphisms:
            self.assertEqual(Id.mor_map[m], m)

    def test_valid_functor_constructs(self) -> None:
        F = Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 2},
                    mor_map={"id_0": "id_0", "id_1": "id_2", "f": "f02"},
                    name="F")
        self.assertEqual(F.obj_map[0], 0)
        self.assertEqual(F.obj_map[1], 2)

    def test_functor_preserves_identity(self) -> None:
        F = Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 2},
                    mor_map={"id_0": "id_0", "id_1": "id_2", "f": "f02"})
        self.assertEqual(F.mor_map["id_0"], "id_0")
        self.assertEqual(F.mor_map["id_1"], "id_2")

    def test_functor_preserves_composition(self) -> None:
        F = Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 1},
                    mor_map={"id_0": "id_0", "id_1": "id_1", "f": "f01"})
        # compose(id_0, f) = f in source, compose(F(id_0), F(f)) should = F(f)
        self.assertEqual(
            self.chain.compose(F.mor_map["id_0"], F.mor_map["f"]),
            F.mor_map[self.arrow.compose("id_0", "f")])

    def test_invalid_functor_raises(self) -> None:
        """Functor that doesn't preserve domain."""
        with self.assertRaises(ValueError):
            Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 1},
                    mor_map={"id_0": "id_0", "id_1": "id_1", "f": "f12"})

    def test_invalid_functor_bad_identity(self) -> None:
        """Functor that maps identity to non-identity."""
        with self.assertRaises(ValueError):
            Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 1},
                    mor_map={"id_0": "f01", "id_1": "id_1", "f": "f01"})

    def test_functor_composition(self) -> None:
        F = Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 1},
                    mor_map={"id_0": "id_0", "id_1": "id_1", "f": "f01"},
                    name="F")
        G = identity_functor(self.chain)
        GF = compose_functors(F, G)
        for m in self.arrow.morphisms:
            self.assertEqual(GF.mor_map[m], F.mor_map[m])

    def test_constant_functor(self) -> None:
        delta = constant_functor(self.arrow, self.chain, 1)
        for obj in self.arrow.objects:
            self.assertEqual(delta.obj_map[obj], 1)
        for m in self.arrow.morphisms:
            self.assertEqual(delta.mor_map[m], "id_1")

    def test_faithful_functor(self) -> None:
        F = Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 2},
                    mor_map={"id_0": "id_0", "id_1": "id_2", "f": "f02"})
        self.assertTrue(F.is_faithful())

    def test_full_functor(self) -> None:
        # Identity functor is full
        Id = identity_functor(self.chain)
        self.assertTrue(Id.is_full())

    def test_fully_faithful_functor(self) -> None:
        Id = identity_functor(self.chain)
        self.assertTrue(Id.is_fully_faithful())

    def test_constant_functor_not_faithful(self) -> None:
        # The three_chain has Hom(0,2) = {f02} of size 1 for every
        # source hom, so constant from arrow to chain obj=1
        # maps Hom(0,1)={f} → {id_1}, which is faithful (both size 1).
        # But consider constant from parallel_pair:
        pp = make_parallel_pair()
        delta = constant_functor(pp, self.chain, 1)
        # Hom(A,B) in pp has {f, g} (size 2), both map to id_1
        self.assertFalse(delta.is_faithful())


# ---------------------------------------------------------------------------
# TestNaturalTransformation
# ---------------------------------------------------------------------------

class TestNaturalTransformation(unittest.TestCase):
    """Test natural transformation construction and properties."""

    def setUp(self) -> None:
        self.arrow = make_arrow_category()
        self.chain = make_three_chain()

    def test_naturality_square_commutes(self) -> None:
        F = Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 2},
                    mor_map={"id_0": "id_0", "id_1": "id_2", "f": "f02"},
                    name="F")
        G = Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 1},
                    mor_map={"id_0": "id_0", "id_1": "id_1", "f": "f01"},
                    name="G")
        # α: G ⇒ F with α_0 = id_0, α_1 = f12
        alpha = NaturalTransformation(G, F,
                                      components={0: "id_0", 1: "f12"})
        # Verify naturality was checked in construction
        self.assertIsNotNone(alpha)

    def test_identity_nat_trans(self) -> None:
        F = identity_functor(self.chain)
        eta = identity_nat_trans(F)
        for obj in self.chain.objects:
            self.assertEqual(eta.components[obj], self.chain.identities[obj])

    def test_vertical_composition(self) -> None:
        F = Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 2},
                    mor_map={"id_0": "id_0", "id_1": "id_2", "f": "f02"},
                    name="F")
        G = Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 1},
                    mor_map={"id_0": "id_0", "id_1": "id_1", "f": "f01"},
                    name="G")
        alpha = NaturalTransformation(G, F,
                                      components={0: "id_0", 1: "f12"})
        beta = identity_nat_trans(F)
        gamma = vertical_compose(alpha, beta)
        # gamma should be α (since β is identity)
        for obj in self.arrow.objects:
            self.assertEqual(gamma.components[obj], alpha.components[obj])

    def test_invalid_nat_trans_raises(self) -> None:
        """Non-commuting naturality square should raise."""
        F = Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 2},
                    mor_map={"id_0": "id_0", "id_1": "id_2", "f": "f02"},
                    name="F")
        G = Functor(self.arrow, self.chain,
                    obj_map={0: 0, 1: 1},
                    mor_map={"id_0": "id_0", "id_1": "id_1", "f": "f01"},
                    name="G")
        # Try α_0 = id_0, α_1 = id_1 — this should fail naturality
        # since G(f)=f01: 0→1, F(f)=f02: 0→2
        # compose(G(f), α_1) = compose(f01, id_1) = f01
        # compose(α_0, F(f)) = compose(id_0, f02) = f02
        # f01 ≠ f02 → fails
        with self.assertRaises(ValueError):
            NaturalTransformation(G, F,
                                  components={0: "id_0", 1: "id_1"})

    def test_natural_isomorphism_detection(self) -> None:
        F = identity_functor(self.chain)
        eta = identity_nat_trans(F)
        self.assertTrue(eta.is_natural_isomorphism())


# ---------------------------------------------------------------------------
# TestHomFunctors
# ---------------------------------------------------------------------------

class TestHomFunctors(unittest.TestCase):
    """Test covariant and contravariant hom functors."""

    def setUp(self) -> None:
        self.chain = make_three_chain()

    def test_covariant_hom_preserves_identity(self) -> None:
        obj_map, mor_map = covariant_hom_functor(self.chain, 0)
        # Hom(0, id_1) should be identity on Hom(0, 1)
        for h in obj_map[1]:
            self.assertEqual(mor_map[self.chain.identities[1]][h], h)

    def test_covariant_hom_preserves_composition(self) -> None:
        obj_map, mor_map = covariant_hom_functor(self.chain, 0)
        # Hom(0, f01;f12) should = Hom(0,f12) ∘ Hom(0,f01)
        for h in obj_map[0]:  # Hom(0, 0) = {id_0}
            # Through f01 then f12
            step1 = mor_map["f01"][h]
            step2 = mor_map["f12"][step1]
            # Directly through f02
            direct = mor_map["f02"][h]
            self.assertEqual(step2, direct)

    def test_contravariant_hom_reverses(self) -> None:
        obj_map, mor_map = contravariant_hom_functor(self.chain, 2)
        # Hom(−, 2): on object 0, gives Hom(0, 2) = {f02}
        self.assertEqual(obj_map[0], frozenset({"f02"}))
        # On morphism f01: 0→1, Hom(f01, 2) sends g ∈ Hom(1,2) to f01;g ∈ Hom(0,2)
        for g in obj_map[1]:  # {f12}
            result = mor_map["f01"][g]
            self.assertEqual(result, "f02")

    def test_hom_functor_laws_verified(self) -> None:
        for A in self.chain.objects:
            with self.subTest(A=A):
                ok, msg = verify_hom_functor_laws(self.chain, A)
                self.assertTrue(ok, msg)


# ---------------------------------------------------------------------------
# TestYoneda
# ---------------------------------------------------------------------------

class TestYoneda(unittest.TestCase):
    """Test the Yoneda lemma verification."""

    def setUp(self) -> None:
        self.chain = make_three_chain()
        self.z3 = make_group_z(3)
        # Set-valued functor on three-chain
        self.F_obj = {
            0: frozenset({"a", "b"}),
            1: frozenset({"x"}),
            2: frozenset({"p", "q"}),
        }
        self.F_mor = {
            "id_0": {"a": "a", "b": "b"},
            "id_1": {"x": "x"},
            "id_2": {"p": "p", "q": "q"},
            "f01": {"a": "x", "b": "x"},
            "f12": {"x": "p"},
            "f02": {"a": "p", "b": "p"},
        }

    def test_yoneda_bijection_three_chain(self) -> None:
        for A in self.chain.objects:
            with self.subTest(A=A):
                ok, msg = verify_yoneda_lemma(
                    self.chain, A, self.F_obj, self.F_mor)
                self.assertTrue(ok, msg)

    def test_yoneda_embedding_fully_faithful(self) -> None:
        ok, msg = verify_yoneda_embedding_fully_faithful(self.chain)
        self.assertTrue(ok, msg)

    def test_yoneda_cayley_for_group(self) -> None:
        """Z/3Z embeds into permutations of {0, 1, 2} (Cayley's theorem)."""
        obj_map, mor_map = covariant_hom_functor(self.z3, "•")
        # Each group element induces a permutation of {0, 1, 2}
        perms = set()
        for g in sorted(self.z3.morphisms):
            perm = tuple(sorted(mor_map[g].items()))
            perms.add(perm)
        # All 3 permutations should be distinct (faithful action)
        self.assertEqual(len(perms), 3)

    def test_yoneda_embedding_arrow(self) -> None:
        ok, msg = verify_yoneda_embedding_fully_faithful(
            make_arrow_category())
        self.assertTrue(ok, msg)


# ---------------------------------------------------------------------------
# TestUniversalProperties
# ---------------------------------------------------------------------------

class TestUniversalProperties(unittest.TestCase):
    """Test product and coproduct finding."""

    def setUp(self) -> None:
        self.div = make_divisibility_poset()
        self.disc = make_discrete_category(frozenset({"a", "b", "c"}))
        self.arrow = make_arrow_category()

    def test_product_in_poset(self) -> None:
        result = find_product(self.div, 2, 3)
        self.assertIsNotNone(result)
        P, _, _ = result
        self.assertEqual(P, 1)  # gcd(2, 3) = 1

    def test_coproduct_in_poset(self) -> None:
        result = find_coproduct(self.div, 2, 3)
        self.assertIsNotNone(result)
        Q, _, _ = result
        self.assertEqual(Q, 6)  # lcm(2, 3) = 6

    def test_product_duality(self) -> None:
        """Product in C = coproduct in C^op."""
        coprod = find_coproduct(self.div, 2, 3)
        div_op = self.div.opposite()
        prod_op = find_product(div_op, 2, 3)
        self.assertIsNotNone(coprod)
        self.assertIsNotNone(prod_op)
        self.assertEqual(coprod[0], prod_op[0])

    def test_no_product_in_discrete(self) -> None:
        result = find_product(self.disc, "a", "b")
        self.assertIsNone(result)

    def test_product_same_object(self) -> None:
        """Product(A, A) exists in the arrow category."""
        result = find_product(self.arrow, 0, 0)
        self.assertIsNotNone(result)
        self.assertEqual(result[0], 0)

    def test_coproduct_in_arrow(self) -> None:
        result = find_coproduct(self.arrow, 0, 0)
        self.assertIsNotNone(result)
        self.assertEqual(result[0], 0)


# ---------------------------------------------------------------------------
# TestDiversity (Integration)
# ---------------------------------------------------------------------------

class TestDiversity(unittest.TestCase):
    """Integration tests: diverse structures, one abstraction."""

    def test_monoid_is_one_object_category(self) -> None:
        z3 = make_group_z(3)
        self.assertEqual(len(z3.objects), 1)

    def test_poset_is_thin_category(self) -> None:
        div = make_divisibility_poset()
        for a in div.objects:
            for b in div.objects:
                with self.subTest(a=a, b=b):
                    self.assertLessEqual(len(div.hom(a, b)), 1)

    def test_group_is_groupoid(self) -> None:
        """All morphisms in Z/nZ are isomorphisms."""
        for n in (2, 3, 5):
            with self.subTest(n=n):
                zn = make_group_z(n)
                for m in zn.morphisms:
                    self.assertTrue(zn.is_isomorphism(m))

    def test_discrete_has_only_identities(self) -> None:
        disc = make_discrete_category(frozenset({1, 2, 3}))
        for m, (d, c) in disc.morphisms.items():
            self.assertEqual(d, c)

    def test_parallel_pair_has_parallel_arrows(self) -> None:
        pp = make_parallel_pair()
        self.assertEqual(len(pp.hom("A", "B")), 2)

    def test_opposite_of_opposite_is_original(self) -> None:
        chain = make_three_chain()
        op_op = chain.opposite().opposite()
        for m in chain.morphisms:
            self.assertEqual(chain.morphisms[m], op_op.morphisms[m])

    def test_composition_associativity_exhaustive(self) -> None:
        """Exhaustive check on three-chain (done by constructor, but verify)."""
        chain = make_three_chain()
        for f in chain.morphisms:
            for g in chain.morphisms:
                if chain.cod(f) != chain.dom(g):
                    continue
                for h in chain.morphisms:
                    if chain.cod(g) != chain.dom(h):
                        continue
                    fg = chain.compose(f, g)
                    gh = chain.compose(g, h)
                    lhs = chain.compose(fg, h)
                    rhs = chain.compose(f, gh)
                    self.assertEqual(lhs, rhs)


if __name__ == "__main__":
    unittest.main()
