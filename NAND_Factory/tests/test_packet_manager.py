import unittest

from core.circuit import Circuit
from core.components import Component, ComponentType, PacketReference
from library.packet_manager import (
    PacketDependencyError,
    PacketManager,
    PacketNotFoundError,
    PacketVersionError,
)


def boundary_circuit(name="Circuit", packet_reference=None):
    circuit = Circuit(name.lower().replace(" ", "_"), name)
    circuit.components["input"] = Component(
        "input", ComponentType.INPUT, 0, 0, parameters={"label": "A"}
    )
    if packet_reference is not None:
        circuit.components["nested"] = Component(
            "nested", ComponentType.PACKET, 100, 0,
            packet_reference=packet_reference,
        )
    circuit.components["output"] = Component(
        "output", ComponentType.OUTPUT, 200, 0, parameters={"label": "Result"}
    )
    return circuit


class PacketManagerTests(unittest.TestCase):
    def setUp(self):
        self.manager = PacketManager()

    def test_register_and_retrieve_exact_version(self):
        first = self.manager.create_from_circuit(
            boundary_circuit(), definition_id="packet_a", name="Packet A"
        )
        self.assertEqual(first.version, 1)
        loaded = self.manager.get_definition(PacketReference("packet_a", 1))
        self.assertEqual(loaded.name, "Packet A")
        self.assertEqual(loaded.dependency_height, 1)

    def test_missing_exact_version_raises_clear_error(self):
        with self.assertRaises(PacketNotFoundError):
            self.manager.get_definition(PacketReference("missing", 1))

    def test_versions_are_sequential_and_old_versions_remain(self):
        first = self.manager.create_from_circuit(
            boundary_circuit(), definition_id="packet_a", name="Packet A"
        )
        changed = boundary_circuit()
        changed.components["input"].parameters["label"] = "Left"
        second = self.manager.create_from_circuit(
            changed, definition_id="packet_a", name="Packet A"
        )
        self.assertEqual((first.version, second.version), (1, 2))
        self.assertEqual(self.manager.get_versions("packet_a"), (1, 2))
        self.assertEqual(
            self.manager.get_definition(PacketReference("packet_a", 1)).interface[0].label,
            "A",
        )
        self.assertEqual(self.manager.get_latest("packet_a").interface[0].label, "Left")

    def test_manual_registration_rejects_skipped_version(self):
        definition = self.manager.create_from_circuit(
            boundary_circuit(), definition_id="packet_a", name="Packet A"
        )
        invalid = type(definition)(
            id="packet_a", version=3, name="Packet A",
            circuit=definition.circuit, interface=definition.interface,
            dependencies=definition.dependencies,
        )
        with self.assertRaises(PacketVersionError):
            self.manager.register(invalid)

    def test_nested_packet_resolves_exact_dependency_and_height(self):
        self.manager.create_from_circuit(
            boundary_circuit(), definition_id="packet_a", name="Packet A"
        )
        nested = self.manager.create_from_circuit(
            boundary_circuit(packet_reference=PacketReference("packet_a", 1)),
            definition_id="packet_b", name="Packet B",
        )
        self.assertEqual(nested.dependencies, (PacketReference("packet_a", 1),))
        self.assertEqual(nested.dependency_height, 2)

    def test_missing_dependency_is_rejected(self):
        with self.assertRaises(PacketDependencyError):
            self.manager.create_from_circuit(
                boundary_circuit(packet_reference=PacketReference("missing", 1)),
                definition_id="packet_b", name="Packet B",
            )

    def test_circular_dependency_is_rejected(self):
        self.manager.create_from_circuit(
            boundary_circuit(), definition_id="packet_a", name="Packet A"
        )
        self.manager.create_from_circuit(
            boundary_circuit(packet_reference=PacketReference("packet_a", 1)),
            definition_id="packet_b", name="Packet B",
        )
        with self.assertRaises(PacketDependencyError):
            self.manager.create_from_circuit(
                boundary_circuit(packet_reference=PacketReference("packet_b", 1)),
                definition_id="packet_a", name="Packet A",
            )

    def test_returned_definition_cannot_mutate_manager_snapshot(self):
        saved = self.manager.create_from_circuit(
            boundary_circuit(), definition_id="packet_a", name="Packet A"
        )
        saved.circuit.name = "Mutated"
        loaded = self.manager.get_latest("packet_a")
        self.assertEqual(loaded.circuit.name, "Circuit")

    def test_dependency_height_tracks_deepest_dependency(self):
        self.manager.create_from_circuit(
            boundary_circuit(), definition_id="packet_a", name="Packet A"
        )
        self.manager.create_from_circuit(
            boundary_circuit(packet_reference=PacketReference("packet_a", 1)),
            definition_id="packet_b", name="Packet B",
        )
        third = self.manager.create_from_circuit(
            boundary_circuit(packet_reference=PacketReference("packet_b", 1)),
            definition_id="packet_c", name="Packet C",
        )
        self.assertEqual(third.dependency_height, 3)


if __name__ == "__main__":
    unittest.main()
