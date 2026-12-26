"""Invoice PDF (reportlab). Every user-entered value is XML-escaped."""
from xml.sax.saxutils import escape

from services import facture_service, parametre_service
from utils.money import format_dh

_MODES = {"cash": "Espèces", "card": "Carte", "transfer": "Virement", "cheque": "Chèque"}


def generer_facture(facture_id, chemin):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    inv = facture_service.detail(facture_id)
    lignes = facture_service.lignes_detail(facture_id)
    paiements = facture_service.paiements(facture_id)
    societe = parametre_service.get_societe()
    st = getSampleStyleSheet()

    def P(txt, style="BodyText"):
        return Paragraph(escape(str(txt)), st[style])

    doc = SimpleDocTemplate(str(chemin), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            topMargin=1.8 * cm, bottomMargin=1.8 * cm, title=inv["invoice_number"])
    el = [P(societe["nom"] or "Société", "Title")]
    for label, key in (("", "adresse"), ("Tél : ", "telephone"), ("ICE : ", "ice"), ("IF : ", "if_")):
        if societe[key]:
            el.append(P(label + societe[key]))
    el += [Spacer(1, 12), P("Facture %s" % inv["invoice_number"], "Heading2"),
           P("Date : %s" % inv["created_at"][:10]), P("Client : %s" % inv["customer_name"])]
    if inv.get("customer_address"):
        el.append(P(inv["customer_address"]))
    el.append(Spacer(1, 12))
    data = [[P(h) for h in ("Réf.", "Produit", "Qté", "PU HT", "Remise", "TVA %", "Total TTC")]]
    for l in lignes:
        data.append([P(l["product_reference"]), P(l["product_name"]), P(l["quantity"]),
                     P(format_dh(l["unit_price"])), P(format_dh(l["remise_ligne"])),
                     P("%g" % l["vat_rate"]), P(format_dh(l["total_ttc"]))])
    t = Table(data, repeatRows=1, colWidths=[2.2 * cm, 5 * cm, 1.2 * cm, 2.6 * cm, 2.2 * cm, 1.4 * cm, 2.8 * cm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    el += [t, Spacer(1, 12)]
    tot = [["Total HT", format_dh(inv["total_ht"])], ["TVA", format_dh(inv["total_tva"])],
           ["Total TTC", format_dh(inv["total_ttc"])], ["Déjà payé", format_dh(inv["total_paye"])],
           ["Reste à payer", format_dh(inv["reste"])]]
    tt = Table([[P(a), P(b)] for a, b in tot], colWidths=[4 * cm, 4 * cm], hAlign="RIGHT")
    tt.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey)]))
    el.append(tt)
    if paiements:
        el += [Spacer(1, 12), P("Paiements", "Heading3")]
        for p in paiements:
            el.append(P("%s - %s (%s)" % (p["created_at"][:10], format_dh(p["amount"]), _MODES.get(p["method"], p["method"]))))
    doc.build(el)
    return str(chemin)
