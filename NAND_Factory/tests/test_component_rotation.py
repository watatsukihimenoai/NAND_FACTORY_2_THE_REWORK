import unittest

from core.circuit import Circuit
from core.components import Component, ComponentType
from core.ports import (
    PortSide,
    rotate_side,
    opposite_side,
)
from library.definitions import build_packet_interface


class ComponentRotationTests(unittest.TestCase):

    def test_component_rotation_normalizes(self):
        component = Component(
            "nand",
            ComponentType.NAND,
            0,
            0,
            rotation=450,
        )

        self.assertEqual(component.rotation, 90)

    def test_component_rejects_non_quarter_turn_rotation(self):
        with self.assertRaises(ValueError):
            Component(
                "nand",
                ComponentType.NAND,
                0,
                0,
                rotation=45,
            )

    def test_component_rejects_non_integer_rotation(self):
        with self.assertRaises(ValueError):
            Component(
                "nand",
                ComponentType.NAND,
                0,
                0,
                rotation=90.0,
            )

    def test_side_rotation_clockwise(self):
        self.assertEqual(
            rotate_side(PortSide.RIGHT, 90),
            PortSide.BOTTOM,
        )
        self.assertEqual(
            rotate_side(PortSide.BOTTOM, 90),
            PortSide.LEFT,
        )

    def test_opposite_side(self):
        self.assertEqual(
            opposite_side(PortSide.LEFT),
            PortSide.RIGHT,
        )


class PacketInterfaceOrientationTests(unittest.TestCase):

    def make_circuit(self, input_rotation=0, output_rotation=0):
        circuit = Circuit("test", "Test")

        circuit.components["input"] = Component(
            "input",
            ComponentType.INPUT,
            0,
            0,
            rotation=input_rotation,
        )

        circuit.components["output"] = Component(
            "output",
            ComponentType.OUTPUT,
            100,
            0,
            rotation=output_rotation,
        )

        return circuit

    def test_default_boundary_orientations(self):
        interface = build_packet_interface(self.make_circuit())

        self.assertEqual(interface[0].definition.side, PortSide.LEFT)
        self.assertEqual(interface[1].definition.side, PortSide.RIGHT)

    def test_rotated_input_moves_public_port_to_top(self):
        interface = build_packet_interface(
            self.make_circuit(input_rotation=90)
        )

        self.assertEqual(interface[0].definition.side, PortSide.TOP)

    def test_rotated_input_moves_public_port_to_bottom(self):
        interface = build_packet_interface(
            self.make_circuit(input_rotation=270)
        )

        self.assertEqual(interface[0].definition.side, PortSide.BOTTOM)

    def test_rotated_output_moves_public_port_to_bottom(self):
        interface = build_packet_interface(
            self.make_circuit(output_rotation=90)
        )

        self.assertEqual(interface[1].definition.side, PortSide.BOTTOM)

    def test_rotated_output_moves_public_port_to_top(self):
        interface = build_packet_interface(
            self.make_circuit(output_rotation=270)
        )

        self.assertEqual(interface[1].definition.side, PortSide.TOP)


if __name__ == "__main__":
    unittest.main()