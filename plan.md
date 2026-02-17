# Sheaf Theory Module — Code Execution Plan

## Prompt for Coder Agent

You are implementing a new educational math module on **sheaf theory** for the project at `/home/skipper/code/mathtest`. Create a new directory `sheaf/` containing two files: `sheaf_theory.py` and `test_sheaf_theory.py`. Follow the exact conventions established by the existing modules (`rsa/rsa_crypto.py` and `1+1/prove_one_plus_one.py`). **No external dependencies — pure stdlib only.** Use `from __future__ import annotations` for type hints.

---

## File 1: `sheaf/sheaf_theory.py`

### Module Docstring
Rich docstring explaining: what a sheaf is (a functor from open sets to data that satisfies locality + gluing), why mathematicians care (local-to-global principle), and the roadmap of the module. Use Unicode math symbols as the existing modules do.

### Section 1: `TopologicalSpace` Class
```
# ---------------------------------------------------------------------------
# 1. Finite Topological Spaces
# ---------------------------------------------------------------------------
```

```python
class TopologicalSpace:
    """A finite topological space with explicitly listed open sets."""
    
    def __init__(self, points: frozenset, open_sets: frozenset[frozenset]):
        """
        Validate and store a finite topology.
        
        Validation rules (raise ValueError if violated):
        1. frozenset() (empty set) must be in open_sets
        2. points (the full set) must be in open_sets  
        3. Closed under finite union: for any two open sets, their union is open
        4. Closed under finite intersection: for any two open sets, their intersection is open
        """
        # Store points as frozenset, open_sets as frozenset of frozensets
        # All validation in __init__
    
    def is_open(self, S: frozenset) -> bool
    def subsets(self, U: frozenset) -> list[frozenset]:
        """Return all open subsets of U (i.e., open sets V with V ⊆ U)."""
    def open_covers(self, U: frozenset) -> list[list[frozenset]]:
        """Return all non-trivial open covers of U. For testing, generate covers 
        where each element is a proper subset of U. At minimum, return the cover 
        by all open subsets that union to U. For ∅, return [[]]: the empty family covers ∅."""
    def minimal_open_neighborhood(self, point) -> frozenset:
        """Return the smallest open set containing the given point.
        (Intersection of all open neighborhoods — exists because topology is finite.)"""
    def connected_components(self, U: frozenset) -> list[frozenset]:
        """Find connected components of U in the subspace topology.
        Two points x, y in U are connected if there is no pair of disjoint open 
        sets A, B in the subspace topology on U with x∈A, y∈B, A∪B=U.
        For discrete topology: each singleton is a component.
        Implementation: build a graph where points are connected if they share 
        every open set (i.e., no separation exists), then find connected components."""
```

**Factory functions** (defined later in Section 6 but referenced here):
```python
def two_point_discrete() -> TopologicalSpace:
    """The two-point discrete space {p, q} with topology {∅, {p}, {q}, {p,q}}.
    Primary worked example throughout the module."""
    points = frozenset({'p', 'q'})
    open_sets = frozenset({
        frozenset(),           # ∅
        frozenset({'p'}),      # {p}
        frozenset({'q'}),      # {q}
        frozenset({'p', 'q'}), # {p,q}
    })
    return TopologicalSpace(points, open_sets)

def sierpinski_space() -> TopologicalSpace:
    """The Sierpiński space: points {0, 1}, open sets {∅, {1}, {0,1}}.
    Non-discrete topology where 0 is "closed" and 1 is "open"."""
    points = frozenset({0, 1})
    open_sets = frozenset({
        frozenset(),
        frozenset({1}),
        frozenset({0, 1}),
    })
    return TopologicalSpace(points, open_sets)
```

### Section 2: `Presheaf` Class
```
# ---------------------------------------------------------------------------
# 2. Presheaves — Assigning Data to Open Sets
# ---------------------------------------------------------------------------
```

