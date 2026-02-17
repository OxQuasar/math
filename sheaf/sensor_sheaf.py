#!/usr/bin/env python3
"""
Sensor Network Sheaf — An Applied Example of Sheaf Theory
==========================================================

This module demonstrates sheaf theory in a concrete, real-world setting:
**temperature sensors with overlapping coverage areas**.

The core insight: a network of sensors with overlapping coverage regions
is naturally modelled by a sheaf on a finite topological space.

  • **Open sets** = sensor coverage areas (and their unions/intersections)
  • **Sections** = temperature readings (functions from locations to values)
  • **Restriction** = reading a sub-region of a sensor's data
  • **Sheaf condition** = sensor readings agree on overlapping regions

When sensors are consistent (agree on overlaps), their readings form a
**sheaf** — the local data can be uniquely glued into a global temperature
map.  When a sensor is faulty (disagrees on overlaps), the sheaf axioms
detect the inconsistency: gluing fails.

This module imports and reuses the abstract machinery from ``sheaf_theory.py``
and applies it to a tangible scenario.

Roadmap
-------
  §1  Building a topology from sensor coverage
  §2  Constructing presheaves from sensor readings
  §3  Consistent sensors — a working sheaf
  §4  Faulty sensor — a broken presheaf
  §5  Diagnosing inconsistencies
  §6  Main demo

No external dependencies — only the Python standard library.
"""

from __future__ import annotations

import itertools

from sheaf_theory import (
    TopologicalSpace,
    Presheaf,
    compute_stalk,
    check_equalizer,
)


# ---------------------------------------------------------------------------
# 1. Building a Topology from Sensor Coverage
# ---------------------------------------------------------------------------

def topology_from_covers(
    points: frozenset, cover_sets: list[frozenset]
) -> TopologicalSpace:
    """Build a valid topology from a collection of covering sets.

    Given a set of points and a list of "basic open sets" (e.g. sensor
    coverage areas), compute the closure under union and intersection to
    produce a valid finite topology.

    Algorithm:
      1. Start with ∅, each cover set, and the full point set.
      2. Repeatedly add all pairwise unions and intersections.
      3. Repeat until no new sets appear (fixed point).
      4. Return the validated TopologicalSpace.

    Parameters
    ----------
    points : frozenset
        The underlying set of all locations.
    cover_sets : list[frozenset]
        The basic open sets (e.g. sensor coverage regions).

    Returns
    -------
    TopologicalSpace
        A valid finite topology containing all cover_sets as open sets.

    Raises
    ------
    ValueError
        If any cover_set contains points not in *points*.
    """
    for cs in cover_sets:
        if not cs <= points:
            raise ValueError(
                f"Cover set {set(cs)} contains points not in "
                f"the underlying set {set(points)}"
            )

    # Seed: ∅, the full set, and each cover set
    open_sets: set[frozenset] = {frozenset(), points}
    for cs in cover_sets:
        open_sets.add(cs)

    # Close under union and intersection until stable
    changed = True
    while changed:
        changed = False
        current = list(open_sets)
        for a in current:
            for b in current:
                union = a | b
                inter = a & b
                if union not in open_sets:
                    open_sets.add(union)
                    changed = True
                if inter not in open_sets:
                    open_sets.add(inter)
                    changed = True

    return TopologicalSpace(points, frozenset(open_sets))


# ---------------------------------------------------------------------------
# 2. Constructing Presheaves from Sensor Readings
# ---------------------------------------------------------------------------

