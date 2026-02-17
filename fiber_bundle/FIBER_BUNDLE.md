# Fiber Bundles — Local Products, Global Twists

> *"A fiber bundle is a space that is locally a product space, but globally
> may have a different topological structure."*  — Norman Steenrod,
> *The Topology of Fibre Bundles*

This document explains the mathematics behind
[`fiber_bundle.py`](fiber_bundle.py) and its applied companion
[`sync_bundle.py`](sync_bundle.py).  It is meant to be read alongside
the code — every definition and theorem here has a concrete, runnable
counterpart.

---

## Table of Contents

0. [The Big Idea in 30 Seconds](#0-the-big-idea-in-30-seconds)
1. [Base Spaces — Where Do the Fibers Live?](#1-base-spaces--where-do-the-fibers-live)
2. [Local Triviality — Looks Like a Product, Locally](#2-local-triviality--looks-like-a-product-locally)
3. [Transition Functions — The Gluing Instructions](#3-transition-functions--the-gluing-instructions)
4. [The Cocycle Condition — Consistency of Gluing](#4-the-cocycle-condition--consistency-of-gluing)
5. [Sections — Consistent Global Choices](#5-sections--consistent-global-choices)
6. [Parallel Transport and Holonomy — Walking Around the Loop](#6-parallel-transport-and-holonomy--walking-around-the-loop)
7. [Trivial vs Non-Trivial Bundles](#7-trivial-vs-non-trivial-bundles)
8. [Special Types of Fiber Bundles](#8-special-types-of-fiber-bundles)
9. [The Long Exact Sequence](#9-the-long-exact-sequence)
10. [Applied Example: Clock Synchronization](#10-applied-example-clock-synchronization)
11. [Connection to Sheaf Theory](#11-connection-to-sheaf-theory)
12. [Appendix: Notation and Symbols](#12-appendix-notation-and-symbols)

---

## 0. The Big Idea in 30 Seconds

Take a strip of paper and glue the short ends together.  If you glue them
the obvious way, you get a **cylinder**.  If you give one end a half-twist
before gluing, you get a **Möbius strip**.

Both are "locally" the same: cut either one open at any point and you see
a flat rectangle.  But **globally** they are profoundly different — the
cylinder has two sides; the Möbius strip has only one.

A **fiber bundle** is the mathematical formalization of this phenomenon:
a space that looks like a product (*base* × *fiber*) in every small
neighborhood, but may be twisted when you consider the whole thing.

The code in `fiber_bundle.py` constructs both the cylinder and the Möbius
strip as discrete fiber bundles over a circle, computes their transition
functions, sections, and holonomy — making the "twist" visible and
computable.  Then `sync_bundle.py` applies the same ideas to a practical
problem: clock synchronization on a network.

---

## 1. Base Spaces — Where Do the Fibers Live?

> **Code:** `class DiscreteCircle` (§1 in `fiber_bundle.py`)

### 1.1 The Discrete Circle

Our base space is a discretized circle S¹ with *n* points:

```
    0
  7   1
6       2
  5   3
    4
```

> **Code:** `DiscreteCircle(8)` constructs an 8-point circle.

The circle is the simplest space where non-trivial bundles exist.  A
line segment (contractible space) can only have trivial bundles, but
the circle has a "hole" that allows twisting.

### 1.2 The Two-Arc Cover

To define a fiber bundle, we need an **open cover** — a collection of
"patches" that tile the base space, with overlaps.  We use two arcs:

```
U₀ = {0, 1, 2, 3, 4}       (top arc)
U₁ = {4, 5, 6, 7, 0}       (bottom arc)
U₀ ∩ U₁ = {0, 4}           (two overlap components)
```

The overlap has **two connected components**: {0} on the right and {4}
on the left.  This two-component overlap is essential — it provides
two "gluing points" where we can make independent choices about how to
identify the fibers.  One component can use the identity while the other
uses a reflection, producing the twist.

---

## 2. Local Triviality — Looks Like a Product, Locally

> **Code:** `FiberBundle.local_trivialization()`, `FiberBundle.verify_local_triviality()`

### 2.1 The Definition

A fiber bundle (E, B, F, π) consists of:

- **E** — the total space
- **B** — the base space
- **F** — the fiber (the "model" space attached to each point)
- **π : E → B** — the projection map (a surjection)

The key property is **local triviality**: for each point b ∈ B, there
exists a neighborhood U ∋ b such that

```
π⁻¹(U) ≅ U × F
```

This means: over each patch, the bundle looks exactly like a product.

### 2.2 In Our Discrete Model

For the 8-point circle with fiber F = {-2, -1, 0, 1, 2}:

```
Total space: |E| = |B| × |F| = 8 × 5 = 40 points
```

Over each chart U_i, we have a **local trivialization**:

```
φ₀ : π⁻¹(U₀) → U₀ × F      (chart 0)
φ₁ : π⁻¹(U₁) → U₁ × F      (chart 1)
```

Both the cylinder and the Möbius strip have valid local trivializations.
They are identical locally — the difference is in how the charts are
**glued together** on the overlaps.

> **Code:** `verify_local_triviality()` checks that each trivialization
> is a valid bijection.

---

## 3. Transition Functions — The Gluing Instructions

> **Code:** `class TransitionData` (§2 in `fiber_bundle.py`)

### 3.1 What Are Transition Functions?

On the overlap U₀ ∩ U₁, every point has **two** chart descriptions.
The **transition function**

```
g₀₁ : U₀ ∩ U₁ → Aut(F)
```

tells us how to convert from one chart to the other.  At each overlap
point p, g₀₁(p) is an automorphism (bijection) of the fiber.

### 3.2 Cylinder vs Möbius Strip

For a Z₂ structure group acting on F = {-2, -1, 0, 1, 2}:

**Cylinder** (trivial bundle):
```
g₀₁(0) = identity:   f ↦ f
g₀₁(4) = identity:   f ↦ f
```

**Möbius strip** (non-trivial bundle):
```
g₀₁(0) = identity:    f ↦ f
g₀₁(4) = reflection:  f ↦ -f
```

The difference is at the single overlap point 4: identity vs reflection.
This one choice — identity or flip — determines the entire global
topology.

> **Code:** The factory functions `make_cylinder()` and `make_mobius_strip()`
> create these transition data.

### 3.3 The Key Insight

*Locally identical, but the gluing is different.*  Both bundles use the
same base, the same fiber, and the same charts.  The only difference is
the transition function at one overlap component.  Yet this tiny local
change produces a global topological distinction visible in holonomy,
sections, and (non-)orientability.

---

## 4. The Cocycle Condition — Consistency of Gluing

> **Code:** `TransitionData.verify_cocycle()`

### 4.1 The Condition

For a 2-chart cover, the cocycle condition is simply:

```
g₀₁(p) · g₁₀(p) = id    for all p ∈ U₀ ∩ U₁
```

This says: converting from chart 1 to chart 0 and back gives the
identity — the two chart descriptions are consistent.

For a 3-chart cover {U₀, U₁, U₂}, we'd also need:

```
g₀₁(p) · g₁₂(p) = g₀₂(p)    for all p ∈ U₀ ∩ U₁ ∩ U₂
```

This is the **triple overlap condition**.

### 4.2 Verification

Since g₁₀ is the inverse of g₀₁, the cocycle condition is automatically
satisfied.  The code verifies this explicitly:

```
Cocycle condition g_01 · g_10 = id verified ✓  (both bundles)
```

---

## 5. Sections — Consistent Global Choices

> **Code:** `class Section`, `find_all_global_sections()`, `find_nonvanishing_sections()` (§4 in `fiber_bundle.py`)

### 5.1 What Is a Section?

A **section** of a fiber bundle is a map s : B → E with π(s(b)) = b
for all b.  In other words, a section picks one point in each fiber,
consistently.

For a "flat" section (parallel-transported), the fiber coordinate is
constant within each chart, and the values transform via the transition
functions at chart boundaries.

### 5.2 The Crucial Difference

**Cylinder** (fiber = {-2, -1, 0, 1, 2}):
- 5 global sections (one for each constant fiber value)
- 4 non-vanishing sections (all except the zero section)
- ✓ Non-vanishing sections exist

**Möbius strip** (fiber = {-2, -1, 0, 1, 2}):
- 1 global section (the zero section only)
- 0 non-vanishing sections
- ✗ No non-vanishing sections exist!

**Principal Z₂ cylinder** (fiber = {+1, -1}):
- 2 global sections (constant +1, constant -1)
- ✓ Sections exist

**Principal Z₂ Möbius** (fiber = {+1, -1}):
- 0 global sections
- ✗ No sections at all!

### 5.3 Why the Möbius Strip Has No Non-Vanishing Section

For a global flat section with value v₀ in chart 0, the chart-1 value
is g₀₁(4)(v₀) = -v₀.  The holonomy constraint requires:

```
g₁₀(0)(g₀₁(4)(v₀)) = v₀
g₁₀(0)(-v₀) = v₀
-v₀ = v₀         (since g₁₀(0) = identity)
```

So v₀ must satisfy v₀ = -v₀, which means **v₀ = 0**.  The only global
section passes through zero — it cannot be non-vanishing.

For the principal bundle with fiber {+1, -1}, there is no element
satisfying f = -f, so **no global section exists at all**.

This is the "aha moment": the twist forces every section to pass through
zero.  For the principal bundle, there IS no zero, so no section is
possible.

> **Code:** `find_all_global_sections()` computes fixed points of the
> holonomy; `find_nonvanishing_sections()` filters for s(b) ≠ 0.

---

## 6. Parallel Transport and Holonomy — Walking Around the Loop

> **Code:** `parallel_transport()`, `compute_holonomy()`, `holonomy_group()` (§5 in `fiber_bundle.py`)

### 6.1 Parallel Transport

Start with a fiber element f at a base point b.  Walk along a path in
the base.  Within each chart, the "transported" value stays the same
(flat connection).  When you cross a chart boundary at an overlap point,
apply the transition function.

### 6.2 The Holonomy Map

Walking around a full loop and recording the total transformation
gives the **holonomy** — the group element that measures the cumulative
twist.

**Cylinder** (starting with +1 at point 0):
```
+1 → +1 → +1 → +1 → +1 → +1 → +1 → +1 → +1
                      (no twist anywhere)
```
Holonomy = identity.

**Möbius strip** (starting with +1 at point 0):
```
+1 → +1 → +1 → +1 → +1 → -1 → -1 → -1 → -1
                           ↑ twist at point 4
```
Holonomy = reflection (f ↦ -f).

### 6.3 The Holonomy Group

The **holonomy group** is generated by iterating the holonomy map:

- **Cylinder**: {id} — trivial group (order 1)
- **Möbius strip**: {id, reflection} ≅ Z₂ (order 2)

Going around twice in the Möbius strip gives -(-f) = f — the identity.
So the holonomy has order 2.

### 6.4 Why Holonomy Matters

The holonomy is the **global fingerprint** of the twist.  It is
invisible in any local chart (each chart looks like a product), but
is revealed by walking around the full loop.

- Trivial holonomy → the bundle is trivial (cylinder)
- Non-trivial holonomy → the bundle is twisted (Möbius strip)

> **Code:** `compute_holonomy(bundle)` returns a dict mapping each fiber
> element to its transported value after a full loop.

---

## 7. Trivial vs Non-Trivial Bundles

> **Code:** `FiberBundle.is_trivial()`, `compare_bundles()`

### 7.1 Comparison Table

| Property | Cylinder | Möbius Strip |
|---|---|---|
| Total space \|E\| | 40 | 40 |
| Fiber | {-2,-1,0,1,2} | {-2,-1,0,1,2} |
| Locally | U × F (product) | U × F (product) |
| Transition at {0} | identity | identity |
| Transition at {4} | identity | **reflection** |
| Holonomy | identity | **f ↦ -f** |
| Trivial? | ✓ Yes | ✗ No |
| # global sections | 5 | 1 |
| # non-vanishing sections | 4 | **0** |
| Orientable? | ✓ Yes | ✗ No |

### 7.2 What Makes a Bundle Trivial?

A bundle is **trivial** if it is isomorphic to the product B × F.
Equivalent conditions:

1. All transition functions can be conjugated to the identity
2. The holonomy is trivial (identity)
3. A global trivialization exists
4. (For principal bundles) A global section exists

For bundles over S¹ with structure group G, the isomorphism classes
are classified by π₁(B) / conjugation in G.  For G = Z₂ over S¹:
exactly **2** isomorphism classes — the cylinder and the Möbius strip.

---

## 8. Special Types of Fiber Bundles

> **Code:** Factory functions in §6 of `fiber_bundle.py`

### 8.1 Vector Bundles (Line Bundles)

A **vector bundle** has a vector space as fiber.  Our line bundle uses
F = {-2, -1, 0, 1, 2} as a discrete approximation to ℝ.  The structure
group acts by linear transformations (here, {±1} acting by multiplication).

> **Code:** `make_cylinder(n, fiber_size)`, `make_mobius_strip(n, fiber_size)`

The Möbius strip is the prototypical non-trivial real line bundle over S¹.

### 8.2 Principal Bundles

A **principal G-bundle** has the group G itself as fiber, with G acting
on itself by left multiplication.  For G = Z₂ = {+1, -1}:

> **Code:** `make_principal_cylinder()`, `make_principal_mobius()`

Key property: a principal bundle is trivial **if and only if** it
admits a global section.  This gives a clean obstruction-theoretic test.

### 8.3 Covering Spaces

A **covering space** is a fiber bundle with discrete fiber.  The simplest
non-trivial example is the double cover z ↦ z² of S¹:

> **Code:** `make_double_cover()` — same as the principal Möbius bundle

The total space is a cycle of length 2n mapping 2-to-1 onto the base
cycle of length n.  It is connected (unlike the trivial double cover,
which has two disjoint copies).

### 8.4 Klein Bottle Bundle

> **Code:** `make_klein_bottle_bundle()`

The Klein bottle can be viewed as a circle bundle over S¹ — a "twisted"
analog of the torus (which is S¹ × S¹).  The transition function
reflects the fiber circle at one overlap component.

---

## 9. The Long Exact Sequence

The **long exact homotopy sequence** of a fiber bundle F → E → B
connects the homotopy groups of fiber, total space, and base:

```
... → π_n(F) → π_n(E) → π_n(B) → π_{n-1}(F) → ... → π_0(F) → π_0(E) → π_0(B) → 0
```

For the double cover (principal Z₂-bundle over S¹):

```
... → π_1({±1}) → π_1(E) → π_1(S¹) → π_0({±1}) → π_0(E) → π_0(S¹)
           0    →   ℤ     →   ℤ    →    ℤ₂     →    0    →    0
```

The connecting map π₁(S¹) → π₀({±1}) is the map ℤ → ℤ₂ sending
n ↦ n mod 2.  Its non-triviality reflects the non-triviality of
the bundle.

Our discrete model doesn't compute homotopy groups directly, but the
holonomy and section obstruction capture the same information at the
π₁ level.

---

## 10. Applied Example: Clock Synchronization

> **Code:** `sync_bundle.py` — the entire module is a worked application
> of fiber bundle ideas.

### 10.1 The Setup

Four nodes form a ring network, each edge carrying a measured time
offset:

```
  A ──(+3)── B
  |           |
(+3)       (+2)
  |           |
  D ──(+4)── C
```

### 10.2 The Fiber Bundle Model

| Clock Network | Fiber Bundle |
|---|---|
| Nodes {A, B, C, D} | Base space B |
| Clock values ℤ₁₂ | Fiber F |
| Pairwise offsets | Transition functions |
| Loop offset sum | Holonomy |
| Global time assignment | Global section |
| Synchronizable? | Bundle trivial? |

### 10.3 Consistent Network → Trivial Bundle

Offsets: A→B = +3, B→C = +2, C→D = +4, D→A = +3.
Loop holonomy: 3 + 2 + 4 + 3 = 12 ≡ 0 (mod 12).  ✓

Global assignment: A=0, B=3, C=5, D=9.

### 10.4 Inconsistent Network → Twisted Bundle

Offsets: A→B = +3, B→C = +2, C→D = +4, D→A = +4.
Loop holonomy: 3 + 2 + 4 + 4 = 13 ≡ 1 (mod 12).  ✗

No consistent global time exists!  The bundle is twisted — like a
Möbius strip for clocks.

> **Code:** `make_consistent_network()`, `make_inconsistent_network()`,
> `find_obstruction_cycles()`, `diagnose_sync_failure()`

---

## 11. Connection to Sheaf Theory

Fiber bundles and sheaves are deeply connected:

1. **Sections of a fiber bundle form a sheaf** on the base space.
   Local sections always exist (by local triviality), and they
   satisfy the gluing axiom (compatible local sections patch together).

2. **The obstruction to a global section** is a cohomological invariant.
   For bundles over S¹ with structure group G, it lives in H¹(S¹; G).
   For G = Z₂: H¹(S¹; Z₂) = Z₂, giving exactly two bundle types.

3. **The transition functions are a Čech 1-cocycle** in the sense of
   sheaf cohomology.  The cocycle condition (§4) is exactly the
   condition for a Čech cochain to be a cocycle.

4. **Trivial bundle ↔ coboundary.**  The bundle is trivial iff the
   cocycle is a coboundary — i.e., the transition functions can be
   absorbed into a change of local trivializations.

In the code, the sheaf module (`sheaf/sheaf_theory.py`) works with
sections over open sets and checks locality + gluing.  The fiber bundle
module works with transition functions and checks cocycle conditions.
Both capture the same local-to-global principle from complementary
angles.

> See also [`SHEAF_THEORY.md`](../sheaf/SHEAF_THEORY.md) for the full
> treatment of sheaf theory.

---

## 12. Appendix: Notation and Symbols

| Symbol | Meaning | Code Equivalent |
|---|---|---|
| E | Total space of the bundle | `bundle.total_space` |
| B | Base space | `bundle.circle.points` |
| F | Fiber (typical fiber) | `bundle.fiber` |
| π : E → B | Projection map | `bundle.projection()` |
| π⁻¹(b) | Fiber over point b | `bundle.fiber_over(b)` |
| U₀, U₁ | Charts (open cover of B) | `circle.u0`, `circle.u1` |
| g₀₁ | Transition function U₀∩U₁ → Aut(F) | `transitions.g_01` |
| g₁₀ | Inverse transition | `transitions.g_10` |
| S¹ | Circle (base space) | `DiscreteCircle(n)` |
| Z₂ | Cyclic group of order 2 | `{identity, reflection}` |
| ℤ_n | Integers mod n | `range(n)` with mod arithmetic |
| Aut(F) | Automorphisms of fiber | Bijections F → F |
| s : B → E | Section | `Section(bundle, values)` |
| ≅ | Isomorphism | `is_trivial()` check |
| ⊔ | Disjoint union | Used in total space construction |
| ✓ | Verification passed | Printed in demo output |
| ✗ | Verification failed | Printed in demo output |
| ∅ | Empty set | `frozenset()` |
| ∩ | Intersection | `&` (frozenset) |
| ∪ | Union | `\|` (frozenset) |
| ⊆ | Subset | `<=` (frozenset) |
| ∈ | Element of | `in` |
