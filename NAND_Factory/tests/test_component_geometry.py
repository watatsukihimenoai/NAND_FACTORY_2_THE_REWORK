
import unittest

from core.component_geometry import (
    calculate_component_geometry,
    GeometrySettings,
)
from core.ports import (
    PortDefinition,
    PortDirection,
    PortSide,
)


def measure_text(text):
    """Predictable text measurement for geometry tests."""
    return len(text) * 8


class ComponentGeometryTests(unittest.TestCase):

    def calculate(self, label="NAND", ports=(), rotation=0):
        return calculate_component_geometry(
            label=label,
            ports=ports,
            measure_text=measure_text,
            rotation=rotation,
        )

    def test_empty_component_has_minimum_dimensions(self):
        geometry = self.calculate(label="")

        self.assertEqual(geometry.width, 132)
        self.assertEqual(geometry.height, 66)
        self.assertEqual(geometry.port_offsets, {})

    def test_short_label_keeps_minimum_width(self):
        geometry = self.calculate(label="NAND")

        self.assertEqual(geometry.width, 132)

    def test_long_label_increases_width(self):
        geometry = self.calculate(
            label="A somewhat longer component name"
        )

        self.assertGreater(geometry.width, 132)
        self.assertLessEqual(geometry.width, 240)

    def test_long_label_wraps_and_increases_height(self):
        geometry = self.calculate(
            label="This is a very long component name that needs wrapping"
        )

        self.assertGreater(len(geometry.label_lines), 1)
        self.assertGreater(geometry.height, 66)

    def test_left_ports_increase_height(self):
        ports = tuple(
            PortDefinition(
                f"P{i}",
                f"P{i}",
                PortDirection.INPUT,
                PortSide.LEFT,
            )
            for i in range(6)
        )

        geometry = self.calculate(ports=ports)

        self.assertGreater(geometry.height, 66)

    def test_top_ports_increase_width(self):
        ports = tuple(
            PortDefinition(
                f"P{i}",
                f"P{i}",
                PortDirection.INPUT,
                PortSide.TOP,
            )
            for i in range(7)
        )

        geometry = self.calculate(ports=ports)

        self.assertGreater(geometry.width, 132)

    def test_each_side_is_positioned_independently(self):
        ports = (
            PortDefinition("L1", "L1", PortDirection.INPUT, PortSide.LEFT),
            PortDefinition("L2", "L2", PortDirection.INPUT, PortSide.LEFT),
            PortDefinition("R1", "R1", PortDirection.INPUT, PortSide.RIGHT),
            PortDefinition("T1", "T1", PortDirection.INPUT, PortSide.TOP),
            PortDefinition("B1", "B1", PortDirection.OUTPUT, PortSide.BOTTOM),
        )

        geometry = self.calculate(ports=ports)
        offsets = geometry.port_offsets

        self.assertEqual(offsets["L1"][0], -geometry.width / 2)
        self.assertEqual(offsets["L2"][0], -geometry.width / 2)
        self.assertEqual(offsets["R1"][0], geometry.width / 2)
        self.assertEqual(offsets["T1"][1], -geometry.height / 2)
        self.assertEqual(offsets["B1"][1], geometry.height / 2)

    def test_ports_keep_order_within_each_side(self):
        ports = (
            PortDefinition("A", "A", PortDirection.INPUT, PortSide.LEFT),
            PortDefinition("B", "B", PortDirection.INPUT, PortSide.LEFT),
            PortDefinition("C", "C", PortDirection.INPUT, PortSide.LEFT),
        )

        geometry = self.calculate(ports=ports)

        y_positions = [
            geometry.port_offsets[port_id][1]
            for port_id in ("A", "B", "C")
        ]

        self.assertEqual(y_positions, sorted(y_positions))
        self.assertLess(y_positions[0], y_positions[1])
        self.assertLess(y_positions[1], y_positions[2])

    def test_minimum_port_spacing_is_respected(self):
        ports = tuple(
            PortDefinition(
                f"P{i}",
                f"P{i}",
                PortDirection.INPUT,
                PortSide.LEFT,
            )
            for i in range(5)
        )

        geometry = self.calculate(ports=ports)

        y_positions = [
            geometry.port_offsets[f"P{i}"][1]
            for i in range(5)
        ]

        for first, second in zip(y_positions, y_positions[1:]):
            self.assertGreaterEqual(second - first, 22)

    def test_rotation_changes_port_side(self):
        ports = (
            PortDefinition(
                "A",
                "A",
                PortDirection.INPUT,
                PortSide.LEFT,
            ),
        )

        geometry = self.calculate(ports=ports, rotation=90)

        # LEFT rotates to TOP.
        self.assertEqual(
            geometry.port_offsets["A"][1],
            -geometry.height / 2,
        )

    def test_rotation_does_not_change_port_identity(self):
        ports = (
            PortDefinition(
                "A",
                "A",
                PortDirection.INPUT,
                PortSide.LEFT,
            ),
            PortDefinition(
                "OUT",
                "OUT",
                PortDirection.OUTPUT,
                PortSide.RIGHT,
            ),
        )

        geometry = self.calculate(ports=ports, rotation=180)

        self.assertEqual(
            set(geometry.port_offsets),
            {"A", "OUT"},
        )

    def test_non_quarter_turn_rotation_is_rejected(self):
        with self.assertRaises(ValueError):
            self.calculate(rotation=45)


if __name__ == "__main__":
    unittest.main()
