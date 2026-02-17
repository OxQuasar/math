#!/usr/bin/env python3
"""
Functorial Data Migration — Categories in the Database
=======================================================

A pure-Python educational module demonstrating the deep connection
between category theory and database theory.

The core insight:
  • A database **schema** IS a category.
  • A database **instance** IS a functor (schema → Set).
  • A schema **mapping** IS a functor between categories.
  • Data **migration** is functor composition — provably correct,
    with zero custom migration code.

This module imports the abstract machinery from ``category_theory.py``
and applies it to a concrete data-management scenario.

Roadmap
-------
  §1  Schemas as categories — tables are objects, foreign keys are arrows
  §2  Instances as functors — rows are set elements, FK maps are functions
  §3  Schema mappings — structure-preserving maps between schemas
  §4  Functorial data migration — the pullback Δ_F
  §5  Example schemas and instances
  §6  Record transformations — natural transformations between instances
  §7  Main demo

No external dependencies — only the Python standard library.
"""

from __future__ import annotations

from category_theory import Category, Functor, NaturalTransformation


# ---------------------------------------------------------------------------
# 1. Schemas as Categories
# ---------------------------------------------------------------------------

class Schema:
    """A database schema as a finitely-presented category.

    Objects = tables, generating morphisms = foreign keys, with optional
    path equations constraining composite paths.

    Path equations are oriented as rewrite rules (longer LHS → shorter
    RHS) to guarantee termination.  The algorithm computes all composite
    morphisms via BFS and reduces by path equations.
    """

    __slots__ = ("tables", "foreign_keys", "path_equations",
                 "_paths", "_composition", "_identities", "name")

    def __init__(self, tables: frozenset, foreign_keys: dict,
                 path_equations: list | None = None,
                 name: str = "S") -> None:
        """Build the schema's path category.

        Parameters
        ----------
        tables : frozenset
            Set of table names (category objects).
        foreign_keys : dict
            fk_name → (source_table, target_table).
        path_equations : list, optional
            [(path1, path2), ...] where each path is a list of FK names.
            The longer side is rewritten to the shorter side.
        """
        self.tables = frozenset(tables)
        self.foreign_keys = dict(foreign_keys)
        self.path_equations = list(path_equations or [])
        self.name = name

        # Validate FK endpoints
        for fk, (src, tgt) in self.foreign_keys.items():
            if src not in self.tables:
                raise ValueError(f"FK {fk!r} source {src!r} not in tables")
            if tgt not in self.tables:
                raise ValueError(f"FK {fk!r} target {tgt!r} not in tables")

        # Validate path equations reference valid FKs
        for lhs, rhs in self.path_equations:
            for path in (lhs, rhs):
                for fk in path:
                    if fk not in self.foreign_keys:
                        raise ValueError(
                            f"Path equation references unknown FK {fk!r}")

        # Build path category
        self._identities = {t: f"id_{t}" for t in self.tables}
        self._paths = {}    # morphism_label → (dom, cod, path_as_fk_list)
        self._composition = {}

        # Initialize: identities
        for t in self.tables:
            self._paths[f"id_{t}"] = (t, t, [])

        # Initialize: length-1 paths (foreign keys)
        for fk, (src, tgt) in self.foreign_keys.items():
            self._paths[fk] = (src, tgt, [fk])

        # BFS: generate composite paths
        changed = True
        safety = 0
        while changed:
            changed = False
            safety += 1
            if len(self._paths) > 1000:
                raise ValueError(
                    "Path generation exceeded 1000 morphisms — "
                    "may not produce a finite category")
            new_paths = {}
            for m1, (d1, c1, p1) in list(self._paths.items()):
                for m2, (d2, c2, p2) in list(self._paths.items()):
                    if c1 != d2:
                        continue
                    raw_path = p1 + p2
                    reduced = self._reduce_path(raw_path)
                    label = self._path_label(d1, c2, reduced)
                    if label not in self._paths and label not in new_paths:
                        new_paths[label] = (d1, c2, reduced)
                        changed = True
            self._paths.update(new_paths)

        # Build composition table
        for m1, (d1, c1, p1) in self._paths.items():
            for m2, (d2, c2, p2) in self._paths.items():
                if c1 != d2:
                    continue
                raw = p1 + p2
                reduced = self._reduce_path(raw)
                label = self._path_label(d1, c2, reduced)
                self._composition[(m1, m2)] = label

    def _reduce_path(self, path: list) -> list:
        """Reduce a path by applying path equations as rewrite rules."""
        path = list(path)
        changed = True
        while changed:
            changed = False
            for lhs, rhs in self.path_equations:
                # Orient: longer side is the LHS to rewrite
                if len(lhs) < len(rhs):
                    lhs, rhs = rhs, lhs
                # Scan for LHS as a subpath
                for i in range(len(path) - len(lhs) + 1):
                    if path[i:i + len(lhs)] == list(lhs):
                        path = path[:i] + list(rhs) + path[i + len(lhs):]
                        changed = True
                        break
        return path

    def _path_label(self, dom, cod, path: list) -> str:
        """Generate a canonical label for a path."""
        if not path:
            return f"id_{dom}"
        if len(path) == 1:
            return path[0]
        return ";".join(path)

    def morphisms(self) -> dict:
        """Return morphisms dict: label → (dom, cod)."""
        return {label: (d, c) for label, (d, c, _) in self._paths.items()}

    def to_category(self) -> Category:
        """Convert to a Category instance for generic operations."""
        morphisms = self.morphisms()
        return Category(self.tables, morphisms, self._composition,
                        self._identities, name=self.name)


