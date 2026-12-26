"""Invoices and payments."""
from datetime import datetime

from database.db import read, transaction
from repositories import commande_repo, facture_repo as repo
from services import auth_service
from utils.money import calculer_lignes, to_centimes

MODES = ("cash", "card", "transfer", "cheque")
STATUTS = (None, "impaye", "partiel", "paye")


def _statut(total_ttc, paye):
    if paye <= 0 and total_ttc > 0:
        return "impaye"
    return "paye" if paye >= total_ttc else "partiel"


def _complete(inv, lignes, paye):
    """Add computed keys to an invoice dict (centimes)."""
    details, t = calculer_lignes(lignes, inv["discount"])
    inv.update({
        "remise": inv["discount"], "total_ht": t["total_ht"], "total_tva": t["total_tva"],
        "total_ttc": t["total_ttc"], "total": t["total_ttc"], "total_paye": paye,
        "reste": t["total_ttc"] - paye, "statut": _statut(t["total_ttc"], paye),
    })
    return inv, details


def _detail(conn, facture_id):
    inv = repo.get(conn, facture_id)
    if not inv:
        raise ValueError("Facture introuvable.")
    lignes = commande_repo.lines(conn, inv["order_id"])
    inv, details = _complete(inv, lignes, repo.paid_sum(conn, facture_id))
    return inv, lignes, details


def lister(statut=None, mode=None, texte=""):
    if statut not in STATUTS:
        raise ValueError("Statut invalide.")
    if mode is not None and mode not in MODES:
        raise ValueError("Mode de paiement invalide.")
    with read() as conn:
        factures = repo.get_all(conn, texte, mode)
        lignes = commande_repo.lines_for_orders(conn, [f["order_id"] for f in factures])
        paye = repo.paid_sums(conn, [f["id"] for f in factures])
        result = []
        for f in factures:
            f, _ = _complete(f, lignes[f["order_id"]], paye[f["id"]])
            f["etat"] = f["statut"]
            if statut is None or f["statut"] == statut:
                result.append(f)
        return result


def detail(facture_id):
    with read() as conn:
        inv, _, _ = _detail(conn, facture_id)
    inv["etat"] = inv["statut"]
    return inv


def lignes_detail(facture_id):
    with read() as conn:
        _, lignes, details = _detail(conn, facture_id)
    return [dict(l, **d) for l, d in zip(lignes, details)]


def reste_a_payer(facture_id):
    return detail(facture_id)["reste"]


def statut(facture_id):
    return detail(facture_id)["statut"]


def paiements(facture_id):
    with read() as conn:
        return repo.payments(conn, facture_id)


def creer(commande_id, remise_dh=0):
    remise = to_centimes(remise_dh)
    if remise < 0:
        raise ValueError("La remise ne peut pas être négative.")
    user = auth_service.current_user()
    with transaction() as conn:
        cmd = commande_repo.get(conn, commande_id)
        if not cmd:
            raise ValueError("Commande introuvable.")
        if cmd["status"] not in ("confirmed", "delivered"):
            raise ValueError("Seule une commande validée ou livrée peut être facturée.")
        if commande_repo.has_invoice(conn, commande_id):
            raise ValueError("Cette commande est déjà facturée.")
        lignes = commande_repo.lines(conn, commande_id)
        calculer_lignes(lignes, remise)  # raises if remise > total HT
        prefix = "FAC-%d-" % datetime.now().year
        last = repo.last_number(conn, prefix)
        seq = int(last[len(prefix):]) + 1 if last else 1
        return repo.insert(conn, commande_id, "%s%04d" % (prefix, seq), remise, user["id"] if user else None)


def payer(facture_id, montant_dh, mode):
    if mode not in MODES:
        raise ValueError("Mode de paiement invalide.")
    montant = to_centimes(montant_dh)
    if montant <= 0:
        raise ValueError("Le montant doit être supérieur à 0.")
    user = auth_service.current_user()
    with transaction() as conn:
        inv, _, _ = _detail(conn, facture_id)
        if montant > inv["reste"]:
            raise ValueError("Le montant dépasse le reste à payer.")
        repo.payment_insert(conn, facture_id, montant, mode, user["id"] if user else None)
        return repo.paid_sum(conn, facture_id)
