# Sheaf Theory — From Local Data to Global Truths

> *"A sheaf is a tool for tracking locally defined data attached to the open
> sets of a topological space."*  — Saunders Mac Lane & Ieke Moerdijk,
> *Sheaves in Geometry and Logic*

This document explains the mathematics behind
[`sheaf_theory.py`](sheaf_theory.py).  It is meant to be read alongside the
code — every definition and theorem here has a concrete, runnable
counterpart.

---

## Table of Contents

0. [The Big Idea in 30 Seconds](#0-the-big-idea-in-30-seconds)
1. [Topological Spaces — What Does "Local" Mean?](#1-topological-spaces)
2. [Presheaves — Assigning Data to Regions](#2-presheaves)
3. [The Sheaf Axioms — Locality and Gluing](#3-the-sheaf-axioms)
4. [Concrete Examples and the "Aha" Moment](#4-concrete-examples)
5. [Stalks and Germs — Zooming In to a Point](#5-stalks-and-germs)
6. [The Equalizer Diagram — One Equation to Rule Them All](#6-the-equalizer-diagram)
7. [Why Mathematicians Care](#7-why-mathematicians-care)
8. [Appendix: Notation and Symbols](#appendix-notation-and-symbols)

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
small enough to check every axiom by brute force.

---

## 1. Topological Spaces

> **Code:** `class TopologicalSpace` (§1 in `sheaf_theory.py`)

### 1.1 What Is a Topology?

Before we can talk about "local" data we need to say what "local" means.
A **topological space** is a set $X$ together with a collection $\tau$ of
subsets — the **open sets** — that serve as the "observable regions."

The rules are:

| Axiom | Meaning |
|-------|---------|
| $\emptyset \in \tau$ and $X \in \tau$ | The empty region and the whole space are observable. |
| $\tau$ is closed under union | Merging any family of observable regions yields an observable region. |
| $\tau$ is closed under finite intersection | The overlap of any two observable regions is observable. |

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

Every arrow points upward by inclusion ($\subseteq$).  The sheaf machinery
will assign data to each node and restriction maps to each arrow.

### 1.3 The Sierpiński Space

```
X = {0, 1}
τ = { ∅, {1}, {0,1} }
```

> **Code:** `sierpinski_space()`

Here `{0}` is **not** open — point 0 is "hidden."  The only way to observe
0 is to observe the entire space.  This makes $\{0,1\}$ **connected** (no
separation into two disjoint non-empty open sets), which changes the sheaf
behaviour — see §4.

### 1.4 Covers and Connected Components

An **open cover** of $U$ is a family of open sets $\{U_i\}$ with
$\bigcup U_i = U$.  The code method `open_covers(U)` enumerates all such
covers (including the trivial cover $[U]$).

**Critical edge case:** the empty set $\emptyset$ is covered by the
**empty family** $[]$.  (The union of zero sets is $\emptyset$.)  This
seemingly pedantic point is the key to why the constant presheaf breaks —
see §3.1.

The **connected components** of $U$ are the maximal subsets that cannot
be split into two disjoint non-empty open pieces.  On the discrete space,
$\{p,q\}$ has two components $\{p\}$ and $\{q\}$.  On the Sierpiński
space, $\{0,1\}$ is one component (connected).

> **Code:** `connected_components(U)` uses a union-find algorithm over
> the subspace topology on $U$.

---

## 2. Presheaves

> **Code:** `class Presheaf` (§2 in `sheaf_theory.py`)

### 2.1 The Definition

A **presheaf** $F$ on a topological space $(X, \tau)$ assigns:

- to each open set $U \in \tau$, a set $F(U)$ called the **sections over $U$**;
- to each inclusion $V \subseteq U$, a function
  $\operatorname{res}_{U,V} : F(U) \to F(V)$ called the **restriction map**.

Think of $F(U)$ as "all possible observations of the phenomenon over the
region $U$," and restriction as "zooming in" — if you observe something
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

In `sheaf_theory.py`, a section over $U$ is a `frozenset` of
`(point, value)` pairs — i.e., a function from the points of $U$ to some
value set.  The unique section over $\emptyset$ is `frozenset()` (the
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

## 3. The Sheaf Axioms

> **Code:** `check_locality()`, `check_gluing()`, `is_sheaf()` in class `Presheaf`

A presheaf $F$ is a **sheaf** if, for every open set $U$ and every
open cover $\{U_i\}$ of $U$, two axioms hold:

### 3.1 Axiom 1: Locality (Uniqueness)

> **If two sections agree on every piece, they are the same section.**

Formally: if $s, t \in F(U)$ and
$\operatorname{res}(U, U_i)(s) = \operatorname{res}(U, U_i)(t)$ for all
$i$, then $s = t$.

**Intuition.** You cannot have two different global pictures that look
identical on every patch.  If someone shows you a jigsaw puzzle and claims
"there are two different ways to read this picture," but every piece looks
the same, then the two readings are actually identical.

**The empty-cover trap.** When $U = \emptyset$, the only cover is the
empty family $[]$.  The condition "for every $U_i$ in the cover" becomes
vacuously true — so *every* pair of sections agrees.  Therefore locality
forces $|F(\emptyset)| \le 1$.

This is where the constant presheaf dies: it assigns $F(\emptyset) = A$,
which has $|A| > 1$ elements.

> **Code:** `check_locality(U, cover)` iterates over all pairs of
> sections and checks the condition.  It correctly handles the
> vacuous-truth case on $\emptyset$.

### 3.2 Axiom 2: Gluing (Existence)

> **Compatible local data can always be assembled into global data.**

Formally: given a family $\{s_i \in F(U_i)\}$ that is **compatible**
(meaning $\operatorname{res}(U_i, U_i \cap U_j)(s_i) =
\operatorname{res}(U_j, U_i \cap U_j)(s_j)$ for all $i, j$),
there exists $s \in F(U)$ with $\operatorname{res}(U, U_i)(s) = s_i$ for
all $i$.

**Intuition.** If you have puzzle pieces that agree on every overlap, you
can always snap them together.  The sheaf promises that the global picture
exists.

**Together with locality**, gluing gives a *unique* global section.
Locality says "at most one"; gluing says "at least one."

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

$F(U) = \{ f : U \to V \}$ — all functions from $U$ to a fixed value set $V$.

On the two-point discrete space with $V = \{0, 1\}$:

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

The naïve idea: assign the same set $A$ to every open set, and make all
restriction maps the identity.

$F(U) = A$ for all $U$, $\quad \operatorname{res}(U,V) = \text{id}$

On the two-point discrete space with $A = \{0, 1\}$:

```
F(∅)      = {0, 1}     ← PROBLEM!
F({p})    = {0, 1}
F({q})    = {0, 1}
F({p,q})  = {0, 1}
```

#### Failure 1: Locality Dies on $\emptyset$

The empty set is covered by the empty family $[]$.  Pick sections $0$
and $1$ in $F(\emptyset) = \{0, 1\}$.  The locality condition asks:

> "Do $0$ and $1$ agree on every $U_i$ in the cover?"

There are **no** $U_i$'s in the empty cover, so the answer is **vacuously
yes**.  But $0 \ne 1$!  Two distinct sections agree on every piece (there
are no pieces), violating locality.

```
Locality check on ∅ with cover []:
  Sections 0 and 1 vacuously agree on every element
  of the empty cover, yet 0 ≠ 1.  ✗ FAILS
```

#### Why This Matters Philosophically

The failure at $\emptyset$ is not a technicality — it reveals a real
incoherence.  A sheaf's $F(\emptyset)$ should have exactly one element:
it represents "the unique way to observe nothing."  The constant presheaf
says there are $|A|$ ways to observe nothing, which is nonsensical.

#### Failure 2: Gluing Trouble on Disconnected Sets

Even if we "fixed" $F(\emptyset)$, there is a deeper problem.  Consider
the cover $\{p\} \cup \{q\} = \{p,q\}$.  In the constant presheaf, we
can pick section $0$ on $\{p\}$ and section $1$ on $\{q\}$.  The overlap
$\{p\} \cap \{q\} = \emptyset$, so compatibility is vacuous.  But any
section on $\{p,q\}$ must restrict (via the identity map!) to the
**same** value on both $\{p\}$ and $\{q\}$ — we can never glue $0$ and $1$
into a single global section.

*(In the current code, the compatibility check for the constant presheaf
with identity restriction forces compatible families to pick the same
value, so gluing passes vacuously.  The real pathology is locality.)*

### 4.3 The Locally Constant Sheaf (The Fix!)

> **Code:** `make_locally_constant_sheaf(space, A)`

The **sheafification** of the constant presheaf replaces bare values with
**locally constant functions** — functions $f : U \to A$ that are constant
on each connected component of $U$.

```
F(∅)      = { ∅→∅ }                                    — 1 section  ✓
F({p})    = { p↦0, p↦1 }                              — 2 sections
F({q})    = { q↦0, q↦1 }                              — 2 sections
F({p,q})  = { (p↦0,q↦0), (p↦0,q↦1),
              (p↦1,q↦0), (p↦1,q↦1) }                  — 4 sections
```

Now $F(\emptyset)$ has exactly one element (the empty function), so
locality on $\emptyset$ is satisfied.  And $F(\{p,q\})$ has four sections
— one for each independent choice on the two connected components
$\{p\}$ and $\{q\}$ — so gluing works:

```
Section 0 on {p}  +  Section 1 on {q}  →  glues to  (p↦0, q↦1)  ✓
```

**On the Sierpiński space**, $\{0,1\}$ is connected, so the locally
constant sheaf has $|F(\{0,1\})| = |A| = 2$ (just constant functions),
not $|A|^2 = 4$.  Connectivity constrains the sections.

The code confirms: `is_sheaf() → (True, [])`.

### 4.4 The Skyscraper Sheaf (Data at a Point)

> **Code:** `make_skyscraper_sheaf(space, point, A)`

$F(U) = A$ if the special point $p \in U$, otherwise $F(U) = \{*\}$ (a
singleton).  All the interesting data lives at one point; everywhere else,
the sheaf is trivial.

This is always a sheaf, and it illustrates how sheaves can model
**localized** phenomena — data concentrated at a single location.

### 4.5 Comparison Table

| Presheaf | $F(\emptyset)$ | $F(\{p,q\})$ on discrete | Is a sheaf? |
|----------|---------------|--------------------------|-------------|
| Function sheaf | $\{∅→∅\}$ (1 element) | All functions $\{p,q\} \to V$ | ✓ Always |
| Constant presheaf | $A$ ($|A|$ elements) | $A$ | ✗ Fails locality |
| Locally constant | $\{∅→∅\}$ (1 element) | $A^{(\text{components})}$ | ✓ Always |
| Skyscraper at $p$ | $\{*\}$ (1 element) | $A$ (since $p \in \{p,q\}$) | ✓ Always |

---

## 5. Stalks and Germs

> **Code:** `compute_stalk(presheaf, point)` (§4 in `sheaf_theory.py`)

### 5.1 The Idea

A **stalk** at a point $x$ captures "what the sheaf looks like
infinitesimally close to $x$."  Formally:

$$F_x = \varinjlim_{U \ni x} F(U)$$

This is a **direct limit** (colimit) over all open neighborhoods of $x$.
Two sections $s \in F(U)$ and $t \in F(V)$ define the same **germ** at $x$
if they agree on some smaller neighborhood $W \subseteq U \cap V$.

### 5.2 Simplification for Finite Spaces

In a finite topological space, every point has a **smallest open
neighborhood** $U_{\min}(x)$ — the intersection of all open sets containing
$x$ (a finite intersection, hence open).

This means the direct limit collapses:

$$F_x \cong F(U_{\min}(x))$$

No equivalence classes needed!  Every germ is fully determined by its
value on the minimal neighborhood.

### 5.3 Examples

**Discrete space $\{p, q\}$:**
- $U_{\min}(p) = \{p\}$, so stalk at $p$ $= F(\{p\})$
- $U_{\min}(q) = \{q\}$, so stalk at $q$ $= F(\{q\})$

**Sierpiński space $\{0, 1\}$:**
- $U_{\min}(1) = \{1\}$, so stalk at $1$ $= F(\{1\})$
- $U_{\min}(0) = \{0, 1\}$, so stalk at $0$ $= F(\{0, 1\})$

Point 0 is "coarser" — you need to see the whole space to observe it.
Its stalk is correspondingly richer.

---

## 6. The Equalizer Diagram

> **Code:** `check_equalizer(presheaf, U, cover)` (§5 in `sheaf_theory.py`)

### 6.1 The Diagram

The sheaf condition can be expressed as a single algebraic statement: the
following sequence is **exact** (i.e., the first arrow is the equalizer of
the two parallel arrows):

```
                    e
            ┌──────────→
0 → F(U) → │∏ F(Uᵢ)    ∏ F(Uᵢ ∩ Uⱼ)
            └──────────→
                    f
```

where:
- The first arrow sends $s \mapsto (\operatorname{res}(U, U_i)(s))_i$
- $e$ sends $(s_i)_i \mapsto (\operatorname{res}(U_i, U_i \cap U_j)(s_i))_{i,j}$
- $f$ sends $(s_i)_i \mapsto (\operatorname{res}(U_j, U_i \cap U_j)(s_j))_{i,j}$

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

## Appendix: Notation and Symbols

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
