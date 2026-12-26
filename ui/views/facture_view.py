from tkinter import filedialog, messagebox

import customtkinter as ctk

from services import facture_service, pdf_service
from ui import theme
from ui.components.data_table import DataTable
from ui.components.dialogs import FormDialog
from ui.helpers import button, date_court, dh_input, need_selection, option_menu, run, title_label
from ui.labels import (INVOICE_STATUS_FILTER, INVOICE_STATUS_LABELS, PAYMENT_METHOD_FILTER,
                       PAYMENT_METHOD_LABELS)
from utils.money import format_dh


class FactureView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        title_label(self, "Factures").pack(fill="x", pady=(0, 8))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 8))
        self.search = ctk.CTkEntry(bar, placeholder_text="N° ou client...", width=180)
        self.search.pack(side="left", padx=(0, 8))
        self.search.bind("<KeyRelease>", lambda e: self.refresh())
        self.st_menu = option_menu(bar, list(INVOICE_STATUS_FILTER), lambda _: self.refresh(), 110)
        self.st_menu.pack(side="left", padx=4)
        self.mode_menu = option_menu(bar, list(PAYMENT_METHOD_FILTER), lambda _: self.refresh(), 110)
        self.mode_menu.pack(side="left", padx=4)
        button(bar, "Détail", self._detail, "neutral", 90).pack(side="left", padx=(12, 4))
        button(bar, "Payer", self._payer, width=90).pack(side="left", padx=4)
        button(bar, "Exporter PDF", self._pdf, "neutral", 120).pack(side="left", padx=4)
        self.table = DataTable(self, "Fac", [("n", "N°", 120, "w"), ("d", "Date", 130, "w"), ("c", "Client", 200, "w"),
                                             ("t", "Total TTC", 110, "e"), ("p", "Payé", 110, "e"),
                                             ("r", "Reste", 110, "e"), ("s", "Statut", 90, "w")],
                               on_double_click=lambda _: self._detail())
        self.table.tag("impaye", theme.BAD_FG)
        self.table.tag("partiel", theme.WARN_FG)
        self.table.tag("paye", theme.OK_FG)
        self.table.pack(fill="both", expand=True)

    def refresh(self):
        ok, rows = run(facture_service.lister, INVOICE_STATUS_FILTER[self.st_menu.get()],
                       PAYMENT_METHOD_FILTER[self.mode_menu.get()], self.search.get(), parent=self)
        self.table.clear()
        for f in rows or []:
            self.table.add(f["id"], (f["invoice_number"], date_court(f["created_at"]), f["customer_name"],
                                     format_dh(f["total"]), format_dh(f["total_paye"]), format_dh(f["reste"]),
                                     INVOICE_STATUS_LABELS[f["statut"]]), (f["statut"],))

    def _payer(self):
        fid = need_selection(self.table, self)
        if fid is None:
            return
        ok, reste = run(facture_service.reste_a_payer, fid, parent=self)
        if not ok:
            return
        if reste <= 0:
            messagebox.showinfo("Paiement", "Cette facture est déjà payée.", parent=self)
            return

        def submit(v):
            facture_service.payer(fid, v["m"], next(c for c, l in PAYMENT_METHOD_LABELS.items() if l == v["mode"]))
            self.refresh()

        FormDialog(self, "Paiement (reste : %s)" % format_dh(reste),
                   [("m", "Montant (DH)", "entry"), ("mode", "Mode", "choice", list(PAYMENT_METHOD_LABELS.values()))],
                   submit, initial={"m": dh_input(reste)}, submit_text="Payer")

    def _pdf(self):
        fid = need_selection(self.table, self)
        if fid is None:
            return
        num = facture_service.detail(fid)["invoice_number"]
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".pdf", initialfile=num + ".pdf",
                                            filetypes=[("PDF", "*.pdf")])
        if path:
            ok, _ = run(pdf_service.generer_facture, fid, path, parent=self)
            if ok:
                messagebox.showinfo("PDF", "Facture exportée.", parent=self)

    def _detail(self):
        fid = need_selection(self.table, self)
        if fid is None:
            return
        ok, d = run(facture_service.detail, fid, parent=self)
        ok2, lignes = run(facture_service.lignes_detail, fid, parent=self)
        ok3, pays = run(facture_service.paiements, fid, parent=self)
        if not (ok and ok2 and ok3):
            return
        win = ctk.CTkToplevel(self)
        win.title("Facture %s" % d["invoice_number"])
        win.geometry("760x560")
        win.transient(self.winfo_toplevel())
        ctk.CTkLabel(win, text="%s  |  %s  |  %s" % (d["invoice_number"], d["customer_name"],
                                                     INVOICE_STATUS_LABELS[d["statut"]]),
                     font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=16, pady=(12, 4))
        t = DataTable(win, "FacDet", [("r", "Réf.", 80, "w"), ("p", "Produit", 220, "w"), ("q", "Qté", 50, "center"),
                                      ("pu", "PU HT", 90, "e"), ("rm", "Remise", 80, "e"), ("tv", "TVA %", 55, "center"),
                                      ("t", "Total TTC", 100, "e")])
        t.pack(fill="both", expand=True, padx=16, pady=4)
        for l in lignes:
            t.add(l["id"], (l["product_reference"], l["product_name"], l["quantity"], format_dh(l["unit_price"]),
                            format_dh(l["remise_ligne"]), "%g" % l["vat_rate"], format_dh(l["total_ttc"])))
        ctk.CTkLabel(win, font=("Segoe UI", 13, "bold"), text="HT %s | TVA %s | TTC %s | Payé %s | Reste %s" % (
            format_dh(d["total_ht"]), format_dh(d["total_tva"]), format_dh(d["total_ttc"]),
            format_dh(d["total_paye"]), format_dh(d["reste"]))).pack(anchor="e", padx=16, pady=4)
        ctk.CTkLabel(win, text="Paiements", anchor="w").pack(fill="x", padx=16)
        pt = DataTable(win, "FacPay", [("d", "Date", 140, "w"), ("m", "Montant", 110, "e"),
                                       ("mode", "Mode", 110, "w"), ("u", "Utilisateur", 120, "w")])
        pt.pack(fill="x", padx=16, pady=(0, 12))
        for p in pays:
            pt.add(p["id"], (date_court(p["created_at"]), format_dh(p["amount"]),
                             PAYMENT_METHOD_LABELS.get(p["method"], p["method"]), p["username"] or ""))
