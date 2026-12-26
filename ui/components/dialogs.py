"""FormDialog: base class for simple forms."""
import customtkinter as ctk

from ui import theme
from ui.helpers import button, log


class FormDialog(ctk.CTkToplevel):
    """fields = [(key, label, kind[, extra])] ; kind: 'entry' | 'password' | 'choice' (extra = labels).
    on_submit(values: dict[str, str]) may raise ValueError: the dialog stays open and shows it."""

    def __init__(self, master, title, fields, on_submit, initial=None, submit_text="Enregistrer", width=440):
        super().__init__(master)
        self.title(title)
        self.resizable(False, False)
        self._on_submit = on_submit
        self._widgets = {}
        initial = initial or {}
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(padx=20, pady=(16, 4), fill="x")
        first = None
        for f in fields:
            key, label, kind = f[0], f[1], f[2]
            extra = f[3] if len(f) > 3 else None
            ctk.CTkLabel(body, text=label, anchor="w", font=theme.FONT).pack(fill="x", pady=(6, 0))
            if kind == "choice":
                w = ctk.CTkOptionMenu(body, values=list(extra) or [""])
                if initial.get(key) in (extra or []):
                    w.set(initial[key])
            else:
                w = ctk.CTkEntry(body, width=width - 40, show="*" if kind == "password" else "")
                if initial.get(key) is not None:
                    w.insert(0, str(initial[key]))
                first = first or w
            w.pack(fill="x")
            self._widgets[key] = w
        self.error = ctk.CTkLabel(self, text="", text_color=theme.BAD_FG, wraplength=width - 40, justify="left")
        self.error.pack(padx=20, pady=(8, 0), fill="x")
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(padx=20, pady=12, fill="x")
        self.submit_btn = button(row, submit_text, self._submit)
        self.submit_btn.pack(side="right")
        button(row, "Annuler", self.destroy, "neutral").pack(side="right", padx=8)
        self.bind("<Return>", lambda e: self._submit())
        self.bind("<Escape>", lambda e: self.destroy())
        self.transient(master.winfo_toplevel())
        self.after(120, self._take_focus, first)

    def _take_focus(self, first):
        try:
            self.grab_set()
            (first or self).focus_set()
        except Exception:
            pass

    def values(self):
        return {k: w.get() for k, w in self._widgets.items()}

    def _submit(self):
        self.submit_btn.configure(state="disabled")
        try:
            self._on_submit(self.values())
        except ValueError as e:
            self.error.configure(text=str(e))
            self.submit_btn.configure(state="normal")
            return
        except Exception:
            log.exception("Unexpected error in form submit")
            self.error.configure(text="Erreur inattendue (voir les logs).")
            self.submit_btn.configure(state="normal")
            return
        self.destroy()
