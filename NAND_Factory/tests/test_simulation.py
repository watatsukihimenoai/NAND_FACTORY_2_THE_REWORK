
import unittest

from core.circuit import Circuit, Connection
from core.components import Component, ComponentType
from core.ports import PortReference
from core.simulation import (
    CombinationalLoopError,
    InvalidCircuitError,
    SimulationEngine,
    SimulationState,
)


def ref(component_id, port_id):
    return PortReference(component_id, port_id)


def connect(circuit, connection_id, source, source_port, target, target_port):
    circuit.connections[connection_id] = Connection(
        connection_id,
        ref(source, source_port),
        ref(target, target_port),
    )


class SimulationStateTests(unittest.TestCase):
    def test_state_starts_empty(self):
        state = SimulationState()

        self.assertEqual(state.signals, {})
        self.assertEqual(state.component_states, {})
        self.assertEqual(state.output_values, {})


class SimulationEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = SimulationEngine()

    def make_nand_circuit(self):
        circuit = Circuit("nand_test", "NAND test")

        # Deliberately insert the NAND before its inputs.
        # The evaluator must still calculate in dependency order.
        circuit.components = {
            "nand": Component("nand", ComponentType.NAND, 100, 0),
            "input_a": Component("input_a", ComponentType.INPUT, 0, 0),
            "input_b": Component("input_b", ComponentType.INPUT, 0, 100),
            "output": Component("output", ComponentType.OUTPUT, 200, 0),
        }

        connect(circuit, "a_to_nand", "input_a", "OUT", "nand", "A")
        connect(circuit, "b_to_nand", "input_b", "OUT", "nand", "B")
        connect(circuit, "nand_to_output", "nand", "OUT", "output", "IN")

        return circuit

    def test_nand_truth_table(self):
        circuit = self.make_nand_circuit()

        expected = {
            (0, 0): 1,
            (0, 1): 1,
            (1, 0): 1,
            (1, 1): 0,
        }

        for (a, b), expected_output in expected.items():
            with self.subTest(a=a, b=b):
                state = self.engine.evaluate(
                    circuit,
                    {"input_a": a, "input_b": b},
                )

                self.assertEqual(
                    state.output_values["output"],
                    expected_output,
                )
                self.assertEqual(
                    state.get_signal("nand", "OUT"),
                    expected_output,
                )

    def test_unspecified_inputs_default_to_zero(self):
        circuit = self.make_nand_circuit()

        state = self.engine.evaluate(circuit)

        self.assertEqual(state.output_values["output"], 1)

    def test_input_values_propagate_through_components(self):
        circuit = self.make_nand_circuit()

        state = self.engine.evaluate(
            circuit,
            {"input_a": 1, "input_b": 1},
        )

        self.assertEqual(state.get_signal("input_a", "OUT"), 1)
        self.assertEqual(state.get_signal("input_b", "OUT"), 1)
        self.assertEqual(state.get_signal("nand", "A"), 1)
        self.assertEqual(state.get_signal("nand", "B"), 1)
        self.assertEqual(state.get_signal("nand", "OUT"), 0)
        self.assertEqual(state.get_signal("output", "IN"), 0)

    def test_output_fanout(self):
        circuit = self.make_nand_circuit()

        circuit.components["nand2"] = Component(
            "nand2", ComponentType.NAND, 100, 100
        )
        circuit.components["output2"] = Component(
            "output2", ComponentType.OUTPUT, 200, 100
        )

        connect(circuit, "a_to_nand2", "input_a", "OUT", "nand2", "A")
        connect(circuit, "b_to_nand2", "input_b", "OUT", "nand2", "B")
        connect(circuit, "nand2_to_output2", "nand2", "OUT", "output2", "IN")

        state = self.engine.evaluate(
            circuit,
            {"input_a": 1, "input_b": 1},
        )

        self.assertEqual(state.output_values["output"], 0)
        self.assertEqual(state.output_values["output2"], 0)

    def test_unconnected_nand_input_is_unknown(self):
        circuit = Circuit("unconnected", "Unconnected NAND")

        circuit.components = {
            "input_a": Component("input_a", ComponentType.INPUT, 0, 0),
            "nand": Component("nand", ComponentType.NAND, 100, 0),
            "output": Component("output", ComponentType.OUTPUT, 200, 0),
        }

        connect(circuit, "a_to_nand", "input_a", "OUT", "nand", "A")
        connect(circuit, "nand_to_output", "nand", "OUT", "output", "IN")

        state = self.engine.evaluate(circuit, {"input_a": 1})

        self.assertIsNone(state.get_signal("nand", "B"))
        self.assertIsNone(state.get_signal("nand", "OUT"))
        self.assertIsNone(state.output_values["output"])

    def test_zero_input_controls_nand_output_even_if_other_is_unknown(self):
        circuit = Circuit("partly_known", "Partly known NAND")

        circuit.components = {
            "input_a": Component("input_a", ComponentType.INPUT, 0, 0),
            "nand": Component("nand", ComponentType.NAND, 100, 0),
            "output": Component("output", ComponentType.OUTPUT, 200, 0),
        }

        connect(circuit, "a_to_nand", "input_a", "OUT", "nand", "A")
        connect(circuit, "nand_to_output", "nand", "OUT", "output", "IN")

        state = self.engine.evaluate(circuit, {"input_a": 0})

        self.assertEqual(state.get_signal("nand", "OUT"), 1)
        self.assertEqual(state.output_values["output"], 1)

    def test_feedback_loop_is_rejected(self):
        circuit = Circuit("feedback", "Feedback")

        circuit.components = {
            "nand": Component("nand", ComponentType.NAND, 100, 0),
        }

        connect(circuit, "feedback", "nand", "OUT", "nand", "A")

        with self.assertRaises(CombinationalLoopError):
            self.engine.evaluate(circuit)

    def test_invalid_multiple_drivers_are_rejected(self):
        circuit = self.make_nand_circuit()

        circuit.components["input_c"] = Component(
            "input_c", ComponentType.INPUT, 0, 200
        )
        connect(circuit, "c_to_nand", "input_c", "OUT", "nand", "A")

        with self.assertRaises(InvalidCircuitError):
            self.engine.evaluate(circuit)

    def test_unknown_input_component_is_rejected(self):
        circuit = self.make_nand_circuit()

        with self.assertRaises(ValueError):
            self.engine.evaluate(circuit, {"missing_input": 1})

    def test_non_input_component_cannot_receive_external_value(self):
        circuit = self.make_nand_circuit()

        with self.assertRaises(ValueError):
            self.engine.evaluate(circuit, {"nand": 1})

    def test_input_values_must_be_binary(self):
        circuit = self.make_nand_circuit()

        with self.assertRaises(ValueError):
            self.engine.evaluate(circuit, {"input_a": 2})


if __name__ == "__main__":
    unittest.main()
