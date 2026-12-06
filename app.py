import streamlit as st

import shield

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

tab_analyze, tab_history, tab_blacklist = st.tabs(["Analyze an email", "History", "Blacklist"])

with tab_analyze:
    uploaded_file = st.file_uploader("Upload an email (.eml or .txt)", type=["eml", "txt"])
    pasted_email = st.text_area("Or paste the raw email here", height=250)

    if st.button("Analyze", type="primary"):
        raw_email = uploaded_file.read() if uploaded_file is not None else pasted_email
        if not raw_email:
            st.warning("Upload or paste an email first.")
        else:
            show_result(shield.analyze_email(raw_email))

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