# ---------------------------------------------------------------------------
# 2. Instances — Set-Valued Functors
# ---------------------------------------------------------------------------

class Instance:
    """A database instance: data populating a schema.

    Mathematically, an instance is a functor I: S → FinSet:
      • I(table) = set of rows
      • I(fk) = function mapping each row to its foreign-key target
    """

    __slots__ = ("schema", "data", "fk_maps", "name")

    def __init__(self, schema: Schema, data: dict, fk_maps: dict,
                 name: str = "I") -> None:
        """Build and validate an instance.

        Parameters
        ----------
        schema : Schema
        data : dict
            table_name → frozenset of row identifiers.
        fk_maps : dict
            fk_name → dict mapping each source row to a target row.
        """
        self.schema = schema
        self.data = {t: frozenset(rows) for t, rows in data.items()}
        self.fk_maps = {fk: dict(m) for fk, m in fk_maps.items()}
        self.name = name

        self._validate()

    def _validate(self) -> None:
        # Every table has data
        for t in self.schema.tables:
            if t not in self.data:
                raise ValueError(f"No data for table {t!r}")

        # Every FK has a map
        for fk in self.schema.foreign_keys:
            if fk not in self.fk_maps:
                raise ValueError(f"No FK map for {fk!r}")

        # FK maps cover all source rows and target valid rows
        for fk, (src, tgt) in self.schema.foreign_keys.items():
            fk_map = self.fk_maps[fk]
            for row in self.data[src]:
                if row not in fk_map:
                    raise ValueError(
                        f"FK {fk!r} not defined for row {row!r} "
                        f"in {src!r}")
                target_row = fk_map[row]
                if target_row not in self.data[tgt]:
                    raise ValueError(
                        f"FK {fk!r} maps {row!r} to {target_row!r} "
                        f"which is not in {tgt!r} "
                        f"(dangling foreign key)")

        # Path equations respected
        for lhs_path, rhs_path in self.schema.path_equations:
            # Determine common domain
            if lhs_path:
                src = self.schema.foreign_keys[lhs_path[0]][0]
            elif rhs_path:
                src = self.schema.foreign_keys[rhs_path[0]][0]
            else:
                continue
            for row in self.data[src]:
                lval = self._apply_path(row, lhs_path)
                rval = self._apply_path(row, rhs_path)
                if lval != rval:
                    raise ValueError(
                        f"Path equation [{'>'.join(lhs_path)}] = "
                        f"[{'>'.join(rhs_path)}] violated at "
                        f"row {row!r}: {lval!r} ≠ {rval!r}")

    def _apply_path(self, row, path: list):
        """Follow a path of FK maps starting from row."""
        current = row
        for fk in path:
            current = self.fk_maps[fk][current]
        return current

    def verify_functor_laws(self) -> tuple[bool, list[str]]:
        """Verify that this instance respects functor laws."""
        msgs = []

        # Identity: FK map for identity path is identity
        # (implicit — identities map rows to themselves)

        # Composition: composite FK maps agree with composed path
        for (m1, m2), h in self.schema._composition.items():
            _, _, p1 = self.schema._paths[m1]
            _, _, p2 = self.schema._paths[m2]
            _, _, ph = self.schema._paths[h]
            src = self.schema._paths[m1][0]
            for row in self.data.get(src, frozenset()):
                v_composed = self._apply_path(row, p1 + p2)
                v_result = self._apply_path(row, ph)
                if v_composed != v_result:
                    msgs.append(
                        f"Composition violated: {m1};{m2} ≠ {h} "
                        f"at row {row!r}")

        if msgs:
            return False, msgs
        return True, ["All functor laws verified ✓"]


