from dataclasses import replace
import json
import tempfile
import unittest

from pathlib import Path

from core.circuit import Circuit
from core.components import Component, ComponentType, PacketReference
from library.library_storage import (
    FORMAT_VERSION,
    LibraryStorage,
    PacketFileExistsError,
)
from library.packet_manager import PacketManager


def boundary_circuit(name="Circuit", packet_reference=None):
    circuit = Circuit(name.lower().replace(" ", "_"), name)
    circuit.components["input"] = Component(
        "input",
        ComponentType.INPUT,
        0,
        0,
        parameters={"label": "A"},
    )

    if packet_reference is not None:
        circuit.components["nested"] = Component(
            "nested",
            ComponentType.PACKET,
            100,
            0,
            packet_reference=packet_reference,
        )

    circuit.components["output"] = Component(
        "output",
        ComponentType.OUTPUT,
        200,
        0,
        parameters={"label": "Result"},
    )
    return circuit


class LibraryStorageTests(unittest.TestCase):

    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary_directory.name)
        self.storage = LibraryStorage(self.directory)
        self.manager = PacketManager()

    def tearDown(self):
        self.temporary_directory.cleanup()

    def make_packet(self, definition_id, packet_reference=None):
        return self.manager.create_from_circuit(
            boundary_circuit(
                name=definition_id,
                packet_reference=packet_reference,
            ),
            definition_id=definition_id,
            name=definition_id.upper(),
            description=f"Test packet {definition_id}",
        )

    def test_save_creates_one_file_per_version(self):
        first = self.make_packet("not")
        second = self.manager.create_from_circuit(
            boundary_circuit("NOT version two"),
            definition_id="not",
            name="NOT",
        )

        first_path = self.storage.save_definition(first)
        second_path = self.storage.save_definition(second)

        self.assertEqual(first_path.name, "not.v1.json")
        self.assertEqual(second_path.name, "not.v2.json")
        self.assertTrue(first_path.exists())
        self.assertTrue(second_path.exists())

    def test_existing_version_is_never_overwritten(self):
        definition = self.make_packet("not")
        path = self.storage.save_definition(definition)
        original_content = path.read_text(encoding="utf-8")

        with self.assertRaises(PacketFileExistsError):
            self.storage.save_definition(definition)

        self.assertEqual(
            path.read_text(encoding="utf-8"),
            original_content,
        )

    def test_round_trip_preserves_definition_structure(self):
        definition = self.make_packet("not")
        self.storage.save_definition(definition)

        report = self.storage.load_library()

        self.assertEqual(report.errors, [])
        self.assertEqual(report.pending, {})
        self.assertEqual(len(report.loaded), 1)

        restored = report.manager.get_definition(
            PacketReference("not", 1)
        )

        self.assertEqual(restored.id, definition.id)
        self.assertEqual(restored.version, definition.version)
        self.assertEqual(restored.name, definition.name)
        self.assertEqual(restored.description, definition.description)
        self.assertEqual(restored.dependency_height, definition.dependency_height)
        self.assertEqual(restored.interface, definition.interface)
        self.assertEqual(restored.circuit, definition.circuit)
        self.assertEqual(restored.dependencies, definition.dependencies)

    def test_nested_definitions_load_in_dependency_order(self):
        not_packet = self.make_packet("not")
        and_packet = self.make_packet(
            "and",
            PacketReference("not", 1),
        )
        or_packet = self.make_packet(
            "or",
            PacketReference("and", 1),
        )

        # Deliberately save in reverse dependency order.
        self.storage.save_definition(or_packet)
        self.storage.save_definition(and_packet)
        self.storage.save_definition(not_packet)

        report = self.storage.load_library()

        self.assertEqual(report.errors, [])
        self.assertEqual(report.pending, {})
        self.assertEqual(
            report.loaded,
            [
                PacketReference("not", 1),
                PacketReference("and", 1),
                PacketReference("or", 1),
            ],
        )

        self.assertEqual(
            report.manager.get_latest("not").dependency_height,
            1,
        )
        self.assertEqual(
            report.manager.get_latest("and").dependency_height,
            2,
        )
        self.assertEqual(
            report.manager.get_latest("or").dependency_height,
            3,
        )

    def test_stored_height_mismatch_is_reported_and_corrected(self):
        definition = self.make_packet("not")
        path = self.storage.save_definition(definition)

        data = json.loads(path.read_text(encoding="utf-8"))
        data["definition"]["dependency_height"] = 99
        path.write_text(json.dumps(data), encoding="utf-8")

        report = self.storage.load_library()

        self.assertEqual(report.errors, [])
        self.assertEqual(
            report.manager.get_latest("not").dependency_height,
            1,
        )
        self.assertEqual(len(report.warnings), 1)
        self.assertIn("Stored dependency height", report.warnings[0].message)

    def test_missing_dependency_remains_pending(self):
        dependent = self.make_packet("and")

        dependent = replace(
            dependent,
            dependencies=[PacketReference("missing", 1)],
        )

        self.storage.save_definition(dependent)

        report = self.storage.load_library()

        reference = PacketReference("and", 1)

        self.assertIn(reference, report.pending)
        self.assertIn("missing", report.pending[reference])
        self.assertFalse(report.errors)

    def test_malformed_file_does_not_block_valid_definitions(self):
        valid = self.make_packet("not")
        self.storage.save_definition(valid)

        malformed_path = self.directory / "broken.v1.json"
        malformed_path.write_text("{ invalid json", encoding="utf-8")

        report = self.storage.load_library()

        self.assertEqual(
            report.loaded,
            [PacketReference("not", 1)],
        )
        self.assertEqual(len(report.errors), 1)
        self.assertIn("broken.v1.json", report.errors[0].path)

    def test_unsupported_format_version_is_reported(self):
        definition = self.make_packet("not")
        path = self.storage.save_definition(definition)

        data = json.loads(path.read_text(encoding="utf-8"))
        data["format_version"] = FORMAT_VERSION + 1
        path.write_text(json.dumps(data), encoding="utf-8")

        report = self.storage.load_library()

        self.assertEqual(report.loaded, [])
        self.assertEqual(len(report.errors), 1)
        self.assertIn("Unsupported packet format version", report.errors[0].message)

    def test_filename_and_definition_identity_must_match(self):
        definition = self.make_packet("not")
        original_path = self.storage.save_definition(definition)

        renamed_path = self.directory / "wrong_name.v1.json"
        original_path.rename(renamed_path)

        report = self.storage.load_library()

        self.assertEqual(report.loaded, [])
        self.assertEqual(len(report.errors), 1)
        self.assertIn("does not match", report.errors[0].message)

    def test_version_gap_remains_pending(self):
        first = self.make_packet("not")
        second = self.manager.create_from_circuit(
            boundary_circuit("NOT v2"),
            definition_id="not",
            name="NOT",
        )

        # Only version 2 is stored.
        self.storage.save_definition(second)

        report = self.storage.load_library()

        self.assertEqual(report.loaded, [])
        self.assertIn(
            PacketReference("not", 2),
            report.pending,
        )
        self.assertIn(
            "Version gap",
            report.pending[PacketReference("not", 2)],
        )
    
    def test_category_survives_storage_round_trip(self):
        definition = replace(
            self.make_packet("not"),
            category="Logic Gates",
        )

        self.storage.save_definition(definition)

        report = self.storage.load_library()

        restored = report.manager.get_definition(
            PacketReference("not", 1)
        )

        self.assertEqual(restored.category, "Logic Gates")
        self.assertEqual(report.errors, [])

    def test_old_packet_without_category_defaults_to_uncategorized(self):
        definition = self.make_packet("not")
        path = self.storage.save_definition(definition)

        data = json.loads(path.read_text(encoding="utf-8"))
        data["definition"].pop("category", None)

        path.write_text(
            json.dumps(data),
            encoding="utf-8",
        )

        report = self.storage.load_library()

        restored = report.manager.get_definition(
            PacketReference("not", 1)
        )

        self.assertEqual(restored.category, "Uncategorized")
        self.assertEqual(report.errors, [])

def test_nested_packet_is_saved_as_exact_reference(self):
    self.make_packet("not")

    wrapper = self.make_packet(
        "wrapper",
        PacketReference("not", 1),
    )

    path = self.storage.save_definition(wrapper)

    data = json.loads(path.read_text(encoding="utf-8"))

    nested_component = next(
        component
        for component in data["definition"]["circuit"]["components"]
        if component["type"] == "packet"
    )

    self.assertEqual(
        nested_component["packet_reference"],
        {
            "definition_id": "not",
            "version": 1,
        },
    )

    self.assertEqual(
        data["definition"]["dependencies"],
        [
            {
                "definition_id": "not",
                "version": 1,
            }
        ],
    )

    self.assertEqual(
        data["definition"]["dependency_height"],
        2,
    )

if __name__ == "__main__":
    unittest.main()
