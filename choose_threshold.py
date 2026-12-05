import json

import matplotlib

matplotlib.use("Agg")
import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from features import load_emails

# ---------------------------------------------------------------
# 1. Rules that define the thresholds
# ---------------------------------------------------------------

MAX_FPR_QUARANTINE = 0.005
MAX_FPR_SUSPECT = 0.05
MIN_QUARANTINE_THRESHOLD = 0.5
MIN_SUSPECT_THRESHOLD = 0.1

# ---------------------------------------------------------------
# 2. Scores of the model
# ---------------------------------------------------------------

model = joblib.load("models/best_model.joblib")
test = load_emails("data/test.csv")
external = load_emails("data/external.csv")

scores = {
    "test": model.predict_proba(test)[:, 1],
    "external": model.predict_proba(external)[:, 1],
}
labels = {"test": test["label"].to_numpy(), "external": external["label"].to_numpy()}

# ---------------------------------------------------------------
# 3. Recall and False Positive Rate for every threshold
# ---------------------------------------------------------------

thresholds = np.round(np.arange(0.01, 1.00, 0.01), 2)


def recall_and_fpr(set_name, threshold):
    predicted_phishing = scores[set_name] >= threshold
    is_phishing = labels[set_name] == 1
    recall = predicted_phishing[is_phishing].mean()
    false_positive_rate = predicted_phishing[~is_phishing].mean()
    return recall, false_positive_rate


curves = {
    name: pd.DataFrame(
        [recall_and_fpr(name, t) for t in thresholds],
        index=thresholds,
        columns=["recall", "fpr"],
    )
    for name in scores
}

# ---------------------------------------------------------------
# 4. Choose the two thresholds on the test set
# ---------------------------------------------------------------

test_curve = curves["test"]


def lowest_threshold_with_fpr_below(max_fpr, default):
    allowed = test_curve[test_curve["fpr"] <= max_fpr]
    return float(allowed.index.min()) if len(allowed) > 0 else default


quarantine = max(lowest_threshold_with_fpr_below(MAX_FPR_QUARANTINE, 0.99), MIN_QUARANTINE_THRESHOLD)
suspect = min(max(lowest_threshold_with_fpr_below(MAX_FPR_SUSPECT, 0.5), MIN_SUSPECT_THRESHOLD), quarantine)

print(f"Suspect threshold    : {suspect:.2f}")
print(f"Quarantine threshold : {quarantine:.2f}")

# ---------------------------------------------------------------
# 5. The three decisions on each set
# ---------------------------------------------------------------


def decision(score):
    if score >= quarantine:
        return "QUARANTINE"
    if score >= suspect:
        return "SUSPICIOUS"
    return "ACCEPTED"


for name in scores:
    table = pd.DataFrame(
        {
            "class": np.where(labels[name] == 1, "phishing", "legitimate"),
            "decision": [decision(s) for s in scores[name]],
        }
    )
    counts = pd.crosstab(table["class"], table["decision"]).reindex(
        columns=["ACCEPTED", "SUSPICIOUS", "QUARANTINE"], fill_value=0
    )
    print(f"\nDecisions on the {name} set (number of emails):")
    print(counts.to_string())

print("\nGood: legitimate emails ACCEPTED, phishing emails QUARANTINE.")
print("Bad : phishing ACCEPTED (missed) or legitimate QUARANTINE (false alarm).")

# ---------------------------------------------------------------
# 6. Save the thresholds and draw the curves
# ---------------------------------------------------------------

with open("models/thresholds.json", "w") as f:
    json.dump({"suspect": suspect, "quarantine": quarantine}, f, indent=2)

figure, axes = plt.subplots(1, 2, figsize=(11, 4))
for name, curve in curves.items():
    axes[0].plot(curve.index, curve["recall"], label=name)
    axes[1].plot(curve.index, curve["fpr"], label=name)
axes[0].set_title("Recall (phishing detected) vs threshold")
axes[1].set_title("False Positive Rate (legitimate blocked) vs threshold")
for axis in axes:
    axis.axvline(suspect, color="orange", linestyle="--", label="suspect")
    axis.axvline(quarantine, color="red", linestyle="--", label="quarantine")
    axis.set_xlabel("threshold")
    axis.legend()
plt.tight_layout()
plt.savefig("results/threshold_curves.png")
plt.close()

print("\nSaved in models/thresholds.json and results/threshold_curves.png")