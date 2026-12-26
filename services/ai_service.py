"""AI analysis (Gemini -> OpenRouter fallback). Only aggregated figures are sent."""
import json
import re
import time
import urllib.error
import urllib.request
from datetime import date, timedelta

from config import settings
from services import auth_service, dashboard_service
from utils.logger import get_logger

log = get_logger(__name__)

RETRY_CODES = (500, 502, 503, 504)
ESSAIS_PAR_MODELE = 3


class _Echec(Exception):
    """Échec d'un fournisseur (message affichable à l'utilisateur)."""


# ---------------------------------------------------------------- clés
def _detecter_fournisseur(cle):
    return "openrouter" if cle.startswith("sk-or-") else "gemini"


def enregistrer_cle(cle):
    auth_service.exiger_admin()
    cle = (cle or "").strip()
    if not cle:
        raise ValueError("La clé API est obligatoire.")
    fournisseur = _detecter_fournisseur(cle)
    try:
        import keyring
        keyring.set_password(settings.KEYRING_SERVICE,
                             settings.KEYRING_USERS[fournisseur], cle)
    except Exception:
        log.exception("keyring set failed")
        raise ValueError("Impossible d'enregistrer la clé dans le coffre Windows.")
    log.info("Clé enregistrée pour le fournisseur: %s", fournisseur)


def _lire_cle(fournisseur):
    try:
        import keyring
        return keyring.get_password(settings.KEYRING_SERVICE,
                                    settings.KEYRING_USERS[fournisseur])
    except Exception:
        log.exception("keyring get failed (%s)", fournisseur)
        return None


# ---------------------------------------------------------------- indicateurs / prompt
def _pct(a, b):
    return round(100.0 * a / b, 1) if b else 0.0


def _mois_precedent(mois):
    """'2026-12' -> un jour du mois précédent."""
    return date(int(mois[:4]), int(mois[5:7]), 1) - timedelta(days=1)


def _indicateurs(r):
    ca, marge, nb = r["chiffre_affaires_ht"], r["marge"], r["nb_factures"]
    jours = [j for j in r.get("ventes_par_jour", []) if j["ht"] > 0]
    ind = {
        "mois": r["mois"],
        "chiffre_affaires_ht": ca,
        "marge": marge,
        "taux_de_marge_pct": _pct(marge, ca),
        "nb_factures": nb,
        "nb_commandes": r["nb_commandes"],
        "panier_moyen_ht": round(ca / nb, 2) if nb else 0,
        "total_ttc": r["total_ttc_mois"],
        "encaisse": r["encaisse_ttc"],
        "reste_a_encaisser": r["reste_a_encaisser"],
        "taux_encaissement_pct": _pct(r["encaisse_ttc"], r["total_ttc_mois"]),
        "produits_en_alerte_stock": r["produits_en_alerte"],
        "jours_avec_ventes": len(jours),
        "ventes_ht_par_jour": {j["jour"][8:]: j["ht"] for j in jours},
    }
    if jours and ca:
        pic = max(jours, key=lambda j: j["ht"])
        ind["jour_de_pic"] = {"jour": pic["jour"][8:], "part_du_ca_pct": _pct(pic["ht"], ca)}
    return ind


def _prompt(r, prec=None):
    cur = _indicateurs(r)
    texte = ("Indicateurs du mois en cours (JSON, montants en DH) : %s\n"
             % json.dumps(cur, ensure_ascii=False))
    if prec and prec["nb_factures"]:
        p = _indicateurs(prec)
        texte += ("Mois précédent complet : %s\nVariation du CA HT : %s%%\n"
                  % (json.dumps({k: p[k] for k in ("mois", "chiffre_affaires_ht", "marge",
                                                    "taux_de_marge_pct", "nb_factures",
                                                    "taux_encaissement_pct")},
                                ensure_ascii=False),
                     _pct(cur["chiffre_affaires_ht"] - p["chiffre_affaires_ht"],
                          p["chiffre_affaires_ht"])))
    texte += "Le mois en cours est incomplet : nous sommes le %d.\n" % date.today().day
    return (
        "Tu es un conseiller de gestion expérimenté pour un petit commerce au Maroc.\n"
        + texte +
        "\nConsignes :\n"
        "1. Première ligne : un diagnostic global en 25 mots maximum.\n"
        "2. Ensuite exactement 3 recommandations numérotées, classées par priorité.\n"
        "3. Chaque recommandation = une action concrète + un chiffre précis tiré des données "
        "+ l'effet attendu.\n"
        "4. Signale les anomalies (ventes concentrées sur un seul jour, encaissement très faible, "
        "marge, stock).\n"
        "5. Interdit : conseils génériques du type « améliorez votre marketing ».\n"
        "6. Réponds en français, 120 mots maximum, sans Markdown (pas d'astérisques ni de titres)."
    )


def _nettoyer(texte):
    """Enlève le Markdown (**gras**, *italique*, `code`, # titres) pour l'affichage."""
    t = texte or ""
    t = t.replace("**", "").replace("__", "").replace("`", "")
    t = re.sub(r"(?m)^\s*#{1,6}\s*", "", t)          # titres
    t = re.sub(r"(?m)^\s*[\*\-•]\s+", "- ", t)        # puces
    t = re.sub(r"\*(\S[^*\n]*?)\*", r"\1", t)         # *italique*
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


