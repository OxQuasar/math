# Sheaf Theory — From Local Data to Global Truths

> *"A sheaf is a tool for tracking locally defined data attached to the open
> sets of a topological space."*  — Saunders Mac Lane & Ieke Moerdijk,
> *Sheaves in Geometry and Logic*

This document explains the mathematics behind
[`sheaf_theory.py`](sheaf_theory.py) and its applied companion
[`sensor_sheaf.py`](sensor_sheaf.py).  It is meant to be read alongside
the code — every definition and theorem here has a concrete, runnable
counterpart.

---

## Table of Contents

0. [The Big Idea in 30 Seconds](#0-the-big-idea-in-30-seconds)
1. [Topological Spaces — What Does "Local" Mean?](#1-topological-spaces--what-does-local-mean)
2. [Presheaves — Assigning Data to Regions](#2-presheaves--assigning-data-to-regions)
3. [The Sheaf Axioms — Locality and Gluing](#3-the-sheaf-axioms--locality-and-gluing)
4. [Concrete Examples and the "Aha" Moment](#4-concrete-examples-and-the-aha-moment)
5. [Stalks and Germs — Zooming In to a Point](#5-stalks-and-germs--zooming-in-to-a-point)
6. [The Equalizer Diagram — One Equation to Rule Them All](#6-the-equalizer-diagram--one-equation-to-rule-them-all)
7. [Why Mathematicians Care](#7-why-mathematicians-care)
8. [Applied Example: Sensor Networks](#8-applied-example-sensor-networks)
9. [Appendix: Notation and Symbols](#9-appendix-notation-and-symbols)

---

## 0. The Big Idea in 30 Seconds

Imagine you are assembling a jigsaw puzzle.  Each piece carries a fragment
of the picture (local data).  When two pieces overlap, the picture on the
overlap must agree (compatibility).  If every pair of touching pieces agrees,
you can snap them all together into a complete picture (gluing).

A **sheaf** is the mathematical axiom system that guarantees this
"local-to-global" assembly works.  It tells you:

1. **Locality** — if two candidate pictures agree on every piece, they must
   be the same picture.
2. **Gluing** — if you have a piece for every region and they all agree on
   overlaps, then a single global picture exists.

The code in `sheaf_theory.py` builds this up from scratch on finite spaces
small enough to check every axiom by brute force.  Then `sensor_sheaf.py`
applies it to a tangible scenario: temperature sensors with overlapping
coverage areas.

---

## 1. Topological Spaces — What Does "Local" Mean?

> **Code:** `class TopologicalSpace` (§1 in `sheaf_theory.py`)

### 1.1 What Is a Topology?

Before we can talk about "local" data we need to say what "local" means.
A **topological space** is a set *X* together with a collection *τ* of
subsets — the **open sets** — that serve as the "observable regions."

The rules are:

| Axiom | Meaning |
|-------|---------|
| ∅ ∈ τ  and  X ∈ τ | The empty region and the whole space are observable. |
| τ is closed under union | Merging any family of observable regions yields an observable region. |
| τ is closed under finite intersection | The overlap of any two observable regions is observable. |

In the code, `TopologicalSpace.__init__` validates all three axioms.
If you pass in a collection that violates any of them, it raises a
`ValueError` with a diagnostic message.

### 1.2 Our Running Example: The Two-Point Discrete Space

```
X = {p, q}
τ = { ∅, {p}, {q}, {p,q} }
```

> **Code:** `two_point_discrete()`

This is the **discrete topology**: every subset is open.  It is the
smallest example where the constant presheaf dramatically fails to be a
sheaf (because `{p,q}` is disconnected).

A picture of the inclusion poset:

```
        {p, q}
       /      \
    {p}        {q}
       \      /
          ∅
```

Every arrow points upward by inclusion (⊆).  The sheaf machinery
will assign data to each node and restriction maps to each arrow.

> In [§8](#8-applied-example-sensor-networks), we build a richer topology
> from sensor coverage areas — the same axioms apply, but with more points
> and a more interesting structure of overlaps.

### 1.3 The Sierpiński Space

```
X = {0, 1}
τ = { ∅, {1}, {0,1} }
```

> **Code:** `sierpinski_space()`

Here `{0}` is **not** open — point 0 is "hidden."  The only way to observe
0 is to observe the entire space.  This makes {0,1} **connected** (no
separation into two disjoint non-empty open sets), which changes the sheaf
behaviour — see §4.

### 1.4 Covers and Connected Components

An **open cover** of *U* is a family of open sets {*U_i*} with
⋃ *U_i* = *U*.  The code method `open_covers(U)` enumerates all such
covers (including the trivial cover [*U*]).

**Critical edge case:** the empty set ∅ is covered by the
**empty family** `[]`.  (The union of zero sets is ∅.)  This
seemingly pedantic point is the key to why the constant presheaf breaks —
see §3.1.

The **connected components** of *U* are the maximal subsets that cannot
be split into two disjoint non-empty open pieces.  On the discrete space,
{p,q} has two components {p} and {q}.  On the Sierpiński
space, {0,1} is one component (connected).

> **Code:** `connected_components(U)` uses a union-find algorithm over
> the subspace topology on *U*.

---

## 2. Presheaves — Assigning Data to Regions

> **Code:** `class Presheaf` (§2 in `sheaf_theory.py`)

### 2.1 The Definition

A **presheaf** *F* on a topological space (*X*, *τ*) assigns:

- to each open set *U* ∈ *τ*, a set *F*(*U*) called the **sections over *U***;
- to each inclusion *V* ⊆ *U*, a function
  res(*U*,*V*) : *F*(*U*) → *F*(*V*) called the **restriction map**.

Think of *F*(*U*) as "all possible observations of the phenomenon over the
region *U*," and restriction as "zooming in" — if you observe something
over a large region, you can always restrict your view to a sub-region.

These assignments must satisfy two **functor laws**:

```
Identity:      res(U, U)(s) = s              for all s ∈ F(U)
Composition:   res(V, W)(res(U, V)(s)) = res(U, W)(s)   for W ⊆ V ⊆ U
```

The identity law says "restricting to the same region does nothing."
The composition law says "restricting in two steps is the same as
restricting in one."

> **Code:** `verify_functoriality()` exhaustively checks both laws.

### 2.2 Section Representation in the Code

In `sheaf_theory.py`, a section over *U* is a `frozenset` of
`(point, value)` pairs — i.e., a function from the points of *U* to some
value set.  The unique section over ∅ is `frozenset()` (the
empty function).

Restriction is simply domain restriction: drop any `(point, value)` pair
where `point ∉ V`.

```python
def restrict(self, U, V, section):
    return frozenset((pt, val) for pt, val in section if pt in V)
```

### 2.3 A Presheaf Is NOT Necessarily a Sheaf

A presheaf only needs to satisfy the functor laws (identity + composition).
It says **nothing** about whether local data can be glued into global data.
That is what the sheaf axioms add — and the constant presheaf will show us
why they matter.

---

## 3. The Sheaf Axioms — Locality and Gluing

> **Code:** `check_locality()`, `check_gluing()`, `is_sheaf()` in class `Presheaf`

A presheaf *F* is a **sheaf** if, for every open set *U* and every
open cover {*U_i*} of *U*, two axioms hold:

### 3.1 Axiom 1: Locality (Uniqueness)

> **If two sections agree on every piece, they are the same section.**

Formally: if *s*, *t* ∈ *F*(*U*) and
res(*U*, *U_i*)(*s*) = res(*U*, *U_i*)(*t*) for all *i*, then *s* = *t*.

**Intuition.** You cannot have two different global pictures that look
identical on every patch.  If someone shows you a jigsaw puzzle and claims
"there are two different ways to read this picture," but every piece looks
the same, then the two readings are actually identical.

**The empty-cover trap.** When *U* = ∅, the only cover is the
empty family `[]`.  The condition "for every *U_i* in the cover" becomes
vacuously true — so *every* pair of sections agrees.  Therefore locality
forces |*F*(∅)| ≤ 1.

This is where the constant presheaf dies: it assigns *F*(∅) = *A*,
which has |*A*| > 1 elements.

> **Code:** `check_locality(U, cover)` iterates over all pairs of
> sections and checks the condition.  It correctly handles the
> vacuous-truth case on ∅.

### 3.2 Axiom 2: Gluing (Existence)

> **Compatible local data can always be assembled into global data.**

Formally: given a family {*s_i* ∈ *F*(*U_i*)} that is **compatible**
(meaning res(*U_i*, *U_i* ∩ *U_j*)(*s_i*) =
res(*U_j*, *U_i* ∩ *U_j*)(*s_j*) for all *i*, *j*),
there exists *s* ∈ *F*(*U*) with res(*U*, *U_i*)(*s*) = *s_i* for
all *i*.

**Intuition.** If you have puzzle pieces that agree on every overlap, you
can always snap them together.  The sheaf promises that the global picture
exists.

**Together with locality**, gluing gives a *unique* global section.
Locality says "at most one"; gluing says "at least one."

> In the sensor network example ([§8](#8-applied-example-sensor-networks)),
> gluing means: if sensors agree on their overlaps, there exists a single
> global temperature reading consistent with all of them.

> **Code:** `check_gluing(U, cover)` enumerates all compatible families
> (using `itertools.product`) and checks that each one lifts to a global
> section.

### 3.3 Summary Table

| | What it guarantees | What it prevents |
|---|---|---|
| **Locality** | At most one global section matches a given local picture | Two distinct sections that are indistinguishable locally |
| **Gluing** | At least one global section exists for every compatible family | Locally consistent data with no global realization |

---

## 4. Concrete Examples and the "Aha" Moment

This section follows the **story arc** of the code:

```
Constant presheaf  ──→  FAILS!  ──→  Why?  ──→  Locally constant sheaf  ──→  WORKS!
```

### 4.1 The Function Sheaf (Always a Sheaf)

> **Code:** `make_function_sheaf(space, value_set)`

*F*(*U*) = { *f* : *U* → *V* } — all functions from *U* to a fixed value set *V*.

On the two-point discrete space with *V* = {0, 1}:

```
F(∅)      = { ∅→∅ }                    — 1 section  (2⁰)
F({p})    = { p↦0, p↦1 }              — 2 sections (2¹)
F({q})    = { q↦0, q↦1 }              — 2 sections (2¹)
F({p,q})  = { (p↦0,q↦0), (p↦0,q↦1),
              (p↦1,q↦0), (p↦1,q↦1) }  — 4 sections (2²)
```

Restriction is domain restriction.  This is **always** a sheaf — the code
confirms this with `is_sheaf() → (True, [])`.

### 4.2 The Constant Presheaf (Breaks!)

> **Code:** `make_constant_presheaf(space, A)`, `class ConstantPresheaf`

The naïve idea: assign the same set *A* to every open set, and make all
restriction maps the identity.

*F*(*U*) = *A* for all *U*,  res(*U*,*V*) = id

On the two-point discrete space with *A* = {0, 1}:

```
F(∅)      = {0, 1}     ← PROBLEM!
F({p})    = {0, 1}
F({q})    = {0, 1}
F({p,q})  = {0, 1}
```

#### Failure 1: Locality Dies on ∅

The empty set is covered by the empty family `[]`.  Pick sections 0
and 1 in *F*(∅) = {0, 1}.  The locality condition asks:

> "Do 0 and 1 agree on every *U_i* in the cover?"

There are **no** *U_i*'s in the empty cover, so the answer is **vacuously
yes**.  But 0 ≠ 1!  Two distinct sections agree on every piece (there
are no pieces), violating locality.

```
Locality check on ∅ with cover []:
  Sections 0 and 1 vacuously agree on every element
  of the empty cover, yet 0 ≠ 1.  ✗ FAILS
```

#### Why This Matters Philosophically

The failure at ∅ is not a technicality — it reveals a real
incoherence.  A sheaf's *F*(∅) should have exactly one element:
it represents "the unique way to observe nothing."  The constant presheaf
says there are |*A*| ways to observe nothing, which is nonsensical.

#### Failure 2: Gluing Trouble on Disconnected Sets

Even if we "fixed" *F*(∅), there is a deeper problem.  Consider
the cover {p} ∪ {q} = {p,q}.  In the constant presheaf, we
can pick section 0 on {p} and section 1 on {q}.  The overlap
{p} ∩ {q} = ∅, so compatibility is vacuous.  But any
section on {p,q} must restrict (via the identity map!) to the
**same** value on both {p} and {q} — we can never glue 0 and 1
into a single global section.

*(In the current code, the compatibility check for the constant presheaf
with identity restriction forces compatible families to pick the same
value, so gluing passes vacuously.  The real pathology is locality.)*

### 4.3 The Locally Constant Sheaf (The Fix!)

> **Code:** `make_locally_constant_sheaf(space, A)`

The **sheafification** of the constant presheaf replaces bare values with
**locally constant functions** — functions *f* : *U* → *A* that are constant
on each connected component of *U*.

```
F(∅)      = { ∅→∅ }                                    — 1 section  ✓
F({p})    = { p↦0, p↦1 }                              — 2 sections
F({q})    = { q↦0, q↦1 }                              — 2 sections
F({p,q})  = { (p↦0,q↦0), (p↦0,q↦1),
              (p↦1,q↦0), (p↦1,q↦1) }                  — 4 sections
```

Now *F*(∅) has exactly one element (the empty function), so
locality on ∅ is satisfied.  And *F*({p,q}) has four sections
— one for each independent choice on the two connected components
{p} and {q} — so gluing works:

```
Section 0 on {p}  +  Section 1 on {q}  →  glues to  (p↦0, q↦1)  ✓
```

**On the Sierpiński space**, {0,1} is connected, so the locally
constant sheaf has |*F*({0,1})| = |*A*| = 2 (just constant functions),
not |*A*|² = 4.  Connectivity constrains the sections.

The code confirms: `is_sheaf() → (True, [])`.

### 4.4 The Skyscraper Sheaf (Data at a Point)

> **Code:** `make_skyscraper_sheaf(space, point, A)`

*F*(*U*) = *A* if the special point *p* ∈ *U*, otherwise *F*(*U*) = {*} (a
singleton).  All the interesting data lives at one point; everywhere else,
the sheaf is trivial.

This is always a sheaf, and it illustrates how sheaves can model
**localized** phenomena — data concentrated at a single location.

### 4.5 Comparison Table

| Presheaf | *F*(∅) | *F*({p,q}) on discrete | Is a sheaf? |
|----------|--------|------------------------|-------------|
| Function sheaf | {∅→∅} (1 element) | All functions {p,q} → V | ✓ Always |
| Constant presheaf | *A* (|*A*| elements) | *A* | ✗ Fails locality |
| Locally constant | {∅→∅} (1 element) | *A*^(components) | ✓ Always |
| Skyscraper at *p* | {*} (1 element) | *A* (since *p* ∈ {p,q}) | ✓ Always |

---

## 5. Stalks and Germs — Zooming In to a Point

> **Code:** `compute_stalk(presheaf, point)` (§4 in `sheaf_theory.py`)

### 5.1 The Idea

A **stalk** at a point *x* captures "what the sheaf looks like
infinitesimally close to *x*."  Formally:

```
F_x = lim  F(U)
      ─→
     U ∋ x
```

This is a **direct limit** (colimit) over all open neighborhoods of *x*.
Two sections *s* ∈ *F*(*U*) and *t* ∈ *F*(*V*) define the same **germ** at *x*
if they agree on some smaller neighborhood *W* ⊆ *U* ∩ *V*.

### 5.2 Simplification for Finite Spaces

In a finite topological space, every point has a **smallest open
neighborhood** *U*_min(*x*) — the intersection of all open sets containing
*x* (a finite intersection, hence open).

This means the direct limit collapses:

```
F_x  ≅  F(U_min(x))
```

No equivalence classes needed!  Every germ is fully determined by its
value on the minimal neighborhood.

### 5.3 Examples

**Discrete space {p, q}:**
- *U*_min(p) = {p}, so stalk at p = *F*({p})
- *U*_min(q) = {q}, so stalk at q = *F*({q})

**Sierpiński space {0, 1}:**
- *U*_min(1) = {1}, so stalk at 1 = *F*({1})
- *U*_min(0) = {0, 1}, so stalk at 0 = *F*({0, 1})

Point 0 is "coarser" — you need to see the whole space to observe it.
Its stalk is correspondingly richer.

---

## 6. The Equalizer Diagram — One Equation to Rule Them All

> **Code:** `check_equalizer(presheaf, U, cover)` (§5 in `sheaf_theory.py`)

### 6.1 The Diagram

The sheaf condition can be expressed as a single algebraic statement: the
following sequence is **exact** (i.e., the first arrow is the equalizer of
the two parallel arrows):

```
                      e
              ┌────────────→
0 → F(U) ──→ │ ∏ F(Uᵢ)      ∏ F(Uᵢ ∩ Uⱼ)
              └────────────→
                      f
```

where:
- The first arrow sends *s* ↦ (res(*U*, *U_i*)(*s*))_i
- *e* sends (*s_i*)_i ↦ (res(*U_i*, *U_i* ∩ *U_j*)(*s_i*))_{i,j}
- *f* sends (*s_i*)_i ↦ (res(*U_j*, *U_i* ∩ *U_j*)(*s_j*))_{i,j}


### 6.2 What the Diagram Says

The **equalizer** of $e$ and $f$ is $\{ x \in \prod F(U_i) : e(x) = f(x) \}$
— exactly the set of **compatible families**.

The sheaf condition says: the first arrow is an **isomorphism** onto this
equalizer.  In other words:

- **Injective** (= locality): distinct sections in $F(U)$ map to distinct
  tuples in $\prod F(U_i)$.
- **Surjective onto the equalizer** (= gluing): every compatible family
  comes from some section in $F(U)$.

### 6.3 Concrete Calculation

For the function sheaf on $\{p,q\}$ with cover $[\{p\}, \{q\}]$:

```
0 → F({p,q}) → F({p}) × F({q}) ⇉ F(∅)
```

The product $F(\{p\}) \times F(\{q\})$ has $2 \times 2 = 4$ elements.
The equalizer condition checks that $\operatorname{res}(\{p\}, \emptyset)(s_p) =
\operatorname{res}(\{q\}, \emptyset)(s_q)$.  Since $F(\emptyset)$ has only
one element (the empty function), all pairs are compatible.  And $F(\{p,q\})$
has exactly $4$ sections — one for each pair.  The first arrow is a
bijection.  ✓

> **Code:** `check_equalizer()` builds the product, computes both maps $e$
> and $f$, finds the equalizer, and checks that the first arrow's image
> matches.

---

## 7. Why Mathematicians Care

Sheaves formalize the **local-to-global principle** that appears throughout
mathematics:

| Domain | Sheaf | Sections over $U$ |
|--------|-------|-------------------|
| **Complex analysis** | Sheaf of holomorphic functions | Holomorphic functions $f : U \to \mathbb{C}$ |
| **Differential geometry** | Sheaf of smooth functions | $C^\infty$ functions on $U$ |
| **Algebraic geometry** | Structure sheaf $\mathcal{O}_X$ | Regular functions on $U$ |
| **Logic** | Sheaf semantics (Kripke–Joyal) | Truth values relative to "stages of knowledge" |
| **Data science / TDA** | Sheaves on cell complexes | Sensor readings on overlapping regions |

In each case, the sheaf axioms guarantee that consistent local
observations assemble into a coherent global picture — and that the
assembly is unique.

### 7.1 Sheafification: Repairing a Broken Presheaf

Not every presheaf is a sheaf.  The constant presheaf demonstrates this.
But there is a universal repair procedure called **sheafification**: given
any presheaf $F$, there is a "closest" sheaf $F^+$ and a canonical map
$F \to F^+$.  In our example:

```
Constant presheaf  ──sheafification──→  Locally constant sheaf
    F(U) = A                              F(U) = { locally constant f : U → A }
```

The code demonstrates this concretely: `make_constant_presheaf` builds the
broken presheaf; `make_locally_constant_sheaf` builds its sheafification.

### 7.2 From Finite to Infinite

Our code uses finite topological spaces (4 open sets, 2 points), which lets
us check every axiom by exhaustive enumeration.  In "real" mathematics, the
spaces are infinite and uncountable — you cannot enumerate all covers.
Instead, proofs use universal properties and categorical arguments.  But the
*ideas* are identical: locality and gluing, covers and compatibility,
restriction and stalks.  The finite examples here are a faithful miniature
of the full theory.

---

## 8. Applied Example: Sensor Networks

> **Code:** `sensor_sheaf.py` — the entire module is a worked application
> of the abstract machinery from `sheaf_theory.py`.

Everything in §1–§7 was built on toy spaces with two points.  Now we
apply the same axioms to a scenario with real-world flavour: **temperature
sensors with overlapping coverage areas**.

### 8.1 The Setup

Five locations along a corridor are monitored by three sensors:

```
Location:  1 ── 2 ── 3 ── 4 ── 5
Sensor A:  ╰─────────╯
Sensor B:       ╰─────────╯
Sensor C:                 ╰────╯
```

| Sensor | Coverage region | Readings (°C) |
|--------|----------------|---------------|
| A | {1, 2, 3} | 1↦20, 2↦22, 3↦25 |
| B | {2, 3, 4} | 2↦22, 3↦25, 4↦28 |
| C | {4, 5} | 4↦28, 5↦30 |

The overlaps are A ∩ B = {2, 3} and B ∩ C = {4}.  In the consistent
scenario above, the sensors agree on every shared point.

### 8.2 From Sensors to Topology

> **Code:** `topology_from_covers(points, cover_sets)`

The sensor regions are the "basic open sets."  To build a valid topology
we close them under union and intersection (repeatedly, until stable):

```
∅                  (empty set — always open)
{4}                = B ∩ C
{2, 3}             = A ∩ B
{4, 5}             = Sensor C
{1, 2, 3}          = Sensor A
{2, 3, 4}          = Sensor B
{1, 2, 3, 4}       = A ∪ B
{2, 3, 4, 5}       = B ∪ C
{1, 2, 3, 4, 5}    = A ∪ B ∪ C  (whole space)
```

Nine open sets in total.  The inclusion poset looks like this:

```
              {1,2,3,4,5}
             /     |      \
      {1,2,3,4}  {2,3,4,5}
        /    \    /    \
  {1,2,3}  {2,3,4}  {4,5}
        \    / \    /
        {2,3}  {4}
           \  /
            ∅
```

Compare this to the two-point discrete poset from §1.2 — same idea,
richer structure.

### 8.3 From Sensors to Presheaf

> **Code:** `make_sensor_presheaf(space, sensor_regions, sensor_readings)`

Each sensor S with region R contributes exactly **one** canonical section
on R — its reading, stored as a frozenset of (point, value) pairs.  For an
arbitrary open set U, the sections *F*(*U*) are all functions
*f* : *U* → ℤ satisfying two constraints:

1. **Per-point**: *f*(*p*) must be a value that at least one covering
   sensor reports for *p*.
2. **Per-sensor**: for every sensor region *R* ⊆ *U*, the restriction
   of *f* to *R* must equal that sensor's canonical reading on *R*.

Constraint 2 is the key.  It says that a section over a large region
must be *simultaneously* consistent with every sensor whose entire
coverage area fits inside it.

### 8.4 Consistent Sensors — A Working Sheaf

> **Code:** `make_consistent_scenario()`

When sensors agree on overlaps, every point has exactly one allowed value.
The presheaf has a unique section on each open set, and the sheaf axioms
pass:

| Open set *U* | \|*F*(*U*)\| | The section |
|---|---|---|
| ∅ | 1 | (empty function) |
| {4} | 1 | 4↦28 |
| {2, 3} | 1 | 2↦22, 3↦25 |
| {4, 5} | 1 | 4↦28, 5↦30 |
| {1, 2, 3} | 1 | 1↦20, 2↦22, 3↦25 |
| {2, 3, 4} | 1 | 2↦22, 3↦25, 4↦28 |
| {1, 2, 3, 4} | 1 | 1↦20, 2↦22, 3↦25, 4↦28 |
| {2, 3, 4, 5} | 1 | 2↦22, 3↦25, 4↦28, 5↦30 |
| {1, 2, 3, 4, 5} | 1 | 1↦20, 2↦22, 3↦25, 4↦28, 5↦30 |

There is exactly one global section — the sensors' local readings glue
into a unique, coherent temperature map.  `is_sheaf()` returns `(True, [])`.

**Gluing in action.**  Take the cover [{1,2,3}, {4,5}] of the full space.
Sensor A provides a section on {1,2,3}; sensor C provides one on {4,5}.
Their overlap {1,2,3} ∩ {4,5} = ∅, so compatibility is vacuously
satisfied.  The glued global section is the union:
1↦20, 2↦22, 3↦25, 4↦28, 5↦30.  ✓

**Stalks.** Every location has exactly one germ in its stalk — the
unique temperature reading at that point.  This reflects the fact that no
sensor disagrees about what any point's value should be.

### 8.5 Faulty Sensor — The Sheaf Detects It

> **Code:** `make_inconsistent_scenario()`

Now suppose Sensor B is faulty:

| Sensor | Readings |
|--------|----------|
| A | 1↦20, 2↦**22**, 3↦25 |
| B | 2↦**23**, 3↦25, 4↦**27** ← faulty! |
| C | 4↦**28**, 5↦30 |

The conflicts:

- A ∩ B = {2, 3}: A says 2↦22, B says 2↦23 — **disagree on point 2!**
- B ∩ C = {4}: B says 4↦27, C says 4↦28 — **disagree on point 4!**

What happens to the presheaf?

| Open set *U* | \|*F*(*U*)\| | Why |
|---|---|---|
| ∅ | 1 | Always one empty function |
| {4} | 2 | B says 27, C says 28 — no sensor region ⊆ {4}, so both allowed |
| {2, 3} | 2 | A says (22,25), B says (23,25) — both allowed |
| {4, 5} | 1 | Sensor C's region ⊆ {4,5}, so C's reading is forced |
| {1, 2, 3} | 1 | Sensor A's region ⊆ {1,2,3}, so A's reading is forced |
| {2, 3, 4} | 1 | Sensor B's region ⊆ {2,3,4}, so B's reading is forced |
| {1, 2, 3, 4} | **0** | Must match A on {1,2,3} (pt 2 = 22) AND B on {2,3,4} (pt 2 = 23). Impossible! |
| {2, 3, 4, 5} | **0** | Must match B on {2,3,4} (pt 4 = 27) AND C on {4,5} (pt 4 = 28). Impossible! |
| {1, 2, 3, 4, 5} | **0** | Both conflicts apply. No valid section exists. |

The zeroes are the mathematical signature of inconsistency.  Any open set
large enough to contain two conflicting sensor regions has an empty section
set — the constraints are unsatisfiable.

#### The Gluing Failure

Consider the cover [{2,3}, {4,5}] of {2,3,4,5}.  Pick sections:

- *s*₁ = {(2,23), (3,25)} ∈ *F*({2,3})   (Sensor B's reading)
- *s*₂ = {(4,28), (5,30)} ∈ *F*({4,5})   (Sensor C's reading)

Their overlap is {2,3} ∩ {4,5} = ∅, so compatibility is vacuously
satisfied — this is a valid compatible family.  But *F*({2,3,4,5}) = ∅.
There is **no** global section to glue them into.

```
Gluing fails on U={2, 3, 4, 5}:
  compatible family ({(2,23),(3,25)}, {(4,28),(5,30)})
  on cover [{2,3}, {4,5}] has no global section.  ✗
```

The code reports 9 such failures across different open sets and covers.
Every failure traces back to the same root cause: Sensor B's readings
conflict with both its neighbours.

#### Functoriality Still Holds

Despite the gluing failure, the presheaf is still a valid presheaf —
`verify_functoriality()` returns `True`.  The functor laws (identity and
composition of restriction maps) are a weaker condition than the sheaf
axioms.  The presheaf faithfully records the sensor data; it just cannot
*glue* that data into a consistent global picture.

### 8.6 Diagnosing the Problem

> **Code:** `identify_conflicts()`, `diagnose_inconsistency()`

The sheaf check tells you *that* something is wrong.  Two companion
functions tell you *where*:

- `identify_conflicts(sensor_regions, sensor_readings)` compares every
  pair of sensors on their overlap and reports pointwise disagreements:

  ```
  Sensors A and B disagree on point 2: A reads 22, B reads 23
  Sensors B and C disagree on point 4: B reads 27, C reads 28
  ```

- `diagnose_inconsistency(presheaf)` runs `is_sheaf()` and returns the
  list of axiom failures — each one names the open set, the cover, and
  the compatible family that could not be glued.

Together these give a complete diagnostic: the abstract sheaf machinery
pinpoints the structural failure, and the sensor-level analysis identifies
the faulty device.

### 8.7 The Dictionary

The sensor network is a concrete instance of every abstract concept from
§1–§7:

| Abstract concept | Sensor interpretation |
|---|---|
| Topological space *X* | 5 locations {1, 2, 3, 4, 5} |
| Open sets *τ* | Sensor coverage areas + closures under ∪ and ∩ |
| Presheaf *F*(*U*) | Temperature readings over region *U* |
| Section *s* ∈ *F*(*U*) | A function assigning a temperature to each point in *U* |
| Restriction res(*U*,*V*) | Read a sub-region of sensor data |
| Canonical section on *R* | Sensor S's own reading on its region *R* |
| Locality axiom | No phantom duplicate readings |
| Gluing axiom | Consistent sensors ⟹ unique global temperature map |
| Stalk *F_x* | The set of possible temperature values at location *x* |
| Sheaf failure | Faulty sensor detected — conflicting constraints on overlaps |

The sheaf axioms are not abstract formalism for its own sake.  They are
a **precise, computable test for data consistency**.  When sensors agree
on overlaps, the local-to-global principle guarantees a unique coherent
picture.  When they don't, sheaf theory tells you exactly where and why
the assembly fails.

---

## 9. Appendix: Notation and Symbols

| Symbol | Meaning | Code equivalent |
|--------|---------|-----------------|
| $X$ | The underlying set of points | `space.points` |
| $\tau$ | The topology (collection of open sets) | `space.open_sets` |
| $F(U)$ | Sections of presheaf $F$ over open set $U$ | `presheaf.sections[U]` |
| $\operatorname{res}(U,V)$ | Restriction map from $U$ to $V \subseteq U$ | `presheaf.restrict(U, V, s)` |
| $\{U_i\}$ | An open cover of $U$ | `space.open_covers(U)` returns all covers |
| $F_x$ | Stalk at point $x$ | `compute_stalk(presheaf, x)` |
| $U_{\min}(x)$ | Minimal open neighborhood of $x$ | `space.minimal_open_neighborhood(x)` |
| $\prod F(U_i)$ | Product of section sets | `itertools.product(...)` in `check_equalizer` |
| $\emptyset$ | The empty set | `frozenset()` |
| $\subseteq$ | Subset inclusion | `V <= U` (frozenset comparison) |
| ✓ / ✗ | Axiom passes / fails | Boolean return from `check_*` methods |

### Running the Code

```bash
# Run the educational demo
cd sheaf/
python sheaf_theory.py

# Run the test suite
python -m pytest test_sheaf_theory.py -v
# or
python -m unittest test_sheaf_theory -v
```

The demo walks through every concept in this document with concrete
computed output.  The tests exhaustively verify every axiom on every
open set with every cover.
