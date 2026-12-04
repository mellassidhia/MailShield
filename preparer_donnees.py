import mailbox
import os
import re
import sys

import pandas as pd
from bs4 import BeautifulSoup
from sklearn.model_selection import train_test_split

DOSSIER = "data/raw"

# ---------------------------------------------------------------
# 1. Lire un email
# ---------------------------------------------------------------


def decoder(bytes_, charset):
    """Transforme des bytes en texte (sans planter si le charset est étrange)."""
    try:
        return bytes_.decode(charset or "utf-8", errors="ignore")
    except LookupError:
        return bytes_.decode("utf-8", errors="ignore")


def html_vers_texte(html):
    """Enlève les balises HTML. Retourne le texte et les liens (href) trouvés."""
    soupe = BeautifulSoup(html, "html.parser")
    liens = [a["href"] for a in soupe.find_all("a", href=True)]
    return soupe.get_text(" "), liens


def extraire_corps(msg):
    """Retourne le texte de l'email et la liste de ses liens (URLs)."""
    morceaux = []
    liens = []
    for partie in msg.walk():
        type_partie = partie.get_content_type()
        if type_partie not in ("text/plain", "text/html"):
            continue
        contenu = partie.get_payload(decode=True)
        if contenu is None:
            continue
        texte = decoder(contenu, partie.get_content_charset())
        if type_partie == "text/html":
            texte, liens_html = html_vers_texte(texte)
            liens += liens_html
        # on cherche aussi les URLs écrites directement dans le texte
        liens += re.findall(r"https?://[^\s<>\"']+", texte)
        morceaux.append(texte)
    liens = [l for l in liens if l.startswith("http")]  # garde seulement http/https
    return " ".join(morceaux), liens


def lire_email(msg, label, source):
    """Transforme un email en une ligne de données."""
    corps, liens = extraire_corps(msg)
    return {
        "expediteur": str(msg.get("From", "")),
        "reply_to": str(msg.get("Reply-To", "")),
        "objet": str(msg.get("Subject", "")),
        "corps": corps,
        "liens": " ".join(liens),  # les URLs, séparées par un espace
        "label": label,
        "source": source,
    }


# ---------------------------------------------------------------
# 2. Lire les corpus
# ---------------------------------------------------------------


def lire_dossier_ham(nom_dossier):
    """Emails légitimes SpamAssassin : un fichier = un email."""
    import email

    lignes = []
    chemin_dossier = os.path.join(DOSSIER, nom_dossier)
    for nom_fichier in os.listdir(chemin_dossier):
        if nom_fichier == "cmds":  # fichier technique, pas un email
            continue
        with open(os.path.join(chemin_dossier, nom_fichier), "rb") as f:
            msg = email.message_from_binary_file(f)
        lignes.append(lire_email(msg, 0, nom_dossier))
    return lignes


def lire_mbox_phishing(nom_fichier):
    """Emails de phishing Nazario : un fichier mbox contient plusieurs emails."""
    lignes = []
    for msg in mailbox.mbox(os.path.join(DOSSIER, nom_fichier)):
        lignes.append(lire_email(msg, 1, nom_fichier))
    return lignes


# ---------------------------------------------------------------
# 3. Nettoyer
# ---------------------------------------------------------------


def nettoyer(df):
    """Enlève les espaces en trop, les emails vides et les doublons."""
    # espaces multiples -> un seul espace
    df["corps"] = df["corps"].apply(lambda t: re.sub(r"\s+", " ", t).strip())
    df["objet"] = df["objet"].apply(lambda t: re.sub(r"\s+", " ", t).strip())

    avant = len(df)
    df = df[df["corps"].str.len() > 20]  # emails vides ou presque
    df = df.drop_duplicates(subset=["objet", "corps"])  # doublons
    print(f"  nettoyage : {avant} -> {len(df)} emails")
    return df.reset_index(drop=True)


# ---------------------------------------------------------------
# 4. Programme principal
# ---------------------------------------------------------------


def main():
    print("Lecture des emails légitimes...")
    ham = lire_dossier_ham("easy_ham")
    ham_externe = lire_dossier_ham("easy_ham_2")

    print("Lecture des emails de phishing...")
    phishing = []
    for nom in ["phishing0.mbox", "phishing1.mbox", "phishing2.mbox", "phishing3.mbox"]:
        phishing += lire_mbox_phishing(nom)
    phishing_externe = lire_mbox_phishing("phishing-2025")

    print("Nettoyage du corpus principal :")
    principal = nettoyer(pd.DataFrame(ham + phishing))
    print("Nettoyage du corpus externe :")
    externe = nettoyer(pd.DataFrame(ham_externe + phishing_externe))

    print("\nNombre d'emails par classe (corpus principal) :")
    print(principal["label"].value_counts().rename({0: "légitime", 1: "phishing"}))
    print("\nNombre d'emails par classe (corpus externe) :")
    print(externe["label"].value_counts().rename({0: "légitime", 1: "phishing"}))

    # Séparation 80 % / 20 %, avec la même proportion de classes (stratify)
    train, test = train_test_split(
        principal, test_size=0.2, stratify=principal["label"], random_state=42
    )

    train.to_csv("data/train.csv", index=False)
    test.to_csv("data/test.csv", index=False)
    externe.to_csv("data/externe.csv", index=False)
    print(f"\nFichiers créés : train ({len(train)}), test ({len(test)}), externe ({len(externe)})")


if __name__ == "__main__":
    sys.exit(main())
