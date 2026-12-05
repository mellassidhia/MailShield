from pathlib import Path

import pandas as pd

import shield

# ---------------------------------------------------------------
# 1. Analyze every fabricated email (without using the blacklist)
# ---------------------------------------------------------------

rows = []
for folder in ["legitimate", "phishing", "spear_phishing"]:
    for path in sorted(Path("sample_emails", folder).glob("*.eml")):
        result = shield.detect_email(path.read_bytes(), use_blacklist=False)
        rows.append(
            {
                "type": folder,
                "file": path.name,
                "subject": result["subject"][:45],
                "risk_percent": result["score_percent"],
                "decision": result["decision"],
            }
        )

table = pd.DataFrame(rows)

# ---------------------------------------------------------------
# 2. Results
# ---------------------------------------------------------------

print(table.to_string(index=False))

summary = pd.crosstab(table["type"], table["decision"]).reindex(
    columns=["ACCEPTED", "SUSPICIOUS", "QUARANTINE"], fill_value=0
)
print("\nDecisions per type of email:")
print(summary.to_string())

table.to_csv("results/sample_results.csv", index=False)
print("\nSaved in results/sample_results.csv")
