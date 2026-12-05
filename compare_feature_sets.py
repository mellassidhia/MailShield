from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import f1_score, recall_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MaxAbsScaler

from features import NUMBER_COLUMNS, emails_to_features, load_emails
from shield import parse_email

QUARANTINE_THRESHOLD = 0.5

# ---------------------------------------------------------------
# 1. Load the data
# ---------------------------------------------------------------

train = load_emails("data/train.csv")
test = load_emails("data/test.csv")
external = load_emails("data/external.csv")

rows = []
for folder in ["legitimate", "phishing", "spear_phishing"]:
    for path in sorted(Path("sample_emails", folder).glob("*.eml")):
        row = parse_email(path.read_bytes())
        row["type"] = folder
        rows.append(row)
samples = emails_to_features(pd.DataFrame(rows))

# ---------------------------------------------------------------
# 2. The three versions of the model
# ---------------------------------------------------------------


def create_model(use_text, use_numbers):
    parts = []
    if use_text:
        parts.append(("text", TfidfVectorizer(ngram_range=(1, 2), max_features=5000, min_df=2), "text"))
    if use_numbers:
        parts.append(("numbers", MaxAbsScaler(), NUMBER_COLUMNS))
    classifier = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    return Pipeline([("preparation", ColumnTransformer(parts)), ("model", classifier)])


variants = {
    "text + features": (True, True),
    "text only": (True, False),
    "features only": (False, True),
}

# ---------------------------------------------------------------
# 3. Train and evaluate each version
# ---------------------------------------------------------------

results = []
for name, (use_text, use_numbers) in variants.items():
    print(f"Training: {name}...")
    model = create_model(use_text, use_numbers)
    model.fit(train, train["label"])

    test_predictions = model.predict(test)
    external_scores = model.predict_proba(external)[:, 1]
    external_predictions = external_scores >= QUARANTINE_THRESHOLD
    sample_scores = model.predict_proba(samples)[:, 1]
    quarantined = pd.Series(sample_scores >= QUARANTINE_THRESHOLD, index=samples.index)

    results.append(
        {
            "Version": name,
            "Test F1": f1_score(test["label"], test_predictions),
            "External F1": f1_score(external["label"], external_predictions),
            "External recall": recall_score(external["label"], external_predictions),
            "External FPR": external_predictions[external["label"] == 0].mean(),
            "Samples: legitimate quarantined": quarantined[samples["type"] == "legitimate"].mean(),
            "Samples: phishing quarantined": quarantined[samples["type"] == "phishing"].mean(),
            "Samples: spear phishing quarantined": quarantined[samples["type"] == "spear_phishing"].mean(),
        }
    )

# ---------------------------------------------------------------
# 4. Results
# ---------------------------------------------------------------

table = pd.DataFrame(results).round(3)
print("\n" + table.T.to_string(header=False))
table.to_csv("results/feature_sets_comparison.csv", index=False)
print("\nSaved in results/feature_sets_comparison.csv")
