#!/usr/bin/env python3
"""Unit tests for the schema category (applied) module."""

from __future__ import annotations

import unittest

from schema_category import (
    Schema,
    Instance,
    SchemaMapping,
    RecordTransformation,
    migrate_data,
    compose_mappings,
    verify_migration_composition,
    make_employee_dept_schema,
    make_person_group_schema,
    make_company_schema,
    make_sample_instance,
    make_valid_mapping,
)


# ---------------------------------------------------------------------------
# TestSchema
# ---------------------------------------------------------------------------

class TestSchema(unittest.TestCase):
    """Test Schema construction and path generation."""

    def setUp(self) -> None:
        self.emp_dept = make_employee_dept_schema()
        self.company = make_company_schema()

    def test_employee_dept_constructs(self) -> None:
        self.assertEqual(self.emp_dept.tables, frozenset({"Employee", "Department"}))
        self.assertIn("works_in", self.emp_dept.foreign_keys)

    def test_schema_has_identity_morphisms(self) -> None:
        for t in self.emp_dept.tables:
            self.assertIn(f"id_{t}", self.emp_dept._paths)

    def test_schema_composition_defined(self) -> None:
        # id_Employee ; works_in should be defined
        key = ("id_Employee", "works_in")
        self.assertIn(key, self.emp_dept._composition)
        self.assertEqual(self.emp_dept._composition[key], "works_in")

    def test_path_equations_enforced(self) -> None:
        """Company schema: works_in;managed_by;works_in = works_in."""
        cat = self.company.to_category()
        # compose(works_in, compose(managed_by, works_in)) should exist
        mb_wi = cat.compose("managed_by", "works_in")
        wi_mb_wi = cat.compose("works_in", mb_wi)
        self.assertEqual(wi_mb_wi, "works_in")

    def test_company_schema_finite(self) -> None:
        """Company schema should have a finite number of morphisms."""
        cat = self.company.to_category()
        self.assertLessEqual(len(cat.morphisms), 10)
        self.assertGreaterEqual(len(cat.morphisms), 6)

    def test_to_category_valid(self) -> None:
        """Converted category should pass all axioms."""
        cat = self.emp_dept.to_category()
        self.assertEqual(len(cat.objects), 2)
        self.assertEqual(len(cat.morphisms), 3)

    def test_invalid_fk_reference_raises(self) -> None:
        with self.assertRaises(ValueError):
            Schema(
                tables=frozenset({"A"}),
                foreign_keys={"f": ("A", "B")})  # B not in tables


# ---------------------------------------------------------------------------
# TestInstance
# ---------------------------------------------------------------------------

class TestInstance(unittest.TestCase):
    """Test Instance construction and validation."""

    def setUp(self) -> None:
        self.schema = make_employee_dept_schema()
        self.inst = make_sample_instance()

    def test_valid_instance_constructs(self) -> None:
        self.assertEqual(len(self.inst.data["Employee"]), 4)
        self.assertEqual(len(self.inst.data["Department"]), 3)

    def test_foreign_keys_map_correctly(self) -> None:
        self.assertEqual(self.inst.fk_maps["works_in"]["alice"], "eng")
        self.assertEqual(self.inst.fk_maps["works_in"]["carol"], "sales")

    def test_invalid_instance_detects_dangling(self) -> None:
        """FK pointing to nonexistent row should raise."""
        with self.assertRaises(ValueError):
            Instance(
                self.schema,
                data={
                    "Employee": {"alice"},
                    "Department": {"eng"},
                },
                fk_maps={
                    "works_in": {"alice": "marketing"},  # dangling
                })

    def test_instance_respects_path_equations(self) -> None:
        """Company schema instance must respect path equations."""
        company = make_company_schema()
        # Valid: manager works in same department
        inst = Instance(
            company,
            data={
                "Employee": {"alice", "bob"},
                "Department": {"eng"},
            },
            fk_maps={
                "works_in": {"alice": "eng", "bob": "eng"},
                "managed_by": {"eng": "alice"},
            })
        ok, msgs = inst.verify_functor_laws()
        self.assertTrue(ok, msgs)

    def test_instance_path_equation_violated(self) -> None:
        """Manager working in different department should raise."""
        company = make_company_schema()
        with self.assertRaises(ValueError):
            Instance(
                company,
                data={
                    "Employee": {"alice", "bob"},
                    "Department": {"eng", "hr"},
                },
                fk_maps={
                    "works_in": {"alice": "eng", "bob": "hr"},
                    "managed_by": {"eng": "bob", "hr": "alice"},
                    # bob manages eng but works in hr → violation
                })

    def test_verify_functor_laws(self) -> None:
        ok, msgs = self.inst.verify_functor_laws()
        self.assertTrue(ok, msgs)


# ---------------------------------------------------------------------------
# TestSchemaMapping
# ---------------------------------------------------------------------------

class TestSchemaMapping(unittest.TestCase):
    """Test SchemaMapping construction and validation."""

    def setUp(self) -> None:
        self.mapping, self.s1, self.s2 = make_valid_mapping()

    def test_valid_mapping_constructs(self) -> None:
        self.assertEqual(self.mapping.table_map["Employee"], "Person")
        self.assertEqual(self.mapping.table_map["Department"], "Group")

    def test_mapping_preserves_identity(self) -> None:
        # Identity paths map to identity paths (implicit via table_map)
        self.assertIn("Employee", self.mapping.table_map)
        self.assertIn("Department", self.mapping.table_map)

    def test_mapping_preserves_composition(self) -> None:
        # works_in maps to [belongs_to] — composable path in target
        path = self.mapping.fk_map["works_in"]
        self.assertEqual(path, ["belongs_to"])

    def test_invalid_mapping_raises(self) -> None:
        """Mapping with wrong codomain should raise."""
        with self.assertRaises(ValueError):
            SchemaMapping(
                self.s1, self.s2,
                table_map={"Employee": "Person", "Department": "Person"},
                fk_map={"works_in": ["belongs_to"]})

    def test_invalid_mapping_missing_table(self) -> None:
        with self.assertRaises(ValueError):
            SchemaMapping(
                self.s1, self.s2,
                table_map={"Employee": "Person"},  # missing Department
                fk_map={"works_in": ["belongs_to"]})


