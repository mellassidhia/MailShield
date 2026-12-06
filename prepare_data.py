# prepare_data.py
# Step 1: read the emails, clean them and create the CSV files.
#
# Output:
#   data/train.csv    -> 80% of the emails (to train the models)
#   data/test.csv     -> 20% of the emails (to test the models)
#   data/external.csv -> another corpus (for the generalization test)
#
# Labels: 0 = legitimate, 1 = phishing

import email
import mailbox
import os
import random
import re
import tarfile
from urllib.parse import urlparse

import pandas as pd
from bs4 import BeautifulSoup
from sklearn.model_selection import train_test_split

RAW_FOLDER = "data/raw"
ENRON_FILE = "enron_mail_20150507.tgz"
ENRON_SAMPLE_SIZE = 3000
FILE_EXTENSIONS = {"pdf", "txt", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "jpg", "jpeg", "png", "gif", "zip", "csv", "html", "htm", "php"}

# ---------------------------------------------------------------
# 1. Read one email
# ---------------------------------------------------------------


def decode_bytes(data, charset):
    """Turns bytes into text (without crashing on an unknown charset)."""
    try:
        return data.decode(charset or "utf-8", errors="ignore")
    except LookupError:
        return data.decode("utf-8", errors="ignore")


def host_of_url(url):
    try:
        return (urlparse(url).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return ""


def host_of_shown_text(text):
    text = text.strip().lower()
    if re.match(r"https?://", text):
        return host_of_url(text)
    if re.fullmatch(r"(www\.)?[a-z0-9-]+(\.[a-z0-9-]+)+(/\S*)?", text):
        host = text.split("/")[0].removeprefix("www.")
        if host.split(".")[-1] not in FILE_EXTENSIONS:
            return host
    return ""


def same_site(host_a, host_b):
    return host_a == host_b or host_a.endswith("." + host_b) or host_b.endswith("." + host_a)


def html_to_text(html):
    """Removes the HTML tags. Returns the text, the links (href) found and the number of misleading links."""
    soup = BeautifulSoup(html, "html.parser")
    links = []
    mismatches = 0
    for anchor in soup.find_all("a", href=True):
        links.append(anchor["href"])
        shown_host = host_of_shown_text(anchor.get_text(" "))
        real_host = host_of_url(anchor["href"])
        if shown_host and real_host and not same_site(shown_host, real_host):
            mismatches += 1
    return soup.get_text(" "), links, mismatches


def extract_body(msg):
    """Returns the text of the email, the list of its links (URLs) and the number of misleading links."""
    pieces = []
    links = []
    mismatches = 0
    for part in msg.walk():
        part_type = part.get_content_type()
        if part_type not in ("text/plain", "text/html"):
            continue
        content = part.get_payload(decode=True)
        if content is None:
            continue
        text = decode_bytes(content, part.get_content_charset())
        if part_type == "text/html":
            text, html_links, html_mismatches = html_to_text(text)
            links += html_links
            mismatches += html_mismatches
        else:
            links += re.findall(r"https?://[^\s<>\"']+", text)
        pieces.append(text)
    links = [link for link in links if link.startswith("http")]  # keep only http/https
    return " ".join(pieces), links, mismatches


def read_email(msg, label, source):
    """Turns one email into one row of data."""
    body, links, mismatches = extract_body(msg)
    return {
        "sender": str(msg.get("From", "")),
        "reply_to": str(msg.get("Reply-To", "")),
        "subject": str(msg.get("Subject", "")),
        "body": body,
        "links": " ".join(links),  # the URLs, separated by a space
        "link_mismatch": mismatches,
        "label": label,
        "source": source,
    }


# ---------------------------------------------------------------
# 2. Read the corpora
# ---------------------------------------------------------------


def read_ham_folder(folder_name):
    """Legitimate SpamAssassin emails: one file = one email."""
    rows = []
    folder_path = os.path.join(RAW_FOLDER, folder_name)
    for file_name in os.listdir(folder_path):
        if file_name == "cmds":  # technical file, not an email
            continue
        with open(os.path.join(folder_path, file_name), "rb") as f:
            msg = email.message_from_binary_file(f)
        rows.append(read_email(msg, 0, folder_name))
    return rows


def read_enron_ham(file_name, sample_size):
    """Enron legitimate emails: a random sample read directly from the archive."""
    generator = random.Random(42)
    chosen = []
    seen = 0
    with tarfile.open(os.path.join(RAW_FOLDER, file_name), "r|gz") as archive:
        for member in archive:
            parts = member.name.split("/")
            if not member.isfile() or len(parts) < 3 or parts[-2] not in ("inbox", "_sent_mail"):
                continue
            if len(chosen) < sample_size:
                chosen.append(archive.extractfile(member).read())
            else:
                slot = generator.randint(0, seen)
                if slot < sample_size:
                    chosen[slot] = archive.extractfile(member).read()
            seen += 1
    print(f"  Enron: {seen} emails found, {len(chosen)} sampled")
    return [read_email(email.message_from_bytes(data), 0, "enron") for data in chosen]


def read_phishing_mbox(file_name):
    """Nazario phishing emails: one mbox file contains many emails."""
    rows = []
    for msg in mailbox.mbox(os.path.join(RAW_FOLDER, file_name)):
        rows.append(read_email(msg, 1, file_name))
    return rows


# ---------------------------------------------------------------
# 3. Clean
# ---------------------------------------------------------------


def clean(df):
    """Removes extra spaces, empty emails and duplicates."""
    # several spaces -> one space
    df["body"] = df["body"].apply(lambda t: re.sub(r"\s+", " ", t).strip())
    df["subject"] = df["subject"].apply(lambda t: re.sub(r"\s+", " ", t).strip())

    before = len(df)
    df = df[df["body"].str.len() > 20]  # empty or almost empty emails
    df = df.drop_duplicates(subset=["subject", "body"])  # duplicates
    print(f"  cleaning: {before} -> {len(df)} emails")
    return df.reset_index(drop=True)


# ---------------------------------------------------------------
# 4. Main program
# ---------------------------------------------------------------


def main():
    print("Reading the legitimate emails...")
    ham = read_ham_folder("easy_ham")
    external_ham = read_ham_folder("easy_ham_2")

    enron = []
    if os.path.exists(os.path.join(RAW_FOLDER, ENRON_FILE)):
        print("Reading the Enron emails (this can take a few minutes)...")
        enron = read_enron_ham(ENRON_FILE, ENRON_SAMPLE_SIZE)
    else:
        print("Enron archive not found in data/raw, skipping it")

    print("Reading the phishing emails...")
    phishing = []
    for name in ["phishing0.mbox", "phishing1.mbox", "phishing2.mbox", "phishing3.mbox"]:
        phishing += read_phishing_mbox(name)
    external_phishing = read_phishing_mbox("phishing-2025")

    print("Cleaning the main corpus:")
    main_corpus = clean(pd.DataFrame(ham + enron + phishing))
    print("Cleaning the external corpus:")
    external = clean(pd.DataFrame(external_ham + external_phishing))

    names = {0: "legitimate", 1: "phishing"}
    print("\nNumber of emails per class (main corpus):")
    print(main_corpus["label"].value_counts().rename(names))
    print("\nNumber of emails per class (external corpus):")
    print(external["label"].value_counts().rename(names))

    # 80% / 20% split, keeping the same proportion of classes (stratify)
    train, test = train_test_split(
        main_corpus, test_size=0.2, stratify=main_corpus["label"], random_state=42
    )

    train.to_csv("data/train.csv", index=False)
    test.to_csv("data/test.csv", index=False)
    external.to_csv("data/external.csv", index=False)
    print(f"\nFiles created: train ({len(train)}), test ({len(test)}), external ({len(external)})")


if __name__ == "__main__":
    main()