# ---------------------------------------------------------------------------
# 3. Schema Mappings — Functors Between Schemas
# ---------------------------------------------------------------------------

class SchemaMapping:
    """A structure-preserving map between schemas.

    Mathematically, a functor F: S₁ → S₂:
      • table_map: source_table → target_table
      • fk_map: source_fk → path of target FKs
    """

    __slots__ = ("source", "target", "table_map", "fk_map", "name")

    def __init__(self, source: Schema, target: Schema,
                 table_map: dict, fk_map: dict,
                 name: str = "F") -> None:
        self.source = source
        self.target = target
        self.table_map = dict(table_map)
        self.fk_map = dict(fk_map)
        self.name = name

        self._validate()

    def _validate(self) -> None:
        # table_map covers all source tables
        for t in self.source.tables:
            if t not in self.table_map:
                raise ValueError(
                    f"table_map not defined for {t!r}")
            if self.table_map[t] not in self.target.tables:
                raise ValueError(
                    f"table_map[{t!r}] = {self.table_map[t]!r} "
                    f"not in target tables")

        # fk_map covers all source FKs
        for fk in self.source.foreign_keys:
            if fk not in self.fk_map:
                raise ValueError(
                    f"fk_map not defined for FK {fk!r}")

        # Domain/codomain preservation
        for fk, (src, tgt) in self.source.foreign_keys.items():
            path = self.fk_map[fk]
            if not path:
                # Empty path = identity: src and tgt must map to same table
                if self.table_map[src] != self.table_map[tgt]:
                    raise ValueError(
                        f"FK {fk!r} maps to empty path but "
                        f"{src!r}↦{self.table_map[src]!r} ≠ "
                        f"{tgt!r}↦{self.table_map[tgt]!r}")
                continue
            # Check that path starts at table_map[src]
            first_src = self.target.foreign_keys[path[0]][0]
            if first_src != self.table_map[src]:
                raise ValueError(
                    f"FK {fk!r}: path starts at {first_src!r} but "
                    f"F({src!r}) = {self.table_map[src]!r}")
            # Check that path ends at table_map[tgt]
            last_tgt = self.target.foreign_keys[path[-1]][1]
            if last_tgt != self.table_map[tgt]:
                raise ValueError(
                    f"FK {fk!r}: path ends at {last_tgt!r} but "
                    f"F({tgt!r}) = {self.table_map[tgt]!r}")
            # Check path is composable
            for i in range(len(path) - 1):
                c_i = self.target.foreign_keys[path[i]][1]
                d_next = self.target.foreign_keys[path[i + 1]][0]
                if c_i != d_next:
                    raise ValueError(
                        f"FK {fk!r}: path not composable at "
                        f"{path[i]!r} → {path[i+1]!r}")

        # Path equations preserved
        for lhs, rhs in self.source.path_equations:
            mapped_lhs = self._map_path(lhs)
            mapped_rhs = self._map_path(rhs)
            reduced_lhs = self.target._reduce_path(mapped_lhs)
            reduced_rhs = self.target._reduce_path(mapped_rhs)
            if reduced_lhs != reduced_rhs:
                raise ValueError(
                    f"Path equation not preserved: "
                    f"F({lhs}) = {mapped_lhs} ≠ F({rhs}) = {mapped_rhs}")

    def _map_path(self, path: list) -> list:
        """Map a source path to a target path."""
        result = []
        for fk in path:
            result.extend(self.fk_map[fk])
        return result


