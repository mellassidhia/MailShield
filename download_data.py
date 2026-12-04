import tarfile
import urllib.request
from pathlib import Path

URL = "https://spamassassin.apache.org/old/publiccorpus/"
FILES = ["20030228_easy_ham.tar.bz2", "20030228_easy_ham_2.tar.bz2"]

folder = Path("data/raw")
folder.mkdir(parents=True, exist_ok=True)

for name in FILES:
    path = folder / name
    print("Downloading", name)
    urllib.request.urlretrieve(URL + name, path)
    with tarfile.open(path, "r:bz2") as archive:
        archive.extractall(folder)

print("Done, look in the data/raw folder")