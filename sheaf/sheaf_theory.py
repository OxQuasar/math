#!/usr/bin/env python3

# Note: this was created using v1 basic working flow - no gates or counsel. 

"""
Sheaf Theory — From Local Data to Global Truths
================================================

A pure-Python educational module on sheaf theory, built from first principles
using only finite topological spaces.

A *sheaf* is a functor from the poset of open sets (ordered by inclusion) to
the category of sets, subject to two axioms:

  1. **Locality** — if two sections agree on every piece of an open cover,
     they must be equal.  (Local agreement ⟹ global agreement.)
  2. **Gluing** — compatible local sections can always be glued into a
     global section.  (Local data ⟹ global existence.)

Together these axioms formalise the *local-to-global principle* that
pervades mathematics: holomorphic functions, smooth vector fields, and
algebraic regular functions all form sheaves.

This module constructs concrete (finite) examples, demonstrates how a
naïve "constant presheaf" *fails* both axioms, and shows how the locally
constant sheaf repairs them — making the abstract definitions tangible.

Roadmap
-------
  §1  Finite topological spaces
  §2  Presheaves — assigning data to open sets
  §3  Concrete examples: function sheaf, constant presheaf, locally constant
      sheaf, skyscraper sheaf
  §4  Stalks — the view from a single point
  §5  The equalizer diagram — a computational sheaf test
  §6  Example topologies
  §7  Main demo

No external dependencies — only the Python standard library.
"""

from __future__ import annotations

import itertools


# ---------------------------------------------------------------------------
# 1. Finite Topological Spaces
# ---------------------------------------------------------------------------

class TopologicalSpace:
    """A finite topological space with explicitly listed open sets.

    A topology on a finite set *X* is a collection τ of subsets of *X*
    (called *open sets*) satisfying:

      • ∅ ∈ τ  and  X ∈ τ
      • τ is closed under finite union
      • τ is closed under finite intersection
    """

    __slots__ = ("points", "open_sets")

    def __init__(self, points: frozenset, open_sets: frozenset[frozenset]) -> None:
        """Validate and store a finite topology.

        Parameters
        ----------
        points : frozenset
            The underlying set X.
        open_sets : frozenset[frozenset]
            The collection τ of open subsets of X.

        Raises
        ------
        ValueError
            If the axioms of a topology are violated.
        """
        # Rule 1: ∅ must be open
        if frozenset() not in open_sets:
            raise ValueError("Topology must contain the empty set ∅")

        # Rule 2: X must be open
        if points not in open_sets:
            raise ValueError("Topology must contain the full set X")

        # Rule 3: closed under finite union
        for a in open_sets:
            for b in open_sets:
                if a | b not in open_sets:
                    raise ValueError(
                        f"Topology not closed under union: "
                        f"{set(a)} ∪ {set(b)} = {set(a | b)} is not open"
                    )

        # Rule 4: closed under finite intersection
        for a in open_sets:
            for b in open_sets:
                if a & b not in open_sets:
                    raise ValueError(
                        f"Topology not closed under intersection: "
                        f"{set(a)} ∩ {set(b)} = {set(a & b)} is not open"
                    )

        self.points = points
        self.open_sets = open_sets

    def is_open(self, S: frozenset) -> bool:
        """Return True iff *S* is an open set in this topology."""
        return S in self.open_sets

    def subsets(self, U: frozenset) -> list[frozenset]:
        """Return all open subsets V with V ⊆ U."""
        return [V for V in self.open_sets if V <= U]

    def open_covers(self, U: frozenset) -> list[list[frozenset]]:
        """Return non-trivial open covers of *U*.

        For ∅, the unique cover is the empty family [].
        For non-empty U, enumerate all sub-families of open proper subsets
        of U whose union equals U, plus the trivial cover [U].
        """
        if not U:
            return [[]]  # the empty family covers ∅

        covers: list[list[frozenset]] = []

        # Proper open subsets of U (non-empty, proper)
        proper = [V for V in self.open_sets if V and V < U]

        # Enumerate all non-empty subfamilies of proper subsets
        for r in range(1, len(proper) + 1):
            for combo in itertools.combinations(proper, r):
                if frozenset().union(*combo) == U:
                    covers.append(list(combo))

        # Always include the trivial cover [U] (U covers itself)
        covers.append([U])

        return covers

    def minimal_open_neighborhood(self, point) -> frozenset:
        """Return the smallest open set containing *point*.

        In a finite topology the intersection of all open neighborhoods
        is again open (finite intersection), so a unique minimal open
        neighborhood always exists.
        """
        result = self.points  # start with X
        for U in self.open_sets:
            if point in U and U <= result:
                result = U
        return result

    def connected_components(self, U: frozenset) -> list[frozenset]:
        """Find the connected components of *U* in the subspace topology.

        Two points x, y ∈ U are in the same component iff there is no
        separation of U into disjoint non-empty open sets A, B with
        A ∪ B = U placing x and y in different parts.
        """
        if not U:
            return []

        points_list = sorted(U, key=str)

        # Subspace topology on U
        sub_open = {V & U for V in self.open_sets}

        # Union-Find
        parent: dict = {p: p for p in points_list}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(x, y):
            rx, ry = find(x), find(y)
            if rx != ry:
                parent[rx] = ry

        # Two points are in the same component if no separation can
        # place them in different parts.
        for x in points_list:
            for y in points_list:
                if find(x) == find(y):
                    continue
                # Check if x and y can be separated
                separated = False
                for A in sub_open:
                    if x not in A or y in A:
                        continue
                    B = U - A
                    if B in sub_open and y in B:
                        separated = True
                        break
                if not separated:
                    union(x, y)

        # Collect components
        comp_map: dict = {}
        for p in points_list:
            root = find(p)
            comp_map.setdefault(root, set()).add(p)

        return [frozenset(c) for c in comp_map.values()]


