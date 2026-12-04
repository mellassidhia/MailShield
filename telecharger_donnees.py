# Télécharge et extrait les emails SpamAssassin
import tarfile
import urllib.request
from pathlib import Path

URL = "https://spamassassin.apache.org/old/publiccorpus/"
FICHIERS = ["20030228_easy_ham.tar.bz2", "20030228_easy_ham_2.tar.bz2"]

dossier = Path("data/raw")
dossier.mkdir(parents=True, exist_ok=True)

for nom in FICHIERS:
    chemin = dossier / nom
    print("Téléchargement de", nom)
    urllib.request.urlretrieve(URL + nom, chemin)
    with tarfile.open(chemin, "r:bz2") as archive:
        archive.extractall(dossier)

print("Terminé")