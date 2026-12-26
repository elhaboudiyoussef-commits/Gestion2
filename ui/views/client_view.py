import customtkinter as ctk

from services import client_service
from ui.components.data_table import DataTable
from ui.components.dialogs import FormDialog
from ui.helpers import button, confirm, date_court, need_selection, run, title_label
from ui.labels import ORDER_STATUS_LABELS
from utils.money import format_dh

_FIELDS = [("name", "Nom", "entry"), ("phone", "Téléphone", "entry"),
           ("email", "E-mail", "entry"), ("address", "Adresse", "entry")]


class ClientView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        title_label(self, "Clients").pack(fill="x", pady=(0, 8))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 8))
        self.search = ctk.CTkEntry(bar, placeholder_text="Rechercher...", width=240)
        self.search.pack(side="left", padx=(0, 10))
        self.search.bind("<KeyRelease>", lambda e: self.refresh())
        button(bar, "Ajouter", self._ajouter).pack(side="left", padx=4)
        button(bar, "Modifier", self._modifier, "neutral").pack(side="left", padx=4)
        button(bar, "Historique", self._historique, "neutral").pack(side="left", padx=4)
        button(bar, "Supprimer", self._supprimer, "danger").pack(side="left", padx=4)
        self.table = DataTable(self, "Cli", [("name", "Nom", 220, "w"), ("phone", "Téléphone", 130, "w"),
                                             ("email", "E-mail", 200, "w"), ("address", "Adresse", 300, "w")],
                               on_double_click=lambda _: self._modifier())
        self.table.pack(fill="both", expand=True)

    def refresh(self):
        txt = self.search.get().strip()
        ok, rows = run(client_service.chercher if txt else client_service.lister, *([txt] if txt else []), parent=self)
        self.table.clear()
        for c in rows or []:
            self.table.add(c["id"], (c["name"], c["phone"], c["email"], c["address"]))

    def _ajouter(self):
        FormDialog(self, "Nouveau client", _FIELDS,
                   lambda v: (client_service.ajouter(v["name"], v["phone"], v["email"], v["address"]), self.refresh()))

    def _modifier(self):
        cid = need_selection(self.table, self)
        if cid is None:
            return
        FormDialog(self, "Modifier le client", _FIELDS,
                   lambda v: (client_service.modifier(cid, v["name"], v["phone"], v["email"], v["address"]),
                              self.refresh()),
                   initial=client_service.get(cid))

    def _supprimer(self):
        cid = need_selection(self.table, self)
        if cid is None or not confirm("Supprimer ce client ?", self):
            return
        run(client_service.supprimer, cid, parent=self)
        self.refresh()

    def _historique(self):
        cid = need_selection(self.table, self)
        if cid is None:
            return
        ok, rows = run(client_service.historique, cid, parent=self)
        if not ok:
            return
        win = ctk.CTkToplevel(self)
        win.title("Historique des commandes")
        win.geometry("640x380")
        win.transient(self.winfo_toplevel())
        t = DataTable(win, "CliHist", [("id", "N°", 60, "center"), ("date", "Date", 140, "w"),
                                       ("st", "Statut", 110, "w"), ("n", "Lignes", 70, "center"),
                                       ("tot", "Total TTC", 120, "e")])
        t.pack(fill="both", expand=True, padx=10, pady=10)
        for c in rows:
            t.add(c["id"], (c["id"], date_court(c["created_at"]), ORDER_STATUS_LABELS.get(c["status"], c["status"]),
                            c["nb_lignes"], format_dh(c["total"])))
