"""CSV imports. Columns: reference, quantite[, motif]. Delimiter , ; or tab."""
import csv

from database.db import transaction
from repositories import produit_repo
from services import _mouvement, auth_service, commande_service
from utils import validation as v


def _lire(chemin):
    try:
        with open(chemin, newline="", encoding="utf-8-sig") as f:
            contenu = f.read()
    except OSError:
        raise ValueError("Impossible de lire le fichier.")
    except UnicodeDecodeError:
        raise ValueError("Le fichier doit être encodé en UTF-8.")
    if not contenu.strip():
        raise ValueError("Le fichier est vide.")
    entete = contenu.splitlines()[0]
    delim = max((";", ",", "\t"), key=entete.count)
    reader = csv.DictReader(contenu.splitlines(), delimiter=delim)
    champs = [(c or "").strip().lower() for c in (reader.fieldnames or [])]
    rows = list(reader)
    if "reference" not in champs or "quantite" not in champs:
        raise ValueError("Colonnes obligatoires : reference, quantite.")
    out = []
    for n, r in enumerate(rows, start=2):
        out.append((n, {(k or "").strip().lower(): (val or "").strip() for k, val in r.items()}))
    return out


def importer_stock(chemin):
    """Admin only. Valid rows are applied (stock entry); returns {'importes': n, 'erreurs': [(ligne, msg)]}."""
    auth_service.exiger_admin()
    lignes = _lire(chemin)
    erreurs, valides = [], []
    with transaction() as conn:
        for n, r in lignes:
            try:
                p = produit_repo.get_by_reference(conn, r.get("reference", ""))
                if not p:
                    raise ValueError("Produit introuvable (%s)." % r.get("reference", ""))
                q = v.entier_positif(r.get("quantite", ""), "La quantité")
                valides.append((p["id"], q, r.get("motif") or "Import CSV"))
            except ValueError as e:
                erreurs.append((n, str(e)))
        for pid, q, motif in valides:
            _mouvement.appliquer(conn, pid, "in", q, motif)
    return {"importes": len(valides), "erreurs": erreurs}


def importer_lignes(commande_id, chemin):
    """All or nothing: any error cancels the whole import. Returns the number of lines added."""
    lignes = _lire(chemin)
    if not lignes:
        raise ValueError("Le fichier ne contient aucune ligne.")
    with transaction() as conn:
        erreurs, vus = [], set()
        for n, r in lignes:
            try:
                ref = r.get("reference", "")
                p = produit_repo.get_by_reference(conn, ref)
                if not p:
                    raise ValueError("Produit introuvable (%s)." % ref)
                if p["id"] in vus:
                    raise ValueError("Produit en double (%s)." % ref)
                vus.add(p["id"])
                commande_service._ajouter_ligne(conn, commande_id, p["id"], r.get("quantite", ""))
            except ValueError as e:
                erreurs.append("Ligne %d : %s" % (n, e))
        if erreurs:
            raise ValueError("Import annulé :\n" + "\n".join(erreurs))
    return len(lignes)
