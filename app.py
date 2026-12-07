import html
import os

import pandas as pd
import streamlit as st

import pdf_report
import shield
from features import address_domain, domain_of

# ---------------------------------------------------------------
# 1. Page setup and style
# ---------------------------------------------------------------

st.set_page_config(page_title="MailShield", page_icon="🛡️", layout="wide")

COLORS = {"ACCEPTED": "#22c55e", "SUSPICIOUS": "#f59e0b", "QUARANTINE": "#ef4444"}
ACCENT = "#6366f1"

STYLE = """
<style>
.block-container {padding-top: 2rem; max-width: 1200px;}
#MainMenu, footer, header {visibility: hidden;}

.hero {
    padding: 28px 32px; margin-bottom: 24px; border-radius: 20px;
    background: linear-gradient(135deg, #312e81 0%, #1e1b4b 45%, #0f172a 100%);
    border: 1px solid #3b3f7a;
}
.hero h1 {margin: 0; font-size: 2.4rem; font-weight: 800; letter-spacing: -0.5px;
    background: linear-gradient(90deg, #ffffff, #a5b4fc);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;}
.hero p {margin: 6px 0 0 0; color: #a5b4fc; font-size: 1.05rem;}

.card {
    background: #131a2f; border: 1px solid #232c4a; border-radius: 16px;
    padding: 22px 24px; margin-bottom: 16px;
}
.card h4 {margin: 0 0 12px 0; font-size: 0.8rem; font-weight: 700;
    letter-spacing: 1.2px; text-transform: uppercase; color: #8b93b8;}
.mail-line {margin: 2px 0; font-size: 1rem; color: #e6e9f5; word-break: break-word;}
.mail-line span {color: #8b93b8; display: inline-block; width: 78px;}

.badge {
    display: inline-block; padding: 6px 16px; border-radius: 999px;
    font-weight: 800; font-size: 0.85rem; letter-spacing: 1px;
}
.score {font-size: 3.4rem; font-weight: 800; line-height: 1; margin: 12px 0 4px 0;}
.verdict {color: #c7cbe6; margin-top: 10px;}

.gauge {position: relative; height: 12px; border-radius: 999px; margin: 22px 0 8px 0;
    background: linear-gradient(90deg, #22c55e 0%, #f59e0b 50%, #ef4444 100%);}
.gauge .needle {position: absolute; top: -6px; width: 6px; height: 24px; border-radius: 3px;
    background: #ffffff; box-shadow: 0 0 0 3px #0b1020;}
.gauge .mark {position: absolute; top: 14px; font-size: 0.7rem; color: #8b93b8; transform: translateX(-50%);}
.gauge-space {height: 22px;}

.clue {display: flex; gap: 10px; align-items: flex-start; padding: 9px 12px; margin-bottom: 8px;
    background: #1a2240; border-left: 3px solid #f59e0b; border-radius: 8px; color: #e6e9f5;}
.link {font-family: monospace; font-size: 0.85rem; padding: 8px 12px; margin-bottom: 6px;
    background: #0f1428; border: 1px solid #232c4a; border-radius: 8px; color: #a5b4fc; word-break: break-all;}
.note {padding: 10px 14px; border-radius: 10px; margin-bottom: 8px; font-size: 0.92rem;}
.note.red {background: #3b1620; color: #fca5a5; border: 1px solid #7f1d1d;}
.note.orange {background: #3a2a12; color: #fcd34d; border: 1px solid #78350f;}

[data-testid="stMetric"] {
    background: #131a2f; border: 1px solid #232c4a; border-radius: 16px; padding: 16px 20px;
}
[data-testid="stMetricLabel"] {color: #8b93b8;}
[data-testid="stMetricValue"] {font-weight: 800;}

.stTabs [data-baseweb="tab-list"] {gap: 6px; border-bottom: 1px solid #232c4a;}
.stTabs [data-baseweb="tab"] {border-radius: 10px 10px 0 0; padding: 10px 18px; color: #8b93b8;}
.stTabs [aria-selected="true"] {color: #ffffff; background: #1a2240;}

.stButton > button {border-radius: 10px; font-weight: 600; padding: 8px 22px;}
.stButton > button[kind="primary"] {
    background: linear-gradient(90deg, #6366f1, #8b5cf6); border: none;
}
.stButton > button[kind="primary"]:hover {filter: brightness(1.12);}

[data-testid="stSidebar"] {background: #0f1428; border-right: 1px solid #232c4a;}
.chip {display: flex; justify-content: space-between; padding: 10px 14px; margin-bottom: 8px;
    background: #131a2f; border: 1px solid #232c4a; border-radius: 10px;}
.chip b {color: #ffffff;}
h3 {font-weight: 700 !important;}
</style>
"""

