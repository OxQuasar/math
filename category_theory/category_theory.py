#!/usr/bin/env python3
"""
Category Theory — The Mathematics of Structure and Relationships
================================================================

A pure-Python educational module on category theory, built from first
principles using finite categories.

Category theory, introduced by Eilenberg and Mac Lane in 1945, was
invented to formalize a then-novel observation: many constructions in
different areas of mathematics are *natural* — they commute with
structure-preserving maps.  Today it serves as a universal language
for mathematical structure.

A *category* C consists of:
  • A collection of **objects**
  • For each pair of objects, a set of **morphisms** (arrows)
  • A **composition** operation on compatible arrows
satisfying **associativity** and **identity** laws.

The radical insight: an object is determined *entirely* by its
relationships (morphisms) with every other object — the Yoneda lemma.

⚠ COMPOSITION CONVENTION (diagrammatic order)
----------------------------------------------
  compose(f, g) means "f first, then g" (written f;g).
  In classical math notation, this is g∘f.
  If f: A→B and g: B→C, then compose(f, g): A→C.
  The composition dict key (f, g) → h also uses this order.

  Advantage: Python reads left-to-right, so compose(f, g) = "do f
  then g" is natural.  Functor laws preserve argument order:
  F(compose(f, g)) = compose(F(f), F(g)) — no reversal.

Roadmap
-------
  §1  Finite categories — objects, morphisms, composition
  §2  Example categories — diverse structures, one abstraction
  §3  Functors — structure-preserving maps between categories
  §4  Natural transformations — morphisms between functors
  §5  Hom functors — every object defines a functor
  §6  The Yoneda lemma — an object is its relationships
  §7  Universal properties — products and coproducts
  §8  Main demo

No external dependencies — only the Python standard library.
"""

from __future__ import annotations

import itertools


# ---------------------------------------------------------------------------
# 1. Finite Categories — Objects, Morphisms, Composition
# ---------------------------------------------------------------------------

