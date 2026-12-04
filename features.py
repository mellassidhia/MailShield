import re
from email.utils import parseaddr
from urllib.parse import urlparse

import pandas as pd

SUSPICIOUS_URL_WORDS = ["login", "verify", "secure", "update", "account"]
# English and French urgency words
URGENCY_WORDS = ["urgent", "immediately", "immédiatement", "suspended", "suspendu", "expire", "important"]

# The numeric columns used by the models
NUMBER_COLUMNS = [
    "num_links",
    "url_avg_length",
    "url_max_length",
    "url_has_ip",
    "url_has_at",
    "url_num_subdomains",
    "url_num_hyphens",
    "url_no_https",
    "url_suspicious_words",
    "sender_name_mismatch",
    "reply_to_mismatch",
    "subject_urgency_words",
    "uppercase_ratio",
    "exclamation_ratio",
]


def domain_of(url):
    """Returns the domain name of a URL (e.g. 'www.paypal.com')."""
    try:
        return (urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def is_ip_address(domain):
    """True if the domain is an IP address (e.g. 192.168.1.1)."""
    return re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", domain) is not None


def url_features(links_text):
    """Features of the links. 'links_text' = the URLs separated by a space."""
    links = links_text.split()
    if not links:
        return {
            "num_links": 0, "url_avg_length": 0, "url_max_length": 0,
            "url_has_ip": 0, "url_has_at": 0, "url_num_subdomains": 0,
            "url_num_hyphens": 0, "url_no_https": 0, "url_suspicious_words": 0,
        }

    domains = [domain_of(link) for link in links]
    lengths = [len(link) for link in links]

    return {
        "num_links": len(links),
        "url_avg_length": sum(lengths) / len(links),
        "url_max_length": max(lengths),
        "url_has_ip": int(any(is_ip_address(d) for d in domains)),
        "url_has_at": int(any("@" in link for link in links)),
        "url_num_subdomains": max(max(d.count(".") - 1, 0) for d in domains),
        "url_num_hyphens": max(d.count("-") for d in domains),
        "url_no_https": int(any(link.startswith("http://") for link in links)),
        "url_suspicious_words": sum(w in link.lower() for link in links for w in SUSPICIOUS_URL_WORDS),
    }


def address_domain(full_address):
    """'Paypal <a@evil.ru>' -> 'evil.ru'"""
    _, address = parseaddr(full_address)
    if "@" not in address:
        return ""
    return address.split("@")[-1].lower()


def sender_features(sender, reply_to, subject, body):
    """Features of the sender, the subject and the text."""
    display_name, _ = parseaddr(sender)
    domain = address_domain(sender)

    # The displayed name (e.g. 'PayPal') does not appear in the domain (e.g. 'evil.ru')
    name_words = [w for w in re.findall(r"[a-z]+", display_name.lower()) if len(w) > 3]
    sender_name_mismatch = int(len(name_words) > 0 and not any(w in domain for w in name_words))

    # The reply address (Reply-To) belongs to another domain than the sender
    reply_domain = address_domain(reply_to)
    reply_to_mismatch = int(reply_domain != "" and reply_domain != domain)

    # Urgency words in the subject
    urgency_words = sum(w in subject.lower() for w in URGENCY_WORDS)

    # Proportion of capital letters and exclamation marks in the text
    letters = [c for c in body if c.isalpha()]
    uppercase_ratio = sum(c.isupper() for c in letters) / len(letters) if letters else 0
    exclamation_ratio = body.count("!") / max(len(body), 1)

    return {
        "sender_name_mismatch": sender_name_mismatch,
        "reply_to_mismatch": reply_to_mismatch,
        "subject_urgency_words": urgency_words,
        "uppercase_ratio": uppercase_ratio,
        "exclamation_ratio": exclamation_ratio,
    }


def add_features(df):
    """Adds all the feature columns to a table of emails."""
    df = df.fillna("").reset_index(drop=True)
    rows = []
    for _, mail in df.iterrows():
        row = url_features(mail["links"])
        row.update(sender_features(mail["sender"], mail["reply_to"], mail["subject"], mail["body"]))
        rows.append(row)
    return pd.concat([df, pd.DataFrame(rows)], axis=1)