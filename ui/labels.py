"""All display labels (codes stay English in the database)."""
ORDER_STATUS_LABELS = {"pending": "En attente", "confirmed": "Validée",
                       "delivered": "Livrée", "cancelled": "Annulée"}
INVOICE_STATUS_LABELS = {"impaye": "Impayée", "partiel": "Partielle", "paye": "Payée"}
PAYMENT_METHOD_LABELS = {"cash": "Espèces", "card": "Carte", "transfer": "Virement", "cheque": "Chèque"}
STOCK_TYPE_LABELS = {"in": "Entrée", "out": "Sortie"}
ROLE_LABELS = {"admin": "Administrateur", "seller": "Vendeur"}


def filter_map(labels):
    """{'Tous': None, label: code, ...} for filter menus."""
    m = {"Tous": None}
    m.update({label: code for code, label in labels.items()})
    return m


ORDER_STATUS_FILTER = filter_map(ORDER_STATUS_LABELS)
INVOICE_STATUS_FILTER = filter_map(INVOICE_STATUS_LABELS)
PAYMENT_METHOD_FILTER = filter_map(PAYMENT_METHOD_LABELS)
STOCK_TYPE_FILTER = filter_map(STOCK_TYPE_LABELS)
STOCK_LEVEL_FILTER = {"Tous": None, "Stock bas": "bas", "Rupture": "rupture"}
