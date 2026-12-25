import unittest

from core.components import Component, ComponentType, PacketReference
from core.component_registry import (
    MissingPacketDefinitionError,
    get_component_ports,
)
from core.ports import PortDefinition, PortDirection, PortReference


class FakePacketLibrary:
    def __init__(self, definition):
        self.definition = definition

    def get_definition(self, reference):
        if (
            reference.definition_id != self.definition.id
            or reference.version != self.definition.version
        ):
            raise LookupError(reference)
        return self.definition


class FakeInterfaceEntry:
    def __init__(self, definition):
        self.definition = definition


class FakeDefinition:
    id = "packet_and"
    version = 1

    def __init__(self):
        self.interface = (
            FakeInterfaceEntry(
                PortDefinition("input_a", "A", PortDirection.INPUT)
            ),
            FakeInterfaceEntry(
                PortDefinition("input_b", "A", PortDirection.INPUT)
            ),
            FakeInterfaceEntry(
                PortDefinition("output", "Result", PortDirection.OUTPUT)
            ),
        )


class PortLookupTests(unittest.TestCase):
    def test_nand_has_two_inputs_and_one_output(self):
        component = Component("nand1", ComponentType.NAND, 0, 0)
        ports = get_component_ports(component)
        self.assertEqual(
            [(p.id, p.direction) for p in ports],
            [
                ("A", PortDirection.INPUT),
                ("B", PortDirection.INPUT),
                ("OUT", PortDirection.OUTPUT),
            ],
        )

    def test_input_boundary_has_output_port(self):
        component = Component("in1", ComponentType.INPUT, 0, 0)
        ports = get_component_ports(component)
        self.assertEqual(len(ports), 1)
        self.assertEqual(ports[0].direction, PortDirection.OUTPUT)

    def test_output_boundary_has_input_port(self):
        component = Component("out1", ComponentType.OUTPUT, 0, 0)
        ports = get_component_ports(component)
        self.assertEqual(len(ports), 1)
        self.assertEqual(ports[0].direction, PortDirection.INPUT)

    def test_packet_uses_exact_definition_interface(self):
        definition = FakeDefinition()
        component = Component(
            "and1",
            ComponentType.PACKET,
            0,
            0,
            PacketReference("packet_and", 1),
        )
        ports = get_component_ports(component, FakePacketLibrary(definition))
        self.assertEqual([p.label for p in ports], ["A", "A", "Result"])

    def test_packet_lookup_requires_library(self):
        component = Component(
            "and1",
            ComponentType.PACKET,
            0,
            0,
            PacketReference("packet_and", 1),
        )
        with self.assertRaises(MissingPacketDefinitionError):
            get_component_ports(component)

    def test_port_ids_and_references_are_stable_values(self):
        self.assertEqual(
            PortReference("component_1", "OUT"),
            PortReference("component_1", "OUT"),
        )
        self.assertNotEqual(
            PortDefinition("p1", "A", PortDirection.INPUT),
            PortDefinition("p1", "B", PortDirection.INPUT),
        )


if __name__ == "__main__":
    unittest.main()