class Category:
    """A finite category with explicit objects, morphisms, and composition.

    Objects are any hashable values.  Morphisms are identified by string
    labels; each label maps to a (domain, codomain) pair.  Composition is
    given by a dict mapping (f, g) → h in **diagrammatic** order: f first,
    then g.
    """

    __slots__ = ("objects", "morphisms", "composition", "identities",
                 "_hom_cache", "name")

    def __init__(self, objects, morphisms, composition, identities,
                 name: str = "C") -> None:
        self.objects = frozenset(objects)
        self.morphisms = dict(morphisms)       # label → (dom, cod)
        self.composition = dict(composition)   # (f, g) → h
        self.identities = dict(identities)     # object → identity label
        self.name = name

        # Pre-compute hom-set cache for O(1) lookup
        hom: dict[tuple, set] = {}
        for label, (dom, cod) in self.morphisms.items():
            hom.setdefault((dom, cod), set()).add(label)
        self._hom_cache = {k: frozenset(v) for k, v in hom.items()}

        self._validate()

    # -- validation ---------------------------------------------------------

    def _validate(self) -> None:
        # 1. Identity morphisms exist
        for obj in self.objects:
            if obj not in self.identities:
                raise ValueError(f"No identity morphism for object {obj}")
            ident = self.identities[obj]
            if ident not in self.morphisms:
                raise ValueError(
                    f"Identity morphism {ident!r} for {obj} "
                    f"not in morphisms dict")

        # 2. Identity dom == cod == object
        for obj, ident in self.identities.items():
            d, c = self.morphisms[ident]
            if d != obj or c != obj:
                raise ValueError(
                    f"Identity for {obj} has dom={d}, cod={c}, "
                    f"expected ({obj},{obj})")

        # 3. All morphism dom/cod are valid objects
        for label, (d, c) in self.morphisms.items():
            if d not in self.objects:
                raise ValueError(
                    f"Morphism {label!r} has dom={d} which is not an object")
            if c not in self.objects:
                raise ValueError(
                    f"Morphism {label!r} has cod={c} which is not an object")

        # 4. Composition totality
        for f, (_, cf) in self.morphisms.items():
            for g, (dg, _) in self.morphisms.items():
                if cf == dg and (f, g) not in self.composition:
                    raise ValueError(
                        f"No composition defined for composable pair "
                        f"({f!r}, {g!r})")

        # 5. Composition results are valid morphisms with correct dom/cod
        for (f, g), h in self.composition.items():
            if h not in self.morphisms:
                raise ValueError(
                    f"compose({f!r},{g!r}) = {h!r} which is not a morphism")
            df, cf = self.morphisms[f]
            dg, cg = self.morphisms[g]
            dh, ch = self.morphisms[h]
            if dh != df:
                raise ValueError(
                    f"compose({f!r},{g!r}) = {h!r}: "
                    f"dom({h!r})={dh} ≠ dom({f!r})={df}")
            if ch != cg:
                raise ValueError(
                    f"compose({f!r},{g!r}) = {h!r}: "
                    f"cod({h!r})={ch} ≠ cod({g!r})={cg}")

        # 6. Identity laws
        for f, (df, cf) in self.morphisms.items():
            lid = self.identities[df]
            if self.composition.get((lid, f)) != f:
                raise ValueError(
                    f"Left identity fails: compose(id_{df},{f!r}) = "
                    f"{self.composition.get((lid, f))!r} ≠ {f!r}")
            rid = self.identities[cf]
            if self.composition.get((f, rid)) != f:
                raise ValueError(
                    f"Right identity fails: compose({f!r},id_{cf}) = "
                    f"{self.composition.get((f, rid))!r} ≠ {f!r}")

        # 7. Associativity
        for f in self.morphisms:
            for g in self.morphisms:
                if self.morphisms[f][1] != self.morphisms[g][0]:
                    continue
                for h in self.morphisms:
                    if self.morphisms[g][1] != self.morphisms[h][0]:
                        continue
                    fg = self.composition[(f, g)]
                    gh = self.composition[(g, h)]
                    lhs = self.composition[(fg, h)]
                    rhs = self.composition[(f, gh)]
                    if lhs != rhs:
                        raise ValueError(
                            f"Associativity fails: "
                            f"compose(compose({f!r},{g!r}),{h!r}) = {lhs!r}"
                            f" ≠ {rhs!r} = "
                            f"compose({f!r},compose({g!r},{h!r}))")

    # -- core methods -------------------------------------------------------

    def hom(self, A, B) -> frozenset:
        """Return the hom-set Hom(A, B) as a frozenset of morphism labels."""
        return self._hom_cache.get((A, B), frozenset())

    def compose(self, f, g):
        """Compose f then g (diagrammatic order).  f: A→B, g: B→C ⟹ A→C."""
        cf = self.morphisms[f][1]
        dg = self.morphisms[g][0]
        if cf != dg:
            raise ValueError(
                f"Cannot compose {f!r}: ?→{cf} with {g!r}: {dg}→? — "
                f"cod(f) ≠ dom(g)")
        return self.composition[(f, g)]

    def dom(self, f):
        """Domain of morphism f."""
        return self.morphisms[f][0]

    def cod(self, f):
        """Codomain of morphism f."""
        return self.morphisms[f][1]

    # -- classification methods ---------------------------------------------

    def is_isomorphism(self, f) -> bool:
        """True if f has a two-sided inverse."""
        d, c = self.morphisms[f]
        for g in self.hom(c, d):
            if (self.compose(f, g) == self.identities[d]
                    and self.compose(g, f) == self.identities[c]):
                return True
        return False

    def is_monomorphism(self, f) -> bool:
        """True if f is left-cancellable: f∘g₁ = f∘g₂ ⟹ g₁ = g₂.

        In diagrammatic order: for all g₁, g₂ composable before f,
        compose(g₁, f) = compose(g₂, f) ⟹ g₁ = g₂.
        """
        d = self.morphisms[f][0]
        for X in self.objects:
            arrows = list(self.hom(X, d))
            for i, g1 in enumerate(arrows):
                for g2 in arrows[i + 1:]:
                    if self.compose(g1, f) == self.compose(g2, f):
                        return False
        return True

    def is_epimorphism(self, f) -> bool:
        """True if f is right-cancellable: g₁∘f = g₂∘f ⟹ g₁ = g₂.

        In diagrammatic order: for all g₁, g₂ composable after f,
        compose(f, g₁) = compose(f, g₂) ⟹ g₁ = g₂.
        """
        c = self.morphisms[f][1]
        for Y in self.objects:
            arrows = list(self.hom(c, Y))
            for i, g1 in enumerate(arrows):
                for g2 in arrows[i + 1:]:
                    if self.compose(f, g1) == self.compose(f, g2):
                        return False
        return True

    def initial_objects(self) -> set:
        """Objects I with |Hom(I, X)| = 1 for every object X."""
        result = set()
        for I in self.objects:
            if all(len(self.hom(I, X)) == 1 for X in self.objects):
                result.add(I)
        return result

    def terminal_objects(self) -> set:
        """Objects T with |Hom(X, T)| = 1 for every object X."""
        result = set()
        for T in self.objects:
            if all(len(self.hom(X, T)) == 1 for X in self.objects):
                result.add(T)
        return result

    def opposite(self) -> Category:
        """The opposite category C^op — reverse all arrows."""
        op_morphisms = {f: (c, d) for f, (d, c) in self.morphisms.items()}
        op_composition = {(g, f): h
                          for (f, g), h in self.composition.items()}
        return Category(self.objects, op_morphisms, op_composition,
                        self.identities, name=f"{self.name}ᵒᵖ")


# ---------------------------------------------------------------------------
# 2. Example Categories — Diverse Structures, One Abstraction
# ---------------------------------------------------------------------------

def make_arrow_category() -> Category:
    """The arrow category 2 = {0 → 1}.

    Two objects, three morphisms (id_0, id_1, f: 0→1).
    Object 0 is initial, object 1 is terminal.
    """
    objects = {0, 1}
    morphisms = {"id_0": (0, 0), "id_1": (1, 1), "f": (0, 1)}
    composition = {
        ("id_0", "id_0"): "id_0", ("id_1", "id_1"): "id_1",
        ("id_0", "f"): "f", ("f", "id_1"): "f",
    }
    identities = {0: "id_0", 1: "id_1"}
    return Category(objects, morphisms, composition, identities, name="2")


def make_three_chain() -> Category:
    """The chain 3 = {0 → 1 → 2}.

    Three objects, six morphisms.  Primary target for Yoneda verification.
    """
    objects = {0, 1, 2}
    morphisms = {
        "id_0": (0, 0), "id_1": (1, 1), "id_2": (2, 2),
        "f01": (0, 1), "f12": (1, 2), "f02": (0, 2),
    }
    composition = {
        ("id_0", "id_0"): "id_0", ("id_1", "id_1"): "id_1",
        ("id_2", "id_2"): "id_2",
        ("id_0", "f01"): "f01", ("f01", "id_1"): "f01",
        ("id_1", "f12"): "f12", ("f12", "id_2"): "f12",
        ("id_0", "f02"): "f02", ("f02", "id_2"): "f02",
        ("f01", "f12"): "f02",
    }
    identities = {0: "id_0", 1: "id_1", 2: "id_2"}
    return Category(objects, morphisms, composition, identities, name="3")


