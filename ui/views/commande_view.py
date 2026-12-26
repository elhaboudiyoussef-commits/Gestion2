from tkinter import filedialog, messagebox

import customtkinter as ctk

from services import client_service, commande_service, facture_service, import_service, produit_service
from ui.components.data_table import DataTable
from ui.components.dialogs import FormDialog
from ui.helpers import button, confirm, date_court, need_selection, option_menu, run, title_label
from ui.labels import ORDER_STATUS_FILTER, ORDER_STATUS_LABELS
from utils import validation
from utils.money import format_dh


class CommandeView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        title_label(self, "Commandes").pack(fill="x", pady=(0, 8))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 8))
        self.search = ctk.CTkEntry(bar, placeholder_text="Client ou n°...", width=190)
        self.search.pack(side="left", padx=(0, 8))
        self.search.bind("<KeyRelease>", lambda e: self.refresh())
        self.st_menu = option_menu(bar, list(ORDER_STATUS_FILTER), lambda _: self.refresh(), 120)
        self.st_menu.pack(side="left", padx=4)
        button(bar, "Nouvelle commande", self._nouvelle, width=160).pack(side="left", padx=(12, 4))
        button(bar, "Ouvrir", self._ouvrir, "neutral").pack(side="left", padx=4)
        self.table = DataTable(self, "Cmd", [("id", "N°", 60, "center"), ("d", "Date", 140, "w"),
                                             ("c", "Client", 240, "w"), ("s", "Statut", 110, "w"),
                                             ("n", "Lignes", 70, "center"), ("t", "Total TTC", 120, "e")],
                               on_double_click=lambda _: self._ouvrir())
        self.table.pack(fill="both", expand=True)

    def refresh(self):
        ok, rows = run(commande_service.lister, ORDER_STATUS_FILTER[self.st_menu.get()], self.search.get(), parent=self)
        self.table.clear()
        for c in rows or []:
            self.table.add(c["id"], (c["id"], date_court(c["created_at"]), c["customer_name"],
                                     ORDER_STATUS_LABELS.get(c["status"], c["status"]), c["nb_lignes"],
                                     format_dh(c["total"])))

    def _nouvelle(self):
        ok, clients = run(client_service.lister, parent=self)
        if not ok:
            return
        choix = {"%s (#%d)" % (c["name"], c["id"]): c["id"] for c in clients}
        if not choix:
            messagebox.showinfo("Commandes", "Créez d'abord un client.", parent=self)
            return

        def submit(v):
            cid = commande_service.creer(choix[v["c"]])
            self.refresh()
            _CommandeDetailDialog(self, cid, self.refresh)

        FormDialog(self, "Nouvelle commande", [("c", "Client", "choice", list(choix))], submit, submit_text="Créer")

    def _ouvrir(self):
        cid = need_selection(self.table, self)
        if cid is not None:
            _CommandeDetailDialog(self, cid, self.refresh)


