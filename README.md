# MailShield

Détection intelligente et prévention du phishing (IDS / IPS basé sur le Machine Learning).

MailShield analyse un email et les liens qu'il contient pour estimer s'il s'agit d'une tentative de phishing. Le projet compare trois modèles de Machine Learning (Naive Bayes, SVM, Random Forest) et sauvegarde le meilleur.

**Auteurs :** Dhia Eddine Mellassi, Mohamed Chaibi

## État du projet

- [x] Prétraitement des données
- [x] Extraction des caractéristiques (texte, URLs, expéditeur)
- [x] Entraînement et comparaison de trois modèles
- [x] Test de généralisation sur un corpus externe
- [ ] Choix du seuil de décision
- [ ] Application Streamlit : module IDS (score de risque)
- [ ] Module IPS (quarantaine, liste noire, journal)

Le détail des résultats est dans [rapport_etape2.md](rapport_etape2.md).

## Règle de sécurité

Aucun vrai email de phishing n'est envoyé à une personne. Nous utilisons uniquement des corpus publics et nous n'ouvrons jamais les liens des emails de phishing. Les emails sont lus comme du texte par un programme Python.

## Installation

Python 3.11 ou plus récent est nécessaire.

```
python -m venv venv
venv\Scripts\activate
pip install pandas scikit-learn matplotlib beautifulsoup4 nltk joblib streamlit notebook
```

Sous Linux ou macOS, remplacer la deuxième ligne par `source venv/bin/activate`.

## Utilisation

Lancer les scripts dans cet ordre :

1. `python telecharger_donnees.py` télécharge les emails légitimes (SpamAssassin).
2. Télécharger à la main les emails de phishing du corpus de Jose Nazario (https://monkey.org/~jose/phishing/) et les placer dans `data/raw` : `phishing0.mbox`, `phishing1.mbox`, `phishing2.mbox`, `phishing3.mbox` et `phishing-2025`.
3. `python preparer_donnees.py` lit et nettoie les emails, puis crée `data/train.csv`, `data/test.csv` et `data/externe.csv`.
4. `python entrainer_modeles.py` entraîne et compare les modèles, puis sauvegarde le meilleur dans `models/meilleur_modele.joblib`. Les tableaux et graphiques sont créés dans `resultats/`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `telecharger_donnees.py` | télécharge les emails légitimes |
| `preparer_donnees.py` | lecture, nettoyage et séparation des données |
| `caracteristiques.py` | calcul des caractéristiques (URLs, expéditeur) |
| `entrainer_modeles.py` | entraînement, comparaison et sauvegarde du meilleur modèle |
| `rapport_etape2.md` | rapport d'avancement |

## Données

- Emails légitimes : [SpamAssassin Public Corpus](https://spamassassin.apache.org/old/publiccorpus/)
- Emails de phishing : corpus de Jose Nazario, https://monkey.org/~jose/phishing/

Les données ne sont pas incluses dans ce dépôt, car elles sont trop lourdes.
