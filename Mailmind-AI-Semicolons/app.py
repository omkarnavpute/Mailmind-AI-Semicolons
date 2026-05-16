import os
from datetime import datetime
from zoneinfo import ZoneInfo
from io import BytesIO

import streamlit as st
from dotenv import load_dotenv
import pandas as pd

from core.logger import setup_logger
logger = setup_logger(__name__)

from core.config import APP_TITLE
from services.mail_client import MailClient
from services.prioritizer import score_email  # is_promotional, filter_by_timeframe no longer needed here
from providers.ai_provider import AIProvider

load_dotenv()

st.set_page_config(page_title=APP_TITLE, layout="wide")
st.title(APP_TITLE)

# ---------------------- HELPER FUNCTIONS ----------------------
def export_emails_to_excel(emails_list: list[dict]) -> BytesIO:
    """
    Export emails to Excel file with sender, subject, time, and body.
    Returns a BytesIO object ready for download.
    """
    data = []
    for e in emails_list:
        data.append({
            "From": e.get("from", "(unknown)"),
            "Subject": e.get("subject", "(no subject)"),
            "Date": e.get("date_local") or e.get("date") or "-",
            "Body": e.get("body") or e.get("snippet", ""),
            "Score": e.get("score", 0)
        })
    
    df = pd.DataFrame(data)
    
    # Create Excel file in memory
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Emails')
        
        # Optional: Format columns for better readability
        worksheet = writer.sheets['Emails']
        worksheet.column_dimensions['A'].width = 25
        worksheet.column_dimensions['B'].width = 40
        worksheet.column_dimensions['C'].width = 25
        worksheet.column_dimensions['D'].width = 50
        worksheet.column_dimensions['E'].width = 10
    
    output.seek(0)
    return output

# ---------------------- SIDEBAR ----------------------
col1, col2, col3 = st.sidebar.columns([1, 3, 1])
with col2:
    st.image("assets/gmail_logo.jpg", width=100)

# ---- Filtering Controls ----
st.sidebar.markdown("### Filtering")
hide_promotions = st.sidebar.checkbox(
    "Hide promotional emails",
    value=True,
    help="Filter newsletters/offers/promotions using Gmail categories"
)
time_unit = st.sidebar.selectbox(
    "Time-based Filtering",
    ["Off", "Hours", "Days"],
    index=2,
    help="Use Gmail newer_than to fetch only recent emails"
)
time_value = st.sidebar.number_input("How many?", min_value=1, max_value=720, value=24, step=1)

def build_gmail_query() -> str | None:
    parts: list[str] = []
    if time_unit == "Hours":
        parts.append(f"newer_than:{int(time_value)}h")
    elif time_unit == "Days":
        parts.append(f"newer_than:{int(time_value)}d")
    if hide_promotions:
        parts.append("-category:promotions")
    return " ".join(parts) if parts else None

st.sidebar.markdown("### Gmail OAuth Setup")
client_secret_upload = st.sidebar.file_uploader(
    "📎 Upload client_secret.json (OAuth 2.0 Desktop app)", type="json"
)
max_fetch = st.sidebar.number_input(
    "📩 Max emails to fetch", min_value=10, max_value=500, value=50, step=10
)
top_n = st.sidebar.slider("📌 Show top N emails", 1, 50, 10)

# ---------------------- INIT CLIENT ----------------------
emails: list[dict] = []
client: MailClient | None = None

if client_secret_upload:
    st.session_state.client = MailClient(client_secret_upload=client_secret_upload)

if "client" in st.session_state:
    client = st.session_state.client

# ---------------------- FETCH EMAILS ----------------------
if client:
    try:
        gmail_q = build_gmail_query()
        # Uses fast headers path under the hood
        emails = client.fetch_emails(limit=int(max_fetch), q=gmail_q)

        try:
            profile = client._ensure_credentials().users().getProfile(userId="me").execute()
            st.sidebar.success(f"✅ Logged in as: {profile.get('emailAddress')}")
        except Exception:
            st.sidebar.warning("⚠️ Not logged in yet.")
    except Exception as e:
        st.error(f"❌ Error fetching emails: {e}")

# ---------------------- SCORING + SORT ----------------------
for e in emails:
    e["score"] = score_email(e)

def _sort_key(e: dict) -> tuple[int, float]:
    score = e.get("score", 0)
    # Prefer local date (IST) if present; fallback to UTC "date"
    date_str = e.get("date_local") or e.get("date")
    ts = 0.0
    if date_str:
        try:
            # Support both "...Z" and offset forms
            ts = datetime.fromisoformat(date_str.replace("Z", "+00:00")).timestamp()
        except Exception:
            ts = 0.0
    return (score, ts)

emails_sorted = sorted(emails, key=_sort_key, reverse=True)
emails_display = emails_sorted[:top_n]

