import os
from dotenv import load_dotenv
load_dotenv()

# ===== LangSmith / LangChain tracing (LLM-only) =====
# Put your LangSmith key in .env as: LANGCHAIN_API_KEY=lsv2_xxx
# Optionally set LANGCHAIN_PROJECT=MailMind-Dev (or -Prod).
LANGCHAIN_TRACING_V2 = os.getenv("LANGCHAIN_TRACING_V2", "true")
LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY", "")
LANGCHAIN_PROJECT = os.getenv("LANGCHAIN_PROJECT", "MailMind-Dev")

if LANGCHAIN_TRACING_V2.lower() == "true" and LANGCHAIN_API_KEY:
    # Enable tracing for LangChain objects (your ChatGoogleGenerativeAI calls).
    # This will trace ONLY LLM calls unless you add @traceable to other code.
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = LANGCHAIN_API_KEY
    os.environ["LANGCHAIN_PROJECT"] = LANGCHAIN_PROJECT

# ===== App/UI =====
APP_TITLE = os.getenv("APP_TITLE", "📧 MailMind — Gmail AI Assistant")

# ===== Timezone =====
TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")  # Default to IST

# ===== Performance / Gmail fetch =====
GMAIL_BATCH_SIZE = int(os.getenv("GMAIL_BATCH_SIZE", "50"))  # up to 100 per batch
GMAIL_LIST_FIELDS = "messages(id,threadId),nextPageToken"
GMAIL_GET_FIELDS = "id,threadId,internalDate,snippet,payload/headers"

# ===== AI Provider / Models =====
AI_PROVIDER = os.getenv("AI_PROVIDER", "gemini")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", "512"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.2"))

# ===== Gmail / OAuth Scopes =====
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/gmail.modify",
]

# ===== Prioritizer keywords =====
IMPORTANT_KEYWORDS = [
    # Already present
    "urgent", "asap", "important", "deadline",
    "action required", "request", "follow up", "invoice",

    # Work & Deadlines
    "meeting", "schedule", "reschedule", "appointment",
    "minutes of meeting", "MoM", "task", "update", "reminder",

    # Academic / Exams
    "exam", "results", "assignment", "submission", "project", "lab",

    # Finance & Payments
    "bill", "payment", "receipt", "transaction",
    "bank", "statement", "salary", "scholarship", "refund",

    # Security & Authentication
    "otp", "password reset", "security alert",
    "verification", "confirm", "confirmation",

    # Official / Job Related
    "offer letter", "joining", "interview", "shortlisted",
    "selected", "recruitment", "placement", "application"
]

PROMO_KEYWORDS = [
    # Already present
    "unsubscribe", "sale", "offer", "promotion",
    "newsletter", "deal",

    # Marketing & Shopping
    "discount", "coupon", "limited time", "exclusive",
    "flash sale", "shop now", "buy 1 get 1", "clearance",

    # Subscriptions & Ads
    "subscribe", "subscription", "ad", "advertisement",
    "campaign", "special price", "voucher", "bonus",

    # Entertainment / Non-essential
    "movie tickets", "concert", "event", "lottery",
    "spin & win", "gaming", "win big", "cashback"
]

# ===== Promotional filtering configuration =====
PROMO_SENDER_HINTS = [
    # Already present
    "no-reply", "noreply", "newsletter", "marketing", "offers", "promo",

    # Common marketing domains
    "mailer", "campaign", "ads", "deals", "sales", "support@", "info@", "mail@timesjobs.com",

    # E-commerce / shopping
    "amazon", "flipkart", "myntra", "ajio", "snapdeal", "ebay",

    # Travel & Booking promos
    "makemytrip", "yatra", "goibibo", "booking.com", "airlines",

    # Entertainment & Social
    "spotify", "netflix", "hotstar", "zomato", "swiggy", "bookmyshow",

    "hello.strat@e.nymag.com", "LinkedIn", "MSN", "foundit"
]
