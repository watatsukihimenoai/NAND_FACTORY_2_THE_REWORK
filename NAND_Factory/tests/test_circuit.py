import unittest

from core.circuit import Circuit, Connection
from core.components import Component, ComponentType
from core.ports import PortReference
from core.validation import validate_circuit


def ref(component_id, port_id):
    return PortReference(component_id, port_id)


class CircuitValidationTests(unittest.TestCase):
    def setUp(self):
        self.circuit = Circuit("c1", "Test")
        self.circuit.components = {
            "input": Component("input", ComponentType.INPUT, 0, 0),
            "nand": Component("nand", ComponentType.NAND, 100, 0),
            "output": Component("output", ComponentType.OUTPUT, 200, 0),
        }

    def test_valid_input_nand_output_chain(self):
        self.circuit.connections = {
            "c1": Connection("c1", ref("input", "OUT"), ref("nand", "A")),
            "c2": Connection("c2", ref("nand", "OUT"), ref("output", "IN")),
        }
        self.assertEqual(validate_circuit(self.circuit), [])

    def test_output_fanout_is_valid(self):
        self.circuit.components["nand2"] = Component(
            "nand2", ComponentType.NAND, 100, 100
        )
        self.circuit.connections = {
            "c1": Connection("c1", ref("input", "OUT"), ref("nand", "A")),
            "c2": Connection("c2", ref("input", "OUT"), ref("nand2", "A")),
        }
        self.assertEqual(validate_circuit(self.circuit), [])

    def test_input_cannot_have_two_drivers(self):
        self.circuit.components["input2"] = Component(
            "input2", ComponentType.INPUT, 0, 100
        )
        self.circuit.connections = {
            "c1": Connection("c1", ref("input", "OUT"), ref("nand", "A")),
            "c2": Connection("c2", ref("input2", "OUT"), ref("nand", "A")),
        }
        errors = validate_circuit(self.circuit)
        self.assertTrue(any("multiple connections" in error for error in errors))

    def test_connection_source_must_be_output(self):
        self.circuit.connections = {
            "c1": Connection("c1", ref("output", "IN"), ref("nand", "A"))
        }
        errors = validate_circuit(self.circuit)
        self.assertTrue(any("source port must be an output" in e for e in errors))

    def test_connection_target_must_be_input(self):
        self.circuit.connections = {
            "c1": Connection("c1", ref("input", "OUT"), ref("nand", "OUT"))
        }
        errors = validate_circuit(self.circuit)
        self.assertTrue(any("target port must be an input" in e for e in errors))

    def test_feedback_connection_is_not_rejected_as_a_cycle(self):
        self.circuit.connections = {
            "feedback": Connection(
                "feedback", ref("nand", "OUT"), ref("nand", "A")
            )
        }
        self.assertEqual(validate_circuit(self.circuit), [])


if __name__ == "__main__":
    unittest.main()