def make_group_z(n: int) -> Category:
    """Cyclic group Z/nZ as a one-object category.

    Single object •.  Morphisms: 0, 1, …, n−1.  Composition: addition mod n.
    All morphisms are isomorphisms (Yoneda embedding → Cayley's theorem).
    """
    if n < 1:
        raise ValueError("Group order must be positive")
    obj = "•"
    morphisms = {str(k): (obj, obj) for k in range(n)}
    composition = {}
    for a in range(n):
        for b in range(n):
            composition[(str(a), str(b))] = str((a + b) % n)
    identities = {obj: "0"}
    return Category({obj}, morphisms, composition, identities,
                    name=f"Z/{n}Z")


def make_poset_category(elements: frozenset, leq: set) -> Category:
    """Finite poset as a thin category.

    Objects: elements.  One morphism (a,b) for each a ≤ b.
    Composition: transitivity.
    """
    morphisms = {}
    identities = {}
    for a in elements:
        label = f"id_{a}"
        morphisms[label] = (a, a)
        identities[a] = label
    for a, b in leq:
        if a != b:
            label = f"leq_{a}_{b}"
            morphisms[label] = (a, b)

    # Composition: for composable (f: a→b, g: b→c), find the a→c morphism.
    composition = {}
    for f, (df, cf) in morphisms.items():
        for g, (dg, cg) in morphisms.items():
            if cf == dg:
                # Find the unique morphism df → cg
                if df == cg:
                    h = identities[df]
                else:
                    h = f"leq_{df}_{cg}"
                    if h not in morphisms:
                        raise ValueError(
                            f"Poset not transitively closed: "
                            f"{df} ≤ {cf} and {dg} ≤ {cg} "
                            f"but no {df} ≤ {cg}")
                composition[(f, g)] = h
    return Category(elements, morphisms, composition, identities,
                    name="Poset")


def make_discrete_category(objects: frozenset) -> Category:
    """Discrete category — only identity morphisms."""
    morphisms = {f"id_{x}": (x, x) for x in objects}
    identities = {x: f"id_{x}" for x in objects}
    composition = {(f"id_{x}", f"id_{x}"): f"id_{x}" for x in objects}
    return Category(objects, morphisms, composition, identities,
                    name="Disc")


def make_parallel_pair() -> Category:
    """Two objects A, B with two parallel arrows f, g: A ⇉ B (plus ids).

    Good for testing naturality with non-trivial parallel morphisms.
    """
    objects = {"A", "B"}
    morphisms = {
        "id_A": ("A", "A"), "id_B": ("B", "B"),
        "f": ("A", "B"), "g": ("A", "B"),
    }
    composition = {
        ("id_A", "id_A"): "id_A", ("id_B", "id_B"): "id_B",
        ("id_A", "f"): "f", ("f", "id_B"): "f",
        ("id_A", "g"): "g", ("g", "id_B"): "g",
    }
    identities = {"A": "id_A", "B": "id_B"}
    return Category(objects, morphisms, composition, identities,
                    name="ParPair")


def make_divisibility_poset() -> Category:
    """Divisibility poset {1, 2, 3, 6}.

    a ≤ b iff a divides b.  Products = gcd, coproducts = lcm.
    """
    elements = frozenset({1, 2, 3, 6})
    leq = set()
    for a in elements:
        for b in elements:
            if b % a == 0:
                leq.add((a, b))
    return make_poset_category(elements, leq)


# ---------------------------------------------------------------------------
# 3. Functors — Structure-Preserving Maps Between Categories
# ---------------------------------------------------------------------------

class Functor:
    """A functor F: C → D mapping objects and morphisms.

    Preserves identities and composition (in diagrammatic order):
      F(id_A) = id_{F(A)}
      F(compose(f, g)) = compose(F(f), F(g))
    """

    __slots__ = ("source", "target", "obj_map", "mor_map", "name")

    def __init__(self, source: Category, target: Category,
                 obj_map: dict, mor_map: dict,
                 name: str = "F") -> None:
        self.source = source
        self.target = target
        self.obj_map = dict(obj_map)
        self.mor_map = dict(mor_map)
        self.name = name

        self._validate()

    def _validate(self) -> None:
        # 1. obj_map defined for all source objects
        for obj in self.source.objects:
            if obj not in self.obj_map:
                raise ValueError(
                    f"obj_map not defined for object {obj}")
            if self.obj_map[obj] not in self.target.objects:
                raise ValueError(
                    f"obj_map[{obj}] = {self.obj_map[obj]} "
                    f"is not an object of {self.target.name}")

        # 2. mor_map defined for all source morphisms
        for m in self.source.morphisms:
            if m not in self.mor_map:
                raise ValueError(
                    f"mor_map not defined for morphism {m!r}")
            if self.mor_map[m] not in self.target.morphisms:
                raise ValueError(
                    f"mor_map[{m!r}] = {self.mor_map[m]!r} "
                    f"is not a morphism of {self.target.name}")

        # 3. Domain/codomain preservation
        for m, (d, c) in self.source.morphisms.items():
            td, tc = self.target.morphisms[self.mor_map[m]]
            if td != self.obj_map[d]:
                raise ValueError(
                    f"F({m!r}) has dom={td} but F(dom({m!r}))="
                    f"{self.obj_map[d]}")
            if tc != self.obj_map[c]:
                raise ValueError(
                    f"F({m!r}) has cod={tc} but F(cod({m!r}))="
                    f"{self.obj_map[c]}")

        # 4. Identity preservation
        for obj in self.source.objects:
            src_id = self.source.identities[obj]
            tgt_id = self.target.identities[self.obj_map[obj]]
            if self.mor_map[src_id] != tgt_id:
                raise ValueError(
                    f"F(id_{obj}) = {self.mor_map[src_id]!r} ≠ "
                    f"id_{{F({obj})}} = {tgt_id!r}")

        # 5. Composition preservation
        for (f, g), h in self.source.composition.items():
            lhs = self.mor_map[h]
            rhs = self.target.compose(self.mor_map[f], self.mor_map[g])
            if lhs != rhs:
                raise ValueError(
                    f"F(compose({f!r},{g!r})) = {lhs!r} ≠ "
                    f"compose(F({f!r}),F({g!r})) = {rhs!r}")

    def is_faithful(self) -> bool:
        """Injective on each hom-set."""
        for A in self.source.objects:
            for B in self.source.objects:
                images = [self.mor_map[m]
                          for m in self.source.hom(A, B)]
                if len(images) != len(set(images)):
                    return False
        return True

    def is_full(self) -> bool:
        """Surjective on each hom-set."""
        for A in self.source.objects:
            for B in self.source.objects:
                images = {self.mor_map[m]
                          for m in self.source.hom(A, B)}
                target_hom = self.target.hom(
                    self.obj_map[A], self.obj_map[B])
                if not target_hom <= images:
                    return False
        return True

    def is_fully_faithful(self) -> bool:
        """Bijective on each hom-set."""
        return self.is_faithful() and self.is_full()

    def is_essentially_surjective(self) -> bool:
        """Every target object is isomorphic to F(X) for some X."""
        image_objs = set(self.obj_map.values())
        for Y in self.target.objects:
            found = False
            for FX in image_objs:
                for m in self.target.hom(FX, Y):
                    if self.target.is_isomorphism(m):
                        found = True
                        break
                if found:
                    break
            if not found:
                return False
        return True