# ---------------------------------------------------------------------------
# 4. Functorial Data Migration — The Pullback Δ_F
# ---------------------------------------------------------------------------

def migrate_data(mapping: SchemaMapping,
                 instance: Instance) -> Instance:
    """Pullback migration Δ_F(I) = I ∘ F.

    For each source table T:  Δ_F(I)(T) = I(F(T))
    For each source FK fk:    Δ_F(I)(fk) = I(F(fk))  (composed FK path)

    You write zero lines of migration code.  The functor gives it
    for free, provably correct.
    """
    new_data = {}
    for t in mapping.source.tables:
        target_table = mapping.table_map[t]
        new_data[t] = instance.data[target_table]

    new_fk_maps = {}
    for fk in mapping.source.foreign_keys:
        path = mapping.fk_map[fk]
        src_table = mapping.source.foreign_keys[fk][0]
        target_src = mapping.table_map[src_table]
        # Compose the FK maps along the path
        if not path:
            # Identity: every row maps to itself
            new_fk_maps[fk] = {r: r for r in instance.data[target_src]}
        else:
            func = {}
            for row in instance.data[target_src]:
                current = row
                for step in path:
                    current = instance.fk_maps[step][current]
                func[row] = current
            new_fk_maps[fk] = func

    return Instance(mapping.source, new_data, new_fk_maps,
                    name=f"Δ_{mapping.name}({instance.name})")


def compose_mappings(F: SchemaMapping,
                     G: SchemaMapping) -> SchemaMapping:
    """Compose schema mappings: (G∘F).

    Key property: Δ(G∘F) = Δ_F ∘ Δ_G  (contravariant!).
    """
    table_map = {t: G.table_map[F.table_map[t]]
                 for t in F.source.tables}
    fk_map = {}
    for fk in F.source.foreign_keys:
        # F maps fk to a path in F.target
        f_path = F.fk_map[fk]
        # G maps each FK in that path to a path in G.target
        g_path = []
        for step in f_path:
            g_path.extend(G.fk_map[step])
        fk_map[fk] = g_path
    return SchemaMapping(F.source, G.target, table_map, fk_map,
                         name=f"{G.name}∘{F.name}")


def verify_migration_composition(F: SchemaMapping, G: SchemaMapping,
                                 instance: Instance) -> tuple[bool, str]:
    """Verify Δ(G∘F)(I) = Δ_F(Δ_G(I))."""
    GF = compose_mappings(F, G)
    direct = migrate_data(GF, instance)
    two_step = migrate_data(F, migrate_data(G, instance))

    for t in F.source.tables:
        if direct.data[t] != two_step.data[t]:
            return False, (
                f"Data mismatch at table {t!r}: "
                f"direct ≠ two-step")
        for fk in F.source.foreign_keys:
            src = F.source.foreign_keys[fk][0]
            for row in direct.data[src]:
                d = direct.fk_maps[fk].get(row)
                s = two_step.fk_maps[fk].get(row)
                if d != s:
                    return False, (
                        f"FK mismatch at {fk!r}, row {row!r}: "
                        f"{d!r} ≠ {s!r}")
    return True, "Δ(G∘F)(I) = Δ_F(Δ_G(I)) verified ✓"


# ---------------------------------------------------------------------------
# 5. Example Schemas and Instances
# ---------------------------------------------------------------------------

def make_employee_dept_schema() -> Schema:
    """Schema: Employee --works_in--> Department."""
    return Schema(
        tables=frozenset({"Employee", "Department"}),
        foreign_keys={"works_in": ("Employee", "Department")},
        name="EmpDept")


