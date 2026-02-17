# Category Theory Module — Execution Plan
## Synthesized from Theory + Implementation Research
**Timestamp:** 2026-02-17 22:05:32

---

## Overview

Build 5 files in `/home/skipper/code/mathtest/category_theory/`:

| File | Purpose | Target Lines |
|------|---------|-------------|
| `category_theory.py` | Pure theory: finite categories, functors, natural transformations, Yoneda | ~700-750 |
| `schema_category.py` | Applied: database schemas as categories, functorial data migration | ~450-500 |
| `test_category_theory.py` | Tests for pure theory module | ~350-400 |
| `test_schema_category.py` | Tests for applied module | ~200-250 |
| `CATEGORY_THEORY.md` | Mathematical exposition covering both theory and application | ~400-500 |

**Constraints:** Pure stdlib only. `from __future__ import annotations`. Follow conventions of `sheaf_theory.py` and `fiber_bundle.py` exactly.

---

## File 1: `category_theory.py`

### Module Docstring
Rich docstring explaining: what a category is (objects + morphisms + composition satisfying associativity and identity laws), historical origin (Eilenberg & Mac Lane, 1945 — invented categories to formalize natural transformations), philosophical core ("an object is determined by its relationships"). Narrative arc: Categories → Functors → Natural Transformations → Yoneda Lemma.

### ⚠ COMPOSITION CONVENTION (document prominently in docstring)
```
compose(f, g) means "f first, then g" (diagrammatic order, written f;g).
In classical math notation, this is g∘f.
If f: A→B and g: B→C, then compose(f, g): A→C.
The composition dict key (f, g) → h also uses diagrammatic order.
```
This is self-consistent and has these advantages:
- Python reads left-to-right — `compose(f, g)` = "do f then g" is natural
- Functor law preserves argument order: `F.mor_map[compose(f,g)] == compose(F.mor_map[f], F.mor_map[g])`
- Naturality squares read left-to-right: `compose(F(f), α_B) == compose(α_A, G(f))`
- No reversal needed anywhere — reduces bugs

### Section 1: Finite Categories — Objects, Morphisms, Composition

```python
class Category:
    __slots__ = ("objects", "morphisms", "composition", "identities", "_hom_cache", "name")
```

**Constructor stores:**
- `objects: frozenset` — the objects
- `morphisms: dict` — label → (dom, cod)
- `composition: dict` — (f_label, g_label) → h_label (diagrammatic order)
- `identities: dict` — object → identity morphism label
- `_hom_cache: dict` — (A, B) → frozenset of morphism labels (pre-computed in __init__ for O(1) lookup)
- `name: str`

**Validation in `__init__` (dependency-ordered, fail-fast with descriptive messages):**
1. Identity morphisms exist in morphisms dict
2. Identity morphisms have dom == cod == the object
3. All morphism dom/cod are valid objects
4. Composition defined for ALL composable pairs (totality): enumerate all (f, g) where cod(f)==dom(g), check key exists
5. Composition results are valid morphisms with correct dom/cod: compose(f:A→B, g:B→C) must yield dom=A, cod=C
6. Identity laws: compose(id_A, f) == f and compose(f, id_B) == f for all f: A→B
7. Associativity: compose(compose(f,g),h) == compose(f,compose(g,h)) for all composable triples

**Error message format** (include specific offending data):
```python
raise ValueError(f"Associativity fails: compose(compose({f},{g}),{h}) = {lhs} ≠ {rhs} = compose({f},compose({g},{h}))")
```

**Methods:**
- `hom(A, B) -> frozenset` — O(1) lookup via `_hom_cache`
- `compose(f, g)` — lookup in composition dict; raise ValueError if cod(f) ≠ dom(g)
- `is_isomorphism(f) -> bool` — scan Hom(cod, dom) for two-sided inverse
- `is_monomorphism(f) -> bool` — f∘g₁ = f∘g₂ ⟹ g₁ = g₂ (left-cancellable)
- `is_epimorphism(f) -> bool` — g₁∘f = g₂∘f ⟹ g₁ = g₂ (right-cancellable)
- `initial_objects() -> set` — objects I with |Hom(I, X)| = 1 for all X
- `terminal_objects() -> set` — objects T with |Hom(X, T)| = 1 for all X
- `opposite() -> Category` — reverse all arrows: swap dom/cod in morphisms, swap (f,g)→(g,f) in composition; share object labels, morphism labels stay the same (interpretation changes)

