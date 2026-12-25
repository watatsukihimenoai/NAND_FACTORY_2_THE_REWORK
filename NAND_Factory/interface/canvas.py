"""Circuit drawing surface for NAND Factory."""

from __future__ import annotations

import math
import tkinter as tk

from core.circuit import Circuit
from core.component_registry import get_component_ports
from core.components import Component, ComponentType
from core.ports import PortDirection, PortReference


class CircuitCanvas(tk.Canvas):
    """Render backend circuit objects on a compact workspace."""

    COMPONENT_WIDTH = 132
    COMPONENT_HEIGHT = 66
    GRID_SIZE = 24
    INPUT_TRIANGLE_DEPTH = 11
    OUTPUT_DOT_RADIUS = 4
    PORT_HIT_RADIUS = 10
    WIRE_HIT_TOLERANCE = 7

    COLORS = {
        "background": "#EEEEEC",
        "grid": "#E2E2DF",
        "component": "#D4D4D1",
        "component_outline": "#777773",
        "component_selected": "#333333",
        "text": "#242421",
        "inactive": "#171717",
        "active": "#22A45A",
        "wire": "#171717",
        "wire_active": "#22A45A",
        "wire_temporary": "#333333",
    }

    def __init__(self, master, circuit: Circuit, packet_library=None, **kwargs):
        super().__init__(
            master,
            background=self.COLORS["background"],
            highlightthickness=0,
            **kwargs,
        )

        self.circuit = circuit
        self.packet_library = packet_library
        self.active_ports: set[tuple[str, str]] = set()
        self.input_values: dict[str, bool] = {}
        self.output_values: dict[str, int | None] = {}
        self.selected_component_id: str | None = None
        self.temporary_wire: tuple[tuple[float, float], tuple[float, float]] | None = None

        self.bind("<Configure>", self._on_resize)
        self.redraw()

    def set_circuit(self, circuit: Circuit) -> None:
        self.circuit = circuit
        self.redraw()

    def set_active_ports(self, active_ports) -> None:
        self.active_ports = set(active_ports)
        self.redraw()

    def set_input_values(self, values: dict[str, bool]) -> None:
        self.input_values = dict(values)
        self.redraw()
    
    def set_output_values(self, values: dict[str, int | None]) -> None:
        self.output_values = dict(values)
        self.redraw()
        
    def set_selected_component(self, component_id: str | None) -> None:
        self.selected_component_id = component_id
        self.redraw()

    def set_temporary_wire(self, start, end) -> None:
        """Display a temporary wire between two canvas coordinates."""
        self.temporary_wire = (start, end)
        self.redraw()

    def clear_temporary_wire(self) -> None:
        self.temporary_wire = None
        self.redraw()

    def _on_resize(self, _event=None) -> None:
        self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        self._draw_grid()

        for connection in self.circuit.connections.values():
            self._draw_connection(
                connection.id,
                connection.source,
                connection.target,
            )

        for component in self.circuit.components.values():
            self._draw_component(component)

        if self.temporary_wire is not None:
            self._draw_temporary_wire(*self.temporary_wire)

    def _draw_grid(self) -> None:
        width = max(self.winfo_width(), 1)
        height = max(self.winfo_height(), 1)

        for x in range(0, width, self.GRID_SIZE):
            self.create_line(
                x, 0, x, height,
                fill=self.COLORS["grid"],
                tags=("grid",),
            )

        for y in range(0, height, self.GRID_SIZE):
            self.create_line(
                0, y, width, y,
                fill=self.COLORS["grid"],
                tags=("grid",),
            )

    def _component_ports(self, component: Component):
        return get_component_ports(component, self.packet_library)

    def _port_positions(self, component: Component):
        """Map stable port IDs to their positions on component edges."""
        ports = self._component_ports(component)

        inputs = [
            port for port in ports
            if port.direction is PortDirection.INPUT
        ]
        outputs = [
            port for port in ports
            if port.direction is PortDirection.OUTPUT
        ]

        left = component.x - self.COMPONENT_WIDTH / 2
        right = component.x + self.COMPONENT_WIDTH / 2
        top = component.y - self.COMPONENT_HEIGHT / 2

        usable_height = self.COMPONENT_HEIGHT - 20
        positions = {}

        for group, x in ((inputs, left), (outputs, right)):
            if not group:
                continue

            step = usable_height / (len(group) + 1)

            for index, port in enumerate(group, start=1):
                positions[port.id] = (
                    x,
                    top + 10 + step * index,
                )

        return positions

    def port_position(self, reference: PortReference):
        """Return the canvas position of a referenced port."""
        component = self.circuit.components.get(reference.component_id)

        if component is None:
            return None

        return self._port_positions(component).get(reference.port_id)

    def port_at(self, x: float, y: float):
        """Return (component, port definition) when a port is hit."""
        for component in reversed(list(self.circuit.components.values())):
            positions = self._port_positions(component)

            for port in self._component_ports(component):
                px, py = positions[port.id]

                if port.direction is PortDirection.INPUT:
                    hit = (
                        px - 5 <= x <= px + self.INPUT_TRIANGLE_DEPTH + 5
                        and abs(y - py) <= self.PORT_HIT_RADIUS
                    )
                else:
                    hit = (
                        math.hypot(x - px, y - py)
                        <= self.OUTPUT_DOT_RADIUS + self.PORT_HIT_RADIUS
                    )

                if hit:
                    return component, port

        return None

    @staticmethod
    def _wire_points(start, end):
        sx, sy = start
        ex, ey = end
        middle_x = (sx + ex) / 2
        return (sx, sy, middle_x, sy, middle_x, ey, ex, ey)

    def _draw_connection(
        self,
        connection_id: str,
        source: PortReference,
        target: PortReference,
    ) -> None:
        start = self.port_position(source)
        end = self.port_position(target)

        if start is None or end is None:
            return

        active = (
            (source.component_id, source.port_id) in self.active_ports
            or (target.component_id, target.port_id) in self.active_ports
        )

        self.create_line(
            *self._wire_points(start, end),
            fill=(
                self.COLORS["wire_active"]
                if active else self.COLORS["wire"]
            ),
            width=3 if active else 2,
            capstyle=tk.ROUND,
            joinstyle=tk.ROUND,
            tags=("connection", f"connection:{connection_id}"),
        )

    def _draw_temporary_wire(self, start, end) -> None:
        self.create_line(
            *self._wire_points(start, end),
            fill=self.COLORS["wire_temporary"],
            width=2,
            dash=(5, 3),
            capstyle=tk.ROUND,
            joinstyle=tk.ROUND,
            tags=("temporary_wire",),
        )

    @staticmethod
    def _distance_to_segment(px, py, ax, ay, bx, by) -> float:
        dx = bx - ax
        dy = by - ay

        if dx == 0 and dy == 0:
            return math.hypot(px - ax, py - ay)

        amount = (
            (px - ax) * dx + (py - ay) * dy
        ) / (dx * dx + dy * dy)
        amount = max(0.0, min(1.0, amount))

        nearest_x = ax + amount * dx
        nearest_y = ay + amount * dy

        return math.hypot(px - nearest_x, py - nearest_y)

    def connection_at(self, x: float, y: float) -> str | None:
        """Return the ID of a wire close to the given canvas position."""
        for connection in reversed(list(self.circuit.connections.values())):
            start = self.port_position(connection.source)
            end = self.port_position(connection.target)

            if start is None or end is None:
                continue

            points = self._wire_points(start, end)
            segments = (
                (points[0], points[1], points[2], points[3]),
                (points[2], points[3], points[4], points[5]),
                (points[4], points[5], points[6], points[7]),
            )

            for ax, ay, bx, by in segments:
                distance = self._distance_to_segment(
                    x, y, ax, ay, bx, by
                )
                if distance <= self.WIRE_HIT_TOLERANCE:
                    return connection.id

        return None

    def _display_label(self, component: Component) -> str:
        custom_label = component.parameters.get("label")

        if component.type is ComponentType.INPUT:
            value = int(self.input_values.get(component.id, False))
            return f"INPUT  {value}"

        if component.type is ComponentType.OUTPUT:
            value = self.output_values.get(component.id)

            if value is None:
                value_text = "?"
            else:
                value_text = str(value)

            if custom_label:
                return f"{custom_label}  {value_text}"

            return f"OUTPUT  {value_text}"

        if custom_label:
            return str(custom_label)

        if (
            component.type is ComponentType.PACKET
            and component.packet_reference
        ):
            return f"PACKET v{component.packet_reference.version}"

        return component.type.value.upper()
    
    def _draw_component(self, component: Component) -> None:
        x, y = component.x, component.y

        half_w = self.COMPONENT_WIDTH / 2
        half_h = self.COMPONENT_HEIGHT / 2

        left = x - half_w
        right = x + half_w
        top = y - half_h
        bottom = y + half_h

        tag = f"component:{component.id}"
        selected = component.id == self.selected_component_id

        outline = (
            self.COLORS["component_selected"]
            if selected
            else self.COLORS["component_outline"]
        )

        self.create_rectangle(
            left, top, right, bottom,
            fill=self.COLORS["component"],
            outline=outline,
            width=3 if selected else 1,
            tags=("component", tag),
        )

        self.create_text(
            x, y,
            text=self._display_label(component),
            fill=self.COLORS["text"],
            font=("Segoe UI", 10, "bold"),
            tags=("component", tag),
        )

        positions = self._port_positions(component)

        for port in self._component_ports(component):
            px, py = positions[port.id]

            active = (
                (component.id, port.id) in self.active_ports
                or (
                    component.type is ComponentType.INPUT
                    and port.id == "OUT"
                    and self.input_values.get(component.id, False)
                )
            )

            color = (
                self.COLORS["active"]
                if active
                else self.COLORS["inactive"]
            )

            port_tag = f"port:{component.id}:{port.id}"

            if port.direction is PortDirection.INPUT:
                depth = self.INPUT_TRIANGLE_DEPTH

                self.create_polygon(
                    px, py - 6,
                    px, py + 6,
                    px + depth, py,
                    fill=color,
                    outline=color,
                    tags=("port", port_tag, tag),
                )
            else:
                radius = self.OUTPUT_DOT_RADIUS

                self.create_oval(
                    px - radius,
                    py - radius,
                    px + radius,
                    py + radius,
                    fill=color,
                    outline=color,
                    tags=("port", port_tag, tag),
                )

    def component_at(self, x: float, y: float) -> Component | None:
        """Find the topmost component under a canvas coordinate."""
        overlapping = self.find_overlapping(x, y, x, y)

        for item in reversed(overlapping):
            for tag in self.gettags(item):
                if tag.startswith("component:"):
                    component_id = tag.split(":", 1)[1]
                    return self.circuit.components.get(component_id)

        return None