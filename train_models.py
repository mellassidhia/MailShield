import os
import time

import joblib
import matplotlib

matplotlib.use("Agg")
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

from features import NUMBER_COLUMNS, add_features

SELECTION_SET = "external"

os.makedirs("results", exist_ok=True)
os.makedirs("models", exist_ok=True)

# ---------------------------------------------------------------
# 1. Load the data and compute the features
# ---------------------------------------------------------------


def load(name):
    df = pd.read_csv(f"data/{name}.csv").fillna("")
    # the text = subject + body (we keep the first 5000 characters to go faster)
    df["text"] = (df["subject"] + " " + df["body"]).str[:5000]
    return add_features(df)


print("Loading the data and computing the features...")
train = load("train")
test = load("test")
external = load("external")

# ---------------------------------------------------------------
# 2. Create the models
# ---------------------------------------------------------------


def create_model(classifier):
    """Preparation (TF-IDF of the text + numeric features), then the classifier."""
    preparation = ColumnTransformer(
        [
            ("text", TfidfVectorizer(ngram_range=(1, 2), max_features=5000, min_df=2), "text"),
            ("numbers", MaxAbsScaler(), NUMBER_COLUMNS),
        ]
    )
    return Pipeline([("preparation", preparation), ("model", classifier)])


models = {
    "Naive Bayes": create_model(MultinomialNB()),
    # LinearSVC is a fast SVM; CalibratedClassifierCV adds a probability score to it
    "SVM": create_model(CalibratedClassifierCV(LinearSVC())),
    "Random Forest": create_model(RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)),
}

# ---------------------------------------------------------------
# 3. Evaluate a model
# ---------------------------------------------------------------


def evaluate(model, df):
    """Returns the metrics and the predictions of the model on a dataset."""
    start = time.time()
    predictions = model.predict(df)
    time_ms = (time.time() - start) / len(df) * 1000  # average time per email

    true_negatives, false_positives, _, _ = confusion_matrix(df["label"], predictions).ravel()
    metrics = {
        "Accuracy": accuracy_score(df["label"], predictions),
        "Precision": precision_score(df["label"], predictions),
        "Recall": recall_score(df["label"], predictions),
        "F1": f1_score(df["label"], predictions),
        "False Positive Rate": false_positives / (false_positives + true_negatives),
        "Time (ms/email)": time_ms,
    }
    return metrics, predictions


# ---------------------------------------------------------------
# 4. Train, test, compare
# ---------------------------------------------------------------

results = []
test_predictions = {}

for name, model in models.items():
    print(f"Training: {name}...")
    model.fit(train, train["label"])

    test_metrics, test_predictions[name] = evaluate(model, test)
    results.append({"Model": name, "Set": "test", **test_metrics})

    external_metrics, _ = evaluate(model, external)
    results.append({"Model": name, "Set": "external", **external_metrics})

table = pd.DataFrame(results).round(4)
table.to_csv("results/comparison.csv", index=False)

print("\n=== Results on the TEST set (same corpus as the training) ===")
print(table[table["Set"] == "test"].drop(columns="Set").to_string(index=False))
print("\n=== Results on the EXTERNAL set (generalization test) ===")
print(table[table["Set"] == "external"].drop(columns="Set").to_string(index=False))

# ---------------------------------------------------------------
# 5. Charts
# ---------------------------------------------------------------

# Confusion matrices (test set)
figure, axes = plt.subplots(1, 3, figsize=(15, 4))
for axis, (name, predictions) in zip(axes, test_predictions.items()):
    ConfusionMatrixDisplay.from_predictions(
        test["label"], predictions, display_labels=["legitimate", "phishing"], ax=axis, colorbar=False
    )
    axis.set_title(name)
plt.tight_layout()
plt.savefig("results/confusion_matrices.png")
plt.close()

# F1-score comparison (test and external)
f1 = table.pivot(index="Model", columns="Set", values="F1")
f1[["test", "external"]].plot(kind="bar", ylim=(0, 1), title="F1-score per model")
plt.ylabel("F1-score")
plt.xticks(rotation=0)
plt.tight_layout()
plt.savefig("results/f1_comparison.png")
plt.close()

# ---------------------------------------------------------------
# 6. Choose and save the best model
# ---------------------------------------------------------------

# The best F1 on SELECTION_SET (see the top of the file).
# (In the report, also discuss the False Positive Rate and the other set.)
best_name = table[table["Set"] == SELECTION_SET].sort_values("F1", ascending=False).iloc[0]["Model"]
joblib.dump(models[best_name], "models/best_model.joblib")

print(f"\nBest model (F1 on the {SELECTION_SET} set): {best_name}")
print("Saved in models/best_model.joblib")
print("Charts and tables are in the results/ folder")