# ---------------------------------------------------------------------------
# 2. Presheaves — Assigning Data to Open Sets
# ---------------------------------------------------------------------------

class Presheaf:
    """
    A presheaf of sets on a finite topological space.

    A presheaf F assigns:
      • To each open set U, a set F(U) of *sections over U*.
      • To each inclusion V ⊆ U, a *restriction map* res(U,V): F(U) → F(V).

    Subject to the functor laws:
      • res(U,U) = id            (identity)
      • res(V,W) ∘ res(U,V) = res(U,W)   for W ⊆ V ⊆ U  (composition)

    Sections are represented as ``frozenset`` of ``(point, value)`` pairs,
    i.e. a function from points to values.  The unique section over ∅ is
    ``frozenset()`` — the empty function.
    """

    __slots__ = ("space", "sections", "name")

    def __init__(
        self,
        space: TopologicalSpace,
        sections: dict[frozenset, frozenset],
        name: str = "F",
    ) -> None:
        self.space = space
        self.sections = sections
        self.name = name

    # -- restriction --------------------------------------------------------

    def restrict(self, U: frozenset, V: frozenset, section) -> frozenset:
        """Restrict a section s ∈ F(U) to the open subset V ⊆ U.

        Default: filter the (point, value) pairs to keep only points in V.
        """
        return frozenset((pt, val) for pt, val in section if pt in V)

    # -- functor laws -------------------------------------------------------

    def verify_functoriality(self) -> tuple[bool, str]:
        """Check identity and composition laws.
    
        Returns (passed, explanation).
        """
        # Identity: res(U, U)(s) = s
        for U in self.space.open_sets:
            for s in self.sections[U]:
                if self.restrict(U, U, s) != s:
                    return False, (
                        f"Identity law failed: res({set(U)},{set(U)})({s}) "
                        f"≠ {s}"
                    )

        # Composition: for W ⊆ V ⊆ U, res(U,W) = res(V,W) ∘ res(U,V)
        opens = list(self.space.open_sets)
        for U in opens:
            for V in opens:
                if not V <= U:
                    continue
                for W in opens:
                    if not W <= V:
                        continue
                    for s in self.sections[U]:
                        direct = self.restrict(U, W, s)
                        composed = self.restrict(V, W, self.restrict(U, V, s))
                        if direct != composed:
                            return False, (
                                f"Composition law failed on "
                                f"W={set(W)} ⊆ V={set(V)} ⊆ U={set(U)}"
                            )

        return True, "All functor laws verified ✓"

    # -- locality -----------------------------------------------------------

    def check_locality(
        self, U: frozenset, cover: list[frozenset]
    ) -> tuple[bool, str]:
        """Check the locality axiom for a given open set and cover.

        Locality: if s, t ∈ F(U) satisfy res(U, Uᵢ)(s) = res(U, Uᵢ)(t)
        for every Uᵢ in the cover, then s = t.

        For U = ∅ with cover = []: every pair vacuously agrees, so
        |F(∅)| must be ≤ 1.
        """
        section_list = list(self.sections[U])
        for i, s in enumerate(section_list):
            for t in section_list[i + 1:]:
                # Do s and t agree on every Uᵢ?
                agree = all(
                    self.restrict(U, Ui, s) == self.restrict(U, Ui, t)
                    for Ui in cover
                )
                if agree:
                    return False, (
                        f"Locality fails on U={set(U)}: sections {s} and "
                        f"{t} agree on every element of the cover "
                        f"{[set(c) for c in cover]} yet are distinct"
                    )

        return True, f"Locality holds on U={set(U)} ✓"

    # -- gluing -------------------------------------------------------------

    def check_gluing(
        self, U: frozenset, cover: list[frozenset]
    ) -> tuple[bool, str]:
        """Check the gluing axiom for a given open set and cover.

        Gluing: for every compatible family {sᵢ ∈ F(Uᵢ)}, there exists
        a section s ∈ F(U) with res(U, Uᵢ)(s) = sᵢ for all i.

        A compatible family satisfies:
          res(Uᵢ, Uᵢ∩Uⱼ)(sᵢ) = res(Uⱼ, Uᵢ∩Uⱼ)(sⱼ)  for all i, j.
        """
        if not cover:
            # Empty cover over ∅ (or any set): the empty family is trivially
            # compatible, and we need at least one section in F(U) to glue to.
            if self.sections[U]:
                return True, f"Gluing holds on U={set(U)} with empty cover ✓"
            return False, (
                f"Gluing fails on U={set(U)}: empty compatible family "
                f"has no section to glue to (F(U) is empty)"
            )

        # Enumerate all families: one section per cover element
        choices = [list(self.sections[Ui]) for Ui in cover]
        for family in itertools.product(*choices):
            # Check compatibility
            compatible = True
            for i in range(len(cover)):
                for j in range(i + 1, len(cover)):
                    Uij = cover[i] & cover[j]
                    ri = self.restrict(cover[i], Uij, family[i])
                    rj = self.restrict(cover[j], Uij, family[j])
                    if ri != rj:
                        compatible = False
                        break
                if not compatible:
                    break

            if not compatible:
                continue

            # Check that some s ∈ F(U) restricts to each sᵢ
            found = False
            for s in self.sections[U]:
                if all(
                    self.restrict(U, cover[k], s) == family[k]
                    for k in range(len(cover))
                ):
                    found = True
                    break

            if not found:
                return False, (
                    f"Gluing fails on U={set(U)}: compatible family "
                    f"{family} on cover {[set(c) for c in cover]} "
                    f"has no global section"
                )

        return True, f"Gluing holds on U={set(U)} ✓"

    # -- full sheaf check ---------------------------------------------------

    def is_sheaf(self) -> tuple[bool, list[str]]:
        """Check both sheaf axioms on ALL open sets with ALL covers.

        Returns (passed, list_of_failure_explanations).
        """
        failures: list[str] = []

        for U in self.space.open_sets:
            for cover in self.space.open_covers(U):
                ok, msg = self.check_locality(U, cover)
                if not ok:
                    failures.append(msg)
                ok, msg = self.check_gluing(U, cover)
                if not ok:
                    failures.append(msg)

        return (len(failures) == 0), failures


