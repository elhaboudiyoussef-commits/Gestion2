import customtkinter as ctk

from services import fournisseur_service
from ui.components.data_table import DataTable
from ui.components.dialogs import FormDialog
from ui.helpers import button, confirm, need_selection, run, title_label

_FIELDS = [("name", "Nom", "entry"), ("phone", "Téléphone", "entry"), ("address", "Adresse", "entry")]


class FournisseurView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        title_label(self, "Fournisseurs").pack(fill="x", pady=(0, 8))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 8))
        self.search = ctk.CTkEntry(bar, placeholder_text="Rechercher...", width=240)
        self.search.pack(side="left", padx=(0, 10))
        self.search.bind("<KeyRelease>", lambda e: self.refresh())
        button(bar, "Ajouter", self._ajouter).pack(side="left", padx=4)
        button(bar, "Modifier", self._modifier, "neutral").pack(side="left", padx=4)
        button(bar, "Supprimer", self._supprimer, "danger").pack(side="left", padx=4)
        self.table = DataTable(self, "Fou", [("name", "Nom", 260, "w"), ("phone", "Téléphone", 140, "w"),
                                             ("address", "Adresse", 380, "w")],
                               on_double_click=lambda _: self._modifier())
        self.table.pack(fill="both", expand=True)

    def refresh(self):
        txt = self.search.get().strip()
        ok, rows = run(fournisseur_service.chercher if txt else fournisseur_service.lister,
                       *([txt] if txt else []), parent=self)
        self.table.clear()
        for f in rows or []:
            self.table.add(f["id"], (f["name"], f["phone"], f["address"]))

    def _ajouter(self):
        FormDialog(self, "Nouveau fournisseur", _FIELDS,
                   lambda v: (fournisseur_service.ajouter(v["name"], v["phone"], v["address"]), self.refresh()))

    def _modifier(self):
        fid = need_selection(self.table, self)
        if fid is None:
            return
        FormDialog(self, "Modifier le fournisseur", _FIELDS,
                   lambda v: (fournisseur_service.modifier(fid, v["name"], v["phone"], v["address"]), self.refresh()),
                   initial=fournisseur_service.get(fid))

    def _supprimer(self):
        fid = need_selection(self.table, self)
        if fid is None or not confirm("Supprimer ce fournisseur ?", self):
            return
        run(fournisseur_service.supprimer, fid, parent=self)
        self.refresh()