### Section 2: Example Categories — Diverse Structures, One Abstraction

**5 essential factory functions:**

```python
def make_arrow_category() -> Category:
    """The arrow category 2 = {0 → 1}. Two objects, three morphisms (id_0, id_1, f: 0→1).
    Simplest non-trivial category. Object 0 is initial, object 1 is terminal."""

def make_three_chain() -> Category:
    """The chain 3 = {0 → 1 → 2}. Three objects, six morphisms.
    Morphisms: id_0, id_1, id_2, f01: 0→1, f12: 1→2, f02: 0→2 (= f01;f12).
    Primary target for Yoneda verification."""

def make_group_z(n: int) -> Category:
    """Cyclic group Z/nZ as a one-object category.
    Single object •. Morphisms: 0, 1, ..., n-1. Composition: addition mod n.
    All morphisms are isomorphisms. Yoneda embedding → Cayley's theorem."""

def make_poset_category(elements: frozenset, leq: set) -> Category:
    """Finite poset as a thin category.
    Objects: elements. One morphism (a,b) for each a ≤ b. Composition: transitivity.
    Products = meets, coproducts = joins.
    
    Pre-built example for demo: divisibility poset {1,2,3,6} with leq = divisibility."""

def make_discrete_category(objects: frozenset) -> Category:
    """Only identity morphisms. No non-trivial arrows.
    Good negative example (no products for distinct objects)."""
```

**Optional/secondary (include if space permits):**
```python
def make_parallel_pair() -> Category:
    """Two objects A, B with two parallel arrows f, g: A ⇉ B (plus identities).
    4 objects of morphisms total. Good for testing naturality."""

def make_monoid_category(elements, operation, identity) -> Category:
    """Generic finite monoid as one-object category. 
    (make_group_z uses this internally)."""
```

### Section 3: Functors — Structure-Preserving Maps Between Categories

```python
class Functor:
    __slots__ = ("source", "target", "obj_map", "mor_map", "name")
```

**Constructor stores:**
- `source: Category`, `target: Category`
- `obj_map: dict` — C-object → D-object
- `mor_map: dict` — C-morphism-label → D-morphism-label
- `name: str`

**Validation in `__init__` (fail-fast):**
1. obj_map defined for all source objects
2. mor_map defined for all source morphisms
3. Domain/codomain preservation: F(f:A→B) must be F(A)→F(B) in target
4. Identity preservation: F(id_A) = id_{F(A)}
5. Composition preservation: F(compose(f,g)) = compose(F(f), F(g)) — note: same argument order on both sides due to diagrammatic convention

**Methods:**
- `is_faithful() -> bool` — injective on each hom-set
- `is_full() -> bool` — surjective on each hom-set
- `is_fully_faithful() -> bool` — bijective on each hom-set
- `is_essentially_surjective() -> bool` — every target object isomorphic to F(X) for some X

**Functor factory functions:**
```python
def identity_functor(cat: Category) -> Functor
def compose_functors(F: Functor, G: Functor) -> Functor  # G∘F: on objects (G∘F)(A)=G(F(A))
def constant_functor(source: Category, target: Category, obj) -> Functor
```
Note: `inclusion_functor` is optional — drop if space is tight.

### Section 4: Natural Transformations — Morphisms Between Functors

```python
class NaturalTransformation:
    __slots__ = ("source_functor", "target_functor", "components", "name")
```

**Constructor stores:**
- `source_functor: Functor` (F), `target_functor: Functor` (G) — must share source and target categories
- `components: dict` — C-object → D-morphism-label (α_A : F(A) → G(A))
- `name: str`

**Validation in `__init__`:**
1. F and G share same source and target categories
2. Each component α_A is a morphism F(A) → G(A) in target category
3. Naturality: for ALL morphisms f: A→B in source, `compose(F(f), α_B) == compose(α_A, G(f))` (diagrammatic order)

**Methods:**
- `is_natural_isomorphism() -> bool` — every component is an isomorphism

