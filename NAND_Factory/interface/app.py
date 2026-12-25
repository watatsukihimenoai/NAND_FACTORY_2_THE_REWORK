
"""Main application window and initial editor workspace."""

import tkinter as tk
from tkinter import ttk

from core.circuit import Circuit, Connection
from core.components import Component, ComponentType
from core.ports import PortReference
from interface.canvas import CircuitCanvas
from library.packet_manager import PacketManager


class NandFactoryApp(tk.Tk):
    """Initial NAND Factory desktop application."""

    COLORS = {
        "window": "#E7EEF0",
        "panel": "#D4E1E5",
        "panel_border": "#B7C9CF",
        "text": "#263D46",
        "muted": "#607780",
        "accent": "#4E91A5",
    }

    def __init__(self):
        super().__init__()

        self.title("NAND Factory")
        self.geometry("1200x760")
        self.minsize(900, 600)
        self.configure(background=self.COLORS["window"])

        self.packet_manager = PacketManager()
        self.circuit = self._build_demo_circuit()

        self._configure_styles()
        self._build_layout()

    def _configure_styles(self) -> None:
        style = ttk.Style(self)
        style.configure(
            "Nand.TFrame",
            background=self.COLORS["window"],
        )
        style.configure(
            "Panel.TFrame",
            background=self.COLORS["panel"],
        )
        style.configure(
            "Nand.TLabel",
            background=self.COLORS["panel"],
            foreground=self.COLORS["text"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "Heading.TLabel",
            background=self.COLORS["panel"],
            foreground=self.COLORS["text"],
            font=("Segoe UI", 10, "bold"),
        )

    def _build_layout(self) -> None:
        root = ttk.Frame(self, style="Nand.TFrame", padding=10)
        root.pack(fill=tk.BOTH, expand=True)

        # Header / toolbar
        header = ttk.Frame(root, style="Panel.TFrame", padding=(14, 10))
        header.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(
            header,
            text="NAND FACTORY",
            style="Heading.TLabel",
            font=("Segoe UI", 13, "bold"),
        ).pack(side=tk.LEFT)

        ttk.Label(
            header,
            text="  Circuit workspace",
            style="Nand.TLabel",
        ).pack(side=tk.LEFT, padx=(12, 0))

        # Main three-column workspace
        workspace = ttk.Frame(root, style="Nand.TFrame")
        workspace.pack(fill=tk.BOTH, expand=True)

        workspace.columnconfigure(1, weight=1)
        workspace.rowconfigure(0, weight=1)

        self._build_palette(workspace)

        self.canvas = CircuitCanvas(
            workspace,
            self.circuit,
            packet_library=self.packet_manager,
        )
        self.canvas.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=10,
        )

        self._build_properties(workspace)

        # Status bar
        status = ttk.Frame(root, style="Panel.TFrame", padding=(10, 6))
        status.pack(fill=tk.X, pady=(10, 0))

        self.status_label = ttk.Label(
            status,
            text="Ready  |  Demo circuit loaded",
            style="Nand.TLabel",
        )
        self.status_label.pack(side=tk.LEFT)

        ttk.Label(
            status,
            text="NAND Factory 2.0",
            style="Nand.TLabel",
        ).pack(side=tk.RIGHT)

    def _build_palette(self, parent) -> None:
        panel = ttk.Frame(
            parent,
            style="Panel.TFrame",
            padding=12,
            width=170,
        )
        panel.grid(row=0, column=0, sticky="ns")
        panel.grid_propagate(False)

        ttk.Label(
            panel,
            text="COMPONENTS",
            style="Heading.TLabel",
        ).pack(anchor="w", pady=(0, 14))

        for title, description in (
            ("INPUT", "Signal source"),
            ("OUTPUT", "Signal destination"),
            ("NAND", "Logic gate"),
            ("PACKET", "Reusable circuit"),
        ):
            item = ttk.Frame(panel, style="Panel.TFrame", padding=(4, 7))
            item.pack(fill=tk.X, pady=3)

            ttk.Label(
                item,
                text=title,
                style="Heading.TLabel",
            ).pack(anchor="w")

            ttk.Label(
                item,
                text=description,
                style="Nand.TLabel",
            ).pack(anchor="w")

        ttk.Label(
            panel,
            text="",
            style="Nand.TLabel",
        ).pack(expand=True)

        ttk.Label(
            panel,
            text="Editing tools\ncoming next",
            style="Nand.TLabel",
            justify=tk.LEFT,
        ).pack(anchor="w", pady=(10, 0))

    def _build_properties(self, parent) -> None:
        panel = ttk.Frame(
            parent,
            style="Panel.TFrame",
            padding=12,
            width=190,
        )
        panel.grid(row=0, column=2, sticky="ns")
        panel.grid_propagate(False)

        ttk.Label(
            panel,
            text="PROPERTIES",
            style="Heading.TLabel",
        ).pack(anchor="w", pady=(0, 14))

        ttk.Label(
            panel,
            text="No component selected",
            style="Nand.TLabel",
        ).pack(anchor="w")

        ttk.Label(
            panel,
            text=(
                "\nSelect a component to inspect\n"
                "its properties here.\n\n"
                "Selection and editing will be\n"
                "added in the next milestone."
            ),
            style="Nand.TLabel",
            justify=tk.LEFT,
        ).pack(anchor="w")

    @staticmethod
    def _build_demo_circuit() -> Circuit:
        """Create a small example using the real backend data structures."""
        circuit = Circuit(
            id="demo_circuit",
            name="NAND Demo",
        )

        circuit.components = {
            "input_a": Component(
                id="input_a",
                type=ComponentType.INPUT,
                x=120,
                y=190,
            ),
            "input_b": Component(
                id="input_b",
                type=ComponentType.INPUT,
                x=120,
                y=370,
            ),
            "nand_1": Component(
                id="nand_1",
                type=ComponentType.NAND,
                x=430,
                y=280,
            ),
            "output_result": Component(
                id="output_result",
                type=ComponentType.OUTPUT,
                x=660,
                y=280,
            ),
        }

        circuit.connections = {
            "connection_1": Connection(
                id="connection_1",
                source=PortReference("input_a", "OUT"),
                target=PortReference("nand_1", "A"),
            ),
            "connection_2": Connection(
                id="connection_2",
                source=PortReference("input_b", "OUT"),
                target=PortReference("nand_1", "B"),
            ),
            "connection_3": Connection(
                id="connection_3",
                source=PortReference("nand_1", "OUT"),
                target=PortReference("output_result", "IN"),
            ),
        }

        return circuit

    def run(self) -> None:
        self.mainloop()