# ---------------------------------------------------------------------------
# 3. Concrete Examples: Function Sheaf, Constant Presheaf, Locally Constant
#    Sheaf, Skyscraper Sheaf
# ---------------------------------------------------------------------------

def make_function_sheaf(
    space: TopologicalSpace, value_set: frozenset
) -> Presheaf:
    """The sheaf of all functions: F(U) = {f : U → value_set}.

    • F(∅) = {frozenset()} — one section (the empty function).
    • F({p}) = { frozenset({(p, v)}) for v in value_set }.
    • F({p,q}) = all combinations.

    Restriction = domain restriction.  This is ALWAYS a sheaf.
    """
    values = sorted(value_set, key=str)
    sections: dict[frozenset, frozenset] = {}

    for U in space.open_sets:
        pts = sorted(U, key=str)
        if not pts:
            sections[U] = frozenset({frozenset()})
        else:
            secs = set()
            for combo in itertools.product(values, repeat=len(pts)):
                sec = frozenset(zip(pts, combo))
                secs.add(sec)
            sections[U] = frozenset(secs)

    return Presheaf(space, sections, name="FunctionSheaf")


class ConstantPresheaf(Presheaf):
    """Presheaf where F(U) = A for all U and restriction = identity.

    Sections are bare values from A (not ``(point, value)`` pairs).
    """

    __slots__ = ()

    def restrict(self, U: frozenset, V: frozenset, section) -> object:
        """Constant presheaf: restriction is the identity map."""
        return section