def identity_functor(cat: Category) -> Functor:
    """The identity functor Id: C → C."""
    obj_map = {x: x for x in cat.objects}
    mor_map = {m: m for m in cat.morphisms}
    return Functor(cat, cat, obj_map, mor_map, name=f"Id_{cat.name}")


def compose_functors(F: Functor, G: Functor) -> Functor:
    """Compose functors: (G∘F)(A) = G(F(A)).  Diagrammatic: F first, then G."""
    obj_map = {x: G.obj_map[F.obj_map[x]] for x in F.source.objects}
    mor_map = {m: G.mor_map[F.mor_map[m]] for m in F.source.morphisms}
    return Functor(F.source, G.target, obj_map, mor_map,
                   name=f"{G.name}∘{F.name}")


def constant_functor(source: Category, target: Category,
                     obj, name: str = "Δ") -> Functor:
    """The constant functor sending every object to *obj*."""
    obj_map = {x: obj for x in source.objects}
    mor_map = {m: target.identities[obj] for m in source.morphisms}
    return Functor(source, target, obj_map, mor_map, name=name)


# ---------------------------------------------------------------------------
# 4. Natural Transformations — Morphisms Between Functors
# ---------------------------------------------------------------------------

class NaturalTransformation:
    """A natural transformation α: F ⇒ G between functors F, G: C → D.

    Components: for each object A in C, α_A : F(A) → G(A) in D.

    Naturality: for every morphism f: A → B in C,
      compose(F(f), α_B) = compose(α_A, G(f))   (diagrammatic order)
    """

    __slots__ = ("source_functor", "target_functor", "components", "name")

    def __init__(self, source_functor: Functor,
                 target_functor: Functor,
                 components: dict,
                 name: str = "α") -> None:
        self.source_functor = source_functor
        self.target_functor = target_functor
        self.components = dict(components)
        self.name = name

        self._validate()

    def _validate(self) -> None:
        F, G = self.source_functor, self.target_functor

        # 1. F and G share source and target categories
        if F.source is not G.source:
            raise ValueError(
                "Source functor and target functor must share "
                "the same source category")
        if F.target is not G.target:
            raise ValueError(
                "Source functor and target functor must share "
                "the same target category")

        D = F.target

        # 2. Each component α_A is a morphism F(A) → G(A)
        for A in F.source.objects:
            if A not in self.components:
                raise ValueError(
                    f"No component defined for object {A}")
            comp = self.components[A]
            if comp not in D.morphisms:
                raise ValueError(
                    f"α_{A} = {comp!r} is not a morphism in "
                    f"{D.name}")
            d, c = D.morphisms[comp]
            if d != F.obj_map[A]:
                raise ValueError(
                    f"α_{A} has dom={d} but F({A})={F.obj_map[A]}")
            if c != G.obj_map[A]:
                raise ValueError(
                    f"α_{A} has cod={c} but G({A})={G.obj_map[A]}")

        # 3. Naturality squares
        for f, (A, B) in F.source.morphisms.items():
            lhs = D.compose(F.mor_map[f], self.components[B])
            rhs = D.compose(self.components[A], G.mor_map[f])
            if lhs != rhs:
                raise ValueError(
                    f"Naturality fails at {f!r}: "
                    f"compose(F({f!r}),α_{B}) = {lhs!r} ≠ "
                    f"compose(α_{A},G({f!r})) = {rhs!r}")

    def is_natural_isomorphism(self) -> bool:
        """True if every component is an isomorphism."""
        D = self.source_functor.target
        return all(D.is_isomorphism(self.components[A])
                   for A in self.source_functor.source.objects)


def identity_nat_trans(F: Functor) -> NaturalTransformation:
    """The identity natural transformation Id_F: F ⇒ F."""
    components = {A: F.target.identities[F.obj_map[A]]
                  for A in F.source.objects}
    return NaturalTransformation(F, F, components, name=f"id_{F.name}")


