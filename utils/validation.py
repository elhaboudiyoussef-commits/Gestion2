"""Pure validation helpers. Messages are French (shown to the user)."""
from decimal import Decimal, InvalidOperation


def texte_requis(valeur, champ, max_len=200):
    s = (valeur or "").strip() if isinstance(valeur, str) or valeur is None else str(valeur).strip()
    if not s:
        raise ValueError("%s est obligatoire." % champ)
    if len(s) > max_len:
        raise ValueError("%s est trop long (max %d caractères)." % (champ, max_len))
    return s


def texte_optionnel(valeur, champ, max_len=300):
    s = (valeur or "").strip() if isinstance(valeur, str) or valeur is None else str(valeur).strip()
    if len(s) > max_len:
        raise ValueError("%s est trop long (max %d caractères)." % (champ, max_len))
    return s


def entier(valeur, champ):
    if isinstance(valeur, bool):
        raise ValueError("%s doit être un nombre entier." % champ)
    try:
        if isinstance(valeur, float) and not valeur.is_integer():
            raise ValueError
        return int(str(valeur).strip()) if not isinstance(valeur, (int, float)) else int(valeur)
    except (ValueError, TypeError):
        raise ValueError("%s doit être un nombre entier." % champ)


def entier_positif(valeur, champ):
    n = entier(valeur, champ)
    if n <= 0:
        raise ValueError("%s doit être supérieur à 0." % champ)
    return n


def entier_positif_ou_zero(valeur, champ):
    n = entier(valeur, champ)
    if n < 0:
        raise ValueError("%s ne peut pas être négatif." % champ)
    return n


def taux_tva(valeur):
    try:
        d = Decimal(str(valeur).strip().replace(",", "."))
    except (InvalidOperation, AttributeError):
        raise ValueError("Le taux de TVA est invalide.")
    if not d.is_finite() or d < 0 or d > 100:
        raise ValueError("Le taux de TVA doit être entre 0 et 100.")
    return float(d)


def email_optionnel(valeur):
    s = texte_optionnel(valeur, "L'e-mail", 120)
    if s and ("@" not in s or s.startswith("@") or s.endswith("@")):
        raise ValueError("L'e-mail est invalide.")
    return s
