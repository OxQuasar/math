# Implementation Patterns Research Report
## Category Theory Module — Applied Architecture and Design Guidance

**Date:** 2026-02-17  
**Scope:** Concrete implementation patterns for `category_theory.py` and `schema_category.py`  
**Method:** Systematic analysis of existing codebase patterns in `sheaf_theory.py`, `sensor_sheaf.py`, `fiber_bundle.py`, `sync_bundle.py`, `rsa_crypto.py`, and all test files.

---

## Table of Contents

1. [Data Structure Choices for `Category`](#1-data-structure-choices-for-category)
2. [Validation Strategy](#2-validation-strategy)
3. [The `schema_category.py` ↔ `category_theory.py` Interface](#3-the-schema_categorypy--category_theorypy-interface)
4. [Test Architecture](#4-test-architecture)
5. [The `main()` Demo Pattern](#5-the-main-demo-pattern)
6. [Functorial Data Migration — Concrete Example Design](#6-functorial-data-migration--concrete-example-design)
7. [Line Count Feasibility](#7-line-count-feasibility)
8. [Summary of Recommendations](#8-summary-of-recommendations)

---

## 1. Data Structure Choices for `Category`

### Question
The plan uses `morphisms: dict` (label → (dom, cod)) and `composition: dict` ((f, g) → h). How should we handle composition totality? What's the right internal representation for efficient operations?

### Analysis of Existing Patterns

**`sheaf_theory.py` — `TopologicalSpace`:**
- Uses `frozenset` for `points` and `open_sets` — immutable collections.
- Validates exhaustively in `__init__`: checks **every pair** for union/intersection closure (lines 88-103).
- All open sets are enumerated up front; no lazy computation.
- Lookup is O(1) via frozenset membership (`S in self.open_sets`).
- `__slots__` used on all classes.

**`fiber_bundle.py` — `TransitionData`:**
- Uses `dict[int, callable]` for transition functions.
- Validates in `__init__`: ensures defined on all overlap points, checks bijection on fiber for each point (lines 150-163).
- Computes inverse transitions eagerly in `__init__` (lines 166-171).
- Stores derived data (g_10) at construction time rather than computing lazily.

**`fiber_bundle.py` — `FiberBundle`:**
- Computes `total_space` as a `frozenset` eagerly in `__init__` (line 284).
- All verification methods iterate the full structure.

### Recommendation: Eager Computation, Exhaustive Validation

**Internal representation for `Category`:**

```python
class Category:
    __slots__ = ("objects", "morphisms", "composition", "identities", 
                 "_hom_cache", "name")
    
    def __init__(self, objects, morphisms, composition, identities, name="C"):
        # Store inputs
        self.objects = frozenset(objects)
        self.morphisms = dict(morphisms)      # label → (dom, cod)
        self.composition = dict(composition)  # (f, g) → h
        self.identities = dict(identities)    # object → identity label
        self.name = name
        
        # Pre-compute hom-set cache: (A, B) → frozenset of labels
        self._hom_cache = {}
        for label, (dom, cod) in self.morphisms.items():
            key = (dom, cod)
            if key not in self._hom_cache:
                self._hom_cache[key] = set()
            self._hom_cache[key].add(label)
        # Freeze the sets
        self._hom_cache = {k: frozenset(v) for k, v in self._hom_cache.items()}
        
        # Run all validations (raise ValueError)
        self._validate()
```

**Why this structure:**
1. **`_hom_cache`** makes `hom(A, B)` O(1) lookup instead of O(|morphisms|) scan. This is critical because `hom()` is called repeatedly in `is_monomorphism`, `is_epimorphism`, `initial_objects`, `terminal_objects`, `find_product`, Yoneda, etc.
2. **Composition must be total** for all composable pairs. The constructor should check this exhaustively: for every (f, g) where cod(f) == dom(g), require (f, g) to be in the composition dict. This is the pattern from TopologicalSpace checking every pair for union/intersection.
3. **The composition dict key is `(f_label, g_label)`** where f: A→B and g: B→C, result: A→C. This is diagrammatic (left-to-right) order, matching the `compose(f, g)` method signature.
4. **`__slots__`** on all classes (every existing class uses them).

**Composition totality check strategy:**
- Enumerate all composable pairs by iterating morphisms × morphisms and checking cod(f) == dom(g).
- For small categories (the use case), this is O(|morphisms|²) which is fine — the existing code does O(|open_sets|²) in TopologicalSpace and O(|open_sets|³) in the presheaf functor laws check.

**Key design factor — `opposite()` method:**
```python
def opposite(self) -> Category:
    # Reverse all arrows: (dom, cod) becomes (cod, dom)
    op_morphisms = {f: (cod, dom) for f, (dom, cod) in self.morphisms.items()}
    # Reverse composition: if compose(f,g)=h in C, then compose(g,f)=h in C^op
    op_composition = {(g, f): h for (f, g), h in self.composition.items()}
    return Category(self.objects, op_morphisms, op_composition, 
                    self.identities, name=f"{self.name}ᵒᵖ")
```
This is straightforward because the representation stores explicit labels; reversing is just swapping dom/cod and composition order.

**Key design factor — `is_isomorphism(f)`:**
```python
def is_isomorphism(self, f) -> bool:
    dom, cod = self.morphisms[f]
    for g in self.hom(cod, dom):
        if self.compose(f, g) == self.identities[dom] and \
           self.compose(g, f) == self.identities[cod]:
            return True
    return False
```
This requires scanning Hom(cod, dom), which the `_hom_cache` makes efficient.

---

## 2. Validation Strategy

### Question
What order should validations run? Should it be exhaustive or fail-fast? What error messages work for educational purposes?

### Analysis of Existing Patterns

**`sheaf_theory.py` — `TopologicalSpace.__init__`:**
- Validates in strict logical dependency order:
  1. Empty set ∈ τ (line 80)
  2. Full set ∈ τ (line 84)
  3. Closed under union — **checks every pair** (lines 88-93)
  4. Closed under intersection — **checks every pair** (lines 96-103)
- **Fail-fast within each check** (raises on first violation).
- **Exhaustive across categories** — all four checks run (but each stops on first failure).
- Error messages include specific offending data: `f"{set(a)} ∪ {set(b)} = {set(a | b)} is not open"`.

**`fiber_bundle.py` — `TransitionData.__init__`:**
- Order: defined on all points → bijection check → compute inverses.
- Error messages specify the point and the images: `f"g_01 at point {p} is not a bijection on the fiber: maps {list(fiber)} to {images}"`.

**`fiber_bundle.py` — `FiberBundle.verify_local_triviality`:**
- Returns `tuple[bool, str]` — not raising, just reporting.
- Checks domain, range (bijection), then transition function consistency.

### Recommendation: Dependency-Ordered, Fail-Fast, Specific Messages

**Validation order for `Category.__init__`:**

```
1. Objects non-empty check (optional — can have empty category)
2. Identity morphisms exist in morphisms dict
3. Identity morphisms have correct dom == cod
4. All morphism dom/cod are valid objects
5. Composition defined for ALL composable pairs (totality)
6. Composition results are valid morphisms
7. Composition results have correct dom/cod: compose(f:A→B, g:B→C) must have dom=A, cod=C
8. Identity laws: compose(id_A, f) == f == compose(f, id_B) for all f: A→B
9. Associativity: for all composable triples (f,g,h), compose(compose(f,g),h) == compose(f,compose(g,h))
```

**Rationale for ordering:**
- Steps 2-4 are prerequisites: you can't check composition if identities/morphisms aren't well-formed.
- Step 5 (totality) must precede steps 6-9: you can't look up compose(f,g) if it might not exist.
- Step 8 (identity law) before step 9 (associativity): identity is simpler and often catches errors first.
- Step 9 last: it's the most expensive (O(|morphisms|³)) and least likely to fail if everything else passes.

**Error message format (following existing conventions):**

```python
raise ValueError(
    f"Identity law fails: compose(id_{A}, {f}) = "
    f"{self.composition[(self.identities[A], f)]} ≠ {f}"
)

raise ValueError(
    f"Composition not defined for composable pair: "
    f"{f}: {dom_f}→{cod_f} and {g}: {dom_g}→{cod_g}"
)

raise ValueError(
    f"Associativity fails: compose(compose({f},{g}),{h}) = "
    f"{lhs} ≠ {rhs} = compose({f},compose({g},{h}))"
)
```

**For Functor validation:**

```
1. obj_map covers all source objects
2. mor_map covers all source morphisms
3. Domain/codomain preservation: if f: A→B then F(f): F(A)→F(B)
4. Identity preservation: F(id_A) = id_{F(A)}
5. Composition preservation: F(compose(f,g)) = compose(F(f),F(g))
```

**For NaturalTransformation validation:**

```
1. Source and target functors share the same source and target categories
2. Component α_A exists and is a morphism F(A)→G(A) for each object A
3. Naturality squares commute: compose(F(f), α_B) = compose(α_A, G(f))
```

### Exhaustive vs. Fail-Fast

**Use fail-fast (like TopologicalSpace)**. Reasons:
- The educational purpose benefits from seeing the *first* violation clearly.
- For small categories (the use case), exhaustive checking would produce overwhelming output.
- The verification *methods* (like `verify_functor_laws`, `is_sheaf`) can be exhaustive since they return lists of messages. But the *constructor* should fail-fast.

This mirrors the existing split:
- `TopologicalSpace.__init__` — fail-fast ValueError
- `Presheaf.is_sheaf()` — exhaustive, returns `(bool, list[str])`
- `FiberBundle.verify_local_triviality()` — fail-fast, returns `(bool, str)`

---

## 3. The `schema_category.py` ↔ `category_theory.py` Interface

### Question
How should the modules interact? Should `Instance` and `SchemaMapping` internally use `Functor`? How to avoid circular deps?

### Analysis of Existing Patterns

**`sensor_sheaf.py` → `sheaf_theory.py` relationship:**
```python
# sensor_sheaf.py (line 41-46):
from sheaf_theory import (
    TopologicalSpace,
    Presheaf,
    compute_stalk,
    check_equalizer,
)
```

Key observations:
1. **One-directional import**: Applied module imports from theory module, never the reverse.
2. **Uses theory classes directly**: `make_sensor_presheaf()` returns a `Presheaf` instance, not a wrapper.
3. **Extends through composition, not inheritance**: `sensor_sheaf.py` wraps `Presheaf` as a return value from factory functions. No subclassing of `Presheaf` (unlike `ConstantPresheaf` which is in the same file).
4. **The applied module adds domain-specific logic** (topology_from_covers, identify_conflicts) that doesn't exist in the theory.

**`sync_bundle.py` → `fiber_bundle.py` relationship:**
- `sync_bundle.py` does NOT import from `fiber_bundle.py`. It's fully standalone.
- It conceptually parallels fiber bundle theory but uses its own `SyncNetwork` class.
- The `main()` demo draws the analogy verbally in a table, but there's no code coupling.

### Recommendation: Hybrid Approach

For `schema_category.py`:

```python
from category_theory import Category, Functor, NaturalTransformation
```

**`Schema` should NOT internally construct a `Category`** eagerly, but should have a `to_category()` method for interop:

```python
class Schema:
    def __init__(self, tables, foreign_keys, path_equations=None, name="S"):
        # Store tables, foreign_keys, path_equations
        # Compute internal path representations
        # Generate all composite paths up to saturation
        # Quotient by path equations
        # Store the result as internal dicts
        pass
    
    def to_category(self) -> Category:
        """Convert to a Category instance for generic operations."""
        # Build morphisms dict, composition dict, identities dict
        # from internal path representation
        return Category(...)
```

**`Instance` should NOT wrap a `Functor`** — it should be standalone with its own lighter-weight validation, for three reasons:
1. A `Functor` targets a `Category`, but the target of an instance is `FinSet` — we'd need to construct a `Category` for the finite sets involved, which is massively over-engineered.
2. The existing pattern (`Presheaf` in `sheaf_theory.py`) validates functor laws directly without wrapping a `Functor` object.
3. `Instance.verify_functor_laws()` can be a standalone method, exactly like `Presheaf.verify_functoriality()`.

**`SchemaMapping` should NOT wrap a `Functor`** internally either:
- A `SchemaMapping` maps foreign keys to *paths* (sequences of foreign keys), not to individual morphisms. The path-handling logic is schema-specific.
- It can have a `to_functor()` method for interop if needed.

**Import structure:**
```
category_theory.py   ← standalone, no project imports
schema_category.py   ← imports from category_theory.py (one-way)
test_category_theory.py  ← imports from category_theory.py
test_schema_category.py  ← imports from schema_category.py (and possibly category_theory.py)
```

No circular dependency risk. This exactly mirrors the `sheaf/` and `fiber_bundle/` patterns.

---

## 4. Test Architecture

### Question
How should test fixtures be organized? Should there be shared factories? What patterns do existing tests use?

### Analysis of Existing Patterns

#### Test Structure

| File | Lines | Classes | Methods | Ratio (test:source) |
|------|-------|---------|---------|---------------------|
| `test_sheaf_theory.py` | 488 | 8 | 38 | 0.56:1 |
| `test_sensor_sheaf.py` | 257 | 5 | 18 | 0.38:1 |
| `test_fiber_bundle.py` | 478 | 8 | 35 | 0.42:1 |
| `test_sync_bundle.py` | 184 | 3 | 14 | 0.36:1 |
| `test_rsa.py` | 410 | ? | ? | 0.65:1 |

**Pattern: 0.4-0.6 lines of test per line of source.**

#### Fixture Patterns

**`test_sheaf_theory.py`:** Uses `setUp` on individual test classes:
```python
class TestPresheafFunctoriality(unittest.TestCase):
    def setUp(self) -> None:
        self.space = two_point_discrete()
        self.val = frozenset({0, 1})
        self.func_sheaf = make_function_sheaf(self.space, self.val)
        self.const_pre = make_constant_presheaf(self.space, self.val)
```
- Each test class creates its own fixtures in `setUp`.
- NO shared module-level fixtures.
- NO factory functions for test data (they use the module's own factory functions).
- Uses `self.subTest(...)` for parameterized assertions (lines 146-148, 163-165).

**`test_fiber_bundle.py`:** Same pattern — `setUp` per class:
```python
class TestTransitionData(unittest.TestCase):
    def setUp(self) -> None:
        self.circle = DiscreteCircle(8)
        self.fiber = (-2, -1, 0, 1, 2)
```

**`test_sensor_sheaf.py`:** Uses the module's scenario factory functions directly:
```python
class TestConsistentScenario(unittest.TestCase):
    def setUp(self) -> None:
        self.space, self.presheaf, self.info = make_consistent_scenario()
```

#### Assertion Patterns

1. **`self.assertTrue(ok, msg)` for verification results** — passes the explanation message as the assertion message.
2. **`self.assertRaises(ValueError)` with context manager** — for invalid construction.
3. **`with self.subTest(...)` for iteration** — when testing all objects/morphisms/pairs.
4. **No external test utilities** — all tests are self-contained within unittest.
5. **Integration test classes** at the end (`TestSheafVerificationIntegration`, `TestIntegration`, `TestSyncIntegration`).

#### Test Class Organization

The pattern is consistent across all modules:
1. **Construction tests** — valid things construct, invalid things raise ValueError.
2. **Component/method tests** — individual methods return correct results.
3. **Property tests** — classification, detection of properties.
4. **Negative tests** — invalid inputs produce expected failures.
5. **Integration tests** — end-to-end scenarios combining multiple components.

### Recommendation for Category Theory Tests

**`test_category_theory.py`** (~350-400 lines, 7-8 classes):

```
TestCategory           — construction, hom(), compose(), opposite
TestMorphismClassification — iso, mono, epi, initial/terminal
TestFunctor            — construction, composition, faithful/full
TestNaturalTransformation — naturality squares, vertical/horizontal compose
TestHomFunctors        — covariant/contravariant hom functors
TestYoneda             — Yoneda bijection, embedding fully faithful
TestUniversalProperties — products, coproducts, duality
TestDiversity          — integration: monoid, poset, group, discrete
```

Each class uses `setUp` to create relevant categories using the module's own factory functions (`make_arrow_category()`, `make_three_chain()`, `make_group_z(3)`, etc.).

**`test_schema_category.py`** (~200-300 lines, 5-6 classes):

```
TestSchema             — construction, path generation, equations
TestInstance           — construction, functor law verification
TestSchemaMapping      — construction, functor law verification
TestDataMigration      — pullback, identity migration, composition
TestBrokenMigration    — non-functorial mapping, corruption detection
TestRecordTransformation — naturality
```

Each class uses `setUp` calling factory functions like `make_employee_dept_schema()` and `make_sample_instance()`.

**No shared test factory functions needed.** The existing pattern is clear: use the module's own factory functions in `setUp`. Don't create separate test helpers.

---

## 5. The `main()` Demo Pattern

### Question
What's the exact box-drawing style? How do demos handle positive/negative patterns? How long are they?

### Analysis of All `main()` Functions

#### Box-Drawing Style

**All modules use identical conventions:**

```python
W = 68  # Width constant

# Title bar:
print("═" * W)
print("  TITLE TEXT — Subtitle")
print("═" * W)

# Section headers:
print()
print("┌" + "─" * (W - 2) + "┐")
print("│  N. Section Title" + " " * padding + "│")  # padded to width
print("│     \"Subtitle in quotes\"" + " " * padding + "│")  # optional
print("└" + "─" * (W - 2) + "┘")

# Closing:
print()
print("═" * W)
print("  Demo complete.  <concluding statement>")
print("═" * W)
```

Width is **W = 68** in all files except `rsa_crypto.py` which uses W = 72 (likely because it was created earlier). The `sheaf_theory.py`, `sensor_sheaf.py`, `fiber_bundle.py`, and `sync_bundle.py` all use W = 68. **Use W = 68.**

Content lines are indented with **2 spaces**: `"  text here"`.

#### Section Count

| Module | Sections | main() lines (approx) |
|--------|----------|-----------------------|
| `sheaf_theory.py` | 7 | ~170 (lines 697-873) |
| `sensor_sheaf.py` | 6 | ~270 (lines 398-671) |
| `fiber_bundle.py` | 8 | ~270 (lines 876-1146) |
| `sync_bundle.py` | 5 | ~175 (lines 339-515) |
| `rsa_crypto.py` | 7 | ~155 (lines 476-629) |

**Average: ~6-7 sections, 170-270 lines for main().**

#### Positive/Negative Pattern

Every applied module follows this structure:
1. **Build the positive case** — construct a valid scenario.
2. **Demonstrate correctness** — run verification, print ✓ results.
3. **Build the negative case** — construct a broken/invalid scenario.
4. **Demonstrate failure** — run verification, print ✗ results.
5. **Diagnose** — explain what went wrong and why.

Specific examples:
- `sensor_sheaf.py`: §2 = consistent sensors (sheaf ✓), §4 = faulty sensor (not sheaf ✗), §5 = equalizer comparison.
- `sync_bundle.py`: §2 = consistent network (sync ✓), §3 = inconsistent network (sync ✗), §4 = diagnosis.
- `fiber_bundle.py`: Cylinder (trivial ✓, nonvanishing sections ✓) vs Möbius (non-trivial ✗, no nonvanishing sections ✗).

#### Demo Content Style

- **Concrete data first, then abstract verification.** Show the actual numbers/values before saying "passes/fails."
- **Triple-quoted strings for block explanations** (sensor_sheaf.py lines 414-428, 469-478, 556-566).
- **ASCII/Unicode art** for diagrams (sensor layout, circle diagram).
- **Comparison tables** using `┌─┬─┐ │ │ │ └─┴─┘` (sync_bundle.py lines 486-507).
- **Explicit verification loops** — iterate and print individual results.

### Recommendation for Category Theory Demos

**`category_theory.py` main() — 7 sections, ~150-180 lines:**

```
§1: What Is a Category? — Build arrow category, print objects/morphisms/composition table.
§2: Diverse Structures — Z/3Z as one-object, poset as thin category. Show the unifying abstraction.
§3: Functors — Valid functor ✓, invalid functor ✗ (ValueError). Functor composition.
§4: Natural Transformations — Naturality squares, vertical composition. Natural isomorphism.
§5: Yoneda Lemma — Hom functors, Yoneda bijection on 3-chain, embedding fully faithful.
§6: Universal Properties — Products and coproducts in poset. Duality.
§7: Big Picture — Connections to sheaf/fiber bundle modules.
```

**`schema_category.py` main() — 7 sections, ~120-150 lines:**

```
§1: Schemas as Categories — Build Employee/Department schema, show category structure.
§2: Instances as Functors — Sample data, verify referential integrity = functor laws.
§3: Schema Mapping — Declare relationship between schemas, verify functor laws.
§4: The Magic: Automatic Migration — Run migrate_data(), show result, verify constraints. ✓
§5: What Goes Wrong — Non-functorial mapping, show data corruption. ✗
§6: Composition — Chain migrations, verify Δ(G∘F) = ΔF(ΔG). ✓
§7: The Lesson — Category theory guarantees correctness.
```

---

## 6. Functorial Data Migration — Concrete Example Design

### Question
What specific tables, rows, and foreign keys make the "aha moment" clear? What does broken migration look like?

### Design: The Core Example

**Source Schema S₁ (Employee/Department):**
```
Tables: Employee, Department
Foreign Keys: works_in: Employee → Department
```

**Source Instance I (concrete data):**
```
Department table: {eng, sales, hr}
Employee table:   {alice, bob, carol, dave}
works_in map:     alice→eng, bob→eng, carol→sales, dave→hr
```

**Target Schema S₂ (Person/Group):**
```
Tables: Person, Group
Foreign Keys: belongs_to: Person → Group
```

**Schema Mapping F: S₁ → S₂ (the functor):**
```
Employee ↦ Person
Department ↦ Group
works_in ↦ belongs_to
```

**Migrated Instance ΔF(I):**
```
Group table:  = I(F(Department)) = I(Group) = {eng, sales, hr}  
Person table: = I(F(Employee)) = I(Person) = {alice, bob, carol, dave}
belongs_to:   = I(F(works_in)) = I(belongs_to) = alice→eng, bob→eng, carol→sales, dave→hr
```

**Key insight to highlight:** The migration is trivially correct because it's defined by composition of functors. No custom code needed. The functor laws guarantee all foreign keys in the migrated data point to valid rows.

### Design: The Broken Example

**Non-functorial "mapping" (not a valid functor):**
```
Employee ↦ Person
Department ↦ Person    ← maps Department to Person, not Group
works_in ↦ ???         ← can't compose correctly
```

Or more subtly:

**Source Schema S₃ (Company — richer):**
```
Tables: Employee, Department, Project
Foreign Keys: 
  works_in: Employee → Department
  assigned_to: Employee → Project
  dept_of: Project → Department
Path equation: assigned_to ∘ dept_of = works_in
  (An employee's assigned project's department = the employee's department)
```

**Broken mapping that ignores path equations:**
```
Employee ↦ Person
Department ↦ Group
Project ↦ Group        ← "merge" project into group
works_in ↦ belongs_to
assigned_to ↦ belongs_to  ← oops, same mapping
dept_of ↦ id_Group     ← maps to identity (collapses the distinction)
```

**What goes wrong:**
- In S₃: `assigned_to ∘ dept_of = works_in` means the path Employee→Project→Department equals Employee→Department.
- Under the broken mapping: F(assigned_to ∘ dept_of) = F(assigned_to) ∘ F(dept_of) = belongs_to ∘ id_Group = belongs_to.
- But F(works_in) = belongs_to too... so this happens to pass! 
  
This subtlety suggests we need a simpler "obviously broken" example.

### Simplified Broken Example

**Better approach — the simpler pattern used by all existing modules:**

Keep the same source/target schemas but provide a mapping that doesn't preserve composition:

```
Schema S₁: Employee --works_in--> Department --has_head--> Employee
Schema S₂: Person --belongs_to--> Group

Mapping attempt:
  Employee ↦ Person
  Department ↦ Group
  works_in ↦ belongs_to
  has_head ↦ ???  ← has_head goes Dept→Employee, 
                     but we mapped Department→Group and Employee→Person,
                     so we need a morphism Group→Person in S₂.
                     No such morphism exists!
```

This immediately shows that the mapping is impossible — **the types don't line up**. The "data corruption" is: if you naively try to follow `has_head` after migration, you get a dangling reference. The department head Alice was an employee, but in the target schema there's no way to express "Group → Person" because that foreign key doesn't exist.

### Concrete Data for Display

Use human-readable names that are short and memorable:

```python
# Department data
departments = {"eng": "Engineering", "sales": "Sales", "hr": "Human Resources"}

# Employee data  
employees = {
    "alice": {"name": "Alice",  "dept": "eng"},
    "bob":   {"name": "Bob",    "dept": "eng"},
    "carol": {"name": "Carol",  "dept": "sales"},
    "dave":  {"name": "Dave",   "dept": "hr"},
}
```

In the data structures, use simple string identifiers for rows (not complex tuples). This matches the approach in `sensor_sheaf.py` where sensor names are strings ("A", "B", "C") and locations are integers.

**Row count guideline:** 3 departments, 4 employees. Small enough to display in full, large enough to show the pattern. This is comparable to 5 sensor locations in `sensor_sheaf.py` and 8 circle points in `fiber_bundle.py`.

### The "Aha Moment" Structure

Following the pattern from `sensor_sheaf.py` (§2 → §4):

1. Show the source data in a nice table.
2. Declare the mapping (one line per table, one line per foreign key).
3. Say: "Now migrate:" — and show the result computed by `migrate_data()`.
4. Say: "Verify:" — show that all foreign keys in the migrated data are valid. ✓
5. Say: "You wrote zero lines of migration code. The functor gave it to you for free."

Then for the broken case:
1. Try to declare an invalid mapping.
2. Show that construction raises ValueError (functor laws violated).
3. Show what happens if you bypass validation: dangling foreign keys, rows pointing to nonexistent targets.

---

## 7. Line Count Feasibility

### Analysis

| Existing Module | Theory | Applied | Test (theory) | Test (applied) |
|----------------|--------|---------|---------------|----------------|
| Sheaf | 874 | 672 | 488 | 257 |
| Fiber Bundle | 1147 | 516 | 478 | 184 |
| RSA | 629 | — | 410 | — |

**Plan estimates:**
- `category_theory.py`: ~650-800 lines
- `schema_category.py`: ~400-500 lines  
- `test_category_theory.py`: ~300-400 lines
- `test_schema_category.py`: ~200-300 lines

### Assessment

**`category_theory.py` at 650-800 lines: FEASIBLE but tight.**

Breakdown of planned content:
- Module docstring + imports: ~40 lines
- `Category` class (with `_validate`, hom, compose, iso, mono, epi, initial, terminal, opposite): ~130 lines
- 7+ factory functions (arrow, three_chain, group_z, monoid, poset, discrete, parallel_pair): ~170 lines
- `Functor` class + factories (identity, compose, inclusion, constant): ~120 lines
- `NaturalTransformation` class + factories (identity, vertical, horizontal): ~90 lines
- Hom functors + verification: ~60 lines
- Yoneda embedding + verification: ~80 lines
- Products/coproducts + duality: ~80 lines
- `main()`: ~150 lines
- **Total: ~920 lines**

This exceeds 800. **Recommendation: trim to essentials.**

Cuts to consider:
- **Drop `horizontal_compose` for natural transformations** — it's complex and rarely used in the demo.
- **Drop `make_finset(n)`** — the plan already noted it's too large. Use smaller handcrafted categories instead.
- **Simplify Yoneda** — verify the embedding is fully faithful, but don't enumerate all natural transformations (which is computationally expensive and hard to display).
- **Drop `demonstrate_duality()` as a standalone function** — show it inline in `main()` instead.
- **Reduce `make_monoid_category` to a helper inside `make_group_z`** rather than a standalone factory.

With these cuts: ~700-750 lines. Feasible.

**`schema_category.py` at 400-500 lines: FEASIBLE.**

Breakdown:
- Module docstring + imports: ~30 lines
- `Schema` class (with path generation, quotient, to_category): ~120 lines
- `Instance` class (with verify_functor_laws): ~80 lines
- `SchemaMapping` class (with verify): ~70 lines
- `migrate_data` + `compose_mappings` + verification: ~60 lines
- Factory functions (4-5): ~80 lines
- `RecordTransformation` class: ~40 lines (can be simplified)
- `main()`: ~120 lines
- **Total: ~600 lines**

Slightly over. Cut `RecordTransformation` to a simpler form (~20 lines) or defer. With cuts: ~500 lines. Feasible.

**Test files: estimates are realistic.** Based on existing ratios (0.4-0.6), 350-400 for theory tests and 200-300 for applied tests are achievable.

---

## 8. Summary of Recommendations

### Data Structures
1. Use `dict` for morphisms (label → (dom, cod)) and composition ((f, g) → h).
2. Pre-compute `_hom_cache` in `__init__` for O(1) hom-set lookups.
3. Use `__slots__` on all classes.
4. Use `frozenset` for objects; `dict` for morphisms/composition/identities.
5. Composition dict uses diagrammatic order: `(f, g)` means "do f first, then g."

### Validation
6. Validate eagerly and exhaustively in `__init__` (following TopologicalSpace pattern).
7. Fail-fast with descriptive error messages including specific offending data.
8. Validation order follows logical dependencies (identities → morphisms → composition totality → identity law → associativity).
9. Return-style verification (`tuple[bool, str]`) for post-construction checks; ValueError for construction checks.

### Module Interface
10. One-directional import: `schema_category.py` imports from `category_theory.py`.
11. `Schema.to_category()` provides interop but isn't required for normal use.
12. `Instance` and `SchemaMapping` are standalone with own validation (like `Presheaf`), not wrapping `Functor`.
13. `RecordTransformation` stays lightweight (analogous to conflict detection in `sensor_sheaf.py`).

### Tests
14. Use `setUp` in each test class calling module factory functions.
15. Use `self.subTest(...)` for parameterized iterations.
16. Organize: construction → methods → properties → negatives → integration.
17. No shared test utilities — keep tests self-contained.

### Demo
18. Use W = 68, box-drawing style identical to `sheaf_theory.py`/`fiber_bundle.py`.
19. 7 sections for theory demo, 7 sections for applied demo.
20. Positive case (✓) before negative case (✗) in each conceptual area.
21. Use concrete, readable data (alice/bob/carol/dave, eng/sales/hr).
22. Show computed results before abstract verification.

### Line Budget
23. Target ~700-750 lines for `category_theory.py` (cut horizontal compose, FinSet factory, duality function).
24. Target ~450-500 lines for `schema_category.py` (simplify RecordTransformation).
25. Target ~350-400 lines for `test_category_theory.py`.
26. Target ~200-250 lines for `test_schema_category.py`.

### Critical Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Composition convention | `compose(f, g)` = diagrammatic (f first, then g) | Matches Python L→R reading; plan specifies this |
| Morphism labels | Strings or tuples | Strings for named morphisms, tuples like `("f", 0, 1)` for generated ones |
| Schema path representation | List of FK names | Natural for composition; quotient by equation = merge equivalence classes |
| Hom functor target | `(obj_map: dict, mor_map: dict)` not a Category | Avoids constructing FinSet category (plan §5 specifies this) |
| Instance validation | Direct (like Presheaf) | Not wrapping Functor; functor target is Set, not a finite Category |
| Error messages | Include specific offending data | Educational purpose; matches all existing modules |
| `opposite()` | Returns new Category | Arrow reversal + composition swap; straightforward with explicit labels |