def make_constant_presheaf(
    space: TopologicalSpace, A: frozenset
) -> ConstantPresheaf:
    """The constant presheaf: F(U) = A for every open U (including ∅!).

    FAILS to be a sheaf in two ways:
      1. F(∅) = A has |A| > 1 ⟹ locality fails on ∅.
      2. Even if we fix F(∅), gluing fails on disconnected opens.
    """
    sections: dict[frozenset, frozenset] = {U: A for U in space.open_sets}
    return ConstantPresheaf(space, sections, name="ConstantPresheaf")


def make_locally_constant_sheaf(
    space: TopologicalSpace, A: frozenset
) -> Presheaf:
    """The locally constant sheaf (= sheafification of the constant presheaf).

    F(U) = { locally constant functions f : U → A }.

    • F(∅) = {frozenset()} — the empty function (0 components).
    • For connected U: F(U) = { frozenset({(pt, a) for pt in U}) : a ∈ A }
    • For disconnected U = C₁ ∪ … ∪ Cₖ: one constant per component,
      independently.

    Restriction = domain restriction.  This IS a sheaf.
    """
    values = sorted(A, key=str)
    sections: dict[frozenset, frozenset] = {}

    for U in space.open_sets:
        if not U:
            sections[U] = frozenset({frozenset()})
            continue

        components = space.connected_components(U)
        # Sort components for determinism
        components = sorted(components, key=lambda c: sorted(c, key=str))

        secs = set()
        for combo in itertools.product(values, repeat=len(components)):
            sec_pairs: list[tuple] = []
            for comp, val in zip(components, combo):
                for pt in comp:
                    sec_pairs.append((pt, val))
            secs.add(frozenset(sec_pairs))
        sections[U] = frozenset(secs)

    return Presheaf(space, sections, name="LocallyConstantSheaf")


def make_skyscraper_sheaf(
    space: TopologicalSpace, point, A: frozenset
) -> Presheaf:
    """The skyscraper sheaf concentrated at *point*.

    F(U) = A  if point ∈ U,  else {*} (a singleton set).

    Represents data localised at a single point.  Always a sheaf.
    """

    sections: dict[frozenset, frozenset] = {}
    for U in space.open_sets:
        if point in U:
            # Sections are elements of A, wrapped as frozenset({(point, a)})
            secs = set()
            for a in A:
                secs.add(frozenset({(point, a)}))
            sections[U] = frozenset(secs)
        else:
            # Unique section: the empty function (away from point)
            sections[U] = frozenset({frozenset()})

    class SkyscraperPresheaf(Presheaf):
        """Skyscraper sheaf with custom restriction."""

        __slots__ = ()

        def restrict(self, U: frozenset, V: frozenset, section) -> frozenset:
            if point in V:
                # Keep the (point, value) pair
                return frozenset((pt, val) for pt, val in section if pt in V)
            else:
                # V doesn't contain the point → unique section
                return frozenset()

    return SkyscraperPresheaf(space, sections, name=f"Skyscraper({point})")


# ---------------------------------------------------------------------------
# 4. Stalks — The View from a Single Point
# ---------------------------------------------------------------------------

def compute_stalk(presheaf: Presheaf, point) -> set:
    """Compute the stalk F_x = direct limit of F(U) over open U ∋ x.

    For finite topological spaces every point has a smallest open
    neighborhood U_min (the intersection of all open neighborhoods).
    Two germs (U, s) and (V, t) are equivalent iff their restrictions
    to U_min agree.

    So the stalk simplifies to F(U_min).

    Returns the set of distinct germs at *point*.
    """
    U_min = presheaf.space.minimal_open_neighborhood(point)
    return set(presheaf.sections[U_min])


