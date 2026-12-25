"""Mouse interactions for the circuit editor."""


class EditorInteractions:
    """Handle component placement, selection and right-click inspection."""

    def __init__(
        self,
        canvas,
        on_place_component,
        on_show_properties,
    ):
        self.canvas = canvas
        self.on_place_component = on_place_component
        self.on_show_properties = on_show_properties
        self.active_tool = None

        canvas.bind("<Button-1>", self._on_left_click)
        canvas.bind("<Button-3>", self._on_right_click)

    def set_tool(self, tool: str | None) -> None:
        self.active_tool = tool

    def _on_left_click(self, event) -> None:
        component = self.canvas.component_at(event.x, event.y)

        if component is not None:
            self.canvas.set_selected_component(component.id)
            return

        if self.active_tool is not None:
            self.on_place_component(
                self.active_tool,
                event.x,
                event.y,
            )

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