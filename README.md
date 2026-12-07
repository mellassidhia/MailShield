# MailShield

Intelligent phishing detection and prevention (IDS / IPS based on Machine Learning).

MailShield analyzes an email and the links it contains to estimate whether it is a phishing attempt. The project compares three Machine Learning models (Naive Bayes, SVM, Random Forest) and saves the best one.

**Authors:** Dhia Eddine Mellassi, Mohamed Chaibi

## Project status

- [x] Data preprocessing
- [x] Feature extraction (text, URLs, sender)
- [x] Training and comparison of three models
- [x] Generalization test on an external corpus
- [x] Choice of the decision thresholds
- [x] IDS/IPS engine (risk score, clues, quarantine, blacklist, log)
- [x] Streamlit application (analysis, dashboard, history, blacklist)
- [x] Instant analysis of an email (paste or upload, result in milliseconds)

## Safety rule

No real phishing email is sent to anyone. We only use public corpora and we never open the links of phishing emails. The emails are read as text by a Python program.

## Installation

Python 3.11 or newer is required.

```
python -m venv venv
venv\Scripts\activate
pip install pandas scikit-learn matplotlib beautifulsoup4 nltk joblib streamlit reportlab notebook
```

On Linux or macOS, replace the second line with `source venv/bin/activate`.

## Usage

Run the scripts in this order:

1. `python download_data.py` downloads the legitimate emails (SpamAssassin).
2. Download the phishing emails of the Jose Nazario corpus by hand (https://monkey.org/~jose/phishing/) and put them in `data/raw`: `phishing0.mbox`, `phishing1.mbox`, `phishing2.mbox`, `phishing3.mbox` and `phishing-2025`.
3. Download the Enron email archive (https://www.cs.cmu.edu/~enron/enron_mail_20150507.tar.gz) and save it as `data/raw/enron_mail_20150507.tgz`. Do not unpack it. It adds more varied legitimate emails to the training data.
4. `python prepare_data.py` reads and cleans the emails, then creates `data/train.csv`, `data/test.csv` and `data/external.csv`.
5. `python train_models.py` trains and compares the models, then saves the best one in `models/best_model.joblib`. The tables and charts are created in `results/`.
6. `python choose_threshold.py` chooses the suspect and quarantine thresholds and saves them in `models/thresholds.json`.
7. `streamlit run app.py` starts the application. You can also analyze one email from the command line: `python shield.py sample_emails/phishing.eml`.

## Files

| File | Role |
|---|---|
| `download_data.py` | downloads the legitimate emails |
| `prepare_data.py` | reading, cleaning and splitting of the data |
| `features.py` | computation of the features (URLs, sender) |
| `train_models.py` | training, comparison and saving of the best model |
| `choose_threshold.py` | choice of the suspect and quarantine thresholds |
| `shield.py` | IDS/IPS engine: score, clues, decision, blacklist and log |
| `pdf_report.py` | PDF report of one analysis |
| `app.py` | Streamlit application |
| `sample_emails/` | fabricated test emails (legitimate, phishing, spear phishing) |

## Data

- Legitimate emails: [SpamAssassin Public Corpus](https://spamassassin.apache.org/old/publiccorpus/)
- Phishing emails: Jose Nazario corpus, https://monkey.org/~jose/phishing/

The data is not included in this repository because it is too large.