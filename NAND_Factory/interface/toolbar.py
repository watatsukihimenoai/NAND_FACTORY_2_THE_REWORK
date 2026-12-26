"""Compact horizontal component toolbar."""

import tkinter as tk
from tkinter import ttk


class ComponentToolbar(ttk.Frame):
    """Toolbar for selecting components and saving packets."""

    TOOLS = (
        ("SELECT", None),
        ("INPUT", "input"),
        ("OUTPUT", "output"),
        ("NAND", "nand"),
        ("PACKETS", "packet"),
    )

    def __init__(
        self,
        master,
        on_tool_selected,
        on_save_packet,
        **kwargs,
    ):
        super().__init__(master, **kwargs)

        self.on_tool_selected = on_tool_selected
        self.active_tool = None
        self.buttons = {}

        ttk.Label(
            self,
            text="NAND FACTORY",
            style="ToolbarBrand.TLabel",
        ).pack(side=tk.LEFT, padx=(4, 18))

        for label, tool in self.TOOLS:
            button = ttk.Button(
                self,
                text=label,
                command=lambda selected=tool: self.select_tool(selected),
            )
            button.pack(side=tk.LEFT, padx=3, pady=2)
            self.buttons[tool] = button

        ttk.Separator(
            self,
            orient=tk.VERTICAL,
        ).pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=3)

        ttk.Button(
            self,
            text="SAVE AS PACKET",
            command=on_save_packet,
        ).pack(side=tk.LEFT, padx=3, pady=2)

        self.select_tool(None)

    def select_tool(self, tool: str | None) -> None:
        self.active_tool = tool

        for key, button in self.buttons.items():
            if key == tool:
                button.state(["pressed"])
            else:
                button.state(["!pressed"])

        self.on_tool_selected(tool)