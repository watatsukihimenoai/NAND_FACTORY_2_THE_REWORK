"""Main NAND Factory editor window."""

import time

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from core.circuit import Circuit, Connection
from core.components import Component, ComponentType, PacketReference
from core.ports import PortReference
from core.validation import validate_circuit
from core.simulation import SimulationEngine, SimulationError

from interface.canvas import CircuitCanvas
from interface.interactions import EditorInteractions
from interface.toolbar import ComponentToolbar
from interface.packet_browser import PacketBrowser

import re
from pathlib import Path
from tkinter import simpledialog

from library.definitions import create_packet_definition
from library.library_storage import LibraryStorage
from library.packet_manager import PacketManager, PacketNotFoundError

class NandFactoryApp(tk.Tk):
    """Compact editor shell around the backend circuit model."""

    COLORS = {
        "window": "#E8E8E5",
        "toolbar": "#DCDCD8",
        "status": "#DCDCD8",
        "text": "#242421",
        "muted": "#5C5C57",
    }

    def __init__(self):
        super().__init__()

        self.title("NAND Factory")
        self.geometry("1100x720")
        self.minsize(760, 480)
        self.configure(background=self.COLORS["window"])

        self.library_storage = LibraryStorage.from_project_root(
            Path(__file__).resolve().parents[1]
        )

        load_report = self.library_storage.load_library()
        self.packet_manager = load_report.manager
        self.library_load_report = load_report
        self.selected_packet_definition = None
        self.packet_browser = None
        self.circuit = self._build_demo_circuit()
    
        self.simulation_engine = SimulationEngine()
        self.simulation_state = None
        self.last_simulation_duration_ms = None
        self._configure_styles()

        self.input_values = {
            component.id: False
            for component in self.circuit.components.values()
            if component.type is ComponentType.INPUT
        }

        self._build_layout()

        # Evaluate the initial circuit immediately.
        self._recalculate_simulation()
        self._fps_last_time = time.perf_counter()
        self._fps_last_redraw_count = self.canvas.redraw_count

        self.after(500, self._update_performance_hud)
                
    def _toggle_input(self, component: Component) -> None:
        if component.type is not ComponentType.INPUT:
            return

        current = self.input_values.get(component.id, False)
        self.input_values[component.id] = not current

        self.canvas.set_input_values(self.input_values)

        self._recalculate_simulation()

        value = int(self.input_values[component.id])

        if self.simulation_state is not None:
            self.status_label.configure(
                text=f"{component.id} set to {value}"
            )

    def _configure_styles(self) -> None:
        style = ttk.Style(self)

        style.configure(
            "App.TFrame",
            background=self.COLORS["window"],
        )

        style.configure(
            "Toolbar.TFrame",
            background=self.COLORS["toolbar"],
        )

        style.configure(
            "Status.TFrame",
            background=self.COLORS["status"],
        )

        style.configure(
            "ToolbarBrand.TLabel",
            background=self.COLORS["toolbar"],
            foreground=self.COLORS["text"],
            font=("Segoe UI", 10, "bold"),
        )

        style.configure(
            "Status.TLabel",
            background=self.COLORS["status"],
            foreground=self.COLORS["muted"],
            font=("Segoe UI", 9),
        )

        style.configure(
            "TButton",
            padding=(10, 5),
            font=("Segoe UI", 9),
        )
        
    def _recalculate_simulation(self) -> bool:
        """Evaluate the circuit and update all signal visuals."""

        started = time.perf_counter()

        try:
            self.simulation_state = self.simulation_engine.evaluate(
                self.circuit,
                input_values=self.input_values,
                packet_library=self.packet_manager,
            )

        except (SimulationError, ValueError) as exc:
            self.last_simulation_duration_ms = (
                time.perf_counter() - started
            ) * 1000

            self.simulation_state = None

            self.canvas.set_active_ports(set())

            unknown_outputs = {
                component.id: None
                for component in self.circuit.components.values()
                if component.type is ComponentType.OUTPUT
            }

            self.canvas.set_output_values(unknown_outputs)

            self.status_label.configure(
                text=f"Simulation error: {exc}"
            )

            return False

        self.last_simulation_duration_ms = (
            time.perf_counter() - started
        ) * 1000

        active_ports = {
            (reference.component_id, reference.port_id)
            for reference, value in self.simulation_state.signals.items()
            if value == 1
        }

        self.canvas.set_active_ports(active_ports)

        self.canvas.set_output_values(
            self.simulation_state.output_values
        )

        return True
        
    def _build_layout(self) -> None:
        root = ttk.Frame(
            self,
            style="App.TFrame",
            padding=8,
        )

        root.pack(fill=tk.BOTH, expand=True)

        root.rowconfigure(1, weight=1)
        root.columnconfigure(0, weight=1)

        self.toolbar = ComponentToolbar(
            root,
            self._on_tool_selected,
            self._save_as_packet,
            style="Toolbar.TFrame",
            padding=(8, 5),
        )

        self.toolbar.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.canvas = CircuitCanvas(
            root,
            self.circuit,
            packet_library=self.packet_manager,
        )

        self.canvas.grid(
            row=1,
            column=0,
            sticky="nsew",
        )

        status = ttk.Frame(
            root,
            style="Status.TFrame",
            padding=(8, 5),
        )

        status.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(7, 0),
        )

        self.status_label = ttk.Label(
            status,
            text="Ready  |  Right-click a component for properties",
            style="Status.TLabel",
        )

        self.status_label.pack(side=tk.LEFT)
        
        self.performance_label = ttk.Label(
            status,
            text="FPS -- | SIM --",
            style="Status.TLabel",
        )

        self.performance_label.pack(side=tk.RIGHT)

        self.interactions = EditorInteractions(
            self.canvas,
            self._place_component,
            self._show_properties,
            self._toggle_input,
            self._create_connection,
            self._disconnect_connection,
            lambda message: self.status_label.configure(text=message),
            self._delete_component,
        )

    def _on_tool_selected(self, tool: str | None) -> None:
        if hasattr(self, "interactions"):
            self.interactions.set_tool(tool)
        if tool != "packet":
            self.selected_packet_definition = None
        if not hasattr(self, "status_label"):
            return
        if tool is None:
            message = "Select tool"
        elif tool == "packet":
            message = "Choose a packet from the library"
            self._open_packet_browser()
        else:
            message = f"Click the workspace to place {tool.upper()}"
        self.status_label.configure(text=message)

    def _open_packet_browser(self) -> None:
        """Open the category-based packet browser."""
        if (
            self.packet_browser is not None
            and self.packet_browser.winfo_exists()
        ):
            self.packet_browser.lift()
            return

        definitions = self.packet_manager.all_latest()

        self.packet_browser = PacketBrowser(
            self.toolbar,
            definitions,
            self._select_packet_for_placement,
        )

    def _select_packet_for_placement(self, definition) -> None:
        """Keep the selected packet active for repeated placement."""
        self.selected_packet_definition = definition

        self.interactions.set_tool("packet")

        self.status_label.configure(
            text=(
                f"Placing {definition.name} v{definition.version} "
                "| Click the workspace to add instances "
                "| Select another tool to exit"
            )
        )

    def _next_component_id(self, prefix: str) -> str:
        index = 1

        while f"{prefix}_{index}" in self.circuit.components:
            index += 1

        return f"{prefix}_{index}"

    def _save_as_packet(self) -> None:
        """Save the current circuit as a new immutable packet version."""

        name = simpledialog.askstring(
            "Save as Packet",
            "Packet name:",
            parent=self,
        )

        if name is None:
            return

        name = name.strip()

        if not name:
            self.status_label.configure(
                text="Packet name cannot be empty"
            )
            return

        description = simpledialog.askstring(
            "Packet Description",
            "Description (optional):",
            parent=self,
        )

        if description is None:
            description = ""
            
        category = simpledialog.askstring(
            "Packet Category",
            "Category:",
            initialvalue="Uncategorized",
            parent=self,
        )

        if category is None:
            return

        category = category.strip() or "Uncategorized"

        # Generate a stable filename-safe identity from the packet name.
        definition_id = re.sub(
            r"[^a-z0-9]+",
            "_",
            name.casefold(),
        ).strip("_")

        if not definition_id:
            self.status_label.configure(
                text="Could not generate a valid packet ID from that name"
            )
            return

        # Saving the same packet name again creates a new version.
        try:
            versions = self.packet_manager.get_versions(definition_id)
            next_version = versions[-1] + 1
        except PacketNotFoundError:
            next_version = 1

        try:
            # Build and validate a snapshot. This preserves every component,
            # connection, interface label, and exact nested packet reference.
            definition = create_packet_definition(
                self.circuit,
                definition_id=definition_id,
                version=next_version,
                name=name,
                description=description,
                category=category,
                packet_library=self.packet_manager,
            )

            # Persist first. A failed disk save must not register a phantom
            # version in the in-memory packet library.
            saved_path = self.library_storage.save_definition(definition)

            # Register the persisted definition for immediate use in the editor.
            definition = self.packet_manager.register(definition)

        except Exception as exc:
            self.status_label.configure(
                text=f"Could not save packet: {exc}"
            )
            return

        self.status_label.configure(
            text=(
                f"Saved {definition.name} v{definition.version} "
                f"| Dependency height: {definition.dependency_height} "
                f"| {saved_path.name}"
            )
        )
    
    def _place_component(
        self,
        tool: str,
        x: float,
        y: float,
    ) -> None:
        type_by_tool = {
            "input": ComponentType.INPUT,
            "output": ComponentType.OUTPUT,
            "nand": ComponentType.NAND,
        }

        if tool == "packet":
            definition = self.selected_packet_definition

            if definition is None:
                self.status_label.configure(
                    text="Choose a packet from the PACKETS browser first"
                )
                return

            self._add_packet(definition, x, y)
            return

        component_type = type_by_tool.get(tool)

        if component_type is None:
            return

        component_id = self._next_component_id(tool)

        self.circuit.components[component_id] = Component(
            id=component_id,
            type=component_type,
            x=x,
            y=y,
        )
        if component_type is ComponentType.INPUT:
            self.input_values[component_id] = False
            self.canvas.set_input_values(self.input_values)

        self.canvas.set_selected_component(component_id)

        self.status_label.configure(
            text=f"Placed {component_type.value.upper()}"
        )

    def _add_packet(self, definition, x: float, y: float) -> None:
        component_id = self._next_component_id("packet")

        self.circuit.components[component_id] = Component(
            id=component_id,
            type=ComponentType.PACKET,
            x=x,
            y=y,
            packet_reference=PacketReference(
                definition.id,
                definition.version,
            ),
            parameters={"label": definition.name},
        )

        self.canvas.set_selected_component(component_id)

        self.status_label.configure(
            text=f"Placed packet: {definition.name}"
        )

    def _show_properties(
        self,
        component: Component,
        screen_x: int,
        screen_y: int,
    ) -> None:
        """Open a small inspector only after a right-click."""

        window = tk.Toplevel(self)
        window.title("Component properties")
        window.transient(self)
        window.resizable(False, False)
        window.configure(background="#EEEEEC")

        body = ttk.Frame(window, padding=12)
        body.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            body,
            text="COMPONENT",
            font=("Segoe UI", 9, "bold"),
        ).grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(0, 9),
        )

        rows = [
            ("ID", component.id),
            ("Type", component.type.value.upper()),
            ("Position", f"({component.x:g}, {component.y:g})"),
        ]

        if component.packet_reference:
            rows.extend([
                ("Packet ID", component.packet_reference.definition_id),
                ("Version", str(component.packet_reference.version)),
            ])

        for row, (label, value) in enumerate(rows, start=1):
            ttk.Label(
                body,
                text=label,
            ).grid(
                row=row,
                column=0,
                sticky="w",
                padx=(0, 14),
                pady=2,
            )

            ttk.Label(
                body,
                text=value,
            ).grid(
                row=row,
                column=1,
                sticky="w",
                pady=2,
            )

        if component.parameters:
            row = len(rows) + 1

            ttk.Label(
                body,
                text="Parameters",
            ).grid(
                row=row,
                column=0,
                sticky="nw",
                padx=(0, 14),
                pady=(8, 2),
            )

            ttk.Label(
                body,
                text=", ".join(
                    f"{key}={value}"
                    for key, value in component.parameters.items()
                ),
                wraplength=260,
            ).grid(
                row=row,
                column=1,
                sticky="w",
                pady=(8, 2),
            )

        ttk.Button(
            body,
            text="Close",
            command=window.destroy,
        ).grid(
            row=len(rows) + 2,
            column=0,
            columnspan=2,
            sticky="e",
            pady=(12, 0),
        )

        window.geometry(f"+{screen_x}+{screen_y}")

    @staticmethod
    def _build_demo_circuit() -> Circuit:
        """Create a small example using the real backend structures."""

        circuit = Circuit(
            id="demo_circuit",
            name="NAND Demo",
        )

        circuit.components = {
            "input_a": Component(
                "input_a",
                ComponentType.INPUT,
                150,
                205,
            ),
            "input_b": Component(
                "input_b",
                ComponentType.INPUT,
                150,
                365,
            ),
            "nand_1": Component(
                "nand_1",
                ComponentType.NAND,
                470,
                285,
            ),
            "output_result": Component(
                "output_result",
                ComponentType.OUTPUT,
                790,
                285,
            ),
        }

        circuit.connections = {
            "connection_1": Connection(
                "connection_1",
                PortReference("input_a", "OUT"),
                PortReference("nand_1", "A"),
            ),
            "connection_2": Connection(
                "connection_2",
                PortReference("input_b", "OUT"),
                PortReference("nand_1", "B"),
            ),
            "connection_3": Connection(
                "connection_3",
                PortReference("nand_1", "OUT"),
                PortReference("output_result", "IN"),
            ),
        }

        return circuit

    def _next_connection_id(self) -> str:
        index = 1

        while f"connection_{index}" in self.circuit.connections:
            index += 1

        return f"connection_{index}"

    def _create_connection(
        self,
        source: PortReference,
        target: PortReference,
    ) -> None:
        """Create a backend connection only if the circuit remains valid."""

        if source.component_id == target.component_id:
            self.status_label.configure(
                text="Connection rejected: a component cannot connect to itself"
            )
            return

        for connection in self.circuit.connections.values():
            if connection.target == target:
                self.status_label.configure(
                    text="Connection rejected: that input is already connected"
                )
                return

        connection_id = self._next_connection_id()

        connection = Connection(
            connection_id,
            source,
            target,
        )

        self.circuit.connections[connection_id] = connection

        errors = validate_circuit(
            self.circuit,
            self.packet_manager,
        )

        if errors:
            del self.circuit.connections[connection_id]
            self.status_label.configure(
                text=f"Connection rejected: {errors[0]}"
            )
            self.canvas.redraw()
            return

        if self._recalculate_simulation():
            self.status_label.configure(
                text=(
                    f"Connected {source.component_id}.{source.port_id} "
                    f"to {target.component_id}.{target.port_id}"
                )
            )
    def _delete_component(self, component_id: str) -> None:
        """Delete a component and all connections attached to it."""

        component = self.circuit.components.get(component_id)

        if component is None:
            return

        # Remove every connection that references this component.
        connections_to_remove = [
            connection_id
            for connection_id, connection in self.circuit.connections.items()
            if (
                connection.source.component_id == component_id
                or connection.target.component_id == component_id
            )
        ]

        for connection_id in connections_to_remove:
            del self.circuit.connections[connection_id]

        # Remove the component and its stored input value.
        del self.circuit.components[component_id]
        self.input_values.pop(component_id, None)

        # Clear selection and refresh the simulation.
        self.canvas.set_selected_component(None)
        self.canvas.set_input_values(self.input_values)

        self._recalculate_simulation()

        self.status_label.configure(
            text=(
                f"Deleted {component_id} "
                f"and {len(connections_to_remove)} connected wire(s)"
            )
        )

    def _disconnect_connection(self, connection_id: str) -> None:
        """Remove a connection from the backend circuit."""
        connection = self.circuit.connections.pop(
            connection_id,
            None,
        )

        if connection is None:
            return

        if self._recalculate_simulation():
            self.status_label.configure(
                text=(
                    f"Disconnected {connection.source.component_id}."
                    f"{connection.source.port_id} from "
                    f"{connection.target.component_id}."
                    f"{connection.target.port_id}"
                )
            )
    
    def _update_performance_hud(self) -> None:
        """Display actual canvas redraw rate and simulation event duration."""

        now = time.perf_counter()
        elapsed = now - self._fps_last_time

        redraw_count = self.canvas.redraw_count
        redraws = redraw_count - self._fps_last_redraw_count

        fps = redraws / elapsed if elapsed > 0 else 0.0

        if self.last_simulation_duration_ms is None:
            simulation_text = "--"
        else:
            simulation_text = (
                f"{self.last_simulation_duration_ms:.2f} ms/event"
            )

        self.performance_label.configure(
            text=(
                f"FPS {fps:.1f}  |  "
                f"SIM {simulation_text}  |  "
                "EVENT-DRIVEN"
            )
        )

        self._fps_last_time = now
        self._fps_last_redraw_count = redraw_count

        self.after(500, self._update_performance_hud)
    
    def run(self) -> None:
        self.mainloop()