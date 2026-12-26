import customtkinter as ctk

from services import categorie_service, produit_service
from ui import theme
from ui.components.data_table import DataTable
from ui.components.dialogs import FormDialog
from ui.helpers import button, confirm, dh_input, need_selection, option_menu, run, title_label
from ui.labels import STOCK_LEVEL_FILTER
from utils.money import format_dh

_TOUTES = "Toutes catégories"


class ProduitView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        title_label(self, "Produits").pack(fill="x", pady=(0, 8))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 8))
        self.search = ctk.CTkEntry(bar, placeholder_text="Rechercher...", width=200)
        self.search.pack(side="left", padx=(0, 8))
        self.search.bind("<KeyRelease>", lambda e: self.refresh())
        self.cat_menu = option_menu(bar, [_TOUTES], lambda _: self.refresh(), 170)
        self.cat_menu.pack(side="left", padx=4)
        self.stock_menu = option_menu(bar, list(STOCK_LEVEL_FILTER), lambda _: self.refresh(), 110)
        self.stock_menu.pack(side="left", padx=4)
        button(bar, "Ajouter", self._ajouter).pack(side="left", padx=(12, 4))
        button(bar, "Modifier", self._modifier, "neutral").pack(side="left", padx=4)
        button(bar, "Supprimer", self._supprimer, "danger").pack(side="left", padx=4)
        self.table = DataTable(self, "Prod", [
            ("ref", "Réf.", 90, "w"), ("name", "Nom", 220, "w"), ("cat", "Catégorie", 130, "w"),
            ("pa", "Prix achat", 100, "e"), ("pv", "Prix vente", 100, "e"), ("tva", "TVA %", 60, "center"),
            ("stock", "Stock", 70, "center"), ("seuil", "Seuil", 60, "center")],
            on_double_click=lambda _: self._modifier())
        self.table.tag("bas", theme.WARN_FG)
        self.table.tag("rupture", theme.BAD_FG)
        self.table.pack(fill="both", expand=True)
        self._cats = {}

    def _load_cats(self):
        ok, cats = run(categorie_service.lister, parent=self)
        self._cats = {c["name"]: c["id"] for c in cats or []}
        current = self.cat_menu.get()
        self.cat_menu.configure(values=[_TOUTES] + list(self._cats))
        self.cat_menu.set(current if current in self._cats else _TOUTES)

    def refresh(self):
        self._load_cats()
        cat_id = self._cats.get(self.cat_menu.get())
        ok, rows = run(produit_service.chercher, self.search.get(), cat_id,
                       STOCK_LEVEL_FILTER[self.stock_menu.get()], parent=self)
        self.table.clear()
        for p in rows or []:
            tag = ("rupture",) if p["stock"] == 0 else ("bas",) if p["stock"] <= p["threshold"] else ()
            self.table.add(p["id"], (p["reference"], p["name"], p["category_name"] or "",
                                     format_dh(p["purchase_price"]), format_dh(p["sale_price"]),
                                     "%g" % p["vat_rate"], p["stock"], p["threshold"]), tag)

    def _fields(self, creation):
        f = [("reference", "Référence", "entry"), ("name", "Nom", "entry"),
             ("pa", "Prix d'achat (DH)", "entry"), ("pv", "Prix de vente (DH)", "entry"),
             ("tva", "TVA (%)", "entry")]
        if creation:
            f.append(("stock", "Stock initial", "entry"))
        f += [("seuil", "Seuil d'alerte", "entry"), ("cat", "Catégorie", "choice", list(self._cats))]
        return f

    def _ajouter(self):
        self._load_cats()
        FormDialog(self, "Nouveau produit", self._fields(True),
                   lambda v: (produit_service.ajouter(v["reference"], v["name"], v["pa"], v["pv"], v["tva"],
                                                      v["stock"], v["seuil"], self._cats.get(v["cat"])),
                              self.refresh()),
                   initial={"tva": "20", "stock": "0", "seuil": "0", "pa": "0", "pv": "0", "cat": "Autre"})

    def _modifier(self):
        pid = need_selection(self.table, self)
        if pid is None:
            return
        self._load_cats()
        p = produit_service.get(pid)
        FormDialog(self, "Modifier le produit", self._fields(False),
                   lambda v: (produit_service.modifier(pid, v["reference"], v["name"], v["pa"], v["pv"], v["tva"],
                                                       v["seuil"], self._cats.get(v["cat"])), self.refresh()),
                   initial={"reference": p["reference"], "name": p["name"], "pa": dh_input(p["purchase_price"]),
                            "pv": dh_input(p["sale_price"]), "tva": "%g" % p["vat_rate"],
                            "seuil": p["threshold"], "cat": p["category_name"]})

    def _supprimer(self):
        pid = need_selection(self.table, self)
        if pid is None or not confirm("Supprimer ce produit ?", self):
            return
        run(produit_service.supprimer, pid, parent=self)
        self.refresh()