def make_sensor_presheaf(
    space: TopologicalSpace,
    sensor_regions: dict[str, frozenset],
    sensor_readings: dict[str, dict],
) -> Presheaf:
    """Build a presheaf from sensor readings.

    Construction
    ------------
    Each sensor S with region R_S contributes exactly **one** canonical
    section on R_S — its reading.  For an arbitrary open set U the
    sections F(U) are all functions f : U → ℤ whose restriction to
    every sensor sub-region R_S ⊆ U equals sensor S's reading on R_S.

    When sensors agree on overlaps every point has a unique forced value
    and F is a sheaf.  When sensors disagree some larger open sets have
    **no** valid section (the conflicting constraints are unsatisfiable)
    and gluing fails — exactly the sheaf-theoretic signature of
    inconsistency.

    Parameters
    ----------
    space : TopologicalSpace
        The topology (typically built via ``topology_from_covers``).
    sensor_regions : dict[str, frozenset]
        Sensor name → set of covered locations.
    sensor_readings : dict[str, dict]
        Sensor name → {location: measured_value} for each covered location.

    Returns
    -------
    Presheaf
        A presheaf on *space* whose sections reflect the sensor readings.
    """
    # Collect all values that appear in any sensor reading
    all_values: set = set()
    for reading in sensor_readings.values():
        all_values.update(reading.values())

    # For each point, collect the "allowed" values: what do the sensors
    # covering this point say its temperature is?
    point_allowed: dict[object, set] = {}
    for pt in space.points:
        allowed = set()
        for name, region in sensor_regions.items():
            if pt in region:
                allowed.add(sensor_readings[name][pt])
        if not allowed:
            # Point not covered by any sensor — allow all values
            allowed = set(all_values)
        point_allowed[pt] = allowed

    # Build the canonical section for each sensor region
    sensor_canonical: dict[frozenset, frozenset] = {}
    for name, region in sensor_regions.items():
        reading = sensor_readings[name]
        sensor_canonical[region] = frozenset(
            (pt, reading[pt]) for pt in region
        )

    sections: dict[frozenset, frozenset] = {}

    for U in space.open_sets:
        if not U:
            # F(∅) = {frozenset()} — the unique empty function
            sections[U] = frozenset({frozenset()})
            continue

        pts = sorted(U, key=str)
        # Enumerate all functions f : U → values where f(pt) ∈ allowed(pt)
        choices = [sorted(point_allowed[pt], key=str) for pt in pts]

        # Identify sensor regions that are subsets of U — these impose
        # hard constraints: restrict(f, R_S) must equal sensor S's reading.
        sub_regions = [
            (r, sensor_canonical[r])
            for r in sensor_canonical
            if r <= U
        ]

        secs: set[frozenset] = set()
        for combo in itertools.product(*choices):
            sec = frozenset(zip(pts, combo))
            # Check that sec is consistent with every sensor whose
            # region is contained in U.
            ok = True
            for region, canonical in sub_regions:
                restricted = frozenset(
                    (p, v) for p, v in sec if p in region
                )
                if restricted != canonical:
                    ok = False
                    break
            if ok:
                secs.add(sec)
        sections[U] = frozenset(secs)

    return Presheaf(space, sections, name="SensorPresheaf")


# ---------------------------------------------------------------------------
# 3. Consistent Sensors — A Working Sheaf
# ---------------------------------------------------------------------------

def make_consistent_scenario() -> tuple[TopologicalSpace, Presheaf, dict]:
    """Build a consistent sensor network that forms a valid sheaf.

    Three temperature sensors with overlapping coverage::

        Location:  1 ── 2 ── 3 ── 4 ── 5
        Sensor A:  ╰─────────╯
        Sensor B:       ╰─────────╯
        Sensor C:                 ╰────╯

    Readings (°C):
        A: {1:20, 2:22, 3:25}
        B: {2:22, 3:25, 4:28}     ← agrees with A on {2,3}
        C: {4:28, 5:30}           ← agrees with B on {4}

    Because all sensors agree on their overlaps, the presheaf is a sheaf:
    the local readings glue into a single global temperature map.

    Returns
    -------
    tuple[TopologicalSpace, Presheaf, dict]
        (space, presheaf, info) where info contains sensor data for display.
    """
    sensor_regions = {
        "A": frozenset({1, 2, 3}),
        "B": frozenset({2, 3, 4}),
        "C": frozenset({4, 5}),
    }
    sensor_readings = {
        "A": {1: 20, 2: 22, 3: 25},
        "B": {2: 22, 3: 25, 4: 28},
        "C": {4: 28, 5: 30},
    }

    points = frozenset({1, 2, 3, 4, 5})
    covers = list(sensor_regions.values())
    space = topology_from_covers(points, covers)
    presheaf = make_sensor_presheaf(space, sensor_regions, sensor_readings)

    info = {
        "sensor_regions": sensor_regions,
        "sensor_readings": sensor_readings,
        "points": points,
    }
    return space, presheaf, info


# ---------------------------------------------------------------------------
# 4. Faulty Sensor — A Broken Presheaf
# ---------------------------------------------------------------------------

