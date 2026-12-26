"""Placement des fenêtres dans la zone de travail (au-dessus de la barre des tâches)."""
import ctypes
import tkinter
from ctypes import wintypes

MARGE = 12      # marge (px) autour de la fenêtre
DECO_W = 16     # bordures Windows (px logiques)
DECO_H = 40     # barre de titre + bordures (px logiques)


class _MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


def _echelle(win):
    try:
        return float(win._get_window_scaling())
    except Exception:
        return 1.0


def _zone_travail(win):
    """(gauche, haut, droite, bas) de l'écran SANS la barre des tâches, en pixels."""
    try:
        user32 = ctypes.windll.user32
        user32.GetParent.argtypes = [ctypes.c_void_p]
        user32.GetParent.restype = ctypes.c_void_p
        user32.MonitorFromWindow.argtypes = [ctypes.c_void_p, wintypes.DWORD]
        user32.MonitorFromWindow.restype = ctypes.c_void_p
        user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_MONITORINFO)]
        hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
        mon = user32.MonitorFromWindow(hwnd, 2)          # MONITOR_DEFAULTTONEAREST
        info = _MONITORINFO()
        info.cbSize = ctypes.sizeof(_MONITORINFO)
        if user32.GetMonitorInfoW(mon, ctypes.byref(info)):
            r = info.rcWork
            return r.left, r.top, r.right, r.bottom
    except Exception:
        pass
    return 0, 0, win.winfo_screenwidth(), win.winfo_screenheight() - 60


def _placer(win, w, h, parent=None):
    """Place la fenêtre (taille client w x h en pixels) dans la zone de travail."""
    s = _echelle(win)
    ref = parent.winfo_toplevel() if parent is not None else win
    zx, zy, zr, zb = _zone_travail(ref)
    dw, dh = int(DECO_W * s), int(DECO_H * s)

    w = max(200, min(w, zr - zx - dw - 2 * MARGE))
    h = max(150, min(h, zb - zy - dh - 2 * MARGE))
    ow, oh = w + dw, h + dh

    cx, cy = (zx + zr) // 2, (zy + zb) // 2
    if parent is not None:
        try:
            top = parent.winfo_toplevel()
            cx = top.winfo_rootx() + top.winfo_width() // 2
            cy = top.winfo_rooty() + top.winfo_height() // 2
        except Exception:
            pass

    x = max(zx + MARGE, min(cx - ow // 2, zr - ow - MARGE))
    y = max(zy + MARGE, min(cy - oh // 2, zb - oh - MARGE))
    # Wm.geometry direct: pixels réels, sans le scaling de CustomTkinter
    tkinter.Wm.geometry(win, "%dx%d+%d+%d" % (w, h, x, y))


def centrer(win, largeur, hauteur, parent=None):
    """À appeler avec des tailles logiques (comme geometry('1200x720'))."""
    s = _echelle(win)
    _placer(win, int(largeur * s), int(hauteur * s), parent)


def _auto(win, parent):
    try:
        if not win.winfo_exists():
            return
        win.update_idletasks()
        _placer(win, win.winfo_width(), win.winfo_height(), parent)
    except Exception:
        pass


def installer_placement_auto():
    """Applique le placement à TOUS les CTkToplevel (dialogues, détails...)."""
    import customtkinter as ctk
    if getattr(ctk.CTkToplevel, "_placement_auto", False):
        return
    original = ctk.CTkToplevel.__init__

    def __init__(self, *args, **kwargs):
        original(self, *args, **kwargs)
        parent = args[0] if args else kwargs.get("master")
        self.after(50, lambda: _auto(self, parent))

    ctk.CTkToplevel.__init__ = __init__
    ctk.CTkToplevel._placement_auto = True