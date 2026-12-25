
"""Integration tests for real NAND-based nested packet composition."""

import unittest

from core.circuit import Circuit, Connection
from core.components import Component, ComponentType, PacketReference
from core.component_registry import get_component_ports
from core.ports import PortReference
from core.validation import validate_circuit
from library.packet_manager import PacketManager


NOT_INPUT = "boundary:not_input"
NOT_OUTPUT = "boundary:not_output"


def connect(circuit, connection_id, source_component, source_port,
            target_component, target_port):
    """Add one output-to-input connection."""
    circuit.connections[connection_id] = Connection(
        connection_id,
        PortReference(source_component, source_port),
        PortReference(target_component, target_port),
    )


def make_not_circuit():
    """Build NOT(A) using one NAND with its inputs tied together."""
    circuit = Circuit("not_workspace", "NOT")

    circuit.components = {
        "not_input": Component(
            "not_input", ComponentType.INPUT, 0, 0,
            parameters={"label": "A"},
        ),
        "nand": Component("nand", ComponentType.NAND, 100, 0),
        "not_output": Component(
            "not_output", ComponentType.OUTPUT, 200, 0,
            parameters={"label": "NOT A"},
        ),
    }

    # One INPUT output drives both NAND inputs.
    connect(circuit, "input_to_nand_a", "not_input", "OUT", "nand", "A")
    connect(circuit, "input_to_nand_b", "not_input", "OUT", "nand", "B")
    connect(circuit, "nand_to_output", "nand", "OUT", "not_output", "IN")

    return circuit


def make_and_circuit():
    """Build AND(A, B) using NAND followed by a NOT packet."""
    circuit = Circuit("and_workspace", "AND")

    circuit.components = {
        "and_a": Component(
            "and_a", ComponentType.INPUT, 0, 0,
            parameters={"label": "A"},
        ),
        "and_b": Component(
            "and_b", ComponentType.INPUT, 0, 100,
            parameters={"label": "B"},
        ),
        "nand": Component("nand", ComponentType.NAND, 100, 50),
        "not_instance": Component(
            "not_instance", ComponentType.PACKET, 200, 50,
            packet_reference=PacketReference("not", 1),
        ),
        "and_output": Component(
            "and_output", ComponentType.OUTPUT, 300, 50,
            parameters={"label": "Result"},
        ),
    }

    connect(circuit, "a_to_nand", "and_a", "OUT", "nand", "A")
    connect(circuit, "b_to_nand", "and_b", "OUT", "nand", "B")
    connect(circuit, "nand_to_not", "nand", "OUT",
            "not_instance", NOT_INPUT)
    connect(circuit, "not_to_output", "not_instance", NOT_OUTPUT,
            "and_output", "IN")

    return circuit


def make_or_circuit():
    """Build OR(A, B) using two NOT packets and one NAND."""
    circuit = Circuit("or_workspace", "OR")

    circuit.components = {
        "or_a": Component(
            "or_a", ComponentType.INPUT, 0, 0,
            parameters={"label": "A"},
        ),
        "or_b": Component(
            "or_b", ComponentType.INPUT, 0, 100,
            parameters={"label": "B"},
        ),
        "not_a": Component(
            "not_a", ComponentType.PACKET, 100, 0,
            packet_reference=PacketReference("not", 1),
        ),
        "not_b": Component(
            "not_b", ComponentType.PACKET, 100, 100,
            packet_reference=PacketReference("not", 1),
        ),
        "nand": Component("nand", ComponentType.NAND, 250, 50),
        "or_output": Component(
            "or_output", ComponentType.OUTPUT, 350, 50,
            parameters={"label": "Result"},
        ),
    }

    connect(circuit, "a_to_not", "or_a", "OUT", "not_a", NOT_INPUT)
    connect(circuit, "b_to_not", "or_b", "OUT", "not_b", NOT_INPUT)
    connect(circuit, "not_a_to_nand", "not_a", NOT_OUTPUT, "nand", "A")
    connect(circuit, "not_b_to_nand", "not_b", NOT_OUTPUT, "nand", "B")
    connect(circuit, "nand_to_output", "nand", "OUT", "or_output", "IN")

    return circuit


def make_combined_circuit():
    """Build a packet containing both an AND and an OR packet instance."""
    circuit = Circuit("combined_workspace", "AND and OR")

    circuit.components = {
        "input_a": Component(
            "input_a", ComponentType.INPUT, 0, 0,
            parameters={"label": "A"},
        ),
        "input_b": Component(
            "input_b", ComponentType.INPUT, 0, 100,
            parameters={"label": "B"},
        ),
        "and_instance": Component(
            "and_instance", ComponentType.PACKET, 150, 0,
            packet_reference=PacketReference("and", 1),
        ),
        "or_instance": Component(
            "or_instance", ComponentType.PACKET, 150, 150,
            packet_reference=PacketReference("or", 1),
        ),
        "and_output": Component(
            "and_output", ComponentType.OUTPUT, 350, 0,
            parameters={"label": "A AND B"},
        ),
        "or_output": Component(
            "or_output", ComponentType.OUTPUT, 350, 150,
            parameters={"label": "A OR B"},
        ),
    }

    # Both input signals fan out to both packet instances.
    connect(circuit, "a_to_and", "input_a", "OUT",
            "and_instance", "boundary:and_a")
    connect(circuit, "b_to_and", "input_b", "OUT",
            "and_instance", "boundary:and_b")
    connect(circuit, "a_to_or", "input_a", "OUT",
            "or_instance", "boundary:or_a")
    connect(circuit, "b_to_or", "input_b", "OUT",
            "or_instance", "boundary:or_b")

    connect(circuit, "and_to_output", "and_instance",
            "boundary:and_output", "and_output", "IN")
    connect(circuit, "or_to_output", "or_instance",
            "boundary:or_output", "or_output", "IN")

    return circuit


