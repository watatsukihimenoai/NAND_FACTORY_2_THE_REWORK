
"""Circuit drawing surface for NAND Factory."""

from __future__ import annotations

import math
import tkinter as tk
import tkinter.font as tkfont

from core.circuit import Circuit
from core.component_registry import get_component_ports
from core.component_geometry import (
    DEFAULT_GEOMETRY_SETTINGS,
    calculate_component_geometry,
)
from core.components import Component, ComponentType
from core.ports import (
    PortDirection,
    PortReference,
    PortSide,
)


class CircuitCanvas(tk.Canvas):
    """Render backend circuit objects on a compact workspace."""

    GRID_SIZE = 24
    INPUT_TRIANGLE_DEPTH = 11
    INPUT_TRIANGLE_HALF_WIDTH = 6
    OUTPUT_DOT_RADIUS = 4
    PORT_HIT_RADIUS = 10
    WIRE_HIT_TOLERANCE = 7

    GEOMETRY = DEFAULT_GEOMETRY_SETTINGS
    ROTATION_CONTROL_SIZE = 18
    ROTATION_CONTROL_GAP = 3
    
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
        self.temporary_wire = None
        self.redraw_count = 0
        
        self.component_font = tkfont.Font(
            root=self,
            family="Segoe UI",
            size=10,
            weight="bold",
        )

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
        self.temporary_wire = (start, end)
        self.redraw()

    def clear_temporary_wire(self) -> None:
        self.temporary_wire = None
        self.redraw()

    def _on_resize(self, _event=None) -> None:
        self.redraw()

    def redraw(self) -> None:
        self.redraw_count += 1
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

    def _display_label(self, component: Component) -> str:
        custom_label = component.parameters.get("label")

        if component.type is ComponentType.INPUT:
            value = int(self.input_values.get(component.id, False))
            return f"IN  {value}"

        if component.type is ComponentType.OUTPUT:
            value = self.output_values.get(component.id)
            value_text = "?" if value is None else str(value)

            if custom_label:
                return f"{custom_label}  {value_text}"

            return f"OUT  {value_text}"
        
        if custom_label:
            return str(custom_label)

        if (
            component.type is ComponentType.PACKET
            and component.packet_reference
        ):
            return f"PACKET v{component.packet_reference.version}"

        return component.type.value.upper()

    def _component_geometry(self, component: Component):
        return calculate_component_geometry(
            label=self._display_label(component),
            ports=self._component_ports(component),
            measure_text=self.component_font.measure,
            rotation=component.rotation,
            settings=self.GEOMETRY,
        )

    def _port_positions(self, component: Component, geometry=None):
        """Map stable port IDs to absolute canvas positions."""

        if geometry is None:
            geometry = self._component_geometry(component)

        return {
            port_id: (
                component.x + offset_x,
                component.y + offset_y,
            )
            for port_id, (offset_x, offset_y)
            in geometry.port_offsets.items()
        }

    def port_position(self, reference: PortReference):
        component = self.circuit.components.get(reference.component_id)

        if component is None:
            return None

        return self._port_positions(component).get(reference.port_id)

    @staticmethod
    def _port_side(component: Component, port) -> PortSide:
        from core.ports import rotate_side

        return rotate_side(port.side, component.rotation)

    def _input_port_hit(self, x, y, px, py, side) -> bool:
        depth = self.INPUT_TRIANGLE_DEPTH
        tolerance = self.PORT_HIT_RADIUS

        if side is PortSide.LEFT:
            return (
                px - tolerance <= x <= px + depth + tolerance
                and abs(y - py) <= tolerance
            )

        if side is PortSide.RIGHT:
            return (
                px - depth - tolerance <= x <= px + tolerance
                and abs(y - py) <= tolerance
            )

        if side is PortSide.TOP:
            return (
                py - tolerance <= y <= py + depth + tolerance
                and abs(x - px) <= tolerance
            )

        return (
            py - depth - tolerance <= y <= py + tolerance
            and abs(x - px) <= tolerance
        )

    def port_at(self, x: float, y: float):
        """Return (component, port definition) when a port is hit."""

        for component in reversed(list(self.circuit.components.values())):
            geometry = self._component_geometry(component)
            positions = self._port_positions(component, geometry)

            for port in self._component_ports(component):
                px, py = positions[port.id]
                side = self._port_side(component, port)

                if port.direction is PortDirection.INPUT:
                    hit = self._input_port_hit(
                        x, y, px, py, side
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

        return (
            sx, sy,
            middle_x, sy,
            middle_x, ey,
            ex, ey,
        )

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
                if self._distance_to_segment(
                    x, y, ax, ay, bx, by
                ) <= self.WIRE_HIT_TOLERANCE:
                    return connection.id

        return None

    def _draw_input_triangle(self, px, py, side, color, tags):
        depth = self.INPUT_TRIANGLE_DEPTH
        half = self.INPUT_TRIANGLE_HALF_WIDTH

        if side is PortSide.LEFT:
            points = (
                px, py - half,
                px, py + half,
                px + depth, py,
            )
        elif side is PortSide.RIGHT:
            points = (
                px, py - half,
                px, py + half,
                px - depth, py,
            )
        elif side is PortSide.TOP:
            points = (
                px - half, py,
                px + half, py,
                px, py + depth,
            )
        else:
            points = (
                px - half, py,
                px + half, py,
                px, py - depth,
            )

        self.create_polygon(
            *points,
            fill=color,
            outline=color,
            tags=tags,
        )

    def _draw_component(self, component: Component) -> None:
        geometry = self._component_geometry(component)

        half_w = geometry.width / 2
        half_h = geometry.height / 2

        left = component.x - half_w
        right = component.x + half_w
        top = component.y - half_h
        bottom = component.y + half_h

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

        label_text = "\n".join(geometry.label_lines)

        self.create_text(
            component.x,
            component.y,
            text=label_text,
            width=max(
                1,
                geometry.width - self.GEOMETRY.horizontal_padding * 2,
            ),
            justify=tk.CENTER,
            fill=self.COLORS["text"],
            font=self.component_font,
            tags=("component", tag),
        )

        positions = self._port_positions(component, geometry)

        for port in self._component_ports(component):
            px, py = positions[port.id]
            side = self._port_side(component, port)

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
            tags = ("port", port_tag, tag)

            if port.direction is PortDirection.INPUT:
                self._draw_input_triangle(
                    px, py, side, color, tags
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
                    tags=tags,
                )
        self._draw_rotation_controls(component, geometry)

    def component_at(self, x: float, y: float) -> Component | None:
        """Find the topmost component under a canvas coordinate."""

        overlapping = self.find_overlapping(x, y, x, y)

        for item in reversed(overlapping):
            for tag in self.gettags(item):
                if tag.startswith("component:"):
                    component_id = tag.split(":", 1)[1]
                    return self.circuit.components.get(component_id)

        return None

    def _rotation_control_bounds(self, component, geometry):
        """Return the Q and E control rectangles for a component."""

        right = component.x + geometry.width / 2
        top = component.y - geometry.height / 2

        size = self.ROTATION_CONTROL_SIZE
        gap = self.ROTATION_CONTROL_GAP

        # Controls sit just above the component's upper-right corner.
        e_right = right
        q_right = e_right - size - gap

        y2 = top - 3
        y1 = y2 - size

        return {
            -90: (
                q_right - size,
                y1,
                q_right,
                y2,
            ),
            90: (
                e_right - size,
                y1,
                e_right,
                y2,
            ),
        }

    def rotation_control_at(self, x, y):
        """Return (component, degrees) if a Q/E control was clicked."""

        component_id = self.selected_component_id

        if component_id is None:
            return None

        component = self.circuit.components.get(component_id)

        if component is None:
            return None

        geometry = self._component_geometry(component)

        for degrees, bounds in self._rotation_control_bounds(
            component,
            geometry,
        ).items():
            x1, y1, x2, y2 = bounds

            if x1 <= x <= x2 and y1 <= y <= y2:
                return component, degrees

        return None

    def _draw_rotation_controls(self, component, geometry):
        """Draw compact rotation controls for the selected component."""

        if component.id != self.selected_component_id:
            return

        controls = self._rotation_control_bounds(
            component,
            geometry,
        )

        for degrees, bounds in controls.items():
            x1, y1, x2, y2 = bounds
            label = "Q" if degrees == -90 else "E"

            self.create_rectangle(
                x1,
                y1,
                x2,
                y2,
                fill="#F5F5F2",
                outline=self.COLORS["component_selected"],
                width=1,
                tags=("rotation_control",),
            )

            self.create_text(
                (x1 + x2) / 2,
                (y1 + y2) / 2,
                text=label,
                fill=self.COLORS["text"],
                font=("Segoe UI", 8, "bold"),
                tags=("rotation_control",),
            )