import customtkinter as ctk

from services import auth_service
from ui import theme
from ui.helpers import button, log


class LoginView(ctk.CTkFrame):
    """Login form, or first-run admin creation when no admin exists."""

    def __init__(self, master, on_success):
        super().__init__(master, fg_color="transparent")
        self.on_success = on_success
        self.first_run = auth_service.besoin_admin()
        box = ctk.CTkFrame(self, corner_radius=12)
        box.place(relx=0.5, rely=0.45, anchor="center")
        ctk.CTkLabel(box, text="Gestion Commerciale", font=theme.FONT_TITLE).pack(padx=40, pady=(28, 4))
        ctk.CTkLabel(box, text="Créer le compte administrateur" if self.first_run else "Connexion",
                     font=theme.FONT, text_color="#4b5563").pack(pady=(0, 10))
        self.user = ctk.CTkEntry(box, width=260, placeholder_text="Nom d'utilisateur")
        self.user.pack(pady=5)
        self.pwd = ctk.CTkEntry(box, width=260, placeholder_text="Mot de passe", show="*")
        self.pwd.pack(pady=5)
        self.pwd2 = None
        if self.first_run:
            self.pwd2 = ctk.CTkEntry(box, width=260, placeholder_text="Confirmer le mot de passe", show="*")
            self.pwd2.pack(pady=5)
        self.error = ctk.CTkLabel(box, text="", text_color=theme.BAD_FG, wraplength=260)
        self.error.pack(pady=(4, 0))
        self.btn = button(box, "Créer et se connecter" if self.first_run else "Se connecter", self._submit, width=260)
        self.btn.pack(pady=(8, 28), padx=40)
        for w in (self.user, self.pwd, self.pwd2):
            if w is not None:
                w.bind("<Return>", lambda e: self._submit())
        self.after(150, self.user.focus_set)

    def _submit(self):
        self.btn.configure(state="disabled")
        try:
            if self.first_run:
                if self.pwd.get() != self.pwd2.get():
                    raise ValueError("Les mots de passe ne correspondent pas.")
                auth_service.creer_admin(self.user.get(), self.pwd.get())
            auth_service.login(self.user.get(), self.pwd.get())
        except ValueError as e:
            self.error.configure(text=str(e))
            self.btn.configure(state="normal")
            return
        except Exception:
            log.exception("Login failed")
            self.error.configure(text="Erreur inattendue (voir les logs).")
            self.btn.configure(state="normal")
            return
        self.on_success()
