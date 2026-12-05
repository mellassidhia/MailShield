import email
import mailbox
import os
import random
import re
import tarfile

import pandas as pd
from bs4 import BeautifulSoup
from sklearn.model_selection import train_test_split

RAW_FOLDER = "data/raw"
ENRON_FILE = "enron_mail_20150507.tgz"
ENRON_SAMPLE_SIZE = 3000

# ---------------------------------------------------------------
# 1. Read one email
# ---------------------------------------------------------------


def decode_bytes(data, charset):
    """Turns bytes into text (without crashing on an unknown charset)."""
    try:
        return data.decode(charset or "utf-8", errors="ignore")
    except LookupError:
        return data.decode("utf-8", errors="ignore")


def html_to_text(html):
    """Removes the HTML tags. Returns the text and the links (href) found."""
    soup = BeautifulSoup(html, "html.parser")
    links = [a["href"] for a in soup.find_all("a", href=True)]
    return soup.get_text(" "), links


def extract_body(msg):
    """Returns the text of the email and the list of its links (URLs)."""
    pieces = []
    links = []
    for part in msg.walk():
        part_type = part.get_content_type()
        if part_type not in ("text/plain", "text/html"):
            continue
        content = part.get_payload(decode=True)
        if content is None:
            continue
        text = decode_bytes(content, part.get_content_charset())
        if part_type == "text/html":
            text, html_links = html_to_text(text)
            links += html_links
        links += re.findall(r"https?://[^\s<>\"']+", text)
        pieces.append(text)
    links = [link for link in links if link.startswith("http")]
    return " ".join(pieces), links


def read_email(msg, label, source):
    """Turns one email into one row of data."""
    body, links = extract_body(msg)
    return {
        "sender": str(msg.get("From", "")),
        "reply_to": str(msg.get("Reply-To", "")),
        "subject": str(msg.get("Subject", "")),
        "body": body,
        "links": " ".join(links),  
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
        if file_name == "cmds": 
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
    df["body"] = df["body"].apply(lambda t: re.sub(r"\s+", " ", t).strip())
    df["subject"] = df["subject"].apply(lambda t: re.sub(r"\s+", " ", t).strip())

    before = len(df)
    df = df[df["body"].str.len() > 20]  
    df = df.drop_duplicates(subset=["subject", "body"])  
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

    train, test = train_test_split(
        main_corpus, test_size=0.2, stratify=main_corpus["label"], random_state=42
    )

    train.to_csv("data/train.csv", index=False)
    test.to_csv("data/test.csv", index=False)
    external.to_csv("data/external.csv", index=False)
    print(f"\nFiles created: train ({len(train)}), test ({len(test)}), external ({len(external)})")


if __name__ == "__main__":
    main()