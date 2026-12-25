
"""Mouse interactions for the circuit editor."""


class EditorInteractions:
    """Handle placement, selection, dragging and input toggling."""

    DRAG_THRESHOLD = 3

    def __init__(
        self,
        canvas,
        on_place_component,
        on_show_properties,
        on_toggle_input,
    ):
        self.canvas = canvas
        self.on_place_component = on_place_component
        self.on_show_properties = on_show_properties
        self.on_toggle_input = on_toggle_input

        self.active_tool = None

        self.drag_component = None
        self.drag_start = None
        self.component_start = None
        self.dragged = False

        canvas.bind("<Button-1>", self._on_press)
        canvas.bind("<B1-Motion>", self._on_drag)
        canvas.bind("<ButtonRelease-1>", self._on_release)
        canvas.bind("<Button-3>", self._on_right_click)

    def set_tool(self, tool: str | None) -> None:
        self.active_tool = tool

    def _on_press(self, event) -> None:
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

        # Connections follow automatically because they reference
        # component IDs and port IDs, not fixed canvas coordinates.
        self.canvas.redraw()

    def _on_release(self, event) -> None:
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

        if component is None:
            self.canvas.set_selected_component(None)
            return

        self.canvas.set_selected_component(component.id)

        self.on_show_properties(
            component,
            event.x_root,
            event.y_root,
        )
