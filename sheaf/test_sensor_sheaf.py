#!/usr/bin/env python3
"""Unit tests for the sensor network sheaf module."""

import unittest

from sensor_sheaf import (
    topology_from_covers,
    make_sensor_presheaf,
    make_consistent_scenario,
    make_inconsistent_scenario,
    diagnose_inconsistency,
    identify_conflicts,
)
from sheaf_theory import TopologicalSpace, compute_stalk


class TestTopologyFromCovers(unittest.TestCase):
    """Tests for building topologies from sensor coverage sets."""

    def test_basic_closure(self) -> None:
        """Covers {1,2} and {2,3} produce topology containing their ∩ and ∪."""
        points = frozenset({1, 2, 3})
        covers = [frozenset({1, 2}), frozenset({2, 3})]
        space = topology_from_covers(points, covers)

        # Must contain ∅, X, each cover, their intersection, their union
        self.assertIn(frozenset(), space.open_sets)
        self.assertIn(points, space.open_sets)
        self.assertIn(frozenset({1, 2}), space.open_sets)
        self.assertIn(frozenset({2, 3}), space.open_sets)
        self.assertIn(frozenset({2}), space.open_sets)       # intersection
        self.assertIn(frozenset({1, 2, 3}), space.open_sets) # union = X

    def test_validates_as_topology(self) -> None:
        """The result passes TopologicalSpace validation (no ValueError)."""
        points = frozenset({1, 2, 3, 4})
        covers = [frozenset({1, 2}), frozenset({3, 4})]
        # Should not raise
        space = topology_from_covers(points, covers)
        self.assertIsInstance(space, TopologicalSpace)

    def test_single_cover_equals_full_space(self) -> None:
        """One cover that equals the full space produces minimal topology."""
        points = frozenset({1, 2})
        covers = [frozenset({1, 2})]
        space = topology_from_covers(points, covers)
        # At minimum: ∅ and {1,2}
        self.assertIn(frozenset(), space.open_sets)
        self.assertIn(points, space.open_sets)

    def test_disjoint_covers(self) -> None:
        """Disjoint sensors produce a topology where their union is open."""
        points = frozenset({1, 2, 3, 4})
        covers = [frozenset({1, 2}), frozenset({3, 4})]
        space = topology_from_covers(points, covers)
        self.assertIn(frozenset({1, 2}), space.open_sets)
        self.assertIn(frozenset({3, 4}), space.open_sets)
        self.assertIn(frozenset({1, 2, 3, 4}), space.open_sets)
        # Intersection of disjoint sets is ∅
        self.assertIn(frozenset(), space.open_sets)

    def test_invalid_cover_raises(self) -> None:
        """ValueError if a cover set contains points not in the point set."""
        points = frozenset({1, 2})
        covers = [frozenset({1, 2, 3})]  # 3 not in points
        with self.assertRaises(ValueError):
            topology_from_covers(points, covers)

    def test_sensor_scenario_topology_size(self) -> None:
        """The 3-sensor scenario produces the expected number of open sets."""
        points = frozenset({1, 2, 3, 4, 5})
        covers = [
            frozenset({1, 2, 3}),
            frozenset({2, 3, 4}),
            frozenset({4, 5}),
        ]
        space = topology_from_covers(points, covers)
        # Should contain at least: ∅, {2,3}, {4}, {1,2,3}, {2,3,4}, {4,5},
        # {1,2,3,4}, {2,3,4,5}, {1,2,3,4,5}
        self.assertGreaterEqual(len(space.open_sets), 9)
        # Verify specific intersections
        self.assertIn(frozenset({2, 3}), space.open_sets)  # A ∩ B
        self.assertIn(frozenset({4}), space.open_sets)      # B ∩ C


class TestConsistentScenario(unittest.TestCase):
    """Tests for the consistent sensor network."""

    def setUp(self) -> None:
        self.space, self.presheaf, self.info = make_consistent_scenario()

    def test_is_sheaf(self) -> None:
        """Consistent sensors form a valid sheaf."""
        ok, failures = self.presheaf.is_sheaf()
        self.assertTrue(ok, f"Should be a sheaf but got failures: {failures}")
        self.assertEqual(failures, [])

    def test_functoriality(self) -> None:
        """Functor laws (identity + composition) hold."""
        ok, msg = self.presheaf.verify_functoriality()
        self.assertTrue(ok, msg)

    def test_empty_set_singleton(self) -> None:
        """F(∅) has exactly one section (the empty function)."""
        self.assertEqual(len(self.presheaf.sections[frozenset()]), 1)
        self.assertIn(frozenset(), self.presheaf.sections[frozenset()])

    def test_global_section_unique(self) -> None:
        """There is exactly one global section over the full space."""
        full = frozenset({1, 2, 3, 4, 5})
        self.assertEqual(len(self.presheaf.sections[full]), 1)

    def test_global_section_values(self) -> None:
        """The unique global section has the expected temperature values."""
        full = frozenset({1, 2, 3, 4, 5})
        sections = self.presheaf.sections[full]
        self.assertEqual(len(sections), 1)
        global_sec = next(iter(sections))
        reading = dict(global_sec)
        self.assertEqual(reading, {1: 20, 2: 22, 3: 25, 4: 28, 5: 30})

    def test_sections_on_overlap(self) -> None:
        """F(A∩B) = F({2,3}) contains the shared reading."""
        overlap = frozenset({2, 3})
        expected = frozenset({(2, 22), (3, 25)})
        self.assertIn(expected, self.presheaf.sections[overlap])

    def test_gluing_works(self) -> None:
        """Sections from sensor A and B glue into a global section on A∪B."""
        region_a = frozenset({1, 2, 3})
        region_b = frozenset({2, 3, 4})
        region_ab = region_a | region_b

        sec_a = frozenset({(1, 20), (2, 22), (3, 25)})
        sec_b = frozenset({(2, 22), (3, 25), (4, 28)})

        # Find a global section on A∪B that restricts to both
        found = False
        for s in self.presheaf.sections[region_ab]:
            if (self.presheaf.restrict(region_ab, region_a, s) == sec_a and
                    self.presheaf.restrict(region_ab, region_b, s) == sec_b):
                found = True
                break
        self.assertTrue(found, "Should find a glued section on A∪B")

    def test_stalks_unique(self) -> None:
        """Each location has exactly one value in its stalk."""
        for pt in self.info["points"]:
            stalk = compute_stalk(self.presheaf, pt)
            with self.subTest(point=pt):
                self.assertEqual(len(stalk), 1,
                                 f"Stalk at {pt} should have 1 germ")


