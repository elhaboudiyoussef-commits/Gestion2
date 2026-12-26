from tkinter import filedialog, messagebox

import customtkinter as ctk

from services import ai_service, auth_service, backup_service, parametre_service
from ui.components.data_table import DataTable
from ui.components.dialogs import FormDialog
from ui.helpers import button, confirm, need_selection, run, title_label
from ui.labels import ROLE_LABELS


class ParametreView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        title_label(self, "Paramètres").pack(fill="x", pady=(0, 8))
        tabs = ctk.CTkTabview(self)
        tabs.pack(fill="both", expand=True)
        self._build_societe(tabs.add("Société"))
        self._build_backup(tabs.add("Sauvegarde"))
        self._build_users(tabs.add("Utilisateurs"))
        self._build_ia(tabs.add("Analyse IA"))

    # --- Société
    def _build_societe(self, tab):
        self.fields = {}
        for key, label in (("nom", "Nom de la société"), ("adresse", "Adresse"), ("telephone", "Téléphone"),
                           ("ice", "ICE"), ("if_", "IF")):
            ctk.CTkLabel(tab, text=label, anchor="w").pack(fill="x", padx=10, pady=(8, 0))
            e = ctk.CTkEntry(tab, width=420)
            e.pack(anchor="w", padx=10)
            self.fields[key] = e
        button(tab, "Enregistrer", self._save_societe).pack(anchor="w", padx=10, pady=14)

    def _save_societe(self):
        ok, _ = run(parametre_service.save_societe, *[self.fields[k].get() for k in
                                                       ("nom", "adresse", "telephone", "ice", "if_")], parent=self)
        if ok:
            messagebox.showinfo("Société", "Informations enregistrées.", parent=self)

    # --- Sauvegarde
    def _build_backup(self, tab):
        ctk.CTkLabel(tab, anchor="w", justify="left", text=(
            "Une sauvegarde automatique est faite chaque jour (7 jours conservés).\n"
            "La restauration remplace toutes les données actuelles.")).pack(fill="x", padx=10, pady=10)
        button(tab, "Sauvegarder...", self._sauvegarder, width=160).pack(anchor="w", padx=10, pady=4)
        button(tab, "Restaurer...", self._restaurer, "danger", 160).pack(anchor="w", padx=10, pady=4)

    def _sauvegarder(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".db", initialfile="sauvegarde.db",
                                            filetypes=[("Base de données", "*.db")])
        if path:
            ok, _ = run(backup_service.sauvegarder, path, parent=self)
            if ok:
                messagebox.showinfo("Sauvegarde", "Sauvegarde créée.", parent=self)

    def _restaurer(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("Base de données", "*.db"), ("Tous", "*.*")])
        if not path or not confirm("Remplacer toutes les données actuelles par cette sauvegarde ?", self):
            return
        ok, _ = run(backup_service.restaurer, path, parent=self)
        if not ok:
            return
        messagebox.showinfo("Restauration", "Restauration terminée.", parent=self)
        if auth_service.current_user() is None:
            self.app.show_login()
        else:
            self.refresh()

    # --- Utilisateurs
    def _build_users(self, tab):
        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.pack(fill="x", pady=6)
        button(bar, "Ajouter", self._add_user).pack(side="left", padx=(0, 6))
        button(bar, "Supprimer", self._del_user, "danger").pack(side="left")
        self.users = DataTable(tab, "Usr", [("u", "Nom d'utilisateur", 260, "w"), ("r", "Rôle", 160, "w")])
        self.users.pack(fill="both", expand=True)

    def _add_user(self):
        roles = {l: c for c, l in ROLE_LABELS.items()}

        def submit(v):
            if v["p"] != v["p2"]:
                raise ValueError("Les mots de passe ne correspondent pas.")
            auth_service.creer_utilisateur(v["u"], v["p"], roles[v["r"]])
            self.refresh()

        FormDialog(self, "Nouvel utilisateur", [("u", "Nom d'utilisateur", "entry"),
                                                ("p", "Mot de passe", "password"),
                                                ("p2", "Confirmer le mot de passe", "password"),
                                                ("r", "Rôle", "choice", list(roles))], submit,
                   initial={"r": ROLE_LABELS["seller"]})

    def _del_user(self):
        uid = need_selection(self.users, self)
        if uid is None or not confirm("Supprimer cet utilisateur ?", self):
            return
        run(auth_service.supprimer_utilisateur, uid, parent=self)
        self.refresh()

    # --- IA
    def _build_ia(self, tab):
        ctk.CTkLabel(tab, text="Clé API (enregistrée dans le coffre Windows)", anchor="w").pack(fill="x", padx=10, pady=(10, 0))
        self.key = ctk.CTkEntry(tab, width=420, show="*")
        self.key.pack(anchor="w", padx=10)
        button(tab, "Enregistrer la clé", self._save_key, width=160).pack(anchor="w", padx=10, pady=12)

    def _save_key(self):
        ok, _ = run(ai_service.enregistrer_cle, self.key.get(), parent=self)
        if ok:
            self.key.delete(0, "end")
            messagebox.showinfo("Analyse IA", "Clé enregistrée.", parent=self)

    def refresh(self):
        ok, s = run(parametre_service.get_societe, parent=self)
        for k, e in self.fields.items():
            e.delete(0, "end")
            e.insert(0, (s or {}).get(k, ""))
        ok, users = run(auth_service.lister_utilisateurs, parent=self)
        self.users.clear()
        for u in users or []:
            self.users.add(u["id"], (u["username"], ROLE_LABELS.get(u["role"], u["role"])))
