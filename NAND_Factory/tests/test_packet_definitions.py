import unittest

from core.circuit import Circuit, Connection
from core.components import Component, ComponentType, PacketReference
from core.ports import PortDirection, PortReference
from library.definitions import (
    PacketDefinition,
    PacketInterfacePort,
    build_packet_interface,
    create_packet_definition,
    extract_packet_dependencies,
    validate_packet_definition,
)


class PacketDefinitionTests(unittest.TestCase):
    def make_circuit(self):
        circuit = Circuit("c1", "AND workspace")
        circuit.components = {
            "in_a": Component("in_a", ComponentType.INPUT, 0, 0, parameters={"label": "A"}),
            "in_b": Component("in_b", ComponentType.INPUT, 0, 100, parameters={"label": "A"}),
            "nand": Component("nand", ComponentType.NAND, 100, 0),
            "out": Component("out", ComponentType.OUTPUT, 200, 0, parameters={"label": "Result"}),
        }
        return circuit

    def test_interface_exposes_boundaries_with_public_directions(self):
        interface = build_packet_interface(self.make_circuit())
        self.assertEqual(
            [(p.id, p.label, p.direction, p.boundary) for p in interface],
            [
                ("boundary:in_a", "A", PortDirection.INPUT, PortReference("in_a", "OUT")),
                ("boundary:in_b", "A", PortDirection.INPUT, PortReference("in_b", "OUT")),
                ("boundary:out", "Result", PortDirection.OUTPUT, PortReference("out", "IN")),
            ],
        )

    def test_duplicate_labels_are_allowed(self):
        definition = create_packet_definition(
            self.make_circuit(), definition_id="and", version=1, name="AND"
        )
        self.assertEqual([p.label for p in definition.interface], ["A", "A", "Result"])
        self.assertEqual(validate_packet_definition(definition), [])

    def test_definition_is_a_snapshot_of_workspace_circuit(self):
        circuit = self.make_circuit()
        definition = create_packet_definition(
            circuit, definition_id="and", version=1, name="AND"
        )
        circuit.components["in_a"].parameters["label"] = "Changed"
        self.assertEqual(definition.interface[0].label, "A")
        self.assertEqual(definition.circuit.components["in_a"].parameters["label"], "A")

    def test_renaming_label_does_not_change_interface_port_id(self):
        first = create_packet_definition(
            self.make_circuit(), definition_id="and", version=1, name="AND"
        )
        changed = self.make_circuit()
        changed.components["in_a"].parameters["label"] = "Left"
        second = create_packet_definition(
            changed, definition_id="and", version=2, name="AND"
        )
        self.assertEqual(first.interface[0].id, second.interface[0].id)
        self.assertEqual(first.interface[0].label, "A")
        self.assertEqual(second.interface[0].label, "Left")

    def test_all_boundary_blocks_must_be_in_interface(self):
        circuit = self.make_circuit()
        definition = PacketDefinition(
            id="and", version=1, name="AND", circuit=circuit,
            interface=build_packet_interface(circuit)[:-1],
        )
        errors = validate_packet_definition(definition)
        self.assertTrue(any("missing from the packet interface" in e for e in errors))

    def test_interface_must_map_to_correct_boundary_direction(self):
        circuit = self.make_circuit()
        wrong = list(build_packet_interface(circuit))
        wrong[0] = PacketInterfacePort(wrong[0].definition, PortReference("in_a", "IN"))
        definition = PacketDefinition(
            id="and", version=1, name="AND", circuit=circuit,
            interface=tuple(wrong),
        )
        errors = validate_packet_definition(definition)
        self.assertTrue(any("expected 'OUT'" in e for e in errors))

    def test_packet_dependencies_are_unique_and_versioned(self):
        circuit = self.make_circuit()
        circuit.components["sub1"] = Component(
            "sub1", ComponentType.PACKET, 10, 10, PacketReference("not", 2)
        )
        circuit.components["sub2"] = Component(
            "sub2", ComponentType.PACKET, 20, 20, PacketReference("not", 2)
        )
        circuit.components["sub3"] = Component(
            "sub3", ComponentType.PACKET, 30, 30, PacketReference("not", 3)
        )
        self.assertEqual(
            extract_packet_dependencies(circuit),
            (PacketReference("not", 2), PacketReference("not", 3)),
        )

    def test_invalid_circuit_cannot_become_packet(self):
        circuit = self.make_circuit()
        circuit.connections["broken"] = Connection(
            "broken", PortReference("in_a", "OUT"), PortReference("missing", "A")
        )
        with self.assertRaisesRegex(ValueError, "invalid circuit"):
            create_packet_definition(
                circuit, definition_id="and", version=1, name="AND"
            )

    def test_boundary_without_custom_label_gets_default_label(self):
        circuit = Circuit("c2", "Simple")
        circuit.components["in"] = Component("in", ComponentType.INPUT, 0, 0)
        interface = build_packet_interface(circuit)
        self.assertEqual(interface[0].label, "INPUT")


if __name__ == "__main__":
    unittest.main()
