import os
import time

import joblib
import matplotlib

matplotlib.use("Agg")  # enregistre les images dans des fichiers, sans ouvrir de fenêtre
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MaxAbsScaler
from sklearn.svm import LinearSVC

from caracteristiques import COLONNES_NOMBRES, ajouter_caracteristiques

os.makedirs("resultats", exist_ok=True)
os.makedirs("models", exist_ok=True)

# ---------------------------------------------------------------
# 1. Charger les données et calculer les caractéristiques
# ---------------------------------------------------------------


def charger(nom):
    df = pd.read_csv(f"data/{nom}.csv").fillna("")
    # le texte = objet + corps (on garde les 5000 premiers caractères pour aller vite)
    df["texte"] = (df["objet"] + " " + df["corps"]).str[:5000]
    return ajouter_caracteristiques(df)


print("Chargement des données et calcul des caractéristiques...")
train = charger("train")
test = charger("test")
externe = charger("externe")

# ---------------------------------------------------------------
# 2. Créer les modèles
# ---------------------------------------------------------------


def creer_modele(classifieur):
    """Préparation (TF-IDF du texte + caractéristiques numériques) puis classifieur."""
    preparation = ColumnTransformer(
        [
            ("texte", TfidfVectorizer(ngram_range=(1, 2), max_features=5000, min_df=2), "texte"),
            ("nombres", MaxAbsScaler(), COLONNES_NOMBRES),
        ]
    )
    return Pipeline([("preparation", preparation), ("modele", classifieur)])


modeles = {
    "Naive Bayes": creer_modele(MultinomialNB()),
    "SVM": creer_modele(CalibratedClassifierCV(LinearSVC())),
    "Random Forest": creer_modele(RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)),
}

# ---------------------------------------------------------------
# 3. Évaluer un modèle
# ---------------------------------------------------------------


def evaluer(modele, df):
    """Retourne les métriques et les prédictions du modèle sur un jeu de données."""
    debut = time.time()
    predictions = modele.predict(df)
    temps_ms = (time.time() - debut) / len(df) * 1000  # temps moyen par email

    vrais_negatifs, faux_positifs, _, _ = confusion_matrix(df["label"], predictions).ravel()
    metriques = {
        "Accuracy": accuracy_score(df["label"], predictions),
        "Precision": precision_score(df["label"], predictions),
        "Recall": recall_score(df["label"], predictions),
        "F1": f1_score(df["label"], predictions),
        "False Positive Rate": faux_positifs / (faux_positifs + vrais_negatifs),
        "Temps (ms/email)": temps_ms,
    }
    return metriques, predictions


# ---------------------------------------------------------------
# 4. Entraîner, tester, comparer
# ---------------------------------------------------------------

resultats = []
predictions_test = {}

for nom, modele in modeles.items():
    print(f"Entraînement : {nom}...")
    modele.fit(train, train["label"])

    metriques_test, predictions_test[nom] = evaluer(modele, test)
    resultats.append({"Modèle": nom, "Jeu": "test", **metriques_test})

    metriques_externe, _ = evaluer(modele, externe)
    resultats.append({"Modèle": nom, "Jeu": "externe", **metriques_externe})

tableau = pd.DataFrame(resultats).round(4)
tableau.to_csv("resultats/comparaison.csv", index=False)

print("\n=== Résultats sur le jeu de TEST (même corpus que l'entraînement) ===")
print(tableau[tableau["Jeu"] == "test"].drop(columns="Jeu").to_string(index=False))
print("\n=== Résultats sur le jeu EXTERNE (test de généralisation) ===")
print(tableau[tableau["Jeu"] == "externe"].drop(columns="Jeu").to_string(index=False))

# ---------------------------------------------------------------
# 5. Graphiques
# ---------------------------------------------------------------

# Matrices de confusion (jeu de test)
figure, axes = plt.subplots(1, 3, figsize=(15, 4))
for axe, (nom, predictions) in zip(axes, predictions_test.items()):
    ConfusionMatrixDisplay.from_predictions(
        test["label"], predictions, display_labels=["légitime", "phishing"], ax=axe, colorbar=False
    )
    axe.set_title(nom)
plt.tight_layout()
plt.savefig("resultats/matrices_confusion.png")
plt.close()

# Comparaison des F1-score (test et externe)
f1 = tableau.pivot(index="Modèle", columns="Jeu", values="F1")
f1[["test", "externe"]].plot(kind="bar", ylim=(0, 1), title="F1-score par modèle")
plt.ylabel("F1-score")
plt.xticks(rotation=0)
plt.tight_layout()
plt.savefig("resultats/comparaison_f1.png")
plt.close()

# ---------------------------------------------------------------
# 6. Choisir et sauvegarder le meilleur modèle
# ---------------------------------------------------------------

meilleur_nom = tableau[tableau["Jeu"] == "test"].sort_values("F1", ascending=False).iloc[0]["Modèle"]
joblib.dump(modeles[meilleur_nom], "models/meilleur_modele.joblib")

print(f"\nMeilleur modèle (F1 sur le test) : {meilleur_nom}")
print("Sauvegardé dans models/meilleur_modele.joblib")
print("Graphiques dans le dossier resultats/")