# ---------------------------------------------------------------------------
# 5. The Equalizer Diagram — A Computational Sheaf Test
# ---------------------------------------------------------------------------

def check_equalizer(
    presheaf: Presheaf, U: frozenset, cover: list[frozenset]
) -> tuple[bool, str]:
    """Check the sheaf condition via the equalizer diagram.

    The sequence:

        0 → F(U) → ∏ F(Uᵢ) ⇉ ∏ F(Uᵢ ∩ Uⱼ)

    The first arrow sends  s ↦ (res(U, Uᵢ)(s))ᵢ .
    The two parallel arrows are:
        e: (sᵢ)ᵢ ↦ (res(Uᵢ, Uᵢ∩Uⱼ)(sᵢ))_{i,j}
        f: (sᵢ)ᵢ ↦ (res(Uⱼ, Uᵢ∩Uⱼ)(sⱼ))_{i,j}

    F is a sheaf on this cover iff the first arrow is the equalizer of
    e and f: its image equals { x ∈ ∏F(Uᵢ) : e(x) = f(x) } and it is
    injective.
    """
    F = presheaf
    n = len(cover)

    # Build the product ∏ F(Uᵢ)
    if n == 0:
        # Product of empty family is a singleton (the empty tuple)
        product_elements = [()]
    else:
        choices = [list(F.sections[cover[i]]) for i in range(n)]
        product_elements = list(itertools.product(*choices))

    # Compute the image of the first arrow: s ↦ (res(U, Uᵢ)(s))ᵢ
    image = set()
    image_map: dict[tuple, list] = {}  # element → list of s that map to it
    for s in F.sections[U]:
        tup = tuple(F.restrict(U, cover[i], s) for i in range(n))
        image.add(tup)
        image_map.setdefault(tup, []).append(s)

    # Check injectivity: each element in the image should come from exactly one s
    for tup, sources in image_map.items():
        if len(sources) > 1:
            return False, (
                f"First arrow is not injective: {sources} all map to {tup}"
            )

    # Compute the equalizer: { x ∈ ∏F(Uᵢ) : e(x) = f(x) }
    equalizer = set()
    for elem in product_elements:
        # e(elem)_{i,j} = res(Uᵢ, Uᵢ∩Uⱼ, elem[i])
        # f(elem)_{i,j} = res(Uⱼ, Uᵢ∩Uⱼ, elem[j])
        is_eq = True
        for i in range(n):
            for j in range(i + 1, n):
                Uij = cover[i] & cover[j]
                ei = F.restrict(cover[i], Uij, elem[i])
                fj = F.restrict(cover[j], Uij, elem[j])
                if ei != fj:
                    is_eq = False
                    break
            if not is_eq:
                break
        if is_eq:
            equalizer.add(elem)

    # The first arrow's image should equal the equalizer
    if image != equalizer:
        missing = equalizer - image
        extra = image - equalizer
        parts = []
        if missing:
            parts.append(f"missing from image: {missing}")
        if extra:
            parts.append(f"extra in image: {extra}")
        return False, (
            f"Equalizer fails on U={set(U)}: " + "; ".join(parts)
        )

    return True, (
        f"Equalizer holds on U={set(U)} with cover "
        f"{[set(c) for c in cover]} ✓"
    )


# ---------------------------------------------------------------------------
# 6. Example Topologies
# ---------------------------------------------------------------------------

def two_point_discrete() -> TopologicalSpace:
    """The two-point discrete space {p, q} with topology {∅, {p}, {q}, {p,q}}.

    Primary worked example throughout this module.
    """
    points = frozenset({"p", "q"})
    open_sets = frozenset({
        frozenset(),
        frozenset({"p"}),
        frozenset({"q"}),
        frozenset({"p", "q"}),
    })
    return TopologicalSpace(points, open_sets)


def sierpinski_space() -> TopologicalSpace:
    """The Sierpiński space: points {0, 1}, open sets {∅, {1}, {0,1}}.

    A non-discrete topology where 0 is "closed" and 1 is "open".
    """
    points = frozenset({0, 1})
    open_sets = frozenset({
        frozenset(),
        frozenset({1}),
        frozenset({0, 1}),
    })
    return TopologicalSpace(points, open_sets)