```python
class Presheaf:
    """
    A presheaf of sets on a finite topological space.
    
    A presheaf F assigns:
    - To each open set U, a set F(U) called the "sections over U"
    - To each inclusion V ⊆ U, a "restriction map" res(U,V): F(U) → F(V)
    
    Subject to functoriality:
    - res(U,U) = identity   (restricting to the same set does nothing)
    - res(U,W) = res(V,W) ∘ res(U,V)  for W ⊆ V ⊆ U  (composition law)
    
    Sections are represented as frozenset[tuple] — specifically, a section 
    over U is a frozenset of (point, value) pairs, representing a function U → values.
    The empty section (over ∅) is frozenset() — there is exactly one empty function.
    """
    
    def __init__(self, space: TopologicalSpace, 
                 sections: dict[frozenset, frozenset],   # open_set → frozenset of sections
                 name: str = "F"):
        """
        Store the presheaf data. sections maps each open set to its set of sections.
        Each section is a frozenset of (point, value) tuples.
        """
    
    def restrict(self, U: frozenset, V: frozenset, section) -> frozenset:
        """
        Restrict a section s ∈ F(U) to V ⊆ U.
        Default implementation: filter the (point, value) pairs to keep only points in V.
        Subclasses may override for non-standard restriction maps.
        """
        # return frozenset((pt, val) for pt, val in section if pt in V)
    
    def verify_functoriality(self) -> tuple[bool, str]:
        """Check identity and composition laws. Return (passed, explanation)."""
    
    def check_locality(self, U: frozenset, cover: list[frozenset]) -> tuple[bool, str]:
        """
        Locality axiom: if two sections s, t ∈ F(U) agree on every Uᵢ in the cover,
        then s = t.
        
        For U=∅ with cover=[] (empty family): every pair of sections vacuously agrees,
        so locality forces |F(∅)| ≤ 1. This is where the constant presheaf fails.
        
        Returns (passed, explanation).
        """
    
    def check_gluing(self, U: frozenset, cover: list[frozenset]) -> tuple[bool, str]:
        """
        Gluing axiom: given sections sᵢ ∈ F(Uᵢ) that are compatible 
        (res(Uᵢ, Uᵢ∩Uⱼ)(sᵢ) = res(Uⱼ, Uᵢ∩Uⱼ)(sⱼ) for all i,j),
        there exists a section s ∈ F(U) with res(U, Uᵢ)(s) = sᵢ for all i.
        
        Returns (passed, explanation).
        """
    
    def is_sheaf(self) -> tuple[bool, list[str]]:
        """
        Check both sheaf axioms on ALL open sets with ALL covers.
        Returns (passed, list_of_failure_explanations).
        Since the space is finite, we can exhaustively check.
        """
```

**Key implementation detail for `check_locality` on ∅**: When U=∅ and cover=[], iterate all pairs (s, t) in F(∅). The condition "s and t agree on every Uᵢ" is vacuously true (no Uᵢ to check). So if |F(∅)| > 1, locality fails because distinct s ≠ t vacuously agree but aren't equal.

**Key implementation detail for `check_gluing`**: Enumerate all compatible families. A compatible family is a choice of one section sᵢ ∈ F(Uᵢ) for each Uᵢ in the cover, such that for all i,j: `restrict(Uᵢ, Uᵢ∩Uⱼ, sᵢ) == restrict(Uⱼ, Uᵢ∩Uⱼ, sⱼ)`. For each compatible family, check that there exists exactly one s ∈ F(U) with `restrict(U, Uᵢ, s) == sᵢ` for all i. (For a sheaf, existence suffices; for a *separated* presheaf, uniqueness already follows from locality.)

### Section 3: Concrete Presheaf/Sheaf Constructors
```
# ---------------------------------------------------------------------------
# 3. Concrete Examples: Function Sheaf, Constant Presheaf, Locally Constant Sheaf
# ---------------------------------------------------------------------------
```

#### 3a. `make_function_sheaf(space, value_set) -> Presheaf`
```python
def make_function_sheaf(space: TopologicalSpace, value_set: frozenset) -> Presheaf:
    """
    The sheaf of all functions: F(U) = {all functions f: U → value_set}.
    
    - F(∅) = {frozenset()} — one section (the empty function)
    - F({p}) = {frozenset({('p', v)}) for v in value_set}
    - F({p,q}) = all combinations {frozenset({('p',v1),('q',v2)}) for v1,v2 in value_set}
    
    Restriction = domain restriction (filter to keep points in V).
    This is ALWAYS a sheaf. Use itertools.product for enumeration.
    """
```

#### 3b. `make_constant_presheaf(space, A) -> Presheaf`
```python
def make_constant_presheaf(space: TopologicalSpace, A: frozenset) -> Presheaf:
    """
    The constant presheaf: F(U) = A for all U (including ∅!).
    All restriction maps = identity.
    
    IMPORTANT: Sections here are NOT (point, value) pairs — they're just 
    elements of A. Override restrict() to return s unchanged.
    
    FAILS to be a sheaf in two ways:
    1. F(∅) = A has |A| > 1 elements → locality fails on ∅
    2. Even if we fix F(∅), gluing fails on disconnected opens
    
    To implement: sections[U] = A for every open set U.
    restriction: always returns the section unchanged (identity map).
    Override restrict() in a ConstantPresheaf subclass.
    """
```

