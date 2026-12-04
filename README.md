# MailShield

Intelligent phishing detection and prevention (IDS / IPS based on Machine Learning).

MailShield analyzes an email and the links it contains to estimate whether it is a phishing attempt. The project compares three Machine Learning models (Naive Bayes, SVM, Random Forest) and saves the best one.

**Authors:** Dhia Eddine Mellassi, Mohamed Chaibi

## Project status

- [x] Data preprocessing
- [x] Feature extraction (text, URLs, sender)
- [x] Training and comparison of three models
- [x] Generalization test on an external corpus
- [ ] Choice of the decision threshold
- [ ] Streamlit application: IDS module (risk score)
- [ ] IPS module (quarantine, blacklist, log)

The detailed results are in [report_step2.md](report_step2.md).

## Safety rule

No real phishing email is sent to anyone. We only use public corpora and we never open the links of phishing emails. The emails are read as text by a Python program.

## Installation

Python 3.11 or newer is required.

```
python -m venv venv
venv\Scripts\activate
pip install pandas scikit-learn matplotlib beautifulsoup4 nltk joblib streamlit notebook
```

On Linux or macOS, replace the second line with `source venv/bin/activate`.

## Usage

Run the scripts in this order:

1. `python download_data.py` downloads the legitimate emails (SpamAssassin).
2. Download the phishing emails of the Jose Nazario corpus by hand (https://monkey.org/~jose/phishing/) and put them in `data/raw`: `phishing0.mbox`, `phishing1.mbox`, `phishing2.mbox`, `phishing3.mbox` and `phishing-2025`.
3. `python prepare_data.py` reads and cleans the emails, then creates `data/train.csv`, `data/test.csv` and `data/external.csv`.
4. `python train_models.py` trains and compares the models, then saves the best one in `models/best_model.joblib`. The tables and charts are created in `results/`.

## Files

| File | Role |
|---|---|
| `download_data.py` | downloads the legitimate emails |
| `prepare_data.py` | reading, cleaning and splitting of the data |
| `features.py` | computation of the features (URLs, sender) |
| `train_models.py` | training, comparison and saving of the best model |
| `report_step2.md` | progress report |

## Data

- Legitimate emails: [SpamAssassin Public Corpus](https://spamassassin.apache.org/old/publiccorpus/)
- Phishing emails: Jose Nazario corpus, https://monkey.org/~jose/phishing/

The data is not included in this repository because it is too large.