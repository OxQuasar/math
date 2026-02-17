#!/usr/bin/env python3
"""Unit tests for the clock synchronization fiber bundle module."""

import unittest

from sync_bundle import (
    SyncNetwork,
    make_consistent_network,
    make_inconsistent_network,
    make_triangle_network,
    make_inconsistent_triangle,
    find_obstruction_cycles,
    diagnose_sync_failure,
)


class TestSyncNetwork(unittest.TestCase):
    """Tests for SyncNetwork construction and synchronization checks."""

    def test_consistent_is_synchronizable(self) -> None:
        """Consistent network returns (True, ...)."""
        net = make_consistent_network()
        ok, msg = net.is_synchronizable()
        self.assertTrue(ok, msg)

    def test_inconsistent_not_synchronizable(self) -> None:
        """Inconsistent network returns (False, ...)."""
        net = make_inconsistent_network()
        ok, msg = net.is_synchronizable()
        self.assertFalse(ok, msg)

    def test_triangle_consistent(self) -> None:
        """Consistent triangle has holonomy = 0."""
        net = make_triangle_network()
        ok, msg = net.is_synchronizable()
        self.assertTrue(ok, msg)
        # Check the specific cycle holonomy
        cycles = net.cycles()
        self.assertGreater(len(cycles), 0)
        for cycle in cycles:
            self.assertEqual(net.cycle_holonomy(cycle), 0)

    def test_triangle_inconsistent(self) -> None:
        """Inconsistent triangle has holonomy ≠ 0."""
        net = make_inconsistent_triangle()
        ok, msg = net.is_synchronizable()
        self.assertFalse(ok)

    def test_cycle_holonomy_sum(self) -> None:
        """Holonomy = sum of offsets mod n."""
        net = make_consistent_network()
        # Manually compute: 3 + 2 + 4 + 3 = 12 ≡ 0 (mod 12)
        cycle = [0, 1, 2, 3, 0]
        hol = net.cycle_holonomy(cycle)
        self.assertEqual(hol, 0)

        net_i = make_inconsistent_network()
        # 3 + 2 + 4 + 4 = 13 ≡ 1 (mod 12)
        hol_i = net_i.cycle_holonomy(cycle)
        self.assertEqual(hol_i, 1)

    def test_inverse_offsets(self) -> None:
        """offset(b,a) = -offset(a,b) mod n."""
        net = make_consistent_network()
        for (a, b), val in list(net.offsets.items()):
            with self.subTest(a=a, b=b):
                inverse = net.offsets.get((b, a))
                if inverse is not None:
                    self.assertEqual(
                        (val + inverse) % net.modulus, 0,
                        f"offset({a},{b})={val}, "
                        f"offset({b},{a})={inverse}, "
                        f"sum mod {net.modulus} = {(val + inverse) % net.modulus}"
                    )

    def test_consistent_global_assignment(self) -> None:
        """Consistent network has a valid global assignment."""
        net = make_consistent_network()
        asg = net.find_global_assignment()
        self.assertIsNotNone(asg)
        # Verify all edges
        for a, b in net.edges:
            diff = (asg[b] - asg[a]) % net.modulus
            expected = net.offsets[(a, b)]
            self.assertEqual(diff, expected,
                             f"Edge {a}→{b}: {asg[b]}-{asg[a]} ≡ "
                             f"{diff} ≠ {expected}")

    def test_inconsistent_no_global_assignment(self) -> None:
        """Inconsistent network has no valid global assignment."""
        net = make_inconsistent_network()
        asg = net.find_global_assignment()
        self.assertIsNone(asg)

    def test_consistent_assignment_values(self) -> None:
        """The assigned times match expected offsets for triangle."""
        net = make_triangle_network()
        asg = net.find_global_assignment()
        self.assertIsNotNone(asg)
        # Starting at A=0: B should be 2, C should be 5
        self.assertEqual(asg[0], 0)
        self.assertEqual((asg[1] - asg[0]) % 12, 2)
        self.assertEqual((asg[2] - asg[1]) % 12, 3)


class TestObstructionDetection(unittest.TestCase):
    """Tests for cycle obstruction detection."""

    def test_consistent_no_obstructions(self) -> None:
        """find_obstruction_cycles returns [] for consistent network."""
        net = make_consistent_network()
        obstructions = find_obstruction_cycles(net)
        self.assertEqual(obstructions, [])

    def test_inconsistent_finds_cycle(self) -> None:
        """Finds at least one obstructing cycle for inconsistent network."""
        net = make_inconsistent_network()
        obstructions = find_obstruction_cycles(net)
        self.assertGreater(len(obstructions), 0)
        # Each obstruction is (cycle, holonomy_value)
        for cycle, hol in obstructions:
            self.assertNotEqual(hol, 0)
            self.assertEqual(cycle[0], cycle[-1])  # closed path

    def test_diagnosis_string(self) -> None:
        """diagnose_sync_failure returns non-empty for inconsistent."""
        net = make_inconsistent_network()
        diagnosis = diagnose_sync_failure(net)
        self.assertIsInstance(diagnosis, str)
        self.assertGreater(len(diagnosis), 0)
        self.assertIn("impossible", diagnosis.lower())

    def test_consistent_diagnosis(self) -> None:
        """diagnose_sync_failure returns 'synchronizable' for consistent."""
        net = make_consistent_network()
        diagnosis = diagnose_sync_failure(net)
        self.assertIn("synchronizable", diagnosis.lower())


class TestSyncIntegration(unittest.TestCase):
    """Integration tests connecting sync network to bundle concepts."""

    def test_consistent_has_global_section(self) -> None:
        """Global time assignment exists for consistent network."""
        net = make_consistent_network()
        asg = net.find_global_assignment()
        self.assertIsNotNone(asg)
        self.assertEqual(len(asg), len(net.nodes))

    def test_inconsistent_no_global_section(self) -> None:
        """No global time assignment exists for inconsistent network."""
        net = make_inconsistent_network()
        asg = net.find_global_assignment()
        self.assertIsNone(asg)

    def test_synchronizability_matches_holonomy(self) -> None:
        """Network synchronizable iff all holonomies trivial."""
        for factory, expected in [
            (make_consistent_network, True),
            (make_inconsistent_network, False),
            (make_triangle_network, True),
            (make_inconsistent_triangle, False),
        ]:
            with self.subTest(factory=factory.__name__):
                net = factory()
                ok, _ = net.is_synchronizable()
                self.assertEqual(ok, expected)

    def test_holonomy_value_inconsistent(self) -> None:
        """Inconsistent network's cycle holonomy matches expected value."""
        net = make_inconsistent_network()
        # Expected: 3+2+4+4=13≡1 mod 12
        cycle = [0, 1, 2, 3, 0]
        self.assertEqual(net.cycle_holonomy(cycle), 1)

    def test_holonomy_value_inconsistent_triangle(self) -> None:
        """Inconsistent triangle's holonomy is 11."""
        net = make_inconsistent_triangle()
        cycle = [0, 1, 2, 0]
        self.assertEqual(net.cycle_holonomy(cycle), 11)


if __name__ == "__main__":
    unittest.main()
