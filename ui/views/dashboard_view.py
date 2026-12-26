import threading

import customtkinter as ctk

from services import ai_service, dashboard_service
from ui import theme
from ui.helpers import button, log, run, title_label
from utils.money import format_dh


class DashboardView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        title_label(self, "Tableau de bord").pack(fill="x", pady=(0, 8))
        self.cards = ctk.CTkFrame(self, fg_color="transparent")
        self.cards.pack(fill="x")
        self.values = {}
        items = [("ca", "Chiffre d'affaires HT"), ("marge", "Marge"), ("ttc", "Total TTC du mois"),
                 ("enc", "Encaissé"), ("reste", "Reste à encaisser"), ("alerte", "Produits en alerte")]
        for i, (key, label) in enumerate(items):
            card = ctk.CTkFrame(self.cards, corner_radius=10, fg_color="#f3f4f6")
            card.grid(row=i // 3, column=i % 3, padx=6, pady=6, sticky="nsew")
            self.cards.grid_columnconfigure(i % 3, weight=1)
            ctk.CTkLabel(card, text=label, font=theme.FONT, text_color="#4b5563").pack(anchor="w", padx=14, pady=(10, 0))
            self.values[key] = ctk.CTkLabel(card, text="-", font=("Segoe UI", 20, "bold"))
            self.values[key].pack(anchor="w", padx=14, pady=(0, 10))
        self.chart_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.chart_frame.pack(fill="both", expand=True, pady=6)
        self.ai_btn = button(self, "Analyse IA", self._analyser, width=130)
        self.ai_btn.pack(anchor="w")
        self.ai_box = ctk.CTkTextbox(self, height=110, wrap="word")
        self.ai_box.pack(fill="x", pady=(6, 0))
        self.ai_box.configure(state="disabled")
        self._canvas = None

    def refresh(self):
        ok, r = run(dashboard_service.resume_mois, parent=self)
        if not ok:
            return
        self.values["ca"].configure(text=format_dh(r["chiffre_affaires_ht_cents"]))
        self.values["marge"].configure(text=format_dh(r["marge_cents"]))
        self.values["ttc"].configure(text=format_dh(r["total_ttc_mois_cents"]))
        self.values["enc"].configure(text=format_dh(r["encaisse_ttc_cents"]))
        self.values["reste"].configure(text=format_dh(r["reste_a_encaisser_cents"]))
        self.values["alerte"].configure(text=str(r["produits_en_alerte"]))
        self._chart(r["ventes_par_jour"])

    def _chart(self, data):
        for w in self.chart_frame.winfo_children():
            w.destroy()
        try:
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            from matplotlib.figure import Figure
        except ImportError:
            ctk.CTkLabel(self.chart_frame, text="(matplotlib non installé : graphique indisponible)").pack()
            return
        fig = Figure(figsize=(6, 2.6), dpi=100)
        ax = fig.add_subplot(111)
        if data:
            ax.bar([d["jour"][8:] for d in data], [d["ht_cents"] / 100 for d in data], color=theme.PRIMARY)
        ax.set_title("Ventes HT par jour (DH)", fontsize=10)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def _show_ai(self, text):
        self.ai_box.configure(state="normal")
        self.ai_box.delete("1.0", "end")
        self.ai_box.insert("1.0", text)
        self.ai_box.configure(state="disabled")

    def _analyser(self):
        self.ai_btn.configure(state="disabled", text="Analyse...")
        box = {}

        def work():
            try:
                box["ok"] = ai_service.analyser()
            except ValueError as e:
                box["err"] = str(e)
            except Exception:
                log.exception("AI analysis failed")
                box["err"] = "Erreur inattendue (voir les logs)."

        threading.Thread(target=work, daemon=True).start()
        self._poll(box)

    def _poll(self, box):
        if not box:
            self.after(200, lambda: self._poll(box))
            return
        self._show_ai(box.get("ok") or box.get("err"))
        self.ai_btn.configure(state="normal", text="Analyse IA")
