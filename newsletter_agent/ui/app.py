import streamlit as st
import sys
import os

# Add parent directory to path to allow importing modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from newsletters.registry import (
    init_db, register, get_all, get_feed, save_summary,
    add_topic, get_topics, delete_topic,
    save_topic_digest, get_topic_digests,
)
from gmail.reader import get_service, fetch_emails, fetch_recent_emails
from agent.summarizer import summarize, classify_emails, summarize_topic
from auth.gmail_auth import get_credentials

st.set_page_config(page_title="Newsletter Feed", page_icon="📰", layout="wide")
init_db()

st.title("📰 Newsletter Feed")

# ── Sidebar ──────────────────────────────────────────────
with st.sidebar:
    # Newsletter management
    st.header("➕ Add Newsletter")
    new_sender = st.text_input("Sender email")
    new_name = st.text_input("Display name")
    if st.button("Register"):
        register(new_sender, new_name)
        st.success(f"Tracking {new_sender}")

    st.divider()

    # Interests
    st.header("🎯 Your Interests")
    user_interests = st.text_area(
        "Describe your interests so summaries focus on what matters to you",
        placeholder="e.g. AI/ML, startups, product management, climate tech…",
        key="user_interests",
    )

    st.divider()

    # Topic management
    st.header("🗂️ Topics")
    existing_topics = get_topics()
    for tname, tdesc in existing_topics:
        col_t, col_x = st.columns([4, 1])
        with col_t:
            st.markdown(f"**{tname}**" + (f" — _{tdesc}_" if tdesc else ""))
        with col_x:
            if st.button("✕", key=f"del_{tname}"):
                delete_topic(tname)
                st.rerun()

    with st.expander("Add topic"):
        topic_name = st.text_input("Topic name", key="new_topic_name")
        topic_desc = st.text_input("Description (optional)", key="new_topic_desc")
        if st.button("Add Topic"):
            if topic_name.strip():
                add_topic(topic_name.strip(), topic_desc.strip())
                st.rerun()

    st.divider()

    # Tracked senders
    st.header("📬 Tracked Senders")
    for sender, name in get_all():
        st.markdown(f"- **{name}** `{sender}`")

    st.divider()

    # Actions
    if st.button("🔄 Generate Topic Digests", type="primary"):
        topics_list = [t[0] for t in get_topics()]
        if not topics_list:
            st.warning("Add at least one topic first.")
        else:
            creds = get_credentials()
            service = get_service(creds)
            with st.spinner("Fetching recent newsletters..."):
                # Fetch from tracked senders (last 24h worth)
                all_emails = []
                for sender, name in get_all():
                    emails = fetch_emails(service, sender, max_results=3)
                    all_emails.extend(emails)

            if not all_emails:
                st.warning("No emails found from tracked senders.")
            else:
                with st.spinner(f"Classifying {len(all_emails)} email(s) into topics..."):
                    classification = classify_emails(all_emails, topics_list)
                    print(f"📊 Classification: { {k: len(v) for k, v in classification.items()} }")

                with st.spinner("Generating topic digests..."):
                    for topic, indices in classification.items():
                        topic_emails = [all_emails[i] for i in indices if i < len(all_emails)]
                        if topic_emails:
                            digest = summarize_topic(topic, topic_emails, interests=user_interests)
                            subjects = [e["subject"] for e in topic_emails]
                            save_topic_digest(topic, digest, len(topic_emails), subjects)

                st.success("Topic digests generated!")

    # Keep legacy single-email summarize button
    if st.button("📧 Summarize Per-Email (legacy)"):
        creds = get_credentials()
        service = get_service(creds)
        newsletters = get_all()
        with st.spinner("Fetching and summarizing..."):
            for sender, name in newsletters:
                emails = fetch_emails(service, sender, max_results=1)
                for email in emails:
                    summary = summarize(email["subject"], email["body"], interests=user_interests)
                    save_summary(sender, email["subject"], summary)
        st.success("Feed updated!")


# ── Main Feed ────────────────────────────────────────────
tab_topics, tab_emails = st.tabs(["🗂️ Topic Digests", "📧 Per-Email Feed"])

with tab_topics:
    digests = get_topic_digests()
    if not digests:
        st.info("No topic digests yet. Add topics and click 'Generate Topic Digests'.")

    for topic_name, summary, email_count, source_subjects, created_at in digests:
        with st.container(border=True):
            col1, col2 = st.columns([5, 1])
            with col1:
                st.markdown(f"### 🗂️ {topic_name}")
                st.caption(f"📅 {created_at[:16]} · {email_count} source(s)")
            st.markdown(summary)
            with st.expander("Sources"):
                for subj in source_subjects:
                    st.markdown(f"- {subj}")

with tab_emails:
    feed = get_feed()
    if not feed:
        st.info("No per-email summaries yet.")

    for sender, subject, summary, fetched_at in feed:
        with st.container(border=True):
            col1, col2 = st.columns([5, 1])
            with col1:
                st.markdown(f"### {subject}")
                st.caption(f"📮 `{sender}` · {fetched_at[:16]}")
            st.markdown(summary)
