import customtkinter as ctk

from services import achat_service, fournisseur_service, produit_service
from ui.components.data_table import DataTable
from ui.helpers import button, date_court, need_selection, option_menu, run, title_label
from utils import validation
from utils.money import format_dh, to_centimes


class AchatView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        title_label(self, "Achats").pack(fill="x", pady=(0, 8))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", pady=(0, 8))
        button(bar, "Nouvel achat", self._nouveau, width=130).pack(side="left", padx=(0, 6))
        button(bar, "Détail", self._detail, "neutral").pack(side="left", padx=6)
        self.table = DataTable(self, "Ach", [("id", "N°", 60, "center"), ("d", "Date", 140, "w"),
                                             ("f", "Fournisseur", 240, "w"), ("n", "Lignes", 70, "center"),
                                             ("t", "Total", 120, "e"), ("u", "Utilisateur", 120, "w")],
                               on_double_click=lambda _: self._detail())
        self.table.pack(fill="both", expand=True)

    def refresh(self):
        ok, rows = run(achat_service.lister, parent=self)
        self.table.clear()
        for a in rows or []:
            self.table.add(a["id"], (a["id"], date_court(a["created_at"]), a["supplier_name"], a["nb_lignes"],
                                     format_dh(a["total"]), a["username"] or ""))

    def _nouveau(self):
        _AchatDialog(self, self.refresh)

    def _detail(self):
        aid = need_selection(self.table, self)
        if aid is None:
            return
        ok, rows = run(achat_service.lignes, aid, parent=self)
        if not ok:
            return
        win = ctk.CTkToplevel(self)
        win.title("Achat #%d" % aid)
        win.geometry("620x340")
        win.transient(self.winfo_toplevel())
        t = DataTable(win, "AchDet", [("r", "Réf.", 90, "w"), ("p", "Produit", 240, "w"), ("q", "Qté", 60, "center"),
                                      ("pu", "Prix unit.", 110, "e"), ("t", "Total", 110, "e")])
        t.pack(fill="both", expand=True, padx=10, pady=10)
        for l in rows:
            t.add(l["id"], (l["product_reference"], l["product_name"], l["quantity"],
                            format_dh(l["unit_price"]), format_dh(l["line_total"])))


class _AchatDialog(ctk.CTkToplevel):
    def __init__(self, master, on_done):
        super().__init__(master)
        self.title("Nouvel achat")
        self.geometry("720x560")
        self.on_done = on_done
        self.lines = []  # (pid, label, qty, cents)
        ok1, fours = run(fournisseur_service.lister, parent=self)
        ok2, prods = run(produit_service.lister, parent=self)
        self.fours = {f["name"]: f["id"] for f in fours or []}
        self.prods = {"%s - %s" % (p["reference"], p["name"]): p["id"] for p in prods or []}
        ctk.CTkLabel(self, text="Fournisseur").pack(anchor="w", padx=16, pady=(12, 0))
        self.f_menu = option_menu(self, self.fours, width=300)
        self.f_menu.pack(anchor="w", padx=16)
        add = ctk.CTkFrame(self, fg_color="transparent")
        add.pack(fill="x", padx=16, pady=10)
        self.p_menu = option_menu(add, self.prods, width=240)
        self.p_menu.pack(side="left")
        self.q = ctk.CTkEntry(add, width=70, placeholder_text="Qté")
        self.q.pack(side="left", padx=6)
        self.pu = ctk.CTkEntry(add, width=100, placeholder_text="Prix DH")
        self.pu.pack(side="left", padx=6)
        button(add, "Ajouter", self._add_line, width=90).pack(side="left", padx=6)
        self.table = DataTable(self, "AchNew", [("p", "Produit", 300, "w"), ("q", "Qté", 70, "center"),
                                                ("pu", "Prix unit.", 110, "e"), ("t", "Total", 110, "e")])
        self.table.pack(fill="both", expand=True, padx=16)
        self.total_lbl = ctk.CTkLabel(self, text="Total : 0,00 DH", anchor="e")
        self.total_lbl.pack(fill="x", padx=16, pady=4)
        self.error = ctk.CTkLabel(self, text="", text_color="#c0392b", wraplength=660, justify="left")
        self.error.pack(fill="x", padx=16)
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=10)
        self.save_btn = button(row, "Enregistrer l'achat", self._save, width=160)
        self.save_btn.pack(side="right")
        button(row, "Retirer la ligne", self._remove, "neutral", 130).pack(side="right", padx=8)
        button(row, "Annuler", self.destroy, "neutral", 90).pack(side="right")
        self.bind("<Escape>", lambda e: self.destroy())
        self.transient(master.winfo_toplevel())
        self.after(120, self._grab)

    def _grab(self):
        try:
            self.grab_set()
        except Exception:
            pass

    def _redraw(self):
        self.table.clear()
        for i, (pid, label, q, c) in enumerate(self.lines):
            self.table.add(i, (label, q, format_dh(c), format_dh(q * c)))
        self.total_lbl.configure(text="Total : " + format_dh(sum(q * c for _, _, q, c in self.lines)))

    def _add_line(self):
        try:
            if not self.prods:
                raise ValueError("Aucun produit disponible.")
            q = validation.entier_positif(self.q.get(), "La quantité")
            c = to_centimes(self.pu.get())
            if c < 0:
                raise ValueError("Le prix ne peut pas être négatif.")
        except ValueError as e:
            self.error.configure(text=str(e))
            return
        label = self.p_menu.get()
        self.lines.append((self.prods[label], label, q, c))
        self.error.configure(text="")
        self.q.delete(0, "end")
        self.pu.delete(0, "end")
        self._redraw()

    def _remove(self):
        i = self.table.selected_id()
        if i is not None:
            del self.lines[i]
            self._redraw()

    def _save(self):
        self.save_btn.configure(state="disabled")
        payload = [{"produit_id": pid, "quantite": q, "prix_unitaire_cents": c} for pid, _, q, c in self.lines]
        ok, _ = run(achat_service.recevoir_achat, self.fours.get(self.f_menu.get()), payload, parent=self)
        if ok:
            self.on_done()
            self.destroy()
        else:
            self.save_btn.configure(state="normal")
