import customtkinter as ctk

from services import categorie_service
from ui.components.data_table import DataTable
from ui.components.dialogs import FormDialog
from ui.helpers import button, confirm, need_selection, run, title_label

_FIELDS = [("name", "Nom", "entry"), ("description", "Description", "entry")]


class CategorieView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        title_label(self, "Catégories").pack(fill="x", pady=(0, 8))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 8))
        button(bar, "Ajouter", self._ajouter).pack(side="left", padx=(0, 6))
        button(bar, "Modifier", self._modifier, "neutral").pack(side="left", padx=6)
        button(bar, "Supprimer", self._supprimer, "danger").pack(side="left", padx=6)
        self.table = DataTable(self, "Cat", [("name", "Nom", 220, "w"), ("description", "Description", 400, "w"),
                                             ("nb", "Produits", 90, "center")],
                               on_double_click=lambda _: self._modifier())
        self.table.pack(fill="both", expand=True)

    def refresh(self):
        ok, rows = run(categorie_service.lister, parent=self)
        self.table.clear()
        for c in rows or []:
            ok2, n = run(categorie_service.compter_produits, c["id"], parent=self)
            self.table.add(c["id"], (c["name"], c["description"], n if ok2 else ""))

    def _ajouter(self):
        FormDialog(self, "Nouvelle catégorie", _FIELDS,
                   lambda v: (categorie_service.ajouter(v["name"], v["description"]), self.refresh()))

    def _modifier(self):
        cid = need_selection(self.table, self)
        if cid is None:
            return
        cat = next(c for c in categorie_service.lister() if c["id"] == cid)
        FormDialog(self, "Modifier la catégorie", _FIELDS,
                   lambda v: (categorie_service.modifier(cid, v["name"], v["description"]), self.refresh()),
                   initial=cat)

    def _supprimer(self):
        cid = need_selection(self.table, self)
        if cid is None or not confirm("Supprimer cette catégorie ?\nSes produits iront dans « Autre ».", self):
            return
        run(categorie_service.supprimer, cid, parent=self)
        self.refresh()
