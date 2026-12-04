import re
from email.utils import parseaddr
from urllib.parse import urlparse

import pandas as pd

MOTS_URL = ["login", "verify", "secure", "update", "account"]
MOTS_URGENCE = ["urgent", "immediately", "immédiatement", "suspended", "suspendu", "expire", "important"]

# Les colonnes numériques utilisées par les modèles
COLONNES_NOMBRES = [
    "nb_liens",
    "url_longueur_moy",
    "url_longueur_max",
    "url_ip",
    "url_arobase",
    "url_nb_sousdomaines",
    "url_nb_tirets",
    "url_sans_https",
    "url_mots_suspects",
    "domaine_different",
    "reply_to_different",
    "mots_urgence_objet",
    "prop_majuscules",
    "prop_exclamations",
]


def nom_de_domaine(url):
    """Retourne le nom de domaine d'une URL (ex: 'www.paypal.com')."""
    try:
        return (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def est_une_ip(domaine):
    """Vrai si le domaine est une adresse IP (ex: 192.168.1.1)."""
    return re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", domaine) is not None


def caracteristiques_urls(liens_texte):
    """Caractéristiques des liens. 'liens_texte' = les URLs séparées par un espace."""
    liens = liens_texte.split()
    if not liens:
        return {
            "nb_liens": 0, "url_longueur_moy": 0, "url_longueur_max": 0,
            "url_ip": 0, "url_arobase": 0, "url_nb_sousdomaines": 0,
            "url_nb_tirets": 0, "url_sans_https": 0, "url_mots_suspects": 0,
        }

    domaines = [nom_de_domaine(lien) for lien in liens]
    longueurs = [len(lien) for lien in liens]

    return {
        "nb_liens": len(liens),
        "url_longueur_moy": sum(longueurs) / len(liens),
        "url_longueur_max": max(longueurs),
        "url_ip": int(any(est_une_ip(d) for d in domaines)),
        "url_arobase": int(any("@" in lien for lien in liens)),
        "url_nb_sousdomaines": max(max(d.count(".") - 1, 0) for d in domaines),
        "url_nb_tirets": max(d.count("-") for d in domaines),
        "url_sans_https": int(any(lien.startswith("http://") for lien in liens)),
        "url_mots_suspects": sum(mot in lien.lower() for lien in liens for mot in MOTS_URL),
    }


def domaine_adresse(adresse_complete):
    """'Paypal <a@evil.ru>' -> 'evil.ru'"""
    _, adresse = parseaddr(adresse_complete)
    if "@" not in adresse:
        return ""
    return adresse.split("@")[-1].lower()


def caracteristiques_expediteur(expediteur, reply_to, objet, corps):
    """Caractéristiques de l'expéditeur, de l'objet et du texte."""
    nom_affiche, _ = parseaddr(expediteur)
    domaine = domaine_adresse(expediteur)

    # Le nom affiché (ex: 'PayPal') n'apparaît pas dans le domaine (ex: 'evil.ru')
    mots_du_nom = [m for m in re.findall(r"[a-z]+", nom_affiche.lower()) if len(m) > 3]
    domaine_different = int(len(mots_du_nom) > 0 and not any(m in domaine for m in mots_du_nom))

    # L'adresse de réponse (Reply-To) est d'un autre domaine que l'expéditeur
    domaine_reponse = domaine_adresse(reply_to)
    reply_to_different = int(domaine_reponse != "" and domaine_reponse != domaine)

    # Mots d'urgence dans l'objet
    mots_urgence = sum(mot in objet.lower() for mot in MOTS_URGENCE)

    # Proportion de majuscules et de points d'exclamation dans le texte
    lettres = [c for c in corps if c.isalpha()]
    prop_majuscules = sum(c.isupper() for c in lettres) / len(lettres) if lettres else 0
    prop_exclamations = corps.count("!") / max(len(corps), 1)

    return {
        "domaine_different": domaine_different,
        "reply_to_different": reply_to_different,
        "mots_urgence_objet": mots_urgence,
        "prop_majuscules": prop_majuscules,
        "prop_exclamations": prop_exclamations,
    }


def ajouter_caracteristiques(df):
    """Ajoute toutes les colonnes de caractéristiques à un tableau d'emails."""
    df = df.fillna("").reset_index(drop=True)
    lignes = []
    for _, email in df.iterrows():
        ligne = caracteristiques_urls(email["liens"])
        ligne.update(
            caracteristiques_expediteur(
                email["expediteur"], email["reply_to"], email["objet"], email["corps"]
            )
        )
        lignes.append(ligne)
    return pd.concat([df, pd.DataFrame(lignes)], axis=1)