st.markdown(STYLE, unsafe_allow_html=True)
st.markdown(
    """
<div class="hero">
    <h1>🛡️ MailShield</h1>
    <p>Phishing detection (IDS) and prevention (IPS) powered by machine learning</p>
</div>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------
# 2. Sidebar
# ---------------------------------------------------------------

with st.sidebar:
    st.header("Settings")
    st.markdown(
        f"""
<div class="chip"><span>Suspect threshold</span><b>{shield.thresholds['suspect'] * 100:.0f}%</b></div>
<div class="chip"><span>Quarantine threshold</span><b>{shield.thresholds['quarantine'] * 100:.0f}%</b></div>
""",
        unsafe_allow_html=True,
    )
    st.divider()
    confirm_reset = st.checkbox("I want to reset the demo")
    if st.button("Reset blacklist and history", disabled=not confirm_reset):
        shield.reset_demo()
        st.success("Blacklist and history cleared")

# ---------------------------------------------------------------
# 3. Show the result of an analysis
# ---------------------------------------------------------------

VERDICTS = {
    "QUARANTINE": "The email is blocked and its links are blacklisted.",
    "SUSPICIOUS": "Be careful with this email.",
    "ACCEPTED": "The email can go to the inbox.",
}


def show_result(result):
    decision = result["decision"]
    color = COLORS[decision]
    score = min(float(result["score_percent"]), 100)
    suspect = shield.thresholds["suspect"] * 100
    quarantine = shield.thresholds["quarantine"] * 100

    left, right = st.columns([3, 2])

    with left:
        st.markdown(
            f"""
<div class="card">
    <h4>Email</h4>
    <div class="mail-line"><span>From</span>{html.escape(result['sender'])}</div>
    <div class="mail-line"><span>Subject</span>{html.escape(result['subject'])}</div>
</div>
""",
            unsafe_allow_html=True,
        )

        if result["clues"]:
            clues_html = "".join(f'<div class="clue">⚠️ <div>{html.escape(clue)}</div></div>' for clue in result["clues"])
        else:
            clues_html = '<div class="verdict">No rule-based clue found. The score comes mainly from the wording of the email.</div>'
        st.markdown(f'<div class="card"><h4>Clues found</h4>{clues_html}</div>', unsafe_allow_html=True)

    with right:
        st.markdown(
            f"""
<div class="card">
    <h4>Verdict</h4>
    <span class="badge" style="background:{color}22; color:{color}; border:1px solid {color};">{decision}</span>
    <div class="score" style="color:{color};">{result['score_percent']}%</div>
    <div style="color:#8b93b8;">risk score</div>
    <div class="gauge">
        <div class="needle" style="left:calc({score}% - 3px);"></div>
        <div class="mark" style="left:{suspect}%;">suspect</div>
        <div class="mark" style="left:{quarantine}%;">quarantine</div>
    </div>
    <div class="gauge-space"></div>
    <div class="verdict">{VERDICTS[decision]}</div>
    <div style="color:#8b93b8; font-size:0.8rem; margin-top:10px;">Analyzed in {result['analysis_ms']} ms</div>
</div>
""",
            unsafe_allow_html=True,
        )

    if result["links"] or result["blocked_links"] or result["new_blacklisted_links"]:
        links_html = "".join(f'<div class="link">{html.escape(link)}</div>' for link in result["links"])
        links_html += "".join(
            f'<div class="note red">Blocked link (already in the blacklist): {html.escape(link)}</div>'
            for link in result["blocked_links"]
        )
        links_html += "".join(
            f'<div class="note orange">Added to the blacklist: {html.escape(link)}</div>'
            for link in result["new_blacklisted_links"]
        )
        st.markdown(f'<div class="card"><h4>Links in the email</h4>{links_html}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------
# 4. Tabs
# ---------------------------------------------------------------

tab_analyze, tab_batch, tab_dashboard, tab_history, tab_blacklist = st.tabs(
    ["🔍 Analyze an email", "📦 Batch analysis", "📊 Dashboard", "🕘 History", "🚫 Blacklist"]
)

with tab_analyze:
    uploaded_file = st.file_uploader("Upload an email (.eml or .txt)", type=["eml", "txt"])
    pasted_email = st.text_area("Or paste the raw email here", height=200)

    if st.button("Analyze", type="primary"):
        raw_email = uploaded_file.read() if uploaded_file is not None else pasted_email
        if not raw_email:
            st.warning("Upload or paste an email first.")
        else:
            st.session_state["result"] = shield.analyze_email(raw_email)

    if "result" in st.session_state:
        result = st.session_state["result"]
        show_result(result)
        st.download_button(
            "Download the report (PDF)",
            pdf_report.make_pdf(result, shield.thresholds),
            file_name="mailshield_report.pdf",
            mime="application/pdf",
        )

with tab_batch:
    st.write("Analyze many emails at once. Every email is also added to the history, and quarantined links are blacklisted.")
    batch_files = st.file_uploader(
        "Upload several emails (.eml or .txt)", type=["eml", "txt"], accept_multiple_files=True
    )
    folder_path = st.text_input("Or type the path of a folder (its subfolders are included)")

    if st.button("Analyze all", type="primary"):
        emails = [(file.name, file.read()) for file in batch_files]
        if folder_path:
            if not os.path.isdir(folder_path):
                st.error("This folder does not exist.")
            else:
                for folder, _, names in os.walk(folder_path):
                    for name in sorted(names):
                        if name.lower().endswith((".eml", ".txt")):
                            with open(os.path.join(folder, name), "rb") as f:
                                emails.append((name, f.read()))

        if not emails:
            st.warning("Upload emails or type a folder path first.")
        else:
            rows = []
            progress = st.progress(0)
            for number, (name, raw_email) in enumerate(emails, start=1):
                result = shield.analyze_email(raw_email)
                rows.append(
                    {
                        "file": name,
                        "sender": result["sender"],
                        "subject": result["subject"],
                        "score_percent": result["score_percent"],
                        "decision": result["decision"],
                        "clues": " | ".join(result["clues"]),
                    }
                )
                progress.progress(number / len(emails))
            st.session_state["batch_results"] = pd.DataFrame(rows)

    if "batch_results" in st.session_state:
        batch_results = st.session_state["batch_results"]
        columns = st.columns(4)
        columns[0].metric("Emails analyzed", len(batch_results))
        for column, decision in zip(columns[1:], ["ACCEPTED", "SUSPICIOUS", "QUARANTINE"]):
            column.metric(decision.capitalize(), int((batch_results["decision"] == decision).sum()))
        st.dataframe(batch_results, hide_index=True)
        csv_column, pdf_column, _ = st.columns([1, 1, 2])
        csv_column.download_button(
            "Download the results (CSV)",
            batch_results.to_csv(index=False).encode("utf-8"),
            file_name="batch_results.csv",
            mime="text/csv",
        )
        pdf_column.download_button(
            "Download the report (PDF)",
            pdf_report.make_batch_pdf(batch_results, shield.thresholds),
            file_name="mailshield_batch_report.pdf",
            mime="application/pdf",
        )

with tab_dashboard:
    history = shield.read_history()
    if history.empty:
        st.info("No email analyzed yet.")
    else:
        decisions = ["ACCEPTED", "SUSPICIOUS", "QUARANTINE"]
        counts = history["decision"].value_counts().reindex(decisions, fill_value=0)

        columns = st.columns(4)
        columns[0].metric("Emails analyzed", len(history))
        for column, decision in zip(columns[1:], decisions):
            column.metric(decision.capitalize(), int(counts[decision]))

        st.subheader("Emails per decision")
        st.bar_chart(counts, color=ACCENT)

        st.subheader("Risk score of each analysis over time")
        scores_over_time = history.assign(time=pd.to_datetime(history["time"])).set_index("time")["score_percent"]
        st.line_chart(scores_over_time, color=ACCENT)

        st.subheader("Distribution of the risk scores")
        score_ranges = pd.cut(history["score_percent"], bins=range(0, 101, 10), include_lowest=True)
        distribution = score_ranges.value_counts(sort=False)
        distribution.index = distribution.index.astype(str)
        st.bar_chart(distribution, color=ACCENT)

        st.subheader("Top sender domains of suspicious and quarantined emails")
        flagged = history[history["decision"] != "ACCEPTED"]
        sender_domains = flagged["sender"].apply(address_domain).replace("", pd.NA).dropna().value_counts().head(10)
        if sender_domains.empty:
            st.info("No suspicious or quarantined email yet.")
        else:
            st.bar_chart(sender_domains, color=ACCENT)

        st.subheader("Top domains of blacklisted links")
        link_domains = pd.Series([domain_of(url) for url in shield.load_blacklist()], dtype="object")
        link_domains = link_domains.replace("", pd.NA).dropna().value_counts().head(10)
        if link_domains.empty:
            st.info("The blacklist is empty.")
        else:
            st.bar_chart(link_domains, color=ACCENT)

with tab_history:
    st.subheader("All analyses")
    history = shield.read_history()
    if history.empty:
        st.info("No email analyzed yet.")
    else:
        st.dataframe(history.iloc[::-1], hide_index=True)
        st.download_button(
            "Download the history (CSV)",
            history.to_csv(index=False).encode("utf-8"),
            file_name="history.csv",
            mime="text/csv",
        )

    st.subheader("Quarantined emails")
    quarantine = shield.read_quarantine()
    if quarantine.empty:
        st.info("No email in quarantine.")
    else:
        st.dataframe(quarantine.iloc[::-1], hide_index=True)
        st.download_button(
            "Download the quarantine (CSV)",
            quarantine.to_csv(index=False).encode("utf-8"),
            file_name="quarantine.csv",
            mime="text/csv",
        )

with tab_blacklist:
    st.subheader("Blacklisted links")
    blacklist = shield.load_blacklist()
    if blacklist:
        st.code("\n".join(blacklist), language=None)
    else:
        st.info("The blacklist is empty.")

    st.subheader("Check a link before opening it")
    link_to_check = st.text_input("Paste a link")
    if st.button("Check link") and link_to_check:
        if shield.is_blocked(link_to_check):
            st.error("Blocked: this link is in the blacklist and must not be opened.")
        else:
            st.success("This link is not in the blacklist.")