def make_person_group_schema() -> Schema:
    """Schema: Person --belongs_to--> Group."""
    return Schema(
        tables=frozenset({"Person", "Group"}),
        foreign_keys={"belongs_to": ("Person", "Group")},
        name="PersGrp")


def make_company_schema() -> Schema:
    """Richer schema with a cycle and path equation.

    Employee --works_in--> Department --managed_by--> Employee

    Path equation: works_in;managed_by;works_in = works_in
    ("An employee's manager works in the same department")
    """
    return Schema(
        tables=frozenset({"Employee", "Department"}),
        foreign_keys={
            "works_in": ("Employee", "Department"),
            "managed_by": ("Department", "Employee"),
        },
        path_equations=[
            (["works_in", "managed_by", "works_in"], ["works_in"]),
        ],
        name="Company")


def make_sample_instance(schema: Schema | None = None) -> Instance:
    """Concrete data for the Employee/Department schema.

    Departments: {eng, sales, hr}
    Employees: {alice, bob, carol, dave}
    works_in: alice→eng, bob→eng, carol→sales, dave→hr
    """
    if schema is None:
        schema = make_employee_dept_schema()
    return Instance(
        schema=schema,
        data={
            "Employee": {"alice", "bob", "carol", "dave"},
            "Department": {"eng", "sales", "hr"},
        },
        fk_maps={
            "works_in": {
                "alice": "eng", "bob": "eng",
                "carol": "sales", "dave": "hr",
            },
        },
        name="SampleData")


def make_valid_mapping() -> tuple[SchemaMapping, Schema, Schema]:
    """Schema mapping: EmpDept → PersGrp.

    Employee ↦ Person, Department ↦ Group, works_in ↦ [belongs_to].
    """
    s1 = make_employee_dept_schema()
    s2 = make_person_group_schema()
    mapping = SchemaMapping(
        s1, s2,
        table_map={"Employee": "Person", "Department": "Group"},
        fk_map={"works_in": ["belongs_to"]},
        name="F")
    return mapping, s1, s2


# ---------------------------------------------------------------------------
# 6. Record Transformations — Natural Transformations Between Instances
# ---------------------------------------------------------------------------

class RecordTransformation:
    """A natural transformation between instances on the same schema.

    Components: for each table T, a function mapping source rows to
    target rows, such that FK maps commute with the transformation.

    Naturality: transform then follow FK = follow FK then transform.
    """

    __slots__ = ("source_instance", "target_instance", "components", "name")

    def __init__(self, source_instance: Instance,
                 target_instance: Instance,
                 components: dict, name: str = "τ") -> None:
        self.source_instance = source_instance
        self.target_instance = target_instance
        self.components = dict(components)
        self.name = name

        self._validate()

    def _validate(self) -> None:
        src, tgt = self.source_instance, self.target_instance
        if src.schema is not tgt.schema:
            raise ValueError("Instances must share the same schema")

        # Components cover all tables
        for t in src.schema.tables:
            if t not in self.components:
                raise ValueError(
                    f"No component for table {t!r}")
            comp = self.components[t]
            # Must map every source row to a valid target row
            for row in src.data[t]:
                if row not in comp:
                    raise ValueError(
                        f"Component for {t!r} missing row {row!r}")
                if comp[row] not in tgt.data[t]:
                    raise ValueError(
                        f"Component for {t!r} maps {row!r} to "
                        f"{comp[row]!r} which is not in target")

        # Naturality: for each FK, transform then follow = follow then transform
        for fk, (src_t, tgt_t) in src.schema.foreign_keys.items():
            for row in src.data[src_t]:
                # Transform then follow FK
                transformed = self.components[src_t][row]
                then_fk = tgt.fk_maps[fk][transformed]
                # Follow FK then transform
                followed = src.fk_maps[fk][row]
                then_transform = self.components[tgt_t][followed]
                if then_fk != then_transform:
                    raise ValueError(
                        f"Naturality fails at FK {fk!r}, row {row!r}: "
                        f"τ then FK = {then_fk!r} ≠ "
                        f"FK then τ = {then_transform!r}")


