from core.config import IMPORTANT_KEYWORDS, PROMO_KEYWORDS
from dateutil import parser
from datetime import datetime


def is_promotional(email: dict) -> bool:
    """Detect promotional emails using content keywords and sender hints."""
    text = (" ".join([email.get("subject",""), email.get("snippet","")]) or "").lower()
    sender = (email.get("from","") or "").lower()
    for k in PROMO_KEYWORDS:
        if k in text:
            return True
    from core.config import PROMO_SENDER_HINTS
    return any(h in sender for h in PROMO_SENDER_HINTS)

def filter_by_timeframe(emails: list, hours: int) -> list:
    """Keep emails whose date is within the last `hours` hours."""
    now = datetime.utcnow()
    kept = []
    for e in emails:
        try:
            dt = parser.parse(e.get("date"))
        except Exception:
            continue
        delta = now - dt.replace(tzinfo=None)
        if delta.total_seconds() <= hours * 3600:
            kept.append(e)
    return kept

def keyword_score(text: str) -> int:
    t = (text or '').lower()
    score = 0
    for k in IMPORTANT_KEYWORDS:
        if k in t:
            score += 3
    for k in PROMO_KEYWORDS:
        if k in t:
            score -= 2
    return score

def recency_score(date_str: str) -> int:
    if not date_str:
        return 0
    try:
        d = parser.parse(date_str)
    except Exception:
        return 0
    delta = datetime.utcnow() - d.replace(tzinfo=None)
    hours = delta.total_seconds() / 3600.0
    if hours < 1:
        return 3
    if hours < 24:
        return 2
    if hours < 168:
        return 1
    return 0

def score_email(email: dict) -> int:
    base = 5
    # Include subject + snippet + sender in the text
    text = ' '.join([
        email.get('subject', ''),
        email.get('snippet', ''),
        email.get('from', '')   # ✅ Added sender field
    ])
    k = keyword_score(text)
    r = recency_score(email.get('date'))
    s = base + k + r
    s = max(1, min(10, int(round(s))))
    return s