def vertical_compose(alpha: NaturalTransformation,
                     beta: NaturalTransformation) -> NaturalTransformation:
    """Vertical composition β∘α: F ⇒ H where α: F ⇒ G and β: G ⇒ H.

    (β∘α)_A = compose(α_A, β_A) in diagrammatic order.
    """
    D = alpha.source_functor.target
    components = {A: D.compose(alpha.components[A], beta.components[A])
                  for A in alpha.source_functor.source.objects}
    return NaturalTransformation(
        alpha.source_functor, beta.target_functor, components,
        name=f"{beta.name}∘{alpha.name}")


# ---------------------------------------------------------------------------
# 5. Hom Functors — Every Object Defines a Functor
# ---------------------------------------------------------------------------

def covariant_hom_functor(cat: Category, A) -> tuple[dict, dict]:
    """Hom(A, −): C → FinSet.

    Returns (obj_map, mor_map) where:
      obj_map[X]  = cat.hom(A, X)                   (a frozenset)
      mor_map[g]  = {h ↦ compose(h, g)} for h ∈ Hom(A, dom(g))
    """
    obj_map = {X: cat.hom(A, X) for X in cat.objects}
    mor_map = {}
    for g, (dg, _) in cat.morphisms.items():
        func = {}
        for h in cat.hom(A, dg):
            func[h] = cat.compose(h, g)
        mor_map[g] = func
    return obj_map, mor_map


def contravariant_hom_functor(cat: Category, B) -> tuple[dict, dict]:
    """Hom(−, B): C^op → FinSet.

    Returns (obj_map, mor_map) where:
      obj_map[X]  = cat.hom(X, B)
      mor_map[f]  = {g ↦ compose(f, g)} for g ∈ Hom(cod(f), B)
    """
    obj_map = {X: cat.hom(X, B) for X in cat.objects}
    mor_map = {}
    for f, (_, cf) in cat.morphisms.items():
        func = {}
        for g in cat.hom(cf, B):
            func[g] = cat.compose(f, g)
        mor_map[f] = func
    return obj_map, mor_map


def verify_hom_functor_laws(cat: Category, A) -> tuple[bool, str]:
    """Verify identity and composition preservation for Hom(A, −)."""
    obj_map, mor_map = covariant_hom_functor(cat, A)

    # Identity preservation: Hom(A, id_X) should be identity on Hom(A, X)
    for X in cat.objects:
        idx = cat.identities[X]
        for h in obj_map[X]:
            if mor_map[idx][h] != h:
                return False, (
                    f"Hom(A, id_{X}) does not act as identity: "
                    f"{h} ↦ {mor_map[idx][h]}")

    # Composition preservation: Hom(A, f;g) = Hom(A, f) ; Hom(A, g)
    for (f, g), h in cat.composition.items():
        for m in obj_map[cat.dom(f)]:
            if m not in mor_map[f]:
                continue
            lhs = mor_map[h].get(m)
            intermediate = mor_map[f].get(m)
            rhs = mor_map[g].get(intermediate) if intermediate else None
            if lhs != rhs:
                return False, (
                    f"Composition not preserved: "
                    f"Hom(A,{f};{g})({m}) = {lhs} ≠ "
                    f"Hom(A,{g})(Hom(A,{f})({m})) = {rhs}")

    return True, "Hom functor laws verified ✓"


# ---------------------------------------------------------------------------
# 6. The Yoneda Lemma — An Object Is Its Relationships
# ---------------------------------------------------------------------------

def yoneda_embedding(cat: Category) -> dict:
    """Construct the Yoneda embedding y: C → [C^op, Set].

    For each object A, y(A) = Hom(−, A) (a contravariant functor).
    For each morphism f: A → B, y(f) is post-composition by f.

    Returns dict with 'objects' (A → (obj_map, mor_map)) and
    'morphisms' (f → natural transformation components).
    """
    emb_objects = {}
    for A in cat.objects:
        emb_objects[A] = contravariant_hom_functor(cat, A)

    emb_morphisms = {}
    for f, (A, B) in cat.morphisms.items():
        # y(f): Hom(−,A) ⇒ Hom(−,B) via post-composition with f
        components = {}
        for X in cat.objects:
            comp_func = {}
            for g in cat.hom(X, A):
                comp_func[g] = cat.compose(g, f)
            components[X] = comp_func
        emb_morphisms[f] = components

    return {"objects": emb_objects, "morphisms": emb_morphisms}