# ---------------------- BULK EXPORT SECTION ----------------------
if emails_display:
    st.markdown("---")
    col_export_all = st.columns([1, 4])
    with col_export_all[0]:
        try:
            excel_file = export_emails_to_excel(emails_display)
            st.download_button(
                label="📊 Export All to Excel",
                data=excel_file,
                file_name=f"emails_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="dl_all",
                use_container_width=False
            )
        except Exception as err:
            st.error(f"❌ Error exporting all emails: {err}")
    st.markdown("---")


# ---------------------- CUSTOM STYLES ----------------------
st.markdown(
    """
<style>
    .stButton>button {
        border-radius: 20px;
        padding: 6px 16px;
        font-weight: 500;
        margin-top: 6px;
        margin-bottom: 6px;
    }
    .summarize-btn button {
        background-color: #34a853; color: white;
    }
    .summarize-btn button:hover {
        background-color: #2c8c47; color: white;
    }
    .draft-btn button {
        background-color: #fbbc05; color: black;
    }
    .draft-btn button:hover {
        background-color: #e0a800; color: black;
    }
    .send-btn button {
        background-color: #1a73e8; color: white;
    }
    .send-btn button:hover {
        background-color: #1558b0; color: white;
    }
    .export-btn button {
        background-color: #ea4335; color: white;
    }
    .export-btn button:hover {
        background-color: #c5221f; color: white;
    }
    .full-mail-btn button {
        background-color: #9c27b0; color: white;
    }
    .full-mail-btn button:hover {
        background-color: #7b1fa2; color: white;
    }
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------- DASHBOARD ----------------------
for e in emails_display:
    subject = e.get("subject") or "(no subject)"
    score = e.get("score", 0)
    with st.expander(f"📩 {subject} — Score: {score}"):
        st.markdown(f"**From:** {e.get('from', '(unknown)')}")
        # Prefer IST date if present
        st.markdown(f"**Date:** {e.get('date_local') or e.get('date') or '-'}")
        st.markdown("**Snippet:**")
        st.write(e.get("snippet", ""))

        # --- AI Summaries ---
        if "summaries" not in st.session_state:
            st.session_state["summaries"] = {}

        col1, col2, col3, col4 = st.columns([1, 1, 1, 1])

        with col1:
            if st.button("📝 Summarize", key=f"summ_{e['id']}"):
                try:
                    provider = AIProvider()
                    summary = provider.summarize_email(
                        e.get("subject", ""),
                        e.get("snippet", "")
                    )
                    st.session_state["summaries"][e["id"]] = summary
                except Exception as gen_err:
                    st.error(f"AI error: {gen_err}")

        if e["id"] in st.session_state["summaries"]:
            st.markdown("**AI Summary:**")
            st.info(st.session_state["summaries"][e["id"]])

        # --- Draft Replies ---
        if "drafts" not in st.session_state:
            st.session_state["drafts"] = {}

        with col2:
            if st.button("✍️ Draft Reply", key=f"draft_{e['id']}"):
                try:
                    provider = AIProvider()
                    body_for_ai = e.get("body") or e.get("snippet", "")
                    draft = provider.draft_reply(e.get("subject", ""), body_for_ai)
                    st.session_state["drafts"][e["id"]] = draft
                except Exception as gen_err:
                    st.error(f"AI error: {gen_err}")

            if e["id"] in st.session_state["drafts"]:
                draft_text = st.text_area(
                    "✍️ Edit Draft",
                    value=st.session_state["drafts"][e["id"]],
                    height=150,
                    key=f"draft_text_{e['id']}"
                )

                if st.button("📤 Send Reply", key=f"send_{e['id']}"):
                    try:
                        result = client.send_reply(
                            to_email=e.get("from", ""),
                            subject=e.get("subject", ""),
                            body_text=draft_text,
                            thread_id=e.get("threadId", ""),
                        )
                        st.success(f"✅ Reply sent! Gmail ID: {result['id']}")
                        del st.session_state["drafts"][e["id"]]
                    except Exception as send_err:
                        st.error(f"❌ Error sending reply: {send_err}")

        with col3:
            if st.button("📄 Show Full Mail", key=f"full_{e['id']}"):
                try:
                    full = client.get_full_message(e.get("id"))
                    st.session_state.setdefault("full_mail", {})[e["id"]] = full
                except Exception as err:
                    st.error(f"Error fetching full mail: {err}")

            if e.get("id") in st.session_state.get("full_mail", {}):
                st.markdown("**Full Mail (plain text):**")
                st.text_area(
                    "Full Mail",
                    value=st.session_state["full_mail"][e["id"]],
                    height=300,
                    key=f"fullarea_{e['id']}"
                )

        with col4:
            try:
                excel_file = export_emails_to_excel([e])
                st.download_button(
                    label="📊 Export to Excel",
                    data=excel_file,
                    file_name=f"email_{e.get('id', 'unknown')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"export_dl_{e['id']}",
                    use_container_width=False
                )
            except Exception as export_err:
                st.error(f"❌ Error exporting to Excel: {export_err}")