class NestedPacketIntegrationTests(unittest.TestCase):

    def setUp(self):
        self.manager = PacketManager()

    def register_not(self):
        return self.manager.create_from_circuit(
            make_not_circuit(),
            definition_id="not",
            name="NOT",
        )

    def test_not_packet_is_built_from_nand(self):
        not_packet = self.register_not()

        self.assertEqual(not_packet.dependencies, ())
        self.assertEqual(not_packet.dependency_height, 1)

        self.assertEqual(
            sum(
                component.type is ComponentType.NAND
                for component in not_packet.circuit.components.values()
            ),
            1,
        )

        self.assertEqual(len(not_packet.circuit.connections), 3)
        self.assertEqual(validate_circuit(not_packet.circuit, self.manager), [])

    def test_and_and_or_packets_use_exact_not_version(self):
        self.register_not()

        and_packet = self.manager.create_from_circuit(
            make_and_circuit(),
            definition_id="and",
            name="AND",
        )
        or_packet = self.manager.create_from_circuit(
            make_or_circuit(),
            definition_id="or",
            name="OR",
        )

        expected_dependency = (PacketReference("not", 1),)

        self.assertEqual(and_packet.dependencies, expected_dependency)
        self.assertEqual(or_packet.dependencies, expected_dependency)

        self.assertEqual(and_packet.dependency_height, 2)
        self.assertEqual(or_packet.dependency_height, 2)

        self.assertEqual(
            validate_circuit(and_packet.circuit, self.manager), []
        )
        self.assertEqual(
            validate_circuit(or_packet.circuit, self.manager), []
        )

    def test_parent_packet_can_contain_and_and_or(self):
        self.register_not()

        self.manager.create_from_circuit(
            make_and_circuit(),
            definition_id="and",
            name="AND",
        )
        self.manager.create_from_circuit(
            make_or_circuit(),
            definition_id="or",
            name="OR",
        )

        combined = self.manager.create_from_circuit(
            make_combined_circuit(),
            definition_id="combined",
            name="AND and OR",
        )

        self.assertEqual(
            combined.dependencies,
            (
                PacketReference("and", 1),
                PacketReference("or", 1),
            ),
        )
        self.assertEqual(combined.dependency_height, 3)

        self.assertEqual(
            validate_circuit(combined.circuit, self.manager), []
        )

    def test_packet_instances_expose_exact_definition_interfaces(self):
        not_v1 = self.register_not()

        instance = Component(
            "not_instance",
            ComponentType.PACKET,
            0,
            0,
            packet_reference=PacketReference("not", 1),
        )

        ports = get_component_ports(instance, self.manager)

        self.assertEqual(
            [(port.id, port.label) for port in ports],
            [
                (not_v1.interface[0].id, "A"),
                (not_v1.interface[1].id, "NOT A"),
            ],
        )

    def test_new_not_version_does_not_change_existing_dependencies(self):
        not_v1 = self.register_not()

        and_v1 = self.manager.create_from_circuit(
            make_and_circuit(),
            definition_id="and",
            name="AND",
        )

        changed_not_circuit = make_not_circuit()
        changed_not_circuit.components["not_input"].parameters["label"] = "Signal"

        not_v2 = self.manager.create_from_circuit(
            changed_not_circuit,
            definition_id="not",
            name="NOT",
        )

        self.assertEqual(not_v1.version, 1)
        self.assertEqual(not_v2.version, 2)

        # The stable interface identity survives the label change.
        self.assertEqual(not_v1.interface[0].id, not_v2.interface[0].id)
        self.assertEqual(not_v1.interface[0].label, "A")
        self.assertEqual(not_v2.interface[0].label, "Signal")

        # The existing AND definition remains pinned to NOT version 1.
        stored_and = self.manager.get_definition(
            PacketReference("and", 1)
        )
        self.assertEqual(
            stored_and.dependencies,
            (PacketReference("not", 1),),
        )

        old_instance = Component(
            "old_not",
            ComponentType.PACKET,
            0,
            0,
            packet_reference=PacketReference("not", 1),
        )
        new_instance = Component(
            "new_not",
            ComponentType.PACKET,
            0,
            0,
            packet_reference=PacketReference("not", 2),
        )

        old_ports = get_component_ports(old_instance, self.manager)
        new_ports = get_component_ports(new_instance, self.manager)

        self.assertEqual(old_ports[0].label, "A")
        self.assertEqual(new_ports[0].label, "Signal")
        self.assertEqual(old_ports[0].id, new_ports[0].id)


if __name__ == "__main__":
    unittest.main()
