"""Shared UI helpers. The UI never imports repositories or database."""
from tkinter import messagebox, ttk

import customtkinter as ctk

from ui import theme
from utils.logger import get_logger

log = get_logger("ui")


def dh_input(centimes):
    """Centimes -> text for an input field: 12345 -> '123.45'."""
    return "%d.%02d" % divmod(int(centimes), 100)


def date_court(valeur):
    return (valeur or "")[:16]


def style_treeview(nom_style):
    """Configure a ttk Treeview style and return its full name."""
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    name = nom_style + ".Treeview"
    style.configure(name, font=theme.FONT, rowheight=28, background="white",
                    fieldbackground="white", foreground="#111827", borderwidth=0)
    style.map(name, background=[("selected", theme.PRIMARY)], foreground=[("selected", "white")])
    style.configure(name + ".Heading", font=theme.FONT_BOLD, background="#e5e7eb",
                    foreground="#111827", relief="flat")
    return name


def run(fn, *args, parent=None, **kwargs):
    """Call a service. Returns (True, result) or (False, None) after showing the error."""
    try:
        return True, fn(*args, **kwargs)
    except ValueError as e:
        messagebox.showwarning("Attention", str(e), parent=parent)
    except Exception:
        log.exception("Unexpected error in %s", getattr(fn, "__name__", fn))
        messagebox.showerror("Erreur", "Erreur inattendue (voir les logs).", parent=parent)
    return False, None


def button(parent, text, command, kind="primary", width=110):
    colors = {"primary": (theme.PRIMARY, theme.PRIMARY_HOVER),
              "danger": (theme.DANGER, theme.DANGER_HOVER),
              "neutral": (theme.NEUTRAL, theme.NEUTRAL_HOVER)}[kind]
    return ctk.CTkButton(parent, text=text, command=command, width=width,
                         fg_color=colors[0], hover_color=colors[1], font=theme.FONT)


def need_selection(table, parent=None):
    sel = table.selected_id()
    if sel is None:
        messagebox.showinfo("Sélection", "Sélectionnez d'abord une ligne.", parent=parent)
    return sel


def confirm(message, parent=None):
    return messagebox.askyesno("Confirmation", message, parent=parent)


def option_menu(parent, values, command=None, width=160):
    return ctk.CTkOptionMenu(parent, values=list(values) or [""], command=command, width=width)


def title_label(parent, text):
    return ctk.CTkLabel(parent, text=text, font=theme.FONT_TITLE, anchor="w")