**Natural transformation factory functions:**
```python
def identity_nat_trans(F: Functor) -> NaturalTransformation
def vertical_compose(alpha, beta) -> NaturalTransformation  # β∘α : F ⇒ H
```
Note: `horizontal_compose` is dropped (complex, rarely used in demo, saves ~40 lines).

### Section 5: Hom Functors — Every Object Defines a Functor

Set-valued functors are represented as `(obj_map: dict, mor_map: dict)` tuples, NOT as `Functor` objects (because the target is Set, not a finite Category):
- `obj_map: dict` — C-object → frozenset (the hom-set)
- `mor_map: dict` — C-morphism-label → dict (function as explicit mapping)

```python
def covariant_hom_functor(cat: Category, A) -> tuple[dict, dict]:
    """Hom(A, −): C → FinSet.
    obj_map[X] = cat.hom(A, X)
    mor_map[g] = {h: cat.compose(h, g) for h in cat.hom(A, dom(g))}  # post-composition"""

def contravariant_hom_functor(cat: Category, B) -> tuple[dict, dict]:
    """Hom(−, B): C^op → FinSet.
    obj_map[X] = cat.hom(X, B)
    mor_map[f] = {g: cat.compose(f, g) for g in cat.hom(cod(f), B)}  # pre-composition"""

def verify_hom_functor_laws(cat: Category, A) -> tuple[bool, str]:
    """Verify identity and composition preservation for Hom(A, −)."""
```

### Section 6: The Yoneda Lemma — An Object Is Its Relationships

```python
def yoneda_embedding(cat: Category) -> dict:
    """Construct y: C → [C^op, Set]. Returns dict with 'objects' and 'morphisms' data."""

def verify_yoneda_lemma(cat, A, F_obj_map, F_mor_map) -> tuple[bool, str]:
    """Verify Nat(Hom(A,−), F) ≅ F(A).
    
    Algorithm:
    1. FORWARD MAP Φ: For each natural transformation α: Hom(A,−) ⇒ F,
       extract Φ(α) = α_A(id_A) ∈ F(A).
    2. BACKWARD MAP Ψ: For each x ∈ F(A), construct α^x where
       α^x_B(f) = F_mor_map[f][x] for each f: A→B.
    3. Verify Ψ(x) is natural for all x.
    4. Verify Φ(Ψ(x)) = x for all x.
    5. Verify Ψ(Φ(α)) = α for all natural α.
    6. Check |Nat| = |F(A)|.
    
    Enumeration: For each object X, candidate α_X maps Hom(A,X) → F(X).
    Search space: ∏_X |F(X)|^|Hom(A,X)| — tractable for ≤5 objects.
    Key insight: naturality forces α to be determined by α_A(id_A) alone.
    """

def verify_yoneda_embedding_fully_faithful(cat: Category) -> tuple[bool, str]:
    """Verify Hom(A,B) → Nat(Hom(−,A), Hom(−,B)) is bijective for all A, B."""
```

### Section 7: Universal Properties — Products and Coproducts

```python
def find_product(cat: Category, A, B) -> tuple | None:
    """Brute-force search: enumerate all (P, π₁, π₂) candidates.
    For each candidate, check universal property against ALL (X, f:X→A, g:X→B):
    exactly one h: X→P with compose(h, π₁) = f and compose(h, π₂) = g.
    Returns (P, π₁, π₂) or None.
    
    In poset categories, this finds the meet (greatest lower bound)."""

def find_coproduct(cat: Category, A, B) -> tuple | None:
    """Dual: search for (Q, ι₁: A→Q, ι₂: B→Q) with universal property.
    In poset categories, this finds the join (least upper bound)."""
```

### Section 8: Duality — Every Theorem Has a Twin

No standalone `demonstrate_duality()` function — show duality inline in `main()` by finding products in C^op and showing they match coproducts in C.

### Section 9: Main Demo

```python
def main():
    W = 68
```

**7 sections following exact box-drawing style of sheaf_theory.py:**

```
════════════════════════════════════════════════════════════════════════
  CATEGORY THEORY — The Mathematics of Structure and Relationships
════════════════════════════════════════════════════════════════════════

┌──────────────────────────────────────────────────────────────────┐
│  1. What Is a Category?                                          │
│     "Objects, arrows, composition."                              │
└──────────────────────────────────────────────────────────────────┘
```
- Build `make_arrow_category()` and `make_three_chain()`.
- Print objects, morphisms, composition table.
- Verify associativity and identity. ✓

