"""Category-based packet library browser."""

import tkinter as tk
from tkinter import ttk

from library.categories import group_by_category


class PacketBrowser(tk.Toplevel):
    """Browse packet definitions by category and select one for placement."""

    def __init__(self, master, definitions, on_select):
        super().__init__(master)

        self.on_select = on_select
        self.groups = group_by_category(definitions)
        self.categories = list(self.groups)
        self.current_packets = []

        self.title("Packet Library")
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())

        self._build_layout()

        if self.categories:
            self.category_list.selection_set(0)
            self._show_category(self.categories[0])
        else:
            self.packet_list.insert(tk.END, "No packets available")
            self.place_button.configure(state=tk.DISABLED)

        self.update_idletasks()

        x = master.winfo_rootx()
        y = master.winfo_rooty() + master.winfo_height() + 4

        self.geometry(f"+{x}+{y}")

    def _build_layout(self):
        container = ttk.Frame(self, padding=10)
        container.pack(fill=tk.BOTH, expand=True)

        ttk.Label(
            container,
            text="PACKET LIBRARY",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w", pady=(0, 8))

        browser = ttk.Frame(container)
        browser.pack(fill=tk.BOTH, expand=True)

        category_frame = ttk.Frame(browser)
        category_frame.pack(side=tk.LEFT, fill=tk.Y)

        packet_frame = ttk.Frame(browser)
        packet_frame.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
            padx=(10, 0),
        )

        ttk.Label(
            category_frame,
            text="CATEGORIES",
        ).pack(anchor="w", pady=(0, 4))

        ttk.Label(
            packet_frame,
            text="PACKETS",
        ).pack(anchor="w", pady=(0, 4))

        self.category_list = tk.Listbox(
            category_frame,
            width=22,
            height=12,
            exportselection=False,
            activestyle="none",
        )
        self.category_list.pack(fill=tk.Y, expand=True)

        self.packet_list = tk.Listbox(
            packet_frame,
            width=34,
            height=12,
            exportselection=False,
            activestyle="none",
        )
        self.packet_list.pack(fill=tk.BOTH, expand=True)

        for category in self.categories:
            count = len(self.groups[category])
            self.category_list.insert(
                tk.END,
                f"{category}  ({count})",
            )

        self.category_list.bind(
            "<<ListboxSelect>>",
            self._on_category_selected,
        )

        self.packet_list.bind(
            "<Double-Button-1>",
            lambda _event: self._select_packet(),
        )

        self.place_button = ttk.Button(
            container,
            text="PLACE PACKET",
            command=self._select_packet,
        )
        self.place_button.pack(anchor="e", pady=(9, 0))

    def _on_category_selected(self, _event=None):
        selection = self.category_list.curselection()

        if not selection:
            return

        index = selection[0]
        self._show_category(self.categories[index])

    def _show_category(self, category):
        self.current_packets = self.groups.get(category, [])

        self.packet_list.delete(0, tk.END)

        for definition in self.current_packets:
            self.packet_list.insert(
                tk.END,
                f"{definition.name}  (v{definition.version})",
            )

        if self.current_packets:
            self.packet_list.selection_set(0)
            self.place_button.configure(state=tk.NORMAL)
        else:
            self.place_button.configure(state=tk.DISABLED)

    def _select_packet(self):
        selection = self.packet_list.curselection()

        if not selection:
            return

        definition = self.current_packets[selection[0]]

        self.on_select(definition)
        self.destroy()