class TestInconsistentScenario(unittest.TestCase):
    """Tests for the faulty sensor network."""

    def setUp(self) -> None:
        self.space, self.presheaf, self.info = make_inconsistent_scenario()

    def test_is_not_sheaf(self) -> None:
        """Inconsistent sensors do NOT form a sheaf."""
        ok, failures = self.presheaf.is_sheaf()
        self.assertFalse(ok)
        self.assertGreater(len(failures), 0)

    def test_functoriality_still_holds(self) -> None:
        """It's a valid presheaf — functor laws pass even though it's not a sheaf."""
        ok, msg = self.presheaf.verify_functoriality()
        self.assertTrue(ok, msg)

    def test_empty_set_singleton(self) -> None:
        """F(∅) still has exactly one section."""
        self.assertEqual(len(self.presheaf.sections[frozenset()]), 1)

    def test_no_global_section(self) -> None:
        """The full space has NO valid section — conflicts are irreconcilable."""
        full = frozenset({1, 2, 3, 4, 5})
        self.assertEqual(len(self.presheaf.sections[full]), 0)

    def test_overlap_has_multiple_values(self) -> None:
        """On the overlap A∩B = {2,3}, point 2 has two allowed values."""
        overlap = frozenset({2, 3})
        sections = self.presheaf.sections[overlap]
        # Point 2 should have values 22 (from A) and 23 (from B)
        vals_at_2 = set()
        for sec in sections:
            for pt, val in sec:
                if pt == 2:
                    vals_at_2.add(val)
        self.assertIn(22, vals_at_2)
        self.assertIn(23, vals_at_2)

    def test_failure_mentions_gluing(self) -> None:
        """At least one failure message mentions gluing."""
        _ok, failures = self.presheaf.is_sheaf()
        gluing_failures = [f for f in failures if "Gluing fails" in f]
        self.assertGreater(len(gluing_failures), 0,
                           "Expected at least one gluing failure")


class TestIdentifyConflicts(unittest.TestCase):
    """Tests for the conflict identification utility."""

    def test_consistent_has_no_conflicts(self) -> None:
        """Consistent sensors produce an empty conflict list."""
        _, _, info = make_consistent_scenario()
        conflicts = identify_conflicts(
            info["sensor_regions"], info["sensor_readings"]
        )
        self.assertEqual(conflicts, [])

    def test_inconsistent_has_conflicts(self) -> None:
        """Faulty sensors produce a non-empty conflict list."""
        _, _, info = make_inconsistent_scenario()
        conflicts = identify_conflicts(
            info["sensor_regions"], info["sensor_readings"]
        )
        self.assertGreater(len(conflicts), 0)

    def test_conflict_identifies_point_2(self) -> None:
        """Conflict on point 2 between sensors A and B is detected."""
        _, _, info = make_inconsistent_scenario()
        conflicts = identify_conflicts(
            info["sensor_regions"], info["sensor_readings"]
        )
        point_2_conflicts = [c for c in conflicts if "point 2" in c]
        self.assertGreater(len(point_2_conflicts), 0)

    def test_conflict_identifies_point_4(self) -> None:
        """Conflict on point 4 between sensors B and C is detected."""
        _, _, info = make_inconsistent_scenario()
        conflicts = identify_conflicts(
            info["sensor_regions"], info["sensor_readings"]
        )
        point_4_conflicts = [c for c in conflicts if "point 4" in c]
        self.assertGreater(len(point_4_conflicts), 0)


class TestDiagnoseInconsistency(unittest.TestCase):
    """Tests for the diagnose_inconsistency wrapper."""

    def test_returns_empty_for_consistent(self) -> None:
        """Consistent scenario returns no failures."""
        _, presheaf, _ = make_consistent_scenario()
        failures = diagnose_inconsistency(presheaf)
        self.assertEqual(failures, [])

    def test_returns_nonempty_for_inconsistent(self) -> None:
        """Inconsistent scenario returns failure descriptions."""
        _, presheaf, _ = make_inconsistent_scenario()
        failures = diagnose_inconsistency(presheaf)
        self.assertGreater(len(failures), 0)


if __name__ == "__main__":
    unittest.main()