# ---------------------------------------------------------------------------
# 7. Main Demo
# ---------------------------------------------------------------------------

def _box_header(W: int, num: int, title: str, subtitle: str = "") -> None:
    """Print a section header in the standard box style."""
    print()
    print("┌" + "─" * (W - 2) + "┐")
    line1 = f"  {num}. {title}"
    print("│" + line1 + " " * (W - 2 - len(line1)) + "│")
    if subtitle:
        line2 = f"     \"{subtitle}\""
        print("│" + line2 + " " * (W - 2 - len(line2)) + "│")
    print("└" + "─" * (W - 2) + "┘")


def main() -> None:
    """Step-by-step demonstration of functorial data migration."""

    W = 68

    print("═" * W)
    print("  FUNCTORIAL DATA MIGRATION — Categories in the Database")
    print("═" * W)

    # ── §1 Schemas as Categories ───────────────────────────────────────
    _box_header(W, 1, "Schemas as Categories",
                "Tables are objects, foreign keys are arrows.")

    schema = make_employee_dept_schema()
    print(f"\n  Schema: Employee --works_in--> Department")
    print(f"    Tables (objects): {set(schema.tables)}")
    print(f"    Foreign keys (arrows):")
    for fk, (src, tgt) in schema.foreign_keys.items():
        print(f"      {fk}: {src} → {tgt}")

    cat = schema.to_category()
    print(f"\n  As a category ({len(cat.morphisms)} morphisms):")
    for m, (d, c) in sorted(cat.morphisms.items(), key=str):
        print(f"    {m}: {d} → {c}")

    # Company schema with cycle
    company = make_company_schema()
    ccat = company.to_category()
    print(f"\n  Company schema (with cycle + path equation):")
    print(f"    works_in;managed_by;works_in = works_in")
    print(f"    Morphisms ({len(ccat.morphisms)} total):")
    for m, (d, c) in sorted(ccat.morphisms.items(), key=str):
        print(f"      {m}: {d} → {c}")

    # ── §2 Instances as Functors ───────────────────────────────────────
    _box_header(W, 2, "Instances as Functors",
                "Rows are set elements, FK maps are functions.")

    inst = make_sample_instance()
    print(f"\n  Sample data:")
    for t in sorted(inst.data):
        print(f"    {t}: {sorted(inst.data[t])}")
    print(f"    works_in:")
    for emp in sorted(inst.fk_maps["works_in"]):
        print(f"      {emp} → {inst.fk_maps['works_in'][emp]}")

    ok, msgs = inst.verify_functor_laws()
    print(f"\n  Functor laws (referential integrity):")
    for m in msgs:
        print(f"    {m}")

    # ── §3 Schema Mapping ──────────────────────────────────────────────
    _box_header(W, 3, "Schema Mapping",
                "A functor between schema-categories.")

    mapping, s1, s2 = make_valid_mapping()
    print(f"\n  Mapping F: EmpDept → PersGrp")
    print(f"    Employee  ↦ Person")
    print(f"    Department ↦ Group")
    print(f"    works_in  ↦ [belongs_to]")
    print(f"\n  Domain/codomain preserved ✓")
    print(f"  Identity preserved ✓")
    print(f"  Composition preserved ✓")

    # ── §4 The Magic: Automatic Migration ──────────────────────────────
    _box_header(W, 4, "The Magic: Automatic Migration",
                "You write zero lines of migration code.")

    # Create instance of *target* schema (PersGrp) to pull back
    inst2 = Instance(
        s2,
        data={
            "Person": {"alice", "bob", "carol", "dave"},
            "Group": {"eng", "sales", "hr"},
        },
        fk_maps={
            "belongs_to": {
                "alice": "eng", "bob": "eng",
                "carol": "sales", "dave": "hr",
            },
        },
        name="I₂")
    print(f"\n  Instance I₂ on PersGrp:")
    for t in sorted(inst2.data):
        print(f"    {t}: {sorted(inst2.data[t])}")

    migrated = migrate_data(mapping, inst2)
    print(f"\n  Δ_F(I₂) — pullback to EmpDept:")
    for t in sorted(migrated.data):
        print(f"    {t}: {sorted(migrated.data[t])}")
    for fk in sorted(migrated.fk_maps):
        print(f"    {fk}:")
        for row in sorted(migrated.fk_maps[fk]):
            print(f"      {row} → {migrated.fk_maps[fk][row]}")

    ok_m, msgs_m = migrated.verify_functor_laws()
    print(f"\n  Migrated instance valid? ", end="")
    print("Yes ✓" if ok_m else "No ✗")
    print(f"  → The functor guarantees all foreign keys are valid.")
    print(f"  → You wrote zero lines of migration code.")

    # ── §5 What Goes Wrong ─────────────────────────────────────────────
    _box_header(W, 5, "What Goes Wrong Without Functors",
                "Non-functorial mapping → immediate error.")

    print(f"\n  Attempting invalid mapping:")
    print(f"    Employee ↦ Person, Department ↦ Person")
    print(f"    works_in ↦ [belongs_to]  (but belongs_to: Person→Group!)")
    try:
        SchemaMapping(
            s1, s2,
            table_map={"Employee": "Person", "Department": "Person"},
            fk_map={"works_in": ["belongs_to"]},
            name="Bad")
        print(f"    Constructed (unexpected)")
    except ValueError as e:
        print(f"\n    ValueError: {e}  ✗")
    print(f"\n  The functor laws caught the type error at schema level,")
    print(f"  before any data was touched.  No dangling foreign keys.")

    # ── §6 Composition ─────────────────────────────────────────────────
    _box_header(W, 6, "Composition of Migrations",
                "Δ(G∘F)(I) = Δ_F(Δ_G(I)) — contravariant!")

    # Create a third schema and a second mapping
    s3 = Schema(
        tables=frozenset({"Member", "Team"}),
        foreign_keys={"on_team": ("Member", "Team")},
        name="MemTeam")
    G = SchemaMapping(
        s2, s3,
        table_map={"Person": "Member", "Group": "Team"},
        fk_map={"belongs_to": ["on_team"]},
        name="G")

    # Instance for s3
    inst3 = Instance(
        s3,
        data={
            "Member": {"alice", "bob", "carol", "dave"},
            "Team": {"eng", "sales", "hr"},
        },
        fk_maps={
            "on_team": {
                "alice": "eng", "bob": "eng",
                "carol": "sales", "dave": "hr",
            },
        },
        name="I₃")

    ok_comp, msg_comp = verify_migration_composition(F=mapping, G=G,
                                                     instance=inst3)
    print(f"\n  Schema chain: EmpDept --F--> PersGrp --G--> MemTeam")
    print(f"  Instance I₃ lives on MemTeam (the final target).")
    print(f"  {msg_comp}")
    print(f"\n  Δ(G∘F)(I₃) = Δ_F(Δ_G(I₃)) — composition works")
    print(f"  because functors compose.  No special migration logic.")

    # ── §7 The Lesson ──────────────────────────────────────────────────
    _box_header(W, 7, "The Lesson",
                "Category theory guarantees migration correctness.")

    print("""
  Key insights:

  1. A database schema IS a category (tables = objects,
     foreign keys = morphisms, referential integrity = composition).

  2. A database instance IS a functor from the schema to Set
     (rows = set elements, FK maps = functions).

  3. A schema mapping IS a functor between categories.
     The functor laws guarantee type safety.

  4. Data migration IS functor composition: Δ_F(I) = I ∘ F.
     The result is *provably* a valid instance of the source schema.

  5. Invalid mappings are caught at the schema level — before any
     data is touched.  No dangling foreign keys, no orphan rows.

  This is not a metaphor.  The mathematics IS the implementation.""")

    print()
    print("═" * W)
    print("  Demo complete.  All constructions use pure Python mathematics.")
    print("═" * W)


if __name__ == "__main__":
    main()