class _CommandeDetailDialog(ctk.CTkToplevel):
    """Fixed grid layout: header / add / table / line actions / totals / buttons."""

    def __init__(self, master, commande_id, on_change):
        super().__init__(master)
        self.cid, self.on_change = commande_id, on_change
        self.title("Commande #%d" % commande_id)
        self.geometry("820x600")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.header = ctk.CTkLabel(self, text="", anchor="w", font=("Segoe UI", 14, "bold"))
        self.header.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 4))

        self.add_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.add_frame.grid(row=1, column=0, sticky="ew", padx=16, pady=4)
        self.prod_map = {}
        self.p_menu = option_menu(self.add_frame, [""], width=330)
        self.p_menu.pack(side="left")
        self.q = ctk.CTkEntry(self.add_frame, width=70, placeholder_text="Qté")
        self.q.pack(side="left", padx=6)
        button(self.add_frame, "Ajouter", self._ajouter, width=90).pack(side="left", padx=4)
        button(self.add_frame, "Importer CSV", self._importer, "neutral", 120).pack(side="left", padx=4)

        self.table = DataTable(self, "CmdDet", [("r", "Réf.", 90, "w"), ("p", "Produit", 260, "w"),
                                                ("q", "Qté", 60, "center"), ("pu", "PU HT", 100, "e"),
                                                ("tva", "TVA %", 60, "center"), ("t", "Total HT", 110, "e")])
        self.table.grid(row=2, column=0, sticky="nsew", padx=16, pady=4)

        self.ligne_actions = ctk.CTkFrame(self, fg_color="transparent")
        self.ligne_actions.grid(row=3, column=0, sticky="ew", padx=16)
        button(self.ligne_actions, "Modifier la quantité", self._modifier_qte, "neutral", 160).pack(side="left", padx=(0, 6))
        button(self.ligne_actions, "Supprimer la ligne", self._supprimer_ligne, "danger", 150).pack(side="left")

        self.totaux_lbl = ctk.CTkLabel(self, text="", anchor="e", font=("Segoe UI", 13, "bold"))
        self.totaux_lbl.grid(row=4, column=0, sticky="ew", padx=16, pady=6)

        self.btns = ctk.CTkFrame(self, fg_color="transparent")
        self.btns.grid(row=5, column=0, sticky="ew", padx=16, pady=(0, 12))
        self.b_valider = button(self.btns, "Valider", self._valider)
        self.b_livrer = button(self.btns, "Livrer", self._livrer, "neutral")
        self.b_facture = button(self.btns, "Créer facture", self._facturer, "neutral", 130)
        self.b_annuler = button(self.btns, "Annuler la commande", self._annuler, "danger", 170)
        for b in (self.b_valider, self.b_livrer, self.b_facture, self.b_annuler):
            b.pack(side="left", padx=(0, 6))
        button(self.btns, "Fermer", self.destroy, "neutral", 90).pack(side="right")
        self.bind("<Escape>", lambda e: self.destroy())
        self.transient(master.winfo_toplevel())
        self._rafraichir()

    def _rafraichir(self):
        ok, cmd = run(commande_service.get, self.cid, parent=self)
        if not ok or not cmd:
            return
        ok, lignes = run(commande_service.lignes, self.cid, parent=self)
        ok, t = run(commande_service.totaux, self.cid, parent=self)
        st = cmd["status"]
        self.header.configure(text="Client : %s   |   Statut : %s   |   %s" % (
            cmd["customer_name"], ORDER_STATUS_LABELS.get(st, st), date_court(cmd["created_at"])))
        self.table.clear()
        for l in lignes or []:
            self.table.add(l["id"], (l["product_reference"], l["product_name"], l["quantity"],
                                     format_dh(l["unit_price"]), "%g" % l["vat_rate"], format_dh(l["line_total"])))
        if t:
            self.totaux_lbl.configure(text="HT %s   |   TVA %s   |   TTC %s" % (
                format_dh(t["total_ht"]), format_dh(t["total_tva"]), format_dh(t["total_ttc"])))
        pending = st == "pending"
        if pending:
            ok, prods = run(produit_service.lister, parent=self)
            self.prod_map = {"%s - %s (stock %d)" % (p["reference"], p["name"], p["stock"]): p["id"] for p in prods or []}
            self.p_menu.configure(values=list(self.prod_map) or [""])
            if self.prod_map and self.p_menu.get() not in self.prod_map:
                self.p_menu.set(next(iter(self.prod_map)))
            self.add_frame.grid()
            self.ligne_actions.grid()
        else:
            self.add_frame.grid_remove()
            self.ligne_actions.grid_remove()
        self.b_valider.configure(state="normal" if pending else "disabled")
        self.b_livrer.configure(state="normal" if st == "confirmed" else "disabled")
        self.b_facture.configure(state="normal" if st in ("confirmed", "delivered") else "disabled")
        self.b_annuler.configure(state="normal" if st in ("pending", "confirmed") else "disabled")

    def _after(self, ok):
        if ok:
            self.on_change()
            self._rafraichir()

    def _ajouter(self):
        try:
            q = validation.entier_positif(self.q.get(), "La quantité")
        except ValueError as e:
            messagebox.showwarning("Attention", str(e), parent=self)
            return
        pid = self.prod_map.get(self.p_menu.get())
        if pid is None:
            messagebox.showinfo("Commande", "Aucun produit disponible.", parent=self)
            return
        ok, _ = run(commande_service.ajouter_ligne, self.cid, pid, q, parent=self)
        if ok:
            self.q.delete(0, "end")
        self._after(ok)

    def _importer(self):
        path = filedialog.askopenfilename(parent=self, title="Importer des lignes (reference;quantite)",
                                          filetypes=[("CSV", "*.csv"), ("Tous", "*.*")])
        if path:
            ok, n = run(import_service.importer_lignes, self.cid, path, parent=self)
            if ok:
                messagebox.showinfo("Import", "%d ligne(s) ajoutée(s)." % n, parent=self)
            self._after(ok)

    def _modifier_qte(self):
        lid = need_selection(self.table, self)
        if lid is None:
            return

        def submit(v):
            commande_service.modifier_qte(lid, validation.entier_positif(v["q"], "La quantité"))
            self._after(True)

        FormDialog(self, "Modifier la quantité", [("q", "Nouvelle quantité", "entry")], submit)

    def _supprimer_ligne(self):
        lid = need_selection(self.table, self)
        if lid is not None:
            ok, _ = run(commande_service.supprimer_ligne, lid, parent=self)
            self._after(ok)

    def _valider(self):
        if confirm("Valider la commande ? Le stock sera déduit.", self):
            ok, _ = run(commande_service.valider, self.cid, parent=self)
            self._after(ok)

    def _livrer(self):
        ok, _ = run(commande_service.livrer, self.cid, parent=self)
        self._after(ok)

    def _annuler(self):
        if confirm("Annuler cette commande ?", self):
            ok, _ = run(commande_service.annuler, self.cid, parent=self)
            self._after(ok)

    def _facturer(self):
        def submit(v):
            facture_service.creer(self.cid, v["remise"])
            messagebox.showinfo("Facture", "Facture créée (voir l'onglet Factures).", parent=self)
            self._after(True)

        FormDialog(self, "Créer la facture", [("remise", "Remise (DH)", "entry")], submit,
                   initial={"remise": "0"}, submit_text="Créer")