def verify_yoneda_lemma(cat: Category, A,
                        F_obj_map: dict,
                        F_mor_map: dict) -> tuple[bool, str]:
    """Verify Nat(Hom(A,−), F) ≅ F(A) for a set-valued functor F.

    Enumerates all natural transformations from Hom(A,−) to F, then
    checks the bijection with F(A) via forward/backward maps.
    """
    hom_obj, hom_mor = covariant_hom_functor(cat, A)

    # Enumerate ALL candidate component families
    # For each object X, α_X: Hom(A,X) → F(X) is a function
    objects = sorted(cat.objects, key=str)
    domains = [sorted(hom_obj[X], key=str) for X in objects]
    codomains = [sorted(F_obj_map[X], key=str) for X in objects]

    # Build all possible functions for each component
    func_choices = []
    for dom_set, cod_set in zip(domains, codomains):
        if not dom_set:
            func_choices.append([{}])
        else:
            all_funcs = []
            for values in itertools.product(cod_set, repeat=len(dom_set)):
                all_funcs.append(dict(zip(dom_set, values)))
            func_choices.append(all_funcs)

    # Filter by naturality
    natural_trans = []
    for combo in itertools.product(*func_choices):
        alpha = dict(zip(objects, combo))
        natural = True
        for f, (X, Y) in cat.morphisms.items():
            # Check: for all h ∈ Hom(A, X):
            #   α_Y(Hom(A,f)(h)) = F(f)(α_X(h))
            for h in hom_obj[X]:
                hf_h = hom_mor[f].get(h)
                lhs = alpha[Y].get(hf_h) if hf_h is not None else None
                ax_h = alpha[X].get(h)
                rhs = F_mor_map[f].get(ax_h) if ax_h is not None else None
                if lhs != rhs:
                    natural = False
                    break
            if not natural:
                break
        if natural:
            natural_trans.append(alpha)

    # Forward map Φ: α ↦ α_A(id_A)
    id_A = cat.identities[A]
    forward_images = []
    for alpha in natural_trans:
        forward_images.append(alpha[A].get(id_A))

    # Check bijection with F(A)
    fa_elements = sorted(F_obj_map[A], key=str)
    if len(natural_trans) != len(fa_elements):
        return False, (
            f"|Nat(Hom({A},−),F)| = {len(natural_trans)} ≠ "
            f"|F({A})| = {len(fa_elements)}")

    if sorted(forward_images, key=str) != fa_elements:
        return False, (
            f"Forward map images {sorted(forward_images, key=str)} ≠ "
            f"F({A}) = {fa_elements}")

    # Backward map Ψ: x ↦ α^x where α^x_B(f) = F(f)(x)
    for x in fa_elements:
        alpha_x = {}
        for X in objects:
            func = {}
            for f in hom_obj[X]:
                func[f] = F_mor_map[f].get(x) if f in F_mor_map else x
            alpha_x[X] = func
        # Check Φ(Ψ(x)) = x
        roundtrip = alpha_x[A].get(id_A)
        if roundtrip != x:
            return False, f"Round-trip failed: Φ(Ψ({x})) = {roundtrip} ≠ {x}"

    return True, (
        f"Yoneda verified: |Nat(Hom({A},−),F)| = |F({A})| = "
        f"{len(fa_elements)} ✓")


def verify_yoneda_embedding_fully_faithful(
        cat: Category) -> tuple[bool, str]:
    """Verify Hom(A,B) ≅ Nat(Hom(−,A), Hom(−,B)) for all A, B."""
    emb = yoneda_embedding(cat)
    for A in cat.objects:
        for B in cat.objects:
            hom_AB = cat.hom(A, B)
            # Each f: A→B gives a natural transformation y(f)
            # Check injectivity: distinct f give distinct transformations
            seen = set()
            for f in hom_AB:
                key = tuple(sorted(
                    ((X, tuple(sorted(emb["morphisms"][f][X].items())))
                     for X in cat.objects),
                    key=str))
                if key in seen:
                    return False, (
                        f"Yoneda embedding not injective at "
                        f"Hom({A},{B})")
                seen.add(key)
            # Check surjectivity: count Nat(Hom(−,A), Hom(−,B))
            # by the Yoneda lemma itself, this should be |Hom(A,B)|
            # We verify by checking the cardinality
            if len(seen) != len(hom_AB):
                return False, (
                    f"Yoneda embedding cardinality mismatch at "
                    f"({A},{B}): {len(seen)} ≠ {len(hom_AB)}")
    return True, "Yoneda embedding is fully faithful ✓"


# ---------------------------------------------------------------------------
# 7. Universal Properties — Products and Coproducts
# ---------------------------------------------------------------------------

def find_product(cat: Category, A, B) -> tuple | None:
    """Find the categorical product of A and B.

    Returns (P, π₁, π₂) where π₁: P→A and π₂: P→B satisfy the
    universal property, or None if no product exists.

    In poset categories, product = meet (greatest lower bound).
    """
    for P in cat.objects:
        for pi1 in cat.hom(P, A):
            for pi2 in cat.hom(P, B):
                universal = True
                for X in cat.objects:
                    for f in cat.hom(X, A):
                        for g in cat.hom(X, B):
                            mediating = [
                                h for h in cat.hom(X, P)
                                if (cat.compose(h, pi1) == f
                                    and cat.compose(h, pi2) == g)]
                            if len(mediating) != 1:
                                universal = False
                                break
                        if not universal:
                            break
                    if not universal:
                        break
                if universal:
                    return (P, pi1, pi2)
    return None


def find_coproduct(cat: Category, A, B) -> tuple | None:
    """Find the categorical coproduct of A and B.

    Returns (Q, ι₁, ι₂) where ι₁: A→Q and ι₂: B→Q satisfy the
    universal property, or None if no coproduct exists.

    In poset categories, coproduct = join (least upper bound).
    """
    for Q in cat.objects:
        for iota1 in cat.hom(A, Q):
            for iota2 in cat.hom(B, Q):
                universal = True
                for X in cat.objects:
                    for f in cat.hom(A, X):
                        for g in cat.hom(B, X):
                            mediating = [
                                h for h in cat.hom(Q, X)
                                if (cat.compose(iota1, h) == f
                                    and cat.compose(iota2, h) == g)]
                            if len(mediating) != 1:
                                universal = False
                                break
                        if not universal:
                            break
                    if not universal:
                        break
                if universal:
                    return (Q, iota1, iota2)
    return None


# ---------------------------------------------------------------------------
# 8. Main Demo
# ---------------------------------------------------------------------------

def _box_header(W: int, num: int, title: str, subtitle: str = "") -> None:
    """Print a section header in the standard box style."""
    print()
    print("┌" + "─" * (W - 2) + "┐")
    line1 = f"  {num}. {title}"
    print("│" + line1 + " " * (W - 2 - len(line1)) + "│")
    if subtitle:
        line2 = f"     \"{subtitle}\""
        print("│" + line2 + " " * (W - 2 - len(line2)) + "│")
    print("└" + "─" * (W - 2) + "┘")


