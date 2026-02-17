#!/usr/bin/env python3
"""
Clock Synchronization via Fiber Bundles — An Applied Example
=============================================================

This module demonstrates fiber bundles in a concrete setting:
**clock synchronization on a network of nodes**.

The core insight: a network of clocks with pairwise time offsets
is naturally modelled by a fiber bundle over the network graph.

  • **Base space** = network nodes (vertices of a graph)
  • **Fiber** = possible clock values (elements of a group, e.g. ℤ_n)
  • **Transition functions** = measured pairwise offsets between neighbors
  • **Holonomy** = accumulated offset around a cycle
  • **Global section** = a consistent global time assignment

When the network is consistent (all holonomies are trivial), the
local offsets can be glued into a unique global time — the bundle
is trivial. When a cycle has non-trivial holonomy, global
synchronization is impossible — the bundle is "twisted."

This directly parallels the cylinder vs Möbius strip: the cylinder
corresponds to a synchronizable network, and the Möbius strip
corresponds to an unsynchronizable one.

Roadmap
-------
  §1  Network graphs and the synchronization problem
  §2  Building a fiber bundle from pairwise offsets
  §3  Consistent network → trivial bundle → global sync exists
  §4  Inconsistent network → non-trivial holonomy → sync impossible
  §5  Detecting which cycle causes the obstruction
  §6  Main demo

No external dependencies — only the Python standard library.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# 1. Network Graphs and the Synchronization Problem
# ---------------------------------------------------------------------------

class SyncNetwork:
    """A network of nodes with measured pairwise time offsets.

    Nodes are integers.  Edges carry offsets: offset(a→b) means
    "node b's clock reads offset(a→b) units ahead of node a's clock."

    Consistency requires: for any cycle a→b→c→...→a, the offsets
    sum to zero (mod the group order).  This is exactly the
    triviality of holonomy in the corresponding fiber bundle.
    """

    __slots__ = ("nodes", "edges", "offsets", "modulus")

    def __init__(self, nodes: list[int], edges: list[tuple[int, int]],
                 offsets: dict[tuple[int, int], int],
                 modulus: int = 12) -> None:
        """
        Parameters
        ----------
        nodes : list of node identifiers (integers).
        edges : list of (a, b) pairs — undirected edges.
        offsets : dict mapping (a, b) edge → offset value.
        modulus : size of the clock group (e.g. 12 for 12-hour clock).

        Automatically computes offset(b, a) = -offset(a, b) mod modulus.
        """
        self.nodes = list(nodes)
        self.edges = list(edges)
        self.modulus = modulus

        # Build complete offset dict with inverse edges
        self.offsets: dict[tuple[int, int], int] = {}
        for (a, b), val in offsets.items():
            self.offsets[(a, b)] = val % modulus
            if (b, a) not in offsets:
                self.offsets[(b, a)] = (-val) % modulus

    def neighbors(self, node: int) -> list[int]:
        """Return list of nodes adjacent to *node*."""
        result = []
        for a, b in self.edges:
            if a == node:
                result.append(b)
            elif b == node:
                result.append(a)
        return result

    def cycles(self) -> list[list[int]]:
        """Find all fundamental cycles in the network (for small graphs).

        Uses DFS to find back edges, then extracts cycles.
        For small graphs, also enumerates simple cycles by brute force.
        Returns list of cycles, each a list starting and ending at same node.
        """
        n = len(self.nodes)
        # Build adjacency list
        adj: dict[int, list[int]] = {node: [] for node in self.nodes}
        for a, b in self.edges:
            adj[a].append(b)
            adj[b].append(a)

        found_cycles: list[list[int]] = []

        # For small graphs, enumerate all simple cycles
        # Use DFS from each node
        for start in self.nodes:
            # DFS looking for cycles back to start
            stack: list[tuple[int, list[int]]] = [(start, [start])]
            while stack:
                node, path = stack.pop()
                for nb in adj[node]:
                    if nb == start and len(path) >= 3:
                        cycle = path + [start]
                        # Normalize: rotate so smallest node is first
                        body = cycle[:-1]
                        min_idx = body.index(min(body))
                        rotated = body[min_idx:] + body[:min_idx] + [body[min_idx]]
                        # Also check reverse direction
                        rev = list(reversed(rotated[:-1])) + [rotated[0]]
                        min_idx_r = rev[:-1].index(min(rev[:-1]))
                        rev_rotated = rev[min_idx_r:-1] + rev[:min_idx_r] + [rev[min_idx_r]]

                        canon = min(
                            tuple(rotated), tuple(rev_rotated)
                        )
                        if list(canon) not in found_cycles:
                            found_cycles.append(list(canon))
                    elif nb not in path and len(path) < n:
                        stack.append((nb, path + [nb]))

        return found_cycles

    def cycle_holonomy(self, cycle: list[int]) -> int:
        """Compute the total offset around a cycle (sum of offsets mod modulus).

        cycle: list of nodes forming a closed path [a, b, c, ..., a].
        """
        total = 0
        for i in range(len(cycle) - 1):
            a, b = cycle[i], cycle[i + 1]
            total += self.offsets.get((a, b), 0)
        return total % self.modulus

    def is_synchronizable(self) -> tuple[bool, str]:
        """True if all cycle holonomies are zero.  Returns (bool, explanation)."""
        all_cycles = self.cycles()
        for cycle in all_cycles:
            hol = self.cycle_holonomy(cycle)
            if hol != 0:
                path_str = " → ".join(str(n) for n in cycle)
                return False, (
                    f"Cycle {path_str} has holonomy {hol} ≠ 0 (mod {self.modulus})"
                )
        return True, f"All {len(all_cycles)} cycle(s) have zero holonomy ✓"

    def find_global_assignment(self) -> dict[int, int] | None:
        """Find a global time assignment consistent with all offsets.

        Uses BFS from the first node, assigning times greedily.
        Returns dict {node: time} or None if inconsistent.
        """
        if not self.nodes:
            return {}

        assignment: dict[int, int] = {self.nodes[0]: 0}
        queue = [self.nodes[0]]
        visited = {self.nodes[0]}

        while queue:
            current = queue.pop(0)
            for nb in self.neighbors(current):
                expected = (assignment[current] + self.offsets.get(
                    (current, nb), 0)) % self.modulus
                if nb in assignment:
                    if assignment[nb] != expected:
                        return None  # Inconsistency found
                else:
                    assignment[nb] = expected
                    visited.add(nb)
                    queue.append(nb)

        return assignment


# ---------------------------------------------------------------------------
# 2. Building a Fiber Bundle from Pairwise Offsets
# ---------------------------------------------------------------------------

def network_to_bundle_description(network: SyncNetwork) -> dict:
    """Describe the fiber bundle corresponding to a synchronization network.

    The base space is the network graph (nodes as a discrete space).
    The fiber is ℤ_modulus.
    The transition functions on each edge encode the pairwise offsets.

    Returns a dict describing the bundle structure for display.
    """
    return {
        "base": network.nodes,
        "fiber": list(range(network.modulus)),
        "structure_group": f"ℤ_{network.modulus}",
        "transitions": {
            f"{a}→{b}": network.offsets[(a, b)]
            for a, b in network.offsets
        },
        "is_trivial": network.is_synchronizable()[0],
    }


# ---------------------------------------------------------------------------
# 3. Consistent Network — Trivial Bundle
# ---------------------------------------------------------------------------

def make_consistent_network() -> SyncNetwork:
    """A 4-node network where all clocks can be synchronized.

    Node layout (a ring):
        A(0) ── B(1)
        |        |
        D(3) ── C(2)

    Offsets: A→B = +3, B→C = +2, C→D = +4, D→A = +3
    Loop holonomy: 3 + 2 + 4 + 3 = 12 ≡ 0 (mod 12) ✓
    Global assignment: A=0, B=3, C=5, D=9
    """
    nodes = [0, 1, 2, 3]
    edges = [(0, 1), (1, 2), (2, 3), (3, 0)]
    offsets = {
        (0, 1): 3,
        (1, 2): 2,
        (2, 3): 4,
        (3, 0): 3,
    }
    return SyncNetwork(nodes, edges, offsets, modulus=12)


def make_inconsistent_network() -> SyncNetwork:
    """A 4-node network where synchronization is impossible.

    Same topology as above, but:
    Offsets: A→B = +3, B→C = +2, C→D = +4, D→A = +4
    Loop holonomy: 3 + 2 + 4 + 4 = 13 ≡ 1 (mod 12) ✗
    No consistent global time exists!
    """
    nodes = [0, 1, 2, 3]
    edges = [(0, 1), (1, 2), (2, 3), (3, 0)]
    offsets = {
        (0, 1): 3,
        (1, 2): 2,
        (2, 3): 4,
        (3, 0): 4,
    }
    return SyncNetwork(nodes, edges, offsets, modulus=12)


def make_triangle_network() -> SyncNetwork:
    """A simple 3-node triangle for a minimal example.

    Consistent: A→B=2, B→C=3, C→A=7  (holonomy 2+3+7=12≡0)
    """
    nodes = [0, 1, 2]
    edges = [(0, 1), (1, 2), (2, 0)]
    offsets = {
        (0, 1): 2,
        (1, 2): 3,
        (2, 0): 7,
    }
    return SyncNetwork(nodes, edges, offsets, modulus=12)


def make_inconsistent_triangle() -> SyncNetwork:
    """A 3-node triangle that cannot be synchronized.

    A→B=2, B→C=3, C→A=6  (holonomy 2+3+6=11≡11≠0)
    """
    nodes = [0, 1, 2]
    edges = [(0, 1), (1, 2), (2, 0)]
    offsets = {
        (0, 1): 2,
        (1, 2): 3,
        (2, 0): 6,
    }
    return SyncNetwork(nodes, edges, offsets, modulus=12)


# ---------------------------------------------------------------------------
# 4. Detecting Which Cycle Causes the Obstruction
# ---------------------------------------------------------------------------

def find_obstruction_cycles(network: SyncNetwork) -> list[tuple[list[int], int]]:
    """Find all cycles with non-trivial holonomy.

    Returns list of (cycle, holonomy_value) for each obstructing cycle.
    """
    obstructions = []
    for cycle in network.cycles():
        hol = network.cycle_holonomy(cycle)
        if hol != 0:
            obstructions.append((cycle, hol))
    return obstructions


def diagnose_sync_failure(network: SyncNetwork) -> str:
    """Human-readable diagnosis of why synchronization fails.

    Reports each obstructing cycle and its holonomy.
    """
    obstructions = find_obstruction_cycles(network)
    if not obstructions:
        return "Network is synchronizable — no obstructions found."

    node_names = {0: "A", 1: "B", 2: "C", 3: "D", 4: "E"}
    lines = [f"Synchronization impossible — {len(obstructions)} "
             f"obstructing cycle(s) found:"]
    for cycle, hol in obstructions:
        names = [node_names.get(n, str(n)) for n in cycle]
        path_str = " → ".join(names)
        offsets_str = " + ".join(
            str(network.offsets[(cycle[i], cycle[i + 1])])
            for i in range(len(cycle) - 1)
        )
        lines.append(
            f"  Cycle {path_str}: offsets {offsets_str} = "
            f"{sum(network.offsets[(cycle[i], cycle[i+1])] for i in range(len(cycle)-1))} "
            f"≡ {hol} (mod {network.modulus}) ≠ 0"
        )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 5. Main Demo
# ---------------------------------------------------------------------------

def main() -> None:
    """Demonstrate clock synchronization as a fiber bundle problem."""

    W = 68
    node_names = {0: "A", 1: "B", 2: "C", 3: "D"}

    def fmt_node(n: int) -> str:
        return node_names.get(n, str(n))

    print("═" * W)
    print("  CLOCK SYNCHRONIZATION — Fiber Bundles in Action")
    print("═" * W)

    # ── §1 The Synchronization Problem ─────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  1. The Synchronization Problem" +
          " " * (W - 35) + "│")
    print("│     \"Can we assign consistent global time to a network?\"" +
          " " * (W - 58) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print("""
  Four nodes form a ring network. Each edge carries a measured
  time offset between neighboring clocks:

      A ──(+3)── B
      |           |
    (+3)       (+2)
      |           |
      D ──(+4)── C

  Question: can we assign absolute times to each node so that
  every pairwise offset is respected?

  This is a fiber bundle problem:
    • Base space  = {A, B, C, D}  (network nodes)
    • Fiber       = ℤ₁₂           (12-hour clock values)
    • Transitions = pairwise offsets on edges
    • Section     = consistent global time assignment""")

    # ── §2 Consistent Network ──────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  2. Consistent Network — The Trivial Bundle" +
          " " * (W - 48) + "│")
    print("│     \"All clocks agree around every loop\"" +
          " " * (W - 44) + "│")
    print("└" + "─" * (W - 2) + "┘")

    net_c = make_consistent_network()
    print(f"\n  Offsets: A→B = +3, B→C = +2, C→D = +4, D→A = +3")

    cycle = net_c.cycles()[0] if net_c.cycles() else [0, 1, 2, 3, 0]
    hol = net_c.cycle_holonomy(cycle)
    path_str = " → ".join(fmt_node(n) for n in cycle)
    offsets_list = [net_c.offsets[(cycle[i], cycle[i + 1])]
                    for i in range(len(cycle) - 1)]
    print(f"  Loop: {path_str}")
    print(f"  Holonomy: {' + '.join(str(o) for o in offsets_list)}"
          f" = {sum(offsets_list)} ≡ {hol} (mod 12)")

    ok, msg = net_c.is_synchronizable()
    print(f"\n  Synchronizable? {msg}")

    assignment = net_c.find_global_assignment()
    if assignment is not None:
        print(f"\n  Global time assignment:")
        for node in sorted(assignment):
            print(f"    {fmt_node(node)}: {assignment[node]:2d}:00")
        # Verify
        print(f"\n  Verification:")
        for a, b in net_c.edges:
            diff = (assignment[b] - assignment[a]) % 12
            expected = net_c.offsets[(a, b)]
            status = "✓" if diff == expected else "✗"
            print(f"    {fmt_node(a)}→{fmt_node(b)}: "
                  f"{assignment[b]} - {assignment[a]} ≡ {diff} "
                  f"(expected {expected}) {status}")

    # ── §3 Inconsistent Network ────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  3. Inconsistent Network — The Twisted Bundle" +
          " " * (W - 50) + "│")
    print("│     \"Going around a loop, time doesn't come back\"" +
          " " * (W - 53) + "│")
    print("└" + "─" * (W - 2) + "┘")

    net_i = make_inconsistent_network()
    print(f"\n  Offsets: A→B = +3, B→C = +2, C→D = +4, D→A = +4")

    cycle_i = net_i.cycles()[0] if net_i.cycles() else [0, 1, 2, 3, 0]
    hol_i = net_i.cycle_holonomy(cycle_i)
    path_str_i = " → ".join(fmt_node(n) for n in cycle_i)
    offsets_list_i = [net_i.offsets[(cycle_i[j], cycle_i[j + 1])]
                      for j in range(len(cycle_i) - 1)]
    print(f"  Loop: {path_str_i}")
    print(f"  Holonomy: {' + '.join(str(o) for o in offsets_list_i)}"
          f" = {sum(offsets_list_i)} ≡ {hol_i} (mod 12)")

    ok_i, msg_i = net_i.is_synchronizable()
    print(f"\n  Synchronizable? No! {msg_i}")

    assignment_i = net_i.find_global_assignment()
    if assignment_i is None:
        print(f"\n  No consistent global time assignment exists!")
        print(f"  The bundle is twisted — like a Möbius strip for clocks.")

    # ── §4 Diagnosis ───────────────────────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  4. Diagnosis: Finding the Obstructing Cycle" +
          " " * (W - 49) + "│")
    print("│     \"Which loop carries the twist?\"" +
          " " * (W - 39) + "│")
    print("└" + "─" * (W - 2) + "┘")

    diagnosis = diagnose_sync_failure(net_i)
    print(f"\n  {diagnosis}")

    print(f"\n  Triangle examples:")
    tri_c = make_triangle_network()
    tri_i = make_inconsistent_triangle()
    ok_tc, msg_tc = tri_c.is_synchronizable()
    ok_ti, msg_ti = tri_i.is_synchronizable()
    print(f"    Consistent triangle (2+3+7=12≡0): {msg_tc}")
    print(f"    Inconsistent triangle (2+3+6=11≡11): Not synchronizable!")

    asg_tri = tri_c.find_global_assignment()
    if asg_tri is not None:
        tri_names = {0: "A", 1: "B", 2: "C"}
        vals = ", ".join(f"{tri_names[k]}={asg_tri[k]}" for k in sorted(asg_tri))
        print(f"    Consistent assignment: {vals}")

    # ── §5 The Fiber Bundle Connection ─────────────────────────────────
    print()
    print("┌" + "─" * (W - 2) + "┐")
    print("│  5. The Fiber Bundle Connection" +
          " " * (W - 35) + "│")
    print("│     \"From clock networks to Möbius strips\"" +
          " " * (W - 47) + "│")
    print("└" + "─" * (W - 2) + "┘")

    print("""
  Dictionary: Clock Sync ↔ Fiber Bundles

  ┌──────────────────────┬──────────────────────────────────┐
  │ Clock Network        │ Fiber Bundle                     │
  ├──────────────────────┼──────────────────────────────────┤
  │ Nodes                │ Base space B                     │
  │ Clock values (ℤ₁₂)  │ Fiber F                          │
  │ Pairwise offsets     │ Transition functions             │
  │ Loop offset sum      │ Holonomy                         │
  │ Global time          │ Global section                   │
  │ Synchronizable?      │ Bundle trivial?                  │
  │ Offset = 0 on loops  │ Holonomy = identity              │
  │ Inconsistent loop    │ Non-trivial holonomy (twist)     │
  └──────────────────────┴──────────────────────────────────┘

  The analogy is exact:
    • Consistent network = cylinder (trivial bundle)
      → Global section (time assignment) exists.
    • Inconsistent network = Möbius strip (twisted bundle)
      → No global section — synchronization impossible.

  The holonomy around a loop is the obstruction to global sync,
  just as the holonomy of the Möbius strip prevents a global
  non-vanishing section.""")

    print()
    print("═" * W)
    print("  Demo complete.  Clock sync is fiber bundle theory in disguise.")
    print("═" * W)


if __name__ == "__main__":
    main()