def make_inconsistent_scenario() -> tuple[TopologicalSpace, Presheaf, dict]:
    """Build an inconsistent sensor network where sheaf gluing fails.

    Same three sensors, but Sensor B is faulty — it disagrees with its
    neighbours on the overlap regions:

        A: {1:20, 2:22, 3:25}
        B: {2:23, 3:25, 4:27}     ← CONFLICT: 23≠22 on pt 2, 27≠28 on pt 4
        C: {4:28, 5:30}

    Overlaps::

        A ∩ B = {2, 3}:  A says (2→22, 3→25), B says (2→23, 3→25)
                          Conflict on point 2!
        B ∩ C = {4}:     B says 4→27, C says 4→28
                          Conflict on point 4!

    The resulting presheaf FAILS to be a sheaf — there is no global
    temperature map that agrees with all sensors simultaneously.

    Returns
    -------
    tuple[TopologicalSpace, Presheaf, dict]
        (space, presheaf, info) where info contains sensor data for display.
    """
    sensor_regions = {
        "A": frozenset({1, 2, 3}),
        "B": frozenset({2, 3, 4}),
        "C": frozenset({4, 5}),
    }
    sensor_readings = {
        "A": {1: 20, 2: 22, 3: 25},
        "B": {2: 23, 3: 25, 4: 27},  # faulty!
        "C": {4: 28, 5: 30},
    }

    points = frozenset({1, 2, 3, 4, 5})
    covers = list(sensor_regions.values())
    space = topology_from_covers(points, covers)
    presheaf = make_sensor_presheaf(space, sensor_regions, sensor_readings)

    info = {
        "sensor_regions": sensor_regions,
        "sensor_readings": sensor_readings,
        "points": points,
    }
    return space, presheaf, info


# ---------------------------------------------------------------------------
# 5. Diagnosing Inconsistencies
# ---------------------------------------------------------------------------

def diagnose_inconsistency(presheaf: Presheaf) -> list[str]:
    """Run the sheaf check and return human-readable failure messages.

    For a consistent sensor network, returns an empty list.
    For an inconsistent one, returns descriptions of which axioms fail
    on which open sets and covers.

    Returns
    -------
    list[str]
        Each entry describes a specific axiom failure.
    """
    _ok, failures = presheaf.is_sheaf()
    return failures


def identify_conflicts(
    sensor_regions: dict[str, frozenset],
    sensor_readings: dict[str, dict],
) -> list[str]:
    """Identify specific sensor-to-sensor conflicts on overlap regions.

    Compares every pair of sensors on their shared coverage and reports
    which points have disagreeing readings.

    Returns
    -------
    list[str]
        Human-readable descriptions of each conflict.
    """
    conflicts: list[str] = []
    names = sorted(sensor_regions.keys())
    for i, name_a in enumerate(names):
        for name_b in names[i + 1:]:
            overlap = sensor_regions[name_a] & sensor_regions[name_b]
            if not overlap:
                continue
            for pt in sorted(overlap, key=str):
                val_a = sensor_readings[name_a][pt]
                val_b = sensor_readings[name_b][pt]
                if val_a != val_b:
                    conflicts.append(
                        f"Sensors {name_a} and {name_b} disagree on "
                        f"point {pt}: {name_a} reads {val_a}, "
                        f"{name_b} reads {val_b}"
                    )
    return conflicts


# ---------------------------------------------------------------------------
# 6. Main Demo
# ---------------------------------------------------------------------------

def _fmt_section(s) -> str:
    """Pretty-print a section (frozenset of (point, value) pairs)."""
    if isinstance(s, frozenset) and all(isinstance(p, tuple) for p in s):
        if not s:
            return "∅→∅"
        pairs = sorted(s, key=lambda p: str(p[0]))
        return "{" + ", ".join(f"{p}↦{v}" for p, v in pairs) + "}"
    return str(s)


def _fmt_open_set(U: frozenset) -> str:
    """Pretty-print an open set."""
    if not U:
        return "∅"
    return "{" + ", ".join(str(x) for x in sorted(U, key=str)) + "}"


