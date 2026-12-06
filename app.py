import pandas as pd
import streamlit as st

import shield
from features import address_domain, domain_of

# ---------------------------------------------------------------
# 1. Page setup
# ---------------------------------------------------------------

st.set_page_config(page_title="MailShield", page_icon="🛡️")
st.title("MailShield")
st.caption("Phishing detection (IDS) and prevention (IPS)")

# ---------------------------------------------------------------
# 2. Sidebar
# ---------------------------------------------------------------

with st.sidebar:
    st.header("Settings")
    st.write(f"Suspect threshold: {shield.thresholds['suspect'] * 100:.0f}%")
    st.write(f"Quarantine threshold: {shield.thresholds['quarantine'] * 100:.0f}%")
    st.divider()
    confirm_reset = st.checkbox("I want to reset the demo")
    if st.button("Reset blacklist and history", disabled=not confirm_reset):
        shield.reset_demo()
        st.success("Blacklist and history cleared")

# ---------------------------------------------------------------
# 3. Show the result of an analysis
# ---------------------------------------------------------------


def show_result(result):
    st.text(f"From: {result['sender']}\nSubject: {result['subject']}")
    st.metric("Risk score", f"{result['score_percent']}%")
    st.progress(min(int(result["score_percent"]), 100))
    st.caption(f"Analyzed in {result['analysis_ms']} ms")

    if result["decision"] == "QUARANTINE":
        st.error("QUARANTINE: the email is blocked and its links are blacklisted")
    elif result["decision"] == "SUSPICIOUS":
        st.warning("SUSPICIOUS: be careful with this email")
    else:
        st.success("ACCEPTED: the email can go to the inbox")

    st.subheader("Clues found")
    if result["clues"]:
        st.markdown("\n".join(f"- {clue}" for clue in result["clues"]))
    else:
        st.write("No rule-based clue found. The score comes mainly from the wording of the email.")

    if result["links"]:
        st.subheader("Links in the email")
        st.code("\n".join(result["links"]), language=None)
    for link in result["blocked_links"]:
        st.error(f"Blocked link (already in the blacklist): {link}")
    for link in result["new_blacklisted_links"]:
        st.warning(f"Added to the blacklist: {link}")


# ---------------------------------------------------------------
# 4. Tabs
# ---------------------------------------------------------------

tab_analyze, tab_dashboard, tab_history, tab_blacklist = st.tabs(
    ["Analyze an email", "Dashboard", "History", "Blacklist"]
)

with tab_analyze:
    uploaded_file = st.file_uploader("Upload an email (.eml or .txt)", type=["eml", "txt"])
    pasted_email = st.text_area("Or paste the raw email here", height=250)

    if st.button("Analyze", type="primary"):
        raw_email = uploaded_file.read() if uploaded_file is not None else pasted_email
        if not raw_email:
            st.warning("Upload or paste an email first.")
        else:
            show_result(shield.analyze_email(raw_email))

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
        st.bar_chart(counts)

        st.subheader("Risk score of each analysis over time")
        scores_over_time = history.assign(time=pd.to_datetime(history["time"])).set_index("time")["score_percent"]
        st.line_chart(scores_over_time)

        st.subheader("Distribution of the risk scores")
        score_ranges = pd.cut(history["score_percent"], bins=range(0, 101, 10), include_lowest=True)
        distribution = score_ranges.value_counts(sort=False)
        distribution.index = distribution.index.astype(str)
        st.bar_chart(distribution)

        st.subheader("Top sender domains of suspicious and quarantined emails")
        flagged = history[history["decision"] != "ACCEPTED"]
        sender_domains = flagged["sender"].apply(address_domain).replace("", pd.NA).dropna().value_counts().head(10)
        if sender_domains.empty:
            st.info("No suspicious or quarantined email yet.")
        else:
            st.bar_chart(sender_domains)

        st.subheader("Top domains of blacklisted links")
        link_domains = pd.Series([domain_of(url) for url in shield.load_blacklist()], dtype="object")
        link_domains = link_domains.replace("", pd.NA).dropna().value_counts().head(10)
        if link_domains.empty:
            st.info("The blacklist is empty.")
        else:
            st.bar_chart(link_domains)

with tab_history:
    st.subheader("All analyses")
    history = shield.read_history()
    if history.empty:
        st.info("No email analyzed yet.")
    else:
        st.dataframe(history.iloc[::-1], hide_index=True)

    st.subheader("Quarantined emails")
    quarantine = shield.read_quarantine()
    if quarantine.empty:
        st.info("No email in quarantine.")
    else:
        st.dataframe(quarantine.iloc[::-1], hide_index=True)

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