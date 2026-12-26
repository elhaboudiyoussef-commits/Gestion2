from tkinter import filedialog, messagebox

import customtkinter as ctk

from services import auth_service, import_service, produit_service, stock_service
from ui import theme
from ui.components.data_table import DataTable
from ui.components.dialogs import FormDialog
from ui.helpers import button, date_court, option_menu, run, title_label
from ui.labels import STOCK_TYPE_FILTER, STOCK_TYPE_LABELS


class StockView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        title_label(self, "Stock").pack(fill="x", pady=(0, 8))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 8))
        self.mode = ctk.CTkSegmentedButton(bar, values=["Mouvements", "Alertes"], command=lambda _: self.refresh())
        self.mode.set("Mouvements")
        self.mode.pack(side="left", padx=(0, 10))
        self.search = ctk.CTkEntry(bar, placeholder_text="Rechercher...", width=180)
        self.search.pack(side="left", padx=4)
        self.search.bind("<KeyRelease>", lambda e: self.refresh())
        self.type_menu = option_menu(bar, list(STOCK_TYPE_FILTER), lambda _: self.refresh(), 100)
        self.type_menu.pack(side="left", padx=4)
        if auth_service.est_admin():
            button(bar, "Entrée", lambda: self._mouvement("in"), width=90).pack(side="left", padx=(12, 4))
            button(bar, "Sortie", lambda: self._mouvement("out"), "neutral", 90).pack(side="left", padx=4)
            button(bar, "Importer CSV", self._importer, "neutral", 120).pack(side="left", padx=4)
        self.mv = DataTable(self, "Mv", [("d", "Date", 130, "w"), ("p", "Produit", 220, "w"), ("r", "Réf.", 90, "w"),
                                         ("t", "Type", 80, "center"), ("q", "Qté", 60, "center"),
                                         ("m", "Motif", 220, "w"), ("u", "Utilisateur", 110, "w")])
        self.mv.tag("in", theme.OK_FG)
        self.mv.tag("out", theme.BAD_FG)
        self.al = DataTable(self, "Al", [("r", "Réf.", 100, "w"), ("p", "Produit", 300, "w"),
                                         ("s", "Stock", 80, "center"), ("t", "Seuil", 80, "center")])
        self.al.tag("rupture", theme.BAD_FG)
        self.al.tag("bas", theme.WARN_FG)

    def refresh(self):
        alertes = self.mode.get() == "Alertes"
        self.mv.pack_forget()
        self.al.pack_forget()
        self.search.configure(state="disabled" if alertes else "normal")
        self.type_menu.configure(state="disabled" if alertes else "normal")
        if alertes:
            ok, rows = run(stock_service.alertes, parent=self)
            self.al.clear()
            for p in rows or []:
                self.al.add(p["id"], (p["reference"], p["name"], p["stock"], p["threshold"]),
                            ("rupture",) if p["stock"] == 0 else ("bas",))
            self.al.pack(fill="both", expand=True)
        else:
            ok, rows = run(stock_service.mouvements, None, STOCK_TYPE_FILTER[self.type_menu.get()],
                           self.search.get(), parent=self)
            self.mv.clear()
            for m in rows or []:
                self.mv.add(m["id"], (date_court(m["created_at"]), m["product_name"], m["product_reference"],
                                      STOCK_TYPE_LABELS[m["type"]], m["quantity"], m["reason"], m["username"] or ""),
                            (m["type"],))
            self.mv.pack(fill="both", expand=True)

    def _mouvement(self, type_):
        ok, prods = run(produit_service.lister, parent=self)
        if not ok:
            return
        choix = {"%s - %s (stock %d)" % (p["reference"], p["name"], p["stock"]): p["id"] for p in prods}
        if not choix:
            messagebox.showinfo("Stock", "Aucun produit. Créez d'abord un produit.", parent=self)
            return
        fn = stock_service.entree if type_ == "in" else stock_service.sortie

        def submit(v):
            from utils import validation
            fn(choix[v["p"]], validation.entier_positif(v["q"], "La quantité"), v["m"])
            self.refresh()

        FormDialog(self, "Entrée de stock" if type_ == "in" else "Sortie de stock",
                   [("p", "Produit", "choice", list(choix)), ("q", "Quantité", "entry"), ("m", "Motif", "entry")],
                   submit, initial={"q": "1"})

    def _importer(self):
        path = filedialog.askopenfilename(parent=self, title="Importer un CSV (reference;quantite)",
                                          filetypes=[("CSV", "*.csv"), ("Tous", "*.*")])
        if not path:
            return
        ok, r = run(import_service.importer_stock, path, parent=self)
        if not ok:
            return
        msg = "%d ligne(s) importée(s)." % r["importes"]
        if r["erreurs"]:
            msg += "\n\nErreurs :\n" + "\n".join("Ligne %d : %s" % e for e in r["erreurs"][:15])
        messagebox.showinfo("Import terminé", msg, parent=self)
        self.refresh()
