"""Pure money helpers. All amounts are integer centimes."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

_ONE = Decimal("1")


def to_centimes(valeur):
    """DH (str/int/Decimal) -> centimes. Floats are accepted only through str()."""
    if isinstance(valeur, bool):
        raise ValueError("Montant invalide.")
    if isinstance(valeur, int):
        d = Decimal(valeur)
    elif isinstance(valeur, Decimal):
        d = valeur
    elif isinstance(valeur, float):
        d = Decimal(str(valeur))
    elif isinstance(valeur, str):
        s = valeur.strip().replace(" ", "").replace("\u00a0", "").replace(",", ".")
        if not s:
            raise ValueError("Montant invalide.")
        try:
            d = Decimal(s)
        except InvalidOperation:
            raise ValueError("Montant invalide.")
    else:
        raise ValueError("Montant invalide.")
    if not d.is_finite():
        raise ValueError("Montant invalide.")
    return int((d * 100).quantize(_ONE, rounding=ROUND_HALF_UP))


def format_dh(centimes):
    """12345 -> '123,45 DH' ; 123456 -> '1 234,56 DH'."""
    sign = "-" if centimes < 0 else ""
    ent, dec = divmod(abs(int(centimes)), 100)
    return "%s%s,%02d DH" % (sign, "{:,}".format(ent).replace(",", " "), dec)


def calcul_tva(montant_ht, taux):
    """VAT on an integer-centimes amount, ROUND_HALF_UP."""
    d = Decimal(montant_ht) * Decimal(str(taux)) / Decimal(100)
    return int(d.quantize(_ONE, rounding=ROUND_HALF_UP))


def repartir_remise(montants, remise):
    """Split `remise` over `montants` (largest remainder): sum(result) == remise."""
    total = sum(montants)
    if remise < 0:
        raise ValueError("La remise ne peut pas être négative.")
    if remise > total:
        raise ValueError("La remise ne peut pas dépasser le total HT.")
    if remise == 0 or total == 0:
        return [0] * len(montants)
    parts, restes = [], []
    for i, a in enumerate(montants):
        q, r = divmod(remise * a, total)
        parts.append(q)
        restes.append((r, i))
    manque = remise - sum(parts)
    for _, i in sorted(restes, key=lambda x: (-x[0], x[1]))[:manque]:
        parts[i] += 1
    return parts


def calculer_lignes(lignes, remise=0):
    """lignes: dicts with quantity, unit_price (centimes), vat_rate.
    Returns (details, totaux). VAT is computed per line after the discount."""
    bruts = [int(l["quantity"]) * int(l["unit_price"]) for l in lignes]
    remises = repartir_remise(bruts, int(remise))
    details = []
    for l, brut, rem in zip(lignes, bruts, remises):
        net = brut - rem
        tva = calcul_tva(net, l["vat_rate"])
        details.append({"total_ht_brut": brut, "remise_ligne": rem,
                        "total_ht": net, "tva": tva, "total_ttc": net + tva})
    totaux = {
        "remise": int(remise),
        "total_ht": sum(d["total_ht"] for d in details),
        "total_tva": sum(d["tva"] for d in details),
        "total_ttc": sum(d["total_ttc"] for d in details),
    }
    return details, totaux
