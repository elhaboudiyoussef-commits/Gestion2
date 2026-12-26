"""ttk.Treeview + scrollbar + style in one widget."""
from tkinter import ttk

import customtkinter as ctk

from ui.helpers import style_treeview


class DataTable(ctk.CTkFrame):
    """columns = [(id, title, width, anchor)]"""

    def __init__(self, master, style_name, columns, on_double_click=None):
        super().__init__(master, fg_color="transparent")
        self.tree = ttk.Treeview(self, columns=[c[0] for c in columns], show="headings",
                                 style=style_treeview(style_name), selectmode="browse")
        for cid, title, width, anchor in columns:
            self.tree.heading(cid, text=title)
            self.tree.column(cid, width=width, anchor=anchor, stretch=True)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        if on_double_click:
            self.tree.bind("<Double-1>", lambda e: on_double_click(self.selected_id()) if self.selected_id() is not None else None)

    def clear(self):
        self.tree.delete(*self.tree.get_children())

    def add(self, iid, values, tags=()):
        self.tree.insert("", "end", iid=str(iid), values=values, tags=tags)

    def selected_id(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def tag(self, nom, foreground):
        self.tree.tag_configure(nom, foreground=foreground)