```
┌──────────────────────────────────────────────────────────────────┐
│  2. Diverse Structures, One Abstraction                          │
│     "Groups, posets, and sets are all categories."               │
└──────────────────────────────────────────────────────────────────┘
```
- Build `make_group_z(3)` — Z/3Z as one-object category. Show all morphisms are isomorphisms.
- Build `make_poset_category` with divisibility {1,2,3,6}. Show thin category (|Hom(A,B)| ≤ 1).
- State: "A monoid is a category with one object. A poset is a category where hom-sets have ≤ 1 element."

```
┌──────────────────────────────────────────────────────────────────┐
│  3. Functors: Bridges Between Worlds                             │
│     "Structure-preserving maps between categories."              │
└──────────────────────────────────────────────────────────────────┘
```
- Build a valid functor (e.g., from arrow category to three_chain, or Z/2Z → Z/4Z via n↦2n).
- Verify functor laws: identity ✓, composition ✓.
- Attempt to build an INVALID functor (doesn't preserve composition) — show ValueError. ✗

```
┌──────────────────────────────────────────────────────────────────┐
│  4. Natural Transformations                                      │
│     "The 'right' way to compare functors."                       │
└──────────────────────────────────────────────────────────────────┘
```
- Define two functors F, G from a small category to another.
- Define α: F ⇒ G. Verify all naturality squares. ✓
- Show vertical composition.

```
┌──────────────────────────────────────────────────────────────────┐
│  5. The Yoneda Lemma: "You Are How You Relate"                   │
│     "An object is determined by its morphisms."                  │
└──────────────────────────────────────────────────────────────────┘
```
- On three_chain: construct hom-functors Hom(A,−) for each object.
- Define a set-valued functor F. Verify Yoneda bijection Nat(Hom(A,−), F) ≅ F(A). ✓
- Verify Yoneda embedding is fully faithful. ✓
- Connect to Cayley's theorem: Z/3Z embeds into permutations of 3 elements.

```
┌──────────────────────────────────────────────────────────────────┐
│  6. Universal Properties: Products and Coproducts                │
│     "One diagram to define them all."                            │
└──────────────────────────────────────────────────────────────────┘
```
- Divisibility poset {1,2,3,6}: Product(2,3) = gcd = 1, Coproduct(2,3) = lcm = 6.
- Build C^op, show product in C^op = coproduct in C (duality). ✓

```
┌──────────────────────────────────────────────────────────────────┐
│  7. The Big Picture                                              │
│     "Category theory reveals the architecture of mathematics."   │
└──────────────────────────────────────────────────────────────────┘
```
- Connect to sheaf module: presheaves are functors C^op → Set.
- Connect to fiber bundle module: cocycle condition is a functor law.
- Mention applied module: schema_category.py.

End with `if __name__ == "__main__": main()`

---

## File 2: `schema_category.py`

### Module Docstring
Core insight: "A database schema IS a category. A database instance IS a functor. A schema mapping IS a functor between categories. Data migration follows automatically."

Import: `from category_theory import Category, Functor, NaturalTransformation`

### Section 1: Database Schemas as Categories

```python
class Schema:
    __slots__ = ("tables", "foreign_keys", "path_equations", "_paths", "_composition", "_identities", "name")
```

**Constructor:**
- `tables: frozenset` — objects
- `foreign_keys: dict` — fk_name → (source_table, target_table)
- `path_equations: list` — [(path1, path2), ...] where paths are lists of fk_names
- Generate all composite paths via BFS, quotient by path equations using rewrite-rule reduction
- Safety bound: if morphism count exceeds 1000, raise ValueError ("may not produce a finite category")

**Path generation algorithm:**
1. Initialize morphisms: identity per table + each foreign key as length-1 path
2. BFS: for each composable pair (m1, m2) where cod(m1)==dom(m2), compute composite path
3. Reduce via path equations (oriented as rewrite rules: longer LHS → shorter RHS)
4. If reduced form is new, add and enqueue
5. Stop when no new morphisms generated

**Methods:**
- `to_category() -> Category` — convert to generic Category for interop

### Section 2: Database Instances — Set-Valued Functors

```python
class Instance:
    __slots__ = ("schema", "data", "fk_maps", "name")
```

- `data: dict` — table_name → frozenset of row identifiers
- `fk_maps: dict` — fk_name → dict mapping row → row
- Standalone validation (like Presheaf, NOT wrapping Functor):
  - Every fk_maps key covers all rows of source table
  - Every fk_maps value points to valid row of target table
  - Path equations respected: composed FK maps agree
- `verify_functor_laws() -> tuple[bool, list[str]]`

### Section 3: Schema Mappings — Functors Between Schemas

```python
class SchemaMapping:
    __slots__ = ("source", "target", "table_map", "fk_map", "name")
```

- `table_map: dict` — source_table → target_table
- `fk_map: dict` — source_fk → path in target (list of fk names)
- Standalone validation:
  - table_map covers all source tables
  - fk_map covers all source FKs
  - Domain/codomain preservation
  - Identity preservation (empty path maps to empty path)
  - Composition preservation
  - Path equations preserved

### Section 4: Functorial Data Migration — The Pullback ΔF

```python
def migrate_data(mapping: SchemaMapping, instance: Instance) -> Instance:
    """ΔF(I) = I ∘ F.
    For each table T in source: ΔF(I)(T) = I(F(T))
    For each fk in source: ΔF(I)(fk) = I(F(fk)) — compose the FK path functions
    
    KEY: You write zero migration code. The functor gives it for free, provably correct."""

def compose_mappings(F: SchemaMapping, G: SchemaMapping) -> SchemaMapping:
    """G ∘ F. KEY: Δ(G∘F) = ΔF ∘ ΔG (contravariant!)."""

def verify_migration_composition(F, G, instance) -> tuple[bool, str]:
    """Verify Δ(G∘F)(I) = ΔF(ΔG(I))."""
```

### Section 5: Example Schemas

```python
def make_employee_dept_schema() -> Schema:
    """Employee --works_in--> Department"""

def make_person_group_schema() -> Schema:
    """Person --belongs_to--> Group"""

def make_company_schema() -> Schema:
    """Richer: Employee --works_in--> Department --managed_by--> Employee
    Path equation: works_in;managed_by;works_in = works_in
    Results in 6 morphisms (finite via length-reducing rewrite rule)."""

def make_sample_instance() -> Instance:
    """Concrete data:
    Departments: {eng, sales, hr}
    Employees: {alice, bob, carol, dave}
    works_in: alice→eng, bob→eng, carol→sales, dave→hr"""

def make_valid_mapping() -> SchemaMapping:
    """Employee↦Person, Department↦Group, works_in↦belongs_to"""
```

### Section 6: Record Transformations — Natural Transformations Between Instances

```python
class RecordTransformation:
    __slots__ = ("source_instance", "target_instance", "components", "name")
```
Lightweight class: components is dict of table → row-mapping dict. Validate naturality: transform rows then follow FK = follow FK then transform rows. (~20-30 lines)

### Section 7: Main Demo

W = 68, 7 sections:

```
════════════════════════════════════════════════════════════════════════
  FUNCTORIAL DATA MIGRATION — Categories in the Database
════════════════════════════════════════════════════════════════════════

§1: Schemas as Categories — Build Employee/Dept, show category structure.
§2: Instances as Functors — Sample data, verify referential integrity = functor laws. ✓
§3: Schema Mapping — Declare mapping, verify functor laws. ✓
§4: The Magic: Automatic Migration — Run migrate_data(), show result, verify constraints. ✓
     "You wrote zero lines of migration code."
§5: What Goes Wrong — Non-functorial mapping → ValueError. Show data corruption if bypassed. ✗
§6: Composition — Chain two mappings. Δ(G∘F)(I) = ΔF(ΔG(I)). ✓
§7: The Lesson — Category theory guarantees migration correctness.
```

End with `if __name__ == "__main__": main()`

---

## File 3: `test_category_theory.py`

```python
#!/usr/bin/env python3
"""Unit tests for the category theory module."""
import unittest
```

**8 test classes, `setUp` per class using module factories, `self.subTest` for iterations:**

### TestCategory (~50 lines)
- `test_arrow_category_constructs` — no error
- `test_three_chain_constructs` — no error
- `test_group_z3_constructs` — no error
- `test_poset_constructs` — divisibility poset
- `test_discrete_constructs` — {a, b, c}
- `test_invalid_missing_identity_raises` — ValueError
- `test_invalid_non_associative_raises` — ValueError
- `test_invalid_missing_composition_raises` — ValueError
- `test_hom_set_correct` — hom(A,B) returns exactly right morphisms
- `test_opposite_category` — C^op valid; (C^op)^op isomorphic to C

### TestMorphismClassification (~40 lines)
- `test_identity_is_isomorphism`
- `test_group_morphisms_are_isomorphisms` — all in Z/3Z
- `test_non_invertible_in_poset`
- `test_monomorphism_detection`
- `test_epimorphism_detection`
- `test_initial_object` — 0 in arrow category
- `test_terminal_object` — 1 in arrow category

### TestFunctor (~60 lines)
- `test_identity_functor`
- `test_valid_functor_constructs`
- `test_functor_preserves_identity`
- `test_functor_preserves_composition`
- `test_invalid_functor_raises` — composition not preserved → ValueError
- `test_invalid_functor_bad_identity` — identity not preserved → ValueError
- `test_functor_composition` — (G∘F)(f) = G(F(f))
- `test_constant_functor`
- `test_faithful_functor`
- `test_full_functor`
- `test_fully_faithful_functor`

### TestNaturalTransformation (~40 lines)
- `test_naturality_square_commutes`
- `test_identity_nat_trans`
- `test_vertical_composition`
- `test_invalid_nat_trans_raises` — non-commuting square → ValueError
- `test_natural_isomorphism_detection`

### TestHomFunctors (~30 lines)
- `test_covariant_hom_preserves_identity`
- `test_covariant_hom_preserves_composition`
- `test_contravariant_hom_reverses`
- `test_hom_functor_laws_verified`

### TestYoneda (~40 lines)
- `test_yoneda_bijection_three_chain` — Nat(Hom(A,−), F) ≅ F(A)
- `test_yoneda_embedding_fully_faithful`
- `test_yoneda_cayley_for_group` — Z/3Z → permutations

### TestUniversalProperties (~40 lines)
- `test_product_in_poset` — Product(2,3) = 1 (gcd) in divisibility poset
- `test_coproduct_in_poset` — Coproduct(2,3) = 6 (lcm)
- `test_product_duality` — product in C = coproduct in C^op
- `test_no_product_in_discrete` — returns None

### TestDiversity (Integration, ~30 lines)
- `test_monoid_is_one_object_category` — Z/3Z has 1 object
- `test_poset_is_thin_category` — |Hom(A,B)| ≤ 1
- `test_group_is_groupoid` — all morphisms invertible
- `test_discrete_has_only_identities`

---

## File 4: `test_schema_category.py`

```python
#!/usr/bin/env python3
"""Unit tests for the schema category (applied) module."""
import unittest
```

**6 test classes:**

### TestSchema (~30 lines)
- `test_employee_dept_constructs`
- `test_schema_has_identity_morphisms`
- `test_schema_composition_defined`
- `test_path_equations_enforced`

### TestInstance (~30 lines)
- `test_valid_instance_constructs`
- `test_foreign_keys_map_correctly`
- `test_invalid_instance_detects_dangling`
- `test_instance_respects_path_equations`

### TestSchemaMapping (~30 lines)
- `test_valid_mapping_constructs`
- `test_mapping_preserves_identity`
- `test_mapping_preserves_composition`
- `test_invalid_mapping_raises`

### TestDataMigration (~40 lines)
- `test_pullback_produces_valid_instance`
- `test_identity_migration_is_noop`
- `test_migration_preserves_row_counts`
- `test_migration_preserves_fk_structure`
- `test_composed_migration_equals_two_step`

### TestBrokenMigration (~30 lines)
- `test_non_functor_raises_on_construction`
- `test_dangling_foreign_keys_explanation`

### TestRecordTransformation (~20 lines)
- `test_naturality_condition`
- `test_invalid_transformation_raises`

---

## File 5: `CATEGORY_THEORY.md`

Follow structure of `SHEAF_THEORY.md` and `FIBER_BUNDLE.md` exactly.

```markdown
# Category Theory — The Mathematics of Structure and Relationships

> *Quote from Mac Lane about inventing categories to study natural transformations.*

This document explains the mathematics behind
[`category_theory.py`](category_theory.py) and its applied companion
[`schema_category.py`](schema_category.py).

---

## Table of Contents

0. The Big Idea in 30 Seconds
1. Categories — Objects and Arrows
2. The Category Axioms — Why Composition Matters
3. Examples That Already Surround You (Sets, Groups, Posets, Monoids)
4. Morphism Types — Mono, Epi, Iso
5. Functors — Structure-Preserving Maps
6. Natural Transformations — The Heart of the Theory
7. The Yoneda Lemma — You Are How You Relate
8. Universal Properties — Products and Coproducts
9. Duality — Every Theorem Has a Twin
10. Applied Example: Database Schema Migration
11. Connection to Sheaf Theory
12. Connection to Fiber Bundles
13. The Big Picture
14. Appendix: Notation and Symbols
```

**Key content for each section:**

- **§0:** "What if mathematics studied not objects themselves, but the relationships between them?" 30-second accessible summary.
- **§1-2:** Categories defined with text diagrams: `A ──f──→ B ──g──→ C` and the two axioms.
- **§3:** Table of examples (Set, Grp, Poset, Monoid, Group) — reference code factories.
- **§4:** Mono, epi, iso classification with examples.
- **§5:** Functors with the two preservation laws; examples; faithful/full/fully faithful.
- **§6:** Naturality square diagram; motivating example (double dual); functor categories.
- **§7:** Yoneda statement, bijection procedure, philosophical import ("you are how you relate"), Cayley's theorem connection.
- **§8:** Products/coproducts with universal property diagrams; table showing products across categories.
- **§9:** Opposite category; product ↔ coproduct duality; "every theorem has a twin."
- **§10:** Functorial data migration walkthrough with the Employee/Department → Person/Group example. Positive case, negative case, why functors guarantee correctness.
- **§11:** "A presheaf on X is a functor Open(X)^op → Set. The Presheaf class in sheaf_theory.py is exactly this. The sheaf condition is an equalizer — a universal property."
- **§12:** "Transition functions form a functor from the nerve of the cover to the structure group. The cocycle condition g_ij · g_jk = g_ik is the functor composition law."
- **§13:** Why category theory matters — unification, abstraction, structural reasoning.
- **§14:** Notation table with Unicode symbols.

---

## Execution Order

1. Write `category_theory/category_theory.py` — all sections
2. Write `category_theory/schema_category.py` — all sections
3. Write `category_theory/test_category_theory.py` — all test classes
4. Write `category_theory/test_schema_category.py` — all test classes
5. Write `category_theory/CATEGORY_THEORY.md`
6. Run `cd /home/skipper/code/mathtest/category_theory && python -m pytest test_category_theory.py -v`
7. Run `cd /home/skipper/code/mathtest/category_theory && python -m pytest test_schema_category.py -v`
8. Run `cd /home/skipper/code/mathtest/category_theory && python category_theory.py`
9. Run `cd /home/skipper/code/mathtest/category_theory && python schema_category.py`
10. Fix any test failures, iterate until all tests pass and demos run clean.

---

## Key Design Decisions Summary

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Composition | Diagrammatic: `compose(f,g)` = f then g | L→R reading; functor law preserves order |
| Morphism labels | Strings | Human-readable for demos |
| `__slots__` | On all classes | Matches existing codebase |
| Validation | Fail-fast in `__init__`, ValueError | Matches TopologicalSpace, TransitionData |
| Hom functor target | `(dict, dict)` tuples | Avoids constructing FinSet category |
| Instance/SchemaMapping | Standalone, not wrapping Functor | Target is Set, not finite Category |
| Import direction | `schema_category` → `category_theory` only | No circular deps |
| Box drawing | W=68, identical to sheaf/fiber modules | Consistency |
| `make_finset` | Dropped | Too large, not needed |
| `horizontal_compose` | Dropped | Complex, saves space |
| Yoneda target | three_chain (3 objects, 6 morphisms) | Small enough for exhaustive enumeration |
| Product demo | Divisibility poset {1,2,3,6} | Products=gcd, coproducts=lcm — concrete |
| Sample data | alice/bob/carol/dave, eng/sales/hr | Readable, memorable |
