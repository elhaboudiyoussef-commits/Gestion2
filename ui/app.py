"""Main window: login, sidebar, views."""
import customtkinter as ctk

from services import auth_service
from ui import theme
from ui.helpers import button
from ui.labels import ROLE_LABELS
from ui.views.achat_view import AchatView
from ui.views.categorie_view import CategorieView
from ui.views.client_view import ClientView
from ui.views.commande_view import CommandeView
from ui.views.dashboard_view import DashboardView
from ui.views.facture_view import FactureView
from ui.views.fournisseur_view import FournisseurView
from ui.views.login_view import LoginView
from ui.views.parametre_view import ParametreView
from ui.views.produit_view import ProduitView
from ui.views.stock_view import StockView
from utils.window import centrer
# (key, label, view class, admin only)
NAV = [("dashboard", "Tableau de bord", DashboardView, False),
       ("commandes", "Commandes", CommandeView, False),
       ("factures", "Factures", FactureView, False),
       ("produits", "Produits", ProduitView, False),
       ("categories", "Catégories", CategorieView, False),
       ("stock", "Stock", StockView, False),
       ("clients", "Clients", ClientView, False),
       ("fournisseurs", "Fournisseurs", FournisseurView, False),
       ("achats", "Achats", AchatView, True),
       ("parametres", "Paramètres", ParametreView, True)]


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        self.title("Gestion Commerciale")
        centrer(self, 1200, 720)
        self.minsize(900, 500)
        self.after(50, lambda: self.state("zoomed"))
        self._root_frame = None
        self.show_login()

    def _reset(self):
        if self._root_frame is not None:
            self._root_frame.destroy()
        self._root_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._root_frame.pack(fill="both", expand=True)
        return self._root_frame

    def show_login(self):
        auth_service.logout()
        LoginView(self._reset(), self.show_main).pack(fill="both", expand=True)

    def show_main(self):
        root = self._reset()
        user = auth_service.current_user()
        admin = auth_service.est_admin()
        side = ctk.CTkFrame(root, width=210, corner_radius=0, fg_color=theme.SIDEBAR_BG)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ctk.CTkLabel(side, text="Gestion\nCommerciale", font=("Segoe UI", 18, "bold"),
                     text_color=theme.SIDEBAR_FG).pack(pady=(20, 14))
        self.content = ctk.CTkFrame(root, fg_color="transparent")
        self.content.pack(side="left", fill="both", expand=True, padx=16, pady=16)
        self._views, self._buttons, self._current = {}, {}, None
        for key, label, cls, admin_only in NAV:
            if admin_only and not admin:
                continue
            b = ctk.CTkButton(side, text=label, anchor="w", height=36, corner_radius=6, fg_color="transparent",
                              hover_color=theme.SIDEBAR_ACTIVE, text_color=theme.SIDEBAR_FG, font=theme.FONT,
                              command=lambda k=key, c=cls: self.show_view(k, c))
            b.pack(fill="x", padx=10, pady=2)
            self._buttons[key] = b
        ctk.CTkLabel(side, text="%s\n%s" % (user["username"], ROLE_LABELS.get(user["role"], user["role"])),
                     text_color=theme.SIDEBAR_FG, font=theme.FONT).pack(side="bottom", pady=(0, 14))
        button(side, "Déconnexion", self.show_login, "neutral", 170).pack(side="bottom", pady=6)
        self.show_view("dashboard", DashboardView)

    def show_view(self, key, cls):
        if self._current:
            self._views[self._current].pack_forget()
            self._buttons[self._current].configure(fg_color="transparent")
        if key not in self._views:
            self._views[key] = cls(self.content, self)
        self._current = key
        self._buttons[key].configure(fg_color=theme.SIDEBAR_ACTIVE)
        self._views[key].pack(fill="both", expand=True)
        self._views[key].refresh()