**Implementation note**: Since constant presheaf sections are NOT function-like (they're bare values from A, not (point,value) tuples), create a subclass `ConstantPresheaf(Presheaf)` that overrides `restrict()` to return the section unchanged. Store sections as `{U: frozenset_of_A_elements for U in open_sets}`.

#### 3c. `make_locally_constant_sheaf(space, A) -> Presheaf`
```python
def make_locally_constant_sheaf(space: TopologicalSpace, A: frozenset) -> Presheaf:
    """
    The locally constant sheaf (= sheafification of the constant presheaf).
    
    F(U) = { locally constant functions f: U → A }
         = A^(number of connected components of U)
    
    - F(∅) = {frozenset()} — one section (the empty function), since ∅ has 0 components
    - For connected U: F(U) = {frozenset({(pt, a) for pt in U}) for a in A}  
      (constant functions)
    - For disconnected U = C₁ ∪ C₂: functions constant on each component independently
    
    Restriction = domain restriction (same as function sheaf).
    This IS a sheaf — it's the correct "constant sheaf" in the categorical sense.
    """
```

#### 3d. `make_skyscraper_sheaf(space, point, A) -> Presheaf`
```python
def make_skyscraper_sheaf(space: TopologicalSpace, point, A: frozenset) -> Presheaf:
    """
    The skyscraper sheaf concentrated at a point:
    F(U) = A if point ∈ U, else {*} (singleton).
    
    Represents data localized at a single point.
    Always a sheaf.
    """
```

### Section 4: Stalks and Germs
```
# ---------------------------------------------------------------------------
# 4. Stalks — The View from a Single Point
# ---------------------------------------------------------------------------
```

```python
def compute_stalk(presheaf: Presheaf, point) -> set:
    """
    Compute the stalk F_x = direct limit of F(U) over open U containing x.
    
    For finite topological spaces, there is a KEY OPTIMIZATION:
    every point has a smallest open neighborhood U_min (the intersection of 
    all open neighborhoods). Two germs (U, s) and (V, t) are equivalent iff
    their restrictions to U_min agree.
    
    So: stalk = { restrict(U, U_min, s) : U is open, x ∈ U, s ∈ F(U) }
    which simplifies to just F(U_min) (up to the equivalence).
    
    Returns the set of distinct germs at x.
    """
```

### Section 5: Sheaf Verification / Equalizer Diagram
```
# ---------------------------------------------------------------------------
# 5. The Equalizer Diagram — A Computational Sheaf Test
# ---------------------------------------------------------------------------
```

```python
def check_equalizer(presheaf: Presheaf, U: frozenset, cover: list[frozenset]) -> tuple[bool, str]:
    """
    Check the sheaf condition via the equalizer diagram:
    
    0 → F(U) → ∏ F(Uᵢ) ⇉ ∏ F(Uᵢ ∩ Uⱼ)
    
    The first arrow sends s ↦ (res(U, Uᵢ)(s))ᵢ
    The two parallel arrows send (sᵢ)ᵢ to:
      e: (sᵢ)ᵢ ↦ (res(Uᵢ, Uᵢ∩Uⱼ)(sᵢ))_{i,j}
      f: (sᵢ)ᵢ ↦ (res(Uⱼ, Uᵢ∩Uⱼ)(sⱼ))_{i,j}
    
    F is a sheaf iff the first arrow is the equalizer of e and f,
    meaning: its image is exactly {x ∈ ∏F(Uᵢ) : e(x) = f(x)},
    and it is injective.
    
    Returns (is_equalizer, explanation).
    """
```

### Section 6: Example Topologies (factory functions)
```
# ---------------------------------------------------------------------------
# 6. Example Topologies
# ---------------------------------------------------------------------------
```
Place `two_point_discrete()` and `sierpinski_space()` here.

### Section 7: Main Demo
```
# ---------------------------------------------------------------------------
# 7. Main Demo
# ---------------------------------------------------------------------------
```

```python
def main():
    """Step-by-step educational demonstration of sheaf theory."""
```

Follow the exact box-drawing style of `rsa_crypto.py`:

```
════════════════════════════════════════════════════════════════════════
  SHEAF THEORY — From Local Data to Global Truths
════════════════════════════════════════════════════════════════════════

┌──────────────────────────────────────────────────────────────────┐
│  1. Building a Topology: "What does 'local' mean?"               │
└──────────────────────────────────────────────────────────────────┘
```
- Construct `two_point_discrete()`. Print points and all 4 open sets.
- Show that {p} and {q} cover {p,q}.
- Show connected components: {p,q} has 2 components in discrete topology.

```
┌──────────────────────────────────────────────────────────────────┐
│  2. Presheaves: Assigning Data to Open Sets                      │
└──────────────────────────────────────────────────────────────────┘
```
- Build `make_function_sheaf(space, frozenset({0, 1}))`.
- Print F(U) for each open set U. Show section counts: |F(U)| = 2^|U|.
- Verify functor laws (identity, composition) — print ✓.

```
┌──────────────────────────────────────────────────────────────────┐
│  3. The Sheaf Condition I: Locality                              │
│     "Local agreement implies global agreement"                   │
└──────────────────────────────────────────────────────────────────┘
```
- Show locality PASSES for function sheaf on all covers. Print ✓.
- Build `make_constant_presheaf(space, frozenset({0, 1}))`.
- Show locality FAILS on ∅: "F(∅) = {0, 1} has 2 elements, but the empty cover forces |F(∅)| ≤ 1. Sections 0 and 1 vacuously agree on every set in the empty cover, yet 0 ≠ 1. ✗"
- **This is the first dramatic failure moment.**

```
┌──────────────────────────────────────────────────────────────────┐
│  4. The Sheaf Condition II: Gluing                               │
│     "Compatible local data can always be glued"                  │
└──────────────────────────────────────────────────────────────────┘
```
- Show gluing PASSES for function sheaf. Print ✓.
- Walk through the specific failure of gluing for the constant presheaf:
  - Cover {p,q} by [{p}, {q}]. Pick section 0 on {p} and 1 on {q}.
  - They agree on {p}∩{q} = ∅ (vacuously — both restrict to the unique element of F(∅)... except F(∅) has multiple elements, so we already failed locality).
  - Even after fixing F(∅) = {*}: F({p,q}) = A with identity restriction, so any section on {p,q} restricts to the same value on both {p} and {q} — can't glue 0 and 1. ✗
- Build `make_locally_constant_sheaf(space, frozenset({0, 1}))`.
- Show gluing PASSES: F({p,q}) = {(p↦0,q↦0), (p↦0,q↦1), (p↦1,q↦0), (p↦1,q↦1)}, so 0-on-{p} and 1-on-{q} glue to (p↦0,q↦1). ✓

```
┌──────────────────────────────────────────────────────────────────┐
│  5. Stalks: The View from a Single Point                         │
│     "What does the data look like infinitesimally?"              │
└──────────────────────────────────────────────────────────────────┘
```
- Compute stalks of the function sheaf at p and q.
- Show stalk_p = F({p}) = {0, 1} (since {p} is the minimal open neighborhood).
- Note: on a discrete space, stalks are trivial — stalk at x = F({x}).

```
┌──────────────────────────────────────────────────────────────────┐
│  6. The Equalizer Diagram                                        │
│     "One equation to rule them all"                              │
└──────────────────────────────────────────────────────────────────┘
```
- Show the equalizer check for the function sheaf on {p,q} with cover [{p},{q}].
- Print the maps and show the diagram holds. ✓

```
┌──────────────────────────────────────────────────────────────────┐
│  7. The Big Picture: Local-to-Global                             │
│     "Why mathematicians care about sheaves"                      │
└──────────────────────────────────────────────────────────────────┘
```
- Print concluding paragraph about sheaves formalizing the local-to-global principle.
- Mention applications: complex analysis (holomorphic functions), algebraic geometry, data fusion.

End with:
```python
if __name__ == "__main__":
    main()
```

---

## File 2: `sheaf/test_sheaf_theory.py`

Follow the exact test conventions of the existing test files: `unittest`, grouped by class per concept, use `subTest` where appropriate, descriptive docstrings.

```python
#!/usr/bin/env python3
"""Unit tests for the sheaf theory module."""

import unittest

from sheaf_theory import (
    TopologicalSpace,
    Presheaf,
    make_function_sheaf,
    make_constant_presheaf,
    make_locally_constant_sheaf,
    make_skyscraper_sheaf,
    compute_stalk,
    check_equalizer,
    two_point_discrete,
    sierpinski_space,
)
```

### Test Classes

#### `TestTopologicalSpace`
```
test_valid_discrete_topology       — two_point_discrete() constructs without error
test_valid_sierpinski_topology     — sierpinski_space() constructs without error
test_missing_empty_set_raises      — ValueError if ∅ not in open_sets
test_missing_full_set_raises       — ValueError if points not in open_sets
test_not_closed_under_union_raises — ValueError for {∅, {p}, {q}, {p,q}} minus {{p,q}} (well, minus union closure)
test_not_closed_under_intersection_raises — ValueError for topology missing an intersection
test_is_open                       — is_open returns correct booleans
test_minimal_open_neighborhood     — on discrete space, min neighborhood of p = {p}; on Sierpiński, min neighborhood of 0 = {0,1}
test_connected_components_discrete — {p,q} in discrete topology has components [{p}, {q}]
test_connected_components_connected — {0,1} in Sierpiński space has 1 component (it's connected)
test_connected_components_singleton — {p} always has 1 component
test_connected_components_empty    — ∅ has 0 components
```

#### `TestPresheafFunctoriality`
```
test_function_sheaf_identity       — res(U,U)(s) = s for all U, s
test_function_sheaf_composition    — res(U,W) = res(V,W) ∘ res(U,V) for W⊆V⊆U
test_constant_presheaf_identity    — identity holds (it's trivially true)
test_constant_presheaf_composition — composition holds (trivially true)
test_restriction_target_correct    — res(U,V)(s) ∈ F(V) for all valid inputs
```

#### `TestFunctionSheaf`
```
test_section_counts                — |F(U)| = |value_set|^|U| for each open U
test_empty_set_singleton           — |F(∅)| = 1 (one empty function)
test_is_sheaf                      — is_sheaf() returns (True, [])
test_locality_all_covers           — locality passes on every open set with every cover
test_gluing_all_covers             — gluing passes on every open set with every cover
```

#### `TestConstantPresheaf`
```
test_is_valid_presheaf             — verify_functoriality() passes
test_locality_fails_on_empty_set   — check_locality(∅, []) returns (False, ...) 
                                     because |F(∅)| = |A| > 1
test_is_not_sheaf                  — is_sheaf() returns (False, [...])
test_gluing_fails_on_disconnected  — check_gluing({p,q}, [{p},{q}]) fails
                                     when we can pick different values per component
```

#### `TestLocallyConstantSheaf`
```
test_is_sheaf                      — is_sheaf() returns (True, [])
test_empty_set_singleton           — |F(∅)| = 1
test_sections_on_connected_set     — on Sierpiński's {0,1} (connected): |F({0,1})| = |A|
test_sections_on_disconnected_set  — on discrete {p,q}: |F({p,q})| = |A|²
test_locality_holds                — explicit check on ∅ and on {p,q}
test_gluing_holds                  — explicit check: 0 on {p}, 1 on {q} glues to (p↦0,q↦1)
```

#### `TestSkyscraperSheaf`
```
test_is_sheaf                      — is_sheaf() returns (True, [])
test_sections_at_point             — F(U) = A if point ∈ U
test_sections_away_from_point      — F(U) = singleton if point ∉ U
test_stalk_at_point                — stalk at the special point = A
test_stalk_away_from_point         — stalk at other points = singleton
```

#### `TestStalk`
```
test_function_sheaf_stalk_equals_value_set — stalk at any point of function sheaf on discrete space = value_set (up to bijection)
test_stalk_on_discrete_space       — stalk at p = F({p}) since {p} is minimal neighborhood
test_stalk_on_sierpinski           — stalk at 1 = F({1}); stalk at 0 = F({0,1})
```

#### `TestEqualizer`
```
test_function_sheaf_equalizer      — equalizer holds for function sheaf on every cover
test_constant_presheaf_equalizer_fails — equalizer fails for constant presheaf
```

#### `TestSheafVerificationIntegration`
```
test_function_sheaf_passes         — full is_sheaf() check
test_constant_presheaf_fails       — full is_sheaf() check returns failure
test_locally_constant_passes       — full is_sheaf() check
test_skyscraper_passes             — full is_sheaf() check
```

---

## Critical Implementation Details

### 1. Section Representation
- **Function sheaf / locally constant sheaf**: sections are `frozenset` of `(point, value)` tuples. E.g., `frozenset({('p', 0), ('q', 1)})` is a section over {p,q}. The empty section over ∅ is `frozenset()`.
- **Constant presheaf**: sections are bare values from A (strings, ints, whatever). Create a `ConstantPresheaf(Presheaf)` subclass that overrides `restrict()` to return the section unchanged. The `sections` dict maps each open set to `A` (the same frozenset of values).
- **Skyscraper sheaf**: sections over U containing the point are elements of A; sections over U not containing the point are a singleton sentinel, e.g., `frozenset({'*'})` as the section set, with `'*'` as the unique section.

### 2. The ConstantPresheaf Subclass
```python
class ConstantPresheaf(Presheaf):
    """Presheaf where F(U) = A for all U and restriction = identity."""
    
    def restrict(self, U, V, section):
        """Constant presheaf: restriction is the identity map."""
        return section  # return section unchanged
```

### 3. Connected Components Algorithm
For finite topological spaces, use this approach:
1. Consider the subspace topology on U: open sets are {V ∩ U : V open in X}.
2. Two points x, y ∈ U are in the same component if there is NO separation of U into disjoint non-empty open subsets A, B with A∪B = U, x∈A, y∈B.
3. Practical implementation: start with each point in its own component. For each pair of points x, y, check if they can be separated. If not, merge their components.
4. Two points x, y can be separated iff there exist disjoint open sets A, B in the subspace topology with x∈A, y∈B, A∪B=U.
5. Alternatively (simpler for finite spaces): x and y are in the same component iff for every partition of U into disjoint open sets A∪B=U, x and y are in the same part.

### 4. Generating Covers for Exhaustive Testing
`is_sheaf()` needs to test all covers. For each open set U, generate covers:
- The **empty cover** for ∅ (this is the critical one).
- For non-empty U: enumerate subsets of open sets whose union equals U. Use combinations of the open subsets of U. This is finite and small for our example spaces.
- At minimum, for each non-empty U, include the cover `[U]` (trivial cover by U itself) and any cover by proper subsets.

### 5. Empty Set Handling Checklist
- `F(∅)` must have exactly 1 element for a sheaf. The function sheaf gets this right (one empty function). The constant presheaf gets it wrong (|A| elements).
- `∅` is covered by the empty family `[]`.
- Locality on `(∅, [])`: for all s,t ∈ F(∅), the condition "s and t agree on every Uᵢ" is vacuously true. So s must equal t. Forces |F(∅)| ≤ 1.
- Gluing on `(∅, [])`: the empty compatible family trivially has a gluing (the unique section in F(∅)). So gluing is automatic if |F(∅)| ≥ 1.

### 6. Imports
Only stdlib: `from __future__ import annotations`, `import itertools` (for `itertools.product`), `from typing import Optional` if needed. No numpy, no networkx.

### 7. Style Compliance
- Numbered section separators: `# ---------------------------------------------------------------------------`
- Rich docstrings with Unicode math: ∅, ⊆, ∪, ∩, →, ∈, ≡, ∏, ✓, ✗
- Box-drawing chars in main(): `┌─┐ │ │ └─┘` and `═══`
- `__slots__` on classes where appropriate (TopologicalSpace, Presheaf)
- No mutable default arguments
- Functions return tuples of (bool, str) for verification results, matching the pattern of returning proof steps as strings (like `prove_two_neq_three()`)

---

## Execution Order

1. Create directory `sheaf/`
2. Write `sheaf/sheaf_theory.py` with all sections
3. Write `sheaf/test_sheaf_theory.py` with all test classes
4. Run `cd sheaf && python -m pytest test_sheaf_theory.py -v` (or `python -m unittest test_sheaf_theory -v`) to verify all tests pass
5. Run `python sheaf_theory.py` to verify the demo runs and produces educational output

## Summary of What to Build

| Component | Type | Lines (est.) |
|-----------|------|-------------|
| `TopologicalSpace` | class | ~80 |
| `Presheaf` | class | ~120 |
| `ConstantPresheaf` | subclass | ~20 |
| `make_function_sheaf()` | factory | ~30 |
| `make_constant_presheaf()` | factory | ~20 |
| `make_locally_constant_sheaf()` | factory | ~40 |
| `make_skyscraper_sheaf()` | factory | ~30 |
| `compute_stalk()` | function | ~25 |
| `check_equalizer()` | function | ~35 |
| `two_point_discrete()` | factory | ~10 |
| `sierpinski_space()` | factory | ~10 |
| `main()` | demo | ~120 |
| **Total `sheaf_theory.py`** | | **~550-650** |
| **Total `test_sheaf_theory.py`** | | **~300-400** |
