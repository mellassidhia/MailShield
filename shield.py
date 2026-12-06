import csv
import email
import json
import os
import re
import sys
import time
from datetime import datetime

import joblib
import pandas as pd

from features import emails_to_features
from prepare_data import read_email

# ---------------------------------------------------------------
# 1. Paths and settings
# ---------------------------------------------------------------

MODEL_PATH = "models/best_model.joblib"
THRESHOLDS_PATH = "models/thresholds.json"
BLACKLIST_PATH = "data/blacklist.json"
LOG_PATH = "data/analysis_log.csv"
LOG_COLUMNS = ["time", "sender", "subject", "score_percent", "decision", "num_links", "clues"]

# ---------------------------------------------------------------
# 2. Load the model and the thresholds
# ---------------------------------------------------------------

model = joblib.load(MODEL_PATH)
with open(THRESHOLDS_PATH) as f:
    thresholds = json.load(f)


# ---------------------------------------------------------------
# 3. Read an email
# ---------------------------------------------------------------


def parse_email(raw_email):
    if isinstance(raw_email, bytes):
        message = email.message_from_bytes(raw_email)
    else:
        message = email.message_from_string(raw_email)
    row = read_email(message, 0, "live")
    row["subject"] = re.sub(r"\s+", " ", row["subject"]).strip()
    row["body"] = re.sub(r"\s+", " ", row["body"]).strip()
    return row


# ---------------------------------------------------------------
# 4. Blacklist
# ---------------------------------------------------------------


def load_blacklist():
    if not os.path.exists(BLACKLIST_PATH):
        return []
    with open(BLACKLIST_PATH) as f:
        return json.load(f)


def save_blacklist(urls):
    os.makedirs(os.path.dirname(BLACKLIST_PATH), exist_ok=True)
    with open(BLACKLIST_PATH, "w") as f:
        json.dump(list(dict.fromkeys(urls)), f, indent=2)


def is_blocked(url):
    return url.strip() in load_blacklist()


# ---------------------------------------------------------------
# 5. Score, decision and clues
# ---------------------------------------------------------------


def decide(score):
    if score >= thresholds["quarantine"]:
        return "QUARANTINE"
    if score >= thresholds["suspect"]:
        return "SUSPICIOUS"
    return "ACCEPTED"


def find_clues(features, blocked_links):
    clues = []
    if blocked_links:
        clues.append("A link is already in the blacklist")
    if features["link_mismatch"] > 0:
        clues.append("A link shows one address but leads to another")
    if features["url_has_ip"]:
        clues.append("A link uses an IP address instead of a domain name")
    if features["url_has_at"]:
        clues.append("A link contains the @ symbol")
    if features["url_no_https"]:
        clues.append("A link does not use HTTPS")
    if features["url_suspicious_words"] > 0:
        clues.append("Links contain suspicious words (login, verify, secure, update, account)")
    if features["url_num_subdomains"] >= 3:
        clues.append("A link has many subdomains")
    if features["url_num_hyphens"] >= 3:
        clues.append("A link domain has many hyphens")
    if features["url_max_length"] > 75:
        clues.append("A link is very long")
    if features["sender_name_mismatch"]:
        clues.append("The displayed sender name does not match the sender domain")
    if features["reply_to_mismatch"]:
        clues.append("The reply address is from a different domain than the sender")
    if features["subject_urgency_words"] > 0:
        clues.append("The subject contains urgency words")
    if features["uppercase_ratio"] > 0.3:
        clues.append("The text contains many capital letters")
    if features["exclamation_ratio"] > 0.01:
        clues.append("The text contains many exclamation marks")
    return clues


# ---------------------------------------------------------------
# 6. IDS: detection
# ---------------------------------------------------------------


def detect_email(raw_email, use_blacklist=True):
    start = time.perf_counter()
    row = parse_email(raw_email)
    features = emails_to_features(pd.DataFrame([row]))
    score = float(model.predict_proba(features)[0, 1])

    links = list(dict.fromkeys(row["links"].split()))
    blacklist = load_blacklist() if use_blacklist else []
    blocked_links = [link for link in links if link in blacklist]

    decision = decide(score)
    if blocked_links:
        decision = "QUARANTINE"

    return {
        "sender": row["sender"],
        "subject": row["subject"],
        "score_percent": round(score * 100, 1),
        "decision": decision,
        "clues": find_clues(features.iloc[0], blocked_links),
        "links": links,
        "blocked_links": blocked_links,
        "new_blacklisted_links": [],
        "analysis_ms": round((time.perf_counter() - start) * 1000, 1),
    }


# ---------------------------------------------------------------
# 7. IPS: prevention and log
# ---------------------------------------------------------------


def write_log(result):
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    is_new_file = not os.path.exists(LOG_PATH)
    with open(LOG_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new_file:
            writer.writerow(LOG_COLUMNS)
        writer.writerow(
            [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                result["sender"],
                result["subject"],
                result["score_percent"],
                result["decision"],
                len(result["links"]),
                " | ".join(result["clues"]),
            ]
        )


def apply_prevention(result):
    if result["decision"] == "QUARANTINE":
        blacklist = load_blacklist()
        result["new_blacklisted_links"] = [link for link in result["links"] if link not in blacklist]
        save_blacklist(blacklist + result["new_blacklisted_links"])
    write_log(result)
    return result


def analyze_email(raw_email):
    return apply_prevention(detect_email(raw_email))


# ---------------------------------------------------------------
# 8. History
# ---------------------------------------------------------------


def read_history():
    if not os.path.exists(LOG_PATH):
        return pd.DataFrame(columns=LOG_COLUMNS)
    return pd.read_csv(LOG_PATH).fillna("")


def read_quarantine():
    history = read_history()
    return history[history["decision"] == "QUARANTINE"]


def reset_demo():
    for path in (BLACKLIST_PATH, LOG_PATH):
        if os.path.exists(path):
            os.remove(path)


# ---------------------------------------------------------------
# 9. Command line: python shield.py email.eml
# ---------------------------------------------------------------

if __name__ == "__main__":
    with open(sys.argv[1], "rb") as f:
        result = analyze_email(f.read())
    print(f"From     : {result['sender']}")
    print(f"Subject  : {result['subject']}")
    print(f"Risk     : {result['score_percent']}%")
    print(f"Decision : {result['decision']}")
    for clue in result["clues"]:
        print(f"  - {clue}")
    for link in result["blocked_links"]:
        print(f"  Blocked link: {link}")
    for link in result["new_blacklisted_links"]:
        print(f"  Added to the blacklist: {link}")