def main() -> None:
    """Step-by-step educational demonstration of sheaves on sensor networks."""

    W = 68

    print("═" * W)
    print("  SENSOR NETWORK SHEAF — Applied Sheaf Theory")
    print("═" * W)

    # ── §1 Building the Topology ──────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  1. Building a Topology from Sensor Coverage" +
          " " * (W - 49) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print("""
  Imagine three temperature sensors monitoring a row of 5 locations:

      Location:  1 ── 2 ── 3 ── 4 ── 5
      Sensor A:  ╰─────────╯
      Sensor B:       ╰─────────╯
      Sensor C:                 ╰────╯

  Sensor A covers {1, 2, 3}
  Sensor B covers {2, 3, 4}
  Sensor C covers {4, 5}

  The coverage areas define a topology: we close them under ∪ and ∩
  to get all "observable regions":\
""")

    space_c, presheaf_c, info_c = make_consistent_scenario()
    open_sorted = sorted(
        space_c.open_sets,
        key=lambda s: (len(s), str(sorted(s, key=str)))
    )
    for U in open_sorted:
        label = _fmt_open_set(U)
        # Annotate what generated this open set
        note = ""
        if not U:
            note = "(empty set)"
        elif U == frozenset({2, 3}):
            note = "= A ∩ B"
        elif U == frozenset({4}):
            note = "= B ∩ C"
        elif U == frozenset({1, 2, 3}):
            note = "= Sensor A"
        elif U == frozenset({2, 3, 4}):
            note = "= Sensor B"
        elif U == frozenset({4, 5}):
            note = "= Sensor C"
        elif U == frozenset({1, 2, 3, 4}):
            note = "= A ∪ B"
        elif U == frozenset({2, 3, 4, 5}):
            note = "= B ∪ C"
        elif U == frozenset({1, 2, 3, 4, 5}):
            note = "= A ∪ B ∪ C (whole space)"
        print(f"    {label:30s} {note}")

    print(f"\n  Total: {len(space_c.open_sets)} open sets "
          f"(closed under ∪ and ∩).")

    # ── §2 Consistent Sensors ─────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  2. Consistent Sensors → A Valid Sheaf" +
          " " * (W - 42) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print("""
  Temperature readings (°C):
    Sensor A: {1↦20, 2↦22, 3↦25}
    Sensor B: {2↦22, 3↦25, 4↦28}
    Sensor C: {4↦28, 5↦30}

  Key overlaps:
    A ∩ B = {2, 3}:  A reads (22, 25),  B reads (22, 25)  ── agree ✓
    B ∩ C = {4}:     B reads 28,        C reads 28        ── agree ✓\
""")

    print("\n  Checking sheaf axioms on the presheaf of sensor readings...")
    ok_c, failures_c = presheaf_c.is_sheaf()
    if ok_c:
        print("    ✓ All locality checks pass.")
        print("    ✓ All gluing checks pass.")
        print("    ✓ The sensor presheaf IS a sheaf!")
    else:
        print(f"    ✗ Sheaf check failed: {len(failures_c)} failure(s)")
        for f in failures_c[:3]:
            print(f"      {f}")

    # Show the global section
    full_set = frozenset({1, 2, 3, 4, 5})
    print(f"\n  Global sections over the whole space "
          f"F({_fmt_open_set(full_set)}):")
    for s in sorted(presheaf_c.sections[full_set],
                    key=lambda x: str(sorted(x, key=str))):
        print(f"    {_fmt_section(s)}")
    print("\n  There is exactly one global temperature map — the sensors'")
    print("  local readings glue into a unique, coherent whole.  ✓")

    # Show gluing explicitly
    print()
    print("  Gluing in action:")
    region_a = frozenset({1, 2, 3})
    region_b = frozenset({2, 3, 4})
    sec_a = frozenset({(1, 20), (2, 22), (3, 25)})
    sec_b = frozenset({(2, 22), (3, 25), (4, 28)})
    overlap_ab = region_a & region_b
    res_a = presheaf_c.restrict(region_a, overlap_ab, sec_a)
    res_b = presheaf_c.restrict(region_b, overlap_ab, sec_b)
    print(f"    Sensor A on {{1,2,3}}: {_fmt_section(sec_a)}")
    print(f"    Sensor B on {{2,3,4}}: {_fmt_section(sec_b)}")
    print(f"    Restrict both to overlap {{2,3}}:")
    print(f"      A|_{{2,3}} = {_fmt_section(res_a)}")
    print(f"      B|_{{2,3}} = {_fmt_section(res_b)}")
    print(f"    Compatible? {res_a == res_b}  ── they agree on the overlap!")

    # Find the glued section on A∪B = {1,2,3,4}
    region_ab = region_a | region_b
    print(f"\n    Glued section on {{1,2,3,4}}:")
    for s in presheaf_c.sections[region_ab]:
        if (presheaf_c.restrict(region_ab, region_a, s) == sec_a and
                presheaf_c.restrict(region_ab, region_b, s) == sec_b):
            print(f"      {_fmt_section(s)}  ✓")
            break

    # ── §3 Stalks at Each Location ────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  3. Stalks: What Does Each Location \"See\"?" +
          " " * (W - 48) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print()
    for pt in sorted(info_c["points"]):
        stalk = compute_stalk(presheaf_c, pt)
        u_min = space_c.minimal_open_neighborhood(pt)
        stalk_vals = set()
        for germ in stalk:
            for p, v in germ:
                if p == pt:
                    stalk_vals.add(v)
        print(f"  Location {pt}: stalk = {stalk_vals}, "
              f"min neighborhood = {_fmt_open_set(u_min)}")

    print("\n  Each location has exactly one temperature in its stalk —")
    print("  the sensors pinpoint a unique reading at every point.")

    # ── §4 Faulty Sensor ──────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  4. Faulty Sensor → The Sheaf Condition Detects It!" +
          " " * (W - 55) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print("""
  Now suppose Sensor B is faulty — it gives different readings:

    Sensor A: {1↦20, 2↦22, 3↦25}
    Sensor B: {2↦23, 3↦25, 4↦27}   ← FAULTY
    Sensor C: {4↦28, 5↦30}

  Conflicts:
    A ∩ B = {2, 3}:  A reads (22, 25),  B reads (23, 25)  ── DISAGREE on 2!
    B ∩ C = {4}:     B reads 27,        C reads 28        ── DISAGREE!\
""")

    space_i, presheaf_i, info_i = make_inconsistent_scenario()

    # Show identified conflicts
    conflicts = identify_conflicts(
        info_i["sensor_regions"],
        info_i["sensor_readings"],
    )
    print("\n  Conflict analysis:")
    for c in conflicts:
        print(f"    ⚠  {c}")

    # Run sheaf check
    print("\n  Checking sheaf axioms...")
    ok_i, failures_i = presheaf_i.is_sheaf()
    if not ok_i:
        print(f"    ✗ Sheaf check FAILED: {len(failures_i)} failure(s)")
        # Show first few failures
        shown = 0
        for f in failures_i:
            if "Gluing fails" in f:
                print(f"    ✗ {f}")
                shown += 1
                if shown >= 3:
                    break
        if shown == 0:
            for f in failures_i[:3]:
                print(f"    ✗ {f}")
    else:
        print("    ✓ Sheaf check passed (unexpected!)")

    n_global = len(presheaf_i.sections[full_set])
    print(f"\n  The presheaf has {n_global} "
          f"global section(s) over {{1,2,3,4,5}}.")
    if n_global == 0:
        print("""
  No global section exists — the conflicting sensor constraints are
  irreconcilable.  The sheaf condition — specifically, the gluing axiom —
  catches this: a compatible local family (one reading per sensor) cannot
  be assembled into any single global section.\
""")
    else:
        for s in sorted(presheaf_i.sections[full_set],
                        key=lambda x: str(sorted(x, key=str))):
            print(f"    {_fmt_section(s)}")
        print("""
  Multiple global sections exist — but the sheaf condition still fails
  because compatible local families cannot always be glued.\
""")

    # ── §5 Equalizer Perspective ──────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  5. The Equalizer Diagram on Sensor Data" +
          " " * (W - 45) + "│")
    print("└" + "─" * (W - 2) + "┘")

    cover_ab = [frozenset({1, 2, 3}), frozenset({2, 3, 4})]
    ok_eq, msg_eq = check_equalizer(
        presheaf_c, frozenset({1, 2, 3, 4}), cover_ab
    )
    print(f"\n  Consistent case — equalizer on {{1,2,3,4}} "
          f"with cover [A, B]:")
    print(f"    {msg_eq}")

    ok_eq_i, msg_eq_i = check_equalizer(
        presheaf_i, frozenset({1, 2, 3, 4}), cover_ab
    )
    print(f"\n  Faulty case — equalizer on {{1,2,3,4}} "
          f"with cover [A, B]:")
    print(f"    {msg_eq_i}")

    # ── §6 Big Picture ────────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  6. The Big Picture" +
          " " * (W - 23) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print("""
  This sensor network is a finite instantiation of the same sheaf theory
  built abstractly in sheaf_theory.py:

    Abstract                  Sensor Network
    ─────────────────────     ──────────────────────────────
    Topological space X       5 locations {1, 2, 3, 4, 5}
    Open sets τ               Sensor coverage areas + closures
    Presheaf F(U)             Temperature readings over U
    Restriction res(U,V)      Read a sub-region of sensor data
    Locality axiom            No phantom duplicate readings
    Gluing axiom              Consistent sensors → global temp map

  The sheaf axioms are not abstract formalism for its own sake — they
  are a precise mathematical test for data consistency.  When sensors
  agree on their overlaps, the local-to-global principle guarantees a
  unique, coherent global picture.  When they don't, sheaf theory tells
  you exactly where the inconsistency lies.
""")

    print("═" * W)
    print("  Demo complete.  Sheaves detect faulty sensors!")
    print("═" * W)


if __name__ == "__main__":
    main()