# ---------------------------------------------------------------- HTTP commun
def _post_json(url, headers, corps):
    req = urllib.request.Request(
        url, method="POST", data=json.dumps(corps).encode("utf-8"),
        headers=dict(headers, **{"Content-Type": "application/json"}))
    with urllib.request.urlopen(req, timeout=settings.AI_TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _limite_journaliere(body):
    b = (body or "").lower()
    return any(m in b for m in ("per-day", "per day", "daily", "quota"))


def _message_http(nom, code):
    if code in (400, 401, 403):
        return "%s : clé API invalide ou non autorisée (HTTP %s)." % (nom, code)
    if code == 402:
        return "%s : crédits insuffisants (HTTP 402)." % nom
    if code == 404:
        return "%s : modèle indisponible (HTTP 404)." % nom
    if code == 429:
        return "%s : service gratuit saturé, réessayez dans 1-2 minutes." % nom
    return "%s : service indisponible (HTTP %s)." % (nom, code)


def _boucle(nom, modeles, appel, extraire):
    """Essaie chaque modèle avec retries. Retourne le texte ou lève _Echec."""
    dernier = None
    for modele in modeles:
        for essai in range(1, ESSAIS_PAR_MODELE + 1):
            try:
                data = appel(modele)
            except urllib.error.HTTPError as e:
                body = ""
                try:
                    body = e.read().decode("utf-8", "replace")[:500]
                except Exception:
                    pass
                log.warning("%s %s essai %s/%s HTTP %s: %s",
                            nom, modele, essai, ESSAIS_PAR_MODELE, e.code, body)
                dernier = e.code
                if e.code == 429 and _limite_journaliere(body):
                    raise _Echec("%s : limite journalière atteinte." % nom)
                if e.code in RETRY_CODES or e.code == 429:
                    if essai < ESSAIS_PAR_MODELE:
                        time.sleep(4 * essai)          # 4s, 8s
                    continue
                if e.code == 404:
                    break                              # modèle suivant
                raise _Echec(_message_http(nom, e.code))
            except TimeoutError:
                log.warning("%s %s timeout (essai %s)", nom, modele, essai)
                dernier = "timeout"
                continue
            except (urllib.error.URLError, ValueError):
                log.exception("%s call failed", nom)
                raise _Echec("%s : problème de connexion." % nom)

            txt = extraire(data)
            if txt:
                log.info("%s: réponse obtenue avec le modèle %s", nom, modele)
                return txt
            log.warning("%s %s: réponse sans texte: %s", nom, modele, str(data)[:500])
            dernier = "vide"
            break                                      # modèle suivant

    if dernier == "timeout":
        raise _Echec("%s : délai dépassé." % nom)
    if dernier == "vide":
        raise _Echec("%s : réponse vide." % nom)
    if isinstance(dernier, int):
        raise _Echec(_message_http(nom, dernier))
    raise _Echec("%s : échec." % nom)


# ---------------------------------------------------------------- Gemini
def _collecter_textes(items):
    out = []
    for it in items or []:
        if isinstance(it, dict) and it.get("type") == "text":
            t = it.get("text")
            if isinstance(t, str) and t.strip():
                out.append(t.strip())
    return out



# ---------------------------------------------------------------- OpenRouter
def _extraire_openrouter(data):
    if not isinstance(data, dict):
        return None
    for choice in data.get("choices") or []:
        msg = (choice or {}).get("message") or {}
        content = msg.get("content")
        if isinstance(content, str) and content.strip():
            return content.strip()
        if isinstance(content, list):
            parts = [p.get("text", "") for p in content
                     if isinstance(p, dict) and isinstance(p.get("text"), str)]
            txt = "\n".join(p.strip() for p in parts if p.strip())
            if txt:
                return txt
        if msg.get("reasoning") and not content:
            log.warning("OpenRouter: tokens épuisés par le raisonnement (finish_reason=%s)",
                        (choice or {}).get("finish_reason"))
    return None


def _via_openrouter(cle, prompt):
    def appel(modele):
        return _post_json(
            settings.OPENROUTER_API_URL,
            {"Authorization": "Bearer " + cle, "X-Title": settings.OPENROUTER_APP_NAME},
            {"model": modele,
             "messages": [
                 {"role": "system", "content": "Tu es un conseiller de gestion pour un petit "
                                               "commerce au Maroc. Réponds toujours en français, "
                                               "directement, sans réfléchir à voix haute."},
                 {"role": "user", "content": prompt}],
             "reasoning": {"enabled": False},   # jamais de tokens perdus en raisonnement
             "max_tokens": 1500,
             "temperature": 0.4})
    return _boucle("OpenRouter", settings.OPENROUTER_MODELS, appel, _extraire_openrouter)


_FOURNISSEURS = { "openrouter": _via_openrouter}


# ---------------------------------------------------------------- API publique
def analyser():
    r = dashboard_service.resume_mois()
    try:
        prec = dashboard_service.resume_mois(_mois_precedent(r["mois"]))
    except Exception:
        log.exception("Mois précédent indisponible")
        prec = None
    prompt = _prompt(r, prec)

    erreurs = []
    essaye = False
    for nom in settings.AI_PROVIDERS:
        cle = _lire_cle(nom)
        if not cle:
            continue
        essaye = True
        try:
            texte = _nettoyer(_FOURNISSEURS[nom](cle, prompt))
            log.info("Analyse IA réussie via %s", nom)
            return texte
        except _Echec as e:
            log.warning("Fournisseur %s en échec: %s", nom, e)
            erreurs.append(str(e))

    if not essaye:
        raise ValueError("Aucune clé API enregistrée (Paramètres → Analyse IA).")
    raise ValueError("L'analyse IA a échoué.\n" + "\n".join(erreurs))