# ---------------------------------------------------------------------------
# TestDataMigration
# ---------------------------------------------------------------------------

class TestDataMigration(unittest.TestCase):
    """Test functorial data migration."""

    def setUp(self) -> None:
        self.mapping, self.s1, self.s2 = make_valid_mapping()
        self.inst2 = Instance(
            self.s2,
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

    def test_pullback_produces_valid_instance(self) -> None:
        migrated = migrate_data(self.mapping, self.inst2)
        ok, msgs = migrated.verify_functor_laws()
        self.assertTrue(ok, msgs)

    def test_identity_migration_is_noop(self) -> None:
        """Identity mapping should produce equivalent instance."""
        id_mapping = SchemaMapping(
            self.s2, self.s2,
            table_map={"Person": "Person", "Group": "Group"},
            fk_map={"belongs_to": ["belongs_to"]},
            name="Id")
        migrated = migrate_data(id_mapping, self.inst2)
        self.assertEqual(migrated.data["Person"], self.inst2.data["Person"])
        self.assertEqual(migrated.data["Group"], self.inst2.data["Group"])

    def test_migration_preserves_row_counts(self) -> None:
        migrated = migrate_data(self.mapping, self.inst2)
        self.assertEqual(len(migrated.data["Employee"]), 4)
        self.assertEqual(len(migrated.data["Department"]), 3)

    def test_migration_preserves_fk_structure(self) -> None:
        migrated = migrate_data(self.mapping, self.inst2)
        self.assertEqual(migrated.fk_maps["works_in"]["alice"], "eng")
        self.assertEqual(migrated.fk_maps["works_in"]["dave"], "hr")

    def test_composed_migration_equals_two_step(self) -> None:
        """Δ(G∘F)(I) = Δ_F(Δ_G(I))."""
        s3 = Schema(
            tables=frozenset({"Member", "Team"}),
            foreign_keys={"on_team": ("Member", "Team")},
            name="MemTeam")
        G = SchemaMapping(
            self.s2, s3,
            table_map={"Person": "Member", "Group": "Team"},
            fk_map={"belongs_to": ["on_team"]},
            name="G")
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
        ok, msg = verify_migration_composition(self.mapping, G, inst3)
        self.assertTrue(ok, msg)


# ---------------------------------------------------------------------------
# TestBrokenMigration
# ---------------------------------------------------------------------------

class TestBrokenMigration(unittest.TestCase):
    """Test that non-functorial mappings are rejected."""

    def test_non_functor_raises_on_construction(self) -> None:
        s1 = make_employee_dept_schema()
        s2 = make_person_group_schema()
        with self.assertRaises(ValueError):
            SchemaMapping(
                s1, s2,
                table_map={"Employee": "Person", "Department": "Person"},
                fk_map={"works_in": ["belongs_to"]})

    def test_dangling_foreign_keys_explanation(self) -> None:
        """Instance with dangling FK should raise with clear message."""
        schema = make_employee_dept_schema()
        with self.assertRaises(ValueError) as ctx:
            Instance(
                schema,
                data={
                    "Employee": {"alice"},
                    "Department": {"eng"},
                },
                fk_maps={
                    "works_in": {"alice": "hr"},  # hr not in Department
                })
        self.assertIn("dangling", str(ctx.exception).lower())


# ---------------------------------------------------------------------------
# TestRecordTransformation
# ---------------------------------------------------------------------------

class TestRecordTransformation(unittest.TestCase):
    """Test record transformations (natural transformations between instances)."""

    def test_naturality_condition(self) -> None:
        schema = make_employee_dept_schema()
        src = Instance(
            schema,
            data={"Employee": {"alice", "bob"}, "Department": {"eng"}},
            fk_maps={"works_in": {"alice": "eng", "bob": "eng"}})
        tgt = Instance(
            schema,
            data={"Employee": {"a", "b"}, "Department": {"e"}},
            fk_maps={"works_in": {"a": "e", "b": "e"}})
        # Transformation: alice↦a, bob↦b, eng↦e
        tau = RecordTransformation(
            src, tgt,
            components={
                "Employee": {"alice": "a", "bob": "b"},
                "Department": {"eng": "e"},
            })
        self.assertIsNotNone(tau)

    def test_invalid_transformation_raises(self) -> None:
        schema = make_employee_dept_schema()
        src = Instance(
            schema,
            data={"Employee": {"alice", "bob"},
                  "Department": {"eng", "hr"}},
            fk_maps={"works_in": {"alice": "eng", "bob": "hr"}})
        tgt = Instance(
            schema,
            data={"Employee": {"a", "b"},
                  "Department": {"e", "h"}},
            fk_maps={"works_in": {"a": "e", "b": "h"}})
        # Transformation that breaks naturality:
        # alice→a (eng), bob→b (hr). If we map eng→h and hr→e,
        # then: transform alice→a, then FK→e; but FK alice→eng,
        # then transform eng→h. e ≠ h → naturality fails.
        with self.assertRaises(ValueError):
            RecordTransformation(
                src, tgt,
                components={
                    "Employee": {"alice": "a", "bob": "b"},
                    "Department": {"eng": "h", "hr": "e"},  # swapped!
                })


if __name__ == "__main__":
    unittest.main()
