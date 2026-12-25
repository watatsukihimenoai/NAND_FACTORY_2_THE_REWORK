
"""Circuit drawing surface.

This module only renders backend circuit objects. It does not own or duplicate
the circuit's component/connection data.
"""

from __future__ import annotations

import tkinter as tk

from core.circuit import Circuit
from core.component_registry import get_component_ports
from core.components import Component, ComponentType
from core.ports import PortDirection, PortReference


class CircuitCanvas(tk.Canvas):
    """Render a Circuit on a soft ocean-toned workspace."""

    COMPONENT_WIDTH = 150
    COMPONENT_HEIGHT = 100
    PORT_RADIUS = 5
    GRID_SIZE = 24

    COLORS = {
        "background": "#DCE8EC",
        "grid": "#C8D8DE",
        "component": "#F2F5F4",
        "component_outline": "#78939D",
        "component_header": "#C5DCE2",
        "text": "#263D46",
        "muted_text": "#607780",
        "input": "#4E91A5",
        "output": "#3F9B83",
        "nand": "#6F86B5",
        "packet": "#8B79AA",
        "wire": "#3C7184",
        "port": "#F8FBFA",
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

        self.bind("<Configure>", self._on_resize)
        self.redraw()

    def set_circuit(self, circuit: Circuit) -> None:
        """Change the circuit being displayed."""
        self.circuit = circuit
        self.redraw()

    def _on_resize(self, _event=None) -> None:
        self.redraw()

    def redraw(self) -> None:
        """Repaint the complete view from the current backend model."""
        self.delete("all")
        self._draw_grid()

        # Connections first, so component bodies cover their endpoints.
        for connection in self.circuit.connections.values():
            self._draw_connection(connection.source, connection.target)

        for component in self.circuit.components.values():
            self._draw_component(component)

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
        """Return stable port-ID to canvas-coordinate mappings."""
        ports = self._component_ports(component)
        inputs = [p for p in ports if p.direction is PortDirection.INPUT]
        outputs = [p for p in ports if p.direction is PortDirection.OUTPUT]

        left = component.x - self.COMPONENT_WIDTH / 2
        right = component.x + self.COMPONENT_WIDTH / 2
        top = component.y - self.COMPONENT_HEIGHT / 2

        positions = {}

        def distribute(items, x):
            if not items:
                return
            usable_height = self.COMPONENT_HEIGHT - 38
            step = usable_height / (len(items) + 1)
            for index, port in enumerate(items, start=1):
                positions[port.id] = (x, top + 24 + step * index)

        distribute(inputs, left)
        distribute(outputs, right)
        return positions

    def _port_position(self, reference: PortReference):
        component = self.circuit.components.get(reference.component_id)
        if component is None:
            return None

        return self._port_positions(component).get(reference.port_id)

    def _draw_connection(
        self,
        source: PortReference,
        target: PortReference,
    ) -> None:
        start = self._port_position(source)
        end = self._port_position(target)

        if start is None or end is None:
            return

        sx, sy = start
        ex, ey = end
        middle_x = (sx + ex) / 2

        self.create_line(
            sx, sy,
            middle_x, sy,
            middle_x, ey,
            ex, ey,
            fill=self.COLORS["wire"],
            width=3,
            capstyle=tk.ROUND,
            joinstyle=tk.ROUND,
            tags=("connection",),
        )

    def _component_color(self, component: Component) -> str:
        return {
            ComponentType.INPUT: self.COLORS["input"],
            ComponentType.OUTPUT: self.COLORS["output"],
            ComponentType.NAND: self.COLORS["nand"],
            ComponentType.PACKET: self.COLORS["packet"],
        }[component.type]

    def _component_title(self, component: Component) -> str:
        if component.type is ComponentType.PACKET:
            reference = component.packet_reference
            return f"PACKET  v{reference.version}"
        return component.type.value.upper()

    def _draw_component(self, component: Component) -> None:
        x = component.x
        y = component.y
        left = x - self.COMPONENT_WIDTH / 2
        right = x + self.COMPONENT_WIDTH / 2
        top = y - self.COMPONENT_HEIGHT / 2
        bottom = y + self.COMPONENT_HEIGHT / 2

        accent = self._component_color(component)

        self.create_rectangle(
            left, top, right, bottom,
            fill=self.COLORS["component"],
            outline=self.COLORS["component_outline"],
            width=2,
            tags=("component", f"component:{component.id}"),
        )

        self.create_rectangle(
            left, top, right, top + 30,
            fill=self.COLORS["component_header"],
            outline="",
            tags=("component", f"component:{component.id}"),
        )

        self.create_rectangle(
            left, top, left + 5, bottom,
            fill=accent,
            outline="",
            tags=("component", f"component:{component.id}"),
        )

        self.create_text(
            left + 16, top + 15,
            text=self._component_title(component),
            anchor="w",
            fill=self.COLORS["text"],
            font=("Segoe UI", 10, "bold"),
            tags=("component", f"component:{component.id}"),
        )

        self.create_text(
            x, bottom - 15,
            text=component.id,
            fill=self.COLORS["muted_text"],
            font=("Segoe UI", 8),
            tags=("component", f"component:{component.id}"),
        )

        for port in self._component_ports(component):
            px, py = self._port_positions(component)[port.id]
            is_input = port.direction is PortDirection.INPUT
            anchor = "w" if is_input else "e"
            label_x = px + 10 if is_input else px - 10

            self.create_oval(
                px - self.PORT_RADIUS,
                py - self.PORT_RADIUS,
                px + self.PORT_RADIUS,
                py + self.PORT_RADIUS,
                fill=self.COLORS["port"],
                outline=accent,
                width=2,
                tags=("port", f"port:{component.id}:{port.id}"),
            )

            self.create_text(
                label_x, py,
                text=port.label,
                anchor=anchor,
                fill=self.COLORS["text"],
                font=("Segoe UI", 8),
                tags=("port-label",),
            )