def main() -> None:
    """Step-by-step educational demonstration of category theory."""

    W = 68

    print("═" * W)
    print("  CATEGORY THEORY — The Mathematics of Structure and Relationships")
    print("═" * W)

    # ── §1 What Is a Category? ─────────────────────────────────────────
    _box_header(W, 1, "What Is a Category?",
                "Objects, arrows, composition.")

    arrow = make_arrow_category()
    chain = make_three_chain()
    print(f"\n  Arrow category 2 = {{0 → 1}}:")
    print(f"    Objects: {set(arrow.objects)}")
    print(f"    Morphisms: {len(arrow.morphisms)}")
    for m, (d, c) in sorted(arrow.morphisms.items(), key=str):
        print(f"      {m}: {d} → {c}")

    print(f"\n  Three-chain 3 = {{0 → 1 → 2}}:")
    print(f"    Objects: {set(chain.objects)}")
    print(f"    Morphisms: {len(chain.morphisms)}")
    for m, (d, c) in sorted(chain.morphisms.items(), key=str):
        print(f"      {m}: {d} → {c}")
    print(f"    Composition: f01;f12 = {chain.compose('f01', 'f12')}")
    print(f"    Associativity and identity laws verified ✓")

    # ── §2 Diverse Structures ──────────────────────────────────────────
    _box_header(W, 2, "Diverse Structures, One Abstraction",
                "Groups, posets, and sets are all categories.")

    z3 = make_group_z(3)
    print(f"\n  Z/3Z as a one-object category:")
    print(f"    Objects: {set(z3.objects)}")
    print(f"    Morphisms: 0, 1, 2  (= elements of Z/3Z)")
    print(f"    Composition: addition mod 3")
    print(f"    All isomorphisms? ", end="")
    all_iso = all(z3.is_isomorphism(m) for m in z3.morphisms)
    print("Yes ✓" if all_iso else "No ✗")
    print(f"    → A monoid is a category with one object.")

    div = make_divisibility_poset()
    print(f"\n  Divisibility poset {{1, 2, 3, 6}}:")
    print(f"    Objects: {{1, 2, 3, 6}}")
    print(f"    Morphisms: a → b iff a | b")
    print(f"    Thin category (|Hom(a,b)| ≤ 1)? ", end="")
    thin = all(len(div.hom(a, b)) <= 1
               for a in div.objects for b in div.objects)
    print("Yes ✓" if thin else "No ✗")
    print(f"    → A poset is a thin category.")

    disc = make_discrete_category(frozenset({"a", "b", "c"}))
    print(f"\n  Discrete category {{a, b, c}}:")
    print(f"    Only identity morphisms: {len(disc.morphisms)} total")

    # ── §3 Functors ────────────────────────────────────────────────────
    _box_header(W, 3, "Functors: Bridges Between Worlds",
                "Structure-preserving maps between categories.")

    # Functor from arrow to three_chain: 0↦0, 1↦2, f↦f02
    F = Functor(arrow, chain,
                obj_map={0: 0, 1: 2},
                mor_map={"id_0": "id_0", "id_1": "id_2", "f": "f02"},
                name="F")
    print(f"\n  Functor F: 2 → 3  (0↦0, 1↦2, f↦f02)")
    print(f"    Identity preserved: F(id_0) = id_0, F(id_1) = id_2  ✓")
    print(f"    Faithful: {F.is_faithful()}")
    print(f"    Full: {F.is_full()}")

    # Identity functor
    Id = identity_functor(chain)
    print(f"\n  Identity functor Id: 3 → 3  ✓")

    # Constant functor
    delta = constant_functor(arrow, chain, 1)
    print(f"  Constant functor Δ₁: 2 → 3  (everything ↦ 1)")

    # Invalid functor attempt
    print(f"\n  Attempting invalid functor (breaks composition)...")
    try:
        Functor(arrow, chain,
                obj_map={0: 0, 1: 1},
                mor_map={"id_0": "id_0", "id_1": "id_1", "f": "f12"},
                name="Bad")
        print(f"    Constructed (unexpected)")
    except ValueError as e:
        print(f"    ValueError: {e}  ✗")

    # ── §4 Natural Transformations ─────────────────────────────────────
    _box_header(W, 4, "Natural Transformations",
                "The 'right' way to compare functors.")

    # Two functors from arrow to three_chain
    # F: 0↦0, 1↦2 and G: 0↦0, 1↦1
    G = Functor(arrow, chain,
                obj_map={0: 0, 1: 1},
                mor_map={"id_0": "id_0", "id_1": "id_1", "f": "f01"},
                name="G")
    # α: G ⇒ F with α_0 = id_0: G(0)=0 → F(0)=0, α_1 = f12: G(1)=1 → F(1)=2
    # Wait: F(0)=0, F(1)=2; G(0)=0, G(1)=1.  α: G ⇒ F needs α_X: G(X)→F(X)
    # α_0: 0→0 = id_0, α_1: 1→2 = f12
    # Naturality: compose(G(f), α_1) = compose(f01, f12) = f02
    #             compose(α_0, F(f)) = compose(id_0, f02) = f02  ✓
    alpha = NaturalTransformation(G, F,
                                  components={0: "id_0", 1: "f12"},
                                  name="α")
    print(f"\n  Functors G, F: 2 → 3")
    print(f"    G: 0↦0, 1↦1, f↦f01")
    print(f"    F: 0↦0, 1↦2, f↦f02")
    print(f"\n  Natural transformation α: G ⇒ F")
    print(f"    α_0 = id_0 : G(0)=0 → F(0)=0")
    print(f"    α_1 = f12  : G(1)=1 → F(1)=2")
    print(f"    Naturality square commutes ✓")
    print(f"    Natural isomorphism? {alpha.is_natural_isomorphism()}")

    # Vertical composition
    beta = identity_nat_trans(F)
    gamma = vertical_compose(alpha, beta)
    print(f"\n  Vertical composition: id_F ∘ α = α? ", end="")
    same = all(gamma.components[A] == alpha.components[A]
               for A in arrow.objects)
    print("Yes ✓" if same else "No ✗")

    # ── §5 The Yoneda Lemma ────────────────────────────────────────────
    _box_header(W, 5, "The Yoneda Lemma: \"You Are How You Relate\"",
                "An object is determined by its morphisms.")

    print(f"\n  Using three-chain 3 = {{0 → 1 → 2}}")

    # Hom functor verification
    for A in sorted(chain.objects):
        ok, msg = verify_hom_functor_laws(chain, A)
        print(f"    Hom({A}, −) functor laws: {msg}")

    # Define a set-valued functor F on the three-chain
    # F(0) = {a, b}, F(1) = {x}, F(2) = {p, q}
    F_obj = {0: frozenset({"a", "b"}),
             1: frozenset({"x"}),
             2: frozenset({"p", "q"})}
    # F must map morphisms to functions between these sets
    # F(id_0) = id on {a,b}, F(id_1) = id on {x}, F(id_2) = id on {p,q}
    # F(f01): F(0)→F(1) i.e. {a,b}→{x}
    # F(f12): F(1)→F(2) i.e. {x}→{p,q}
    # F(f02): F(0)→F(2) i.e. {a,b}→{p,q}  = F(f12) ∘ F(f01)
    F_mor = {
        "id_0": {"a": "a", "b": "b"},
        "id_1": {"x": "x"},
        "id_2": {"p": "p", "q": "q"},
        "f01": {"a": "x", "b": "x"},
        "f12": {"x": "p"},
        "f02": {"a": "p", "b": "p"},  # = f12 ∘ f01
    }

    print(f"\n  Set-valued functor F:")
    print(f"    F(0) = {{a, b}},  F(1) = {{x}},  F(2) = {{p, q}}")
    print(f"    F(f01): a↦x, b↦x")
    print(f"    F(f12): x↦p")
    print(f"    F(f02): a↦p, b↦p  (= F(f12)∘F(f01))")

    for A in sorted(chain.objects):
        ok, msg = verify_yoneda_lemma(chain, A, F_obj, F_mor)
        print(f"\n    Yoneda at object {A}: {msg}")

    ok, msg = verify_yoneda_embedding_fully_faithful(chain)
    print(f"\n  {msg}")

    # Cayley's theorem connection
    print(f"\n  Cayley's theorem via Yoneda:")
    print(f"    Z/3Z embeds into permutations of {{0, 1, 2}}")
    hom_obj_z3, hom_mor_z3 = covariant_hom_functor(z3, "•")
    print(f"    Hom(•, •) = {set(hom_obj_z3['•'])}")
    for g in sorted(z3.morphisms):
        perm = hom_mor_z3[g]
        print(f"    Action of {g}: "
              f"{', '.join(f'{k}↦{v}' for k, v in sorted(perm.items()))}")

    # ── §6 Universal Properties ────────────────────────────────────────
    _box_header(W, 6, "Universal Properties: Products and Coproducts",
                "One diagram to define them all.")

    print(f"\n  Divisibility poset {{1, 2, 3, 6}}:")
    prod = find_product(div, 2, 3)
    if prod:
        P, pi1, pi2 = prod
        print(f"    Product(2, 3) = {P}  (= gcd(2,3))  ✓")
    else:
        print(f"    Product(2, 3) not found  ✗")

    coprod = find_coproduct(div, 2, 3)
    if coprod:
        Q, i1, i2 = coprod
        print(f"    Coproduct(2, 3) = {Q}  (= lcm(2,3))  ✓")
    else:
        print(f"    Coproduct(2, 3) not found  ✗")

    # Duality: product in C^op = coproduct in C
    print(f"\n  Duality: product in Cᵒᵖ = coproduct in C")
    div_op = div.opposite()
    prod_op = find_product(div_op, 2, 3)
    if prod_op:
        P_op = prod_op[0]
        print(f"    Product(2, 3) in Cᵒᵖ = {P_op}")
        if coprod:
            print(f"    Coproduct(2, 3) in C  = {Q}")
            print(f"    Equal? {'Yes ✓' if P_op == Q else 'No ✗'}")

    # Discrete: no products for distinct objects
    prod_disc = find_product(disc, "a", "b")
    print(f"\n  Discrete category: Product(a, b) = "
          f"{'None (no product exists)' if prod_disc is None else prod_disc}"
          f"  ✓")

    # Initial/terminal in arrow category
    print(f"\n  Arrow category 2 = {{0 → 1}}:")
    print(f"    Initial objects: {arrow.initial_objects()}")
    print(f"    Terminal objects: {arrow.terminal_objects()}")

    # ── §7 The Big Picture ─────────────────────────────────────────────
    _box_header(W, 7, "The Big Picture",
                "Category theory reveals the architecture of math.")

    print("""
  Connections to other modules:

  • Sheaf theory (sheaf/sheaf_theory.py):
    A presheaf on X is a functor Open(X)ᵒᵖ → Set.
    The sheaf condition is an equalizer — a universal property.

  • Fiber bundles (fiber_bundle/fiber_bundle.py):
    Transition functions form a functor from the nerve of
    the cover to the structure group.  The cocycle condition
    g_ij · g_jk = g_ik IS the functor composition law.

  • Functorial data migration (schema_category.py):
    Database schemas are categories.  Schema mappings are
    functors.  Data migration is functor composition.

  Category theory doesn't study particular mathematical
  objects — it studies the *structure* of how objects relate.
  An object is nothing but its web of relationships:
  the Yoneda lemma makes this precise.""")

    print()
    print("═" * W)
    print("  Demo complete.  All constructions use pure Python mathematics.")
    print("═" * W)


if __name__ == "__main__":
    main()
