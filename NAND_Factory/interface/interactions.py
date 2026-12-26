
"""Mouse and keyboard interactions for the circuit editor."""

from core.ports import PortDirection, PortReference


class EditorInteractions:
    """Handle placement, selection, dragging, wiring, rotation and deletion."""

    DRAG_THRESHOLD = 3

    def __init__(
        self,
        canvas,
        on_place_component,
        on_show_properties,
        on_toggle_input,
        on_connect,
        on_disconnect,
        on_status,
        on_delete_component,
    ):
        self.canvas = canvas
        self.on_place_component = on_place_component
        self.on_show_properties = on_show_properties
        self.on_toggle_input = on_toggle_input
        self.on_connect = on_connect
        self.on_disconnect = on_disconnect
        self.on_status = on_status
        self.on_delete_component = on_delete_component

        self.active_tool = None

        self.drag_component = None
        self.drag_start = None
        self.component_start = None
        self.dragged = False

        self.drag_source_port = None

        canvas.bind("<Button-1>", self._on_press)
        canvas.bind("<B1-Motion>", self._on_drag)
        canvas.bind("<ButtonRelease-1>", self._on_release)
        canvas.bind("<Button-3>", self._on_right_click)

        canvas.bind("<Delete>", self._on_delete_key)
        canvas.bind("<BackSpace>", self._on_delete_key)

        canvas.bind("<KeyPress-q>", self._on_rotate_key)
        canvas.bind("<KeyPress-Q>", self._on_rotate_key)
        canvas.bind("<KeyPress-e>", self._on_rotate_key)
        canvas.bind("<KeyPress-E>", self._on_rotate_key)

    def set_tool(self, tool: str | None) -> None:
        self.active_tool = tool

    def _rotate_component(self, component, degrees: int) -> None:
        """Rotate a component without changing its identity or connections."""

        component.rotation = (component.rotation + degrees) % 360

        self.canvas.redraw()

        direction = (
            "counterclockwise"
            if degrees < 0
            else "clockwise"
        )

        self.on_status(
            f"Rotated {component.id} {direction} "
            f"to {component.rotation}°"
        )

    def _on_rotate_key(self, event):
        """Q rotates counterclockwise; E rotates clockwise."""

        component_id = self.canvas.selected_component_id

        if component_id is None:
            return

        component = self.canvas.circuit.components.get(component_id)

        if component is None:
            return

        key = event.keysym.lower()

        if key == "q":
            self._rotate_component(component, -90)
        elif key == "e":
            self._rotate_component(component, 90)

        return "break"

    def _on_press(self, event) -> None:
        self.canvas.focus_set()

        # Rotation controls take priority over ports and component bodies.
        rotation_hit = self.canvas.rotation_control_at(
            event.x,
            event.y,
        )

        if rotation_hit is not None:
            component, degrees = rotation_hit
            self._rotate_component(component, degrees)
            return

        hit_port = self.canvas.port_at(event.x, event.y)

        if hit_port is not None:
            component, port = hit_port

            if port.direction is PortDirection.OUTPUT:
                self.drag_source_port = PortReference(
                    component.id,
                    port.id,
                )

                self.canvas.set_selected_component(component.id)

                start = self.canvas.port_position(
                    self.drag_source_port
                )

                self.canvas.set_temporary_wire(
                    start,
                    (event.x, event.y),
                )

                self.on_status(
                    "Drag to an input triangle to connect"
                )
            else:
                self.on_status(
                    "Connections must start from an output dot"
                )

            return

        component = self.canvas.component_at(event.x, event.y)

        if component is None:
            self.drag_component = None

            if self.active_tool is not None:
                self.on_place_component(
                    self.active_tool,
                    event.x,
                    event.y,
                )
            else:
                self.canvas.set_selected_component(None)

            return

        self.canvas.set_selected_component(component.id)

        self.drag_component = component
        self.drag_start = (event.x, event.y)
        self.component_start = (component.x, component.y)
        self.dragged = False

    def _on_drag(self, event) -> None:
        if self.drag_source_port is not None:
            start = self.canvas.port_position(
                self.drag_source_port
            )

            self.canvas.set_temporary_wire(
                start,
                (event.x, event.y),
            )
            return

        if self.drag_component is None:
            return

        start_x, start_y = self.drag_start
        dx = event.x - start_x
        dy = event.y - start_y

        if (
            abs(dx) > self.DRAG_THRESHOLD
            or abs(dy) > self.DRAG_THRESHOLD
        ):
            self.dragged = True

        if not self.dragged:
            return

        original_x, original_y = self.component_start

        self.drag_component.x = original_x + dx
        self.drag_component.y = original_y + dy

        self.canvas.redraw()

    def _on_release(self, event) -> None:
        if self.drag_source_port is not None:
            source = self.drag_source_port
            hit_port = self.canvas.port_at(event.x, event.y)

            self.canvas.clear_temporary_wire()
            self.drag_source_port = None

            if hit_port is None:
                self.on_status("Connection cancelled")
                return

            target_component, target_port = hit_port

            if target_port.direction is not PortDirection.INPUT:
                self.on_status(
                    "A connection must end at an input triangle"
                )
                return

            target = PortReference(
                target_component.id,
                target_port.id,
            )

            self.on_connect(source, target)
            return

        component = self.drag_component

        if component is None:
            return

        if not self.dragged:
            self.on_toggle_input(component)

        self.drag_component = None
        self.drag_start = None
        self.component_start = None
        self.dragged = False

    def _on_right_click(self, event) -> None:
        component = self.canvas.component_at(event.x, event.y)

        if component is not None:
            self.canvas.set_selected_component(component.id)

            self.on_show_properties(
                component,
                event.x_root,
                event.y_root,
            )
            return

        connection_id = self.canvas.connection_at(
            event.x,
            event.y,
        )

        if connection_id is not None:
            self.on_disconnect(connection_id)
            return

        self.canvas.set_selected_component(None)

    def _on_delete_key(self, _event=None) -> None:
        component_id = self.canvas.selected_component_id

        if component_id is None:
            return

        self.on_delete_component(component_id)