# ---------------------------------------------------------------------------
# 7. Main Demo
# ---------------------------------------------------------------------------

def _fmt_section(s) -> str:
    """Pretty-print a section (frozenset of (point, value) pairs)."""
    if isinstance(s, frozenset) and all(isinstance(p, tuple) for p in s):
        if not s:
            return "∅→∅"
        pairs = sorted(s, key=lambda p: str(p[0]))
        return "{" + ", ".join(f"{p}↦{v}" for p, v in pairs) + "}"
    return str(s)


def _fmt_sections(sec_set) -> str:
    """Pretty-print a set of sections."""
    if not sec_set:
        return "{ }"
    parts = sorted([_fmt_section(s) for s in sec_set])
    return "{ " + ", ".join(parts) + " }"


def main() -> None:
    """Step-by-step educational demonstration of sheaf theory."""

    W = 68

    print("═" * W)
    print("  SHEAF THEORY — From Local Data to Global Truths")
    print("═" * W)

    # ── §1 Topology ────────────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  1. Building a Topology: \"What does 'local' mean?\"" +
          " " * (W - 53) + "│")
    print("└" + "─" * (W - 2) + "┘")

    space = two_point_discrete()
    print(f"\n  Underlying set X = {{p, q}}")
    print(f"  Open sets τ:")
    for U in sorted(space.open_sets, key=lambda s: (len(s), str(sorted(s, key=str)))):
        print(f"    {set(U) if U else '∅'}")
    print(f"\n  The cover {{p}} ∪ {{q}} = {{p, q}} — two pieces that tile the whole space.")
    comps = space.connected_components(frozenset({"p", "q"}))
    print(f"  Connected components of {{p,q}}: {[set(c) for c in comps]}")
    print(f"  (In a discrete topology, every point is its own component.)")

    # ── §2 Presheaves ──────────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  2. Presheaves: Assigning Data to Open Sets" +
          " " * (W - 47) + "│")
    print("└" + "─" * (W - 2) + "┘")

    val_set = frozenset({0, 1})
    func_sheaf = make_function_sheaf(space, val_set)
    print(f"\n  Function sheaf F with value set {{0, 1}}:")
    for U in sorted(space.open_sets, key=lambda s: (len(s), str(sorted(s, key=str)))):
        label = set(U) if U else "∅"
        secs = func_sheaf.sections[U]
        print(f"    F({label}) has {len(secs)} section(s): "
              f"{_fmt_sections(secs)}")

    ok, msg = func_sheaf.verify_functoriality()
    print(f"\n  Functor laws (identity + composition): {msg}")

    # ── §3 Locality ────────────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  3. The Sheaf Condition I: Locality" +
          " " * (W - 39) + "│")
    print("│     \"Local agreement implies global agreement\"" +
          " " * (W - 51) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print(f"\n  Function sheaf — locality check:")
    all_ok = True
    for U in sorted(space.open_sets, key=lambda s: (len(s), str(sorted(s, key=str)))):
        for cover in space.open_covers(U):
            ok, msg = func_sheaf.check_locality(U, cover)
            if not ok:
                all_ok = False
    print(f"    All covers: {'✓ passes' if all_ok else '✗ FAILS'}")

    print(f"\n  Now build the constant presheaf with A = {{0, 1}}:")
    const_pre = make_constant_presheaf(space, frozenset({0, 1}))
    for U in sorted(space.open_sets, key=lambda s: (len(s), str(sorted(s, key=str)))):
        label = set(U) if U else "∅"
        print(f"    F({label}) = {set(const_pre.sections[U])}")

    ok_loc, msg_loc = const_pre.check_locality(frozenset(), [])
    print(f"\n  Locality on ∅ with empty cover []:")
    print(f"    {msg_loc}")
    print(f"    F(∅) = {{0, 1}} has 2 elements, but the empty cover forces")
    print(f"    |F(∅)| ≤ 1.  Sections 0 and 1 vacuously agree on every set")
    print(f"    in the empty cover, yet 0 ≠ 1.  ✗")

    # ── §4 Gluing ──────────────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  4. The Sheaf Condition II: Gluing" +
          " " * (W - 38) + "│")
    print("│     \"Compatible local data can always be glued\"" +
          " " * (W - 51) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print(f"\n  Function sheaf — gluing check:")
    all_ok = True
    for U in sorted(space.open_sets, key=lambda s: (len(s), str(sorted(s, key=str)))):
        for cover in space.open_covers(U):
            ok, msg = func_sheaf.check_gluing(U, cover)
            if not ok:
                all_ok = False
    print(f"    All covers: {'✓ passes' if all_ok else '✗ FAILS'}")

    print(f"\n  Constant presheaf — gluing on {{p,q}} with cover [{{p}}, {{q}}]:")
    cover_pq = [frozenset({"p"}), frozenset({"q"})]
    ok_gl, msg_gl = const_pre.check_gluing(frozenset({"p", "q"}), cover_pq)
    print(f"    {msg_gl}")
    print(f"    Identity restriction forces compatible families to pick the")
    print(f"    same value on {{p}} and {{q}} — those DO glue, so gluing holds")
    print(f"    vacuously.  The real pathology is locality: F(∅) is too large.")

    print(f"\n  Now build the locally constant sheaf with A = {{0, 1}}:")
    loc_const = make_locally_constant_sheaf(space, frozenset({0, 1}))
    pq = frozenset({"p", "q"})
    print(f"    F({{p,q}}) = {_fmt_sections(loc_const.sections[pq])}")
    ok_gl2, msg_gl2 = loc_const.check_gluing(pq, cover_pq)
    print(f"    Gluing on {{p,q}} with cover [{{p}}, {{q}}]: {msg_gl2}")
    print(f"    Section 0 on {{p}} and 1 on {{q}} glues to {{p↦0, q↦1}}.  ✓")

    full_ok, failures = loc_const.is_sheaf()
    print(f"\n  Full sheaf check for locally constant sheaf: "
          f"{'✓ passes' if full_ok else '✗ FAILS'}")

    # ── §5 Stalks ──────────────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  5. Stalks: The View from a Single Point" +
          " " * (W - 44) + "│")
    print("│     \"What does the data look like infinitesimally?\"" +
          " " * (W - 54) + "│")
    print("└" + "─" * (W - 2) + "┘")

    stalk_p = compute_stalk(func_sheaf, "p")
    stalk_q = compute_stalk(func_sheaf, "q")
    print(f"\n  Function sheaf (value set {{0, 1}}) on discrete {{p, q}}:")
    print(f"    Stalk at p = F({{p}}) = {_fmt_sections(stalk_p)}")
    print(f"    Stalk at q = F({{q}}) = {_fmt_sections(stalk_q)}")
    print(f"    On a discrete space, stalk at x = F({{x}}).")

    # ── §6 Equalizer ──────────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  6. The Equalizer Diagram" +
          " " * (W - 29) + "│")
    print("│     \"One equation to rule them all\"" +
          " " * (W - 39) + "│")
    print("└" + "─" * (W - 2) + "┘")

    ok_eq, msg_eq = check_equalizer(func_sheaf, pq, cover_pq)
    print(f"\n  Function sheaf on {{p,q}} with cover [{{p}}, {{q}}]:")
    print(f"    {msg_eq}")
    print(f"\n  0 → F({{p,q}}) → F({{p}}) × F({{q}}) ⇉ F(∅)")
    print(f"    The first arrow sends s ↦ (s|_{{p}}, s|_{{q}}).")
    print(f"    Compatible pairs (s_p, s_q) with s_p|_∅ = s_q|_∅ are")
    print(f"    exactly the image — the diagram is exact.  ✓")

    # ── §7 Big Picture ─────────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  7. The Big Picture: Local-to-Global" +
          " " * (W - 40) + "│")
    print("│     \"Why mathematicians care about sheaves\"" +
          " " * (W - 47) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print("""
  Sheaves formalise the local-to-global principle: data defined on
  overlapping patches, consistent on overlaps, can be uniquely assembled
  into a coherent whole.

  Applications span mathematics and beyond:
    • Complex analysis  — holomorphic functions form a sheaf
    • Algebraic geometry — the structure sheaf of a variety
    • Data fusion        — merging sensor readings from overlapping regions
    • Logic / CS         — sheaf semantics, topological data analysis

  The constant presheaf's failure reveals *why* sheaves insist on both
  locality and gluing: without them, local-to-global reasoning breaks.
""")

    print("═" * W)
    print("  Demo complete.  All constructions use pure Python mathematics.")
    print("═" * W)


if __name__ == "__main__":
    main()
