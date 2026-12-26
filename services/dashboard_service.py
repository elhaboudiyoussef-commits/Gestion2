"""Dashboard figures for a month."""
from datetime import date, datetime

from database.db import read
from repositories import commande_repo, facture_repo, stock_repo
from utils.money import calculer_lignes


def _mois(jour):
    if jour is None:
        jour = date.today()
    elif isinstance(jour, str):
        jour = datetime.strptime(jour, "%Y-%m-%d").date()
    return jour.strftime("%Y-%m")


def resume_mois(jour=None):
    """Keys without suffix are DH floats (legacy, used by ai_service and the dashboard);
    keys ending in _cents are integer centimes."""
    mois = _mois(jour)
    with read() as conn:
        factures = facture_repo.of_month(conn, mois)
        lignes = commande_repo.lines_for_orders(conn, [f["order_id"] for f in factures])
        paye = facture_repo.paid_sums(conn, [f["id"] for f in factures])
        nb_commandes = facture_repo.count_orders_of_month(conn, mois)
        alertes = stock_repo.count_alerts(conn)
    ht = ttc = cout = encaisse = 0
    par_jour = {}
    for f in factures:
        ls = lignes[f["order_id"]]
        _, t = calculer_lignes(ls, f["discount"])
        ht += t["total_ht"]
        ttc += t["total_ttc"]
        cout += sum(l["quantity"] * l["purchase_price"] for l in ls)
        encaisse += paye[f["id"]]
        j = f["created_at"][:10]
        par_jour[j] = par_jour.get(j, 0) + t["total_ht"]
    marge = ht - cout
    reste = ttc - encaisse
    return {
        "mois": mois, "nb_factures": len(factures), "nb_commandes": nb_commandes,
        "produits_en_alerte": alertes,
        "chiffre_affaires_ht": ht / 100, "marge": marge / 100, "total_ttc_mois": ttc / 100,
        "encaisse_ttc": encaisse / 100, "reste_a_encaisser": reste / 100,
        "chiffre_affaires_ht_cents": ht, "marge_cents": marge, "total_ttc_mois_cents": ttc,
        "encaisse_ttc_cents": encaisse, "reste_a_encaisser_cents": reste,
        "ventes_par_jour": [{"jour": j, "ht": c / 100, "ht_cents": c} for j, c in sorted(par_jour.items())],
    }
