"""
Email Intake & Parsing
=======================
Extracts structured signal from a raw, messy client email: which company
sent it, how urgent/angry the tone is, and what the technical symptom
sounds like in plain language (before it's correlated against real monitoring
alerts).

Uses Gemini's free tier. Falls back to a simple rule-based extractor if no
GEMINI_API_KEY is set, so the pipeline stays testable without a key.
"""

import os
import re
import json
import requests

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", None)

EXTRACTION_PROMPT = """You are an intake parser for a network operations center.
Given a client email, extract ONLY a JSON object with these exact keys:
- "company_name": the company name mentioned, or null if none found
- "tone": one of "angry", "urgent", "neutral"
- "symptom": a short plain-English description of the technical problem
- "urgency_signal": true if the email suggests this is business-critical/down-right-now, else false

Return ONLY the JSON object, no other text, no markdown fences.

Email:
\"\"\"{email_text}\"\"\"
"""


def _gemini_extract(email_text: str):
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
    )
    prompt = EXTRACTION_PROMPT.format(email_text=email_text)
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    resp = requests.post(url, json=payload, timeout=15)
    resp.raise_for_status()
    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    text = re.sub(r'^```json\s*|\s*```$', '', text.strip())
    return json.loads(text)


def _rule_based_extract(email_text: str):
    """
    Simple fallback: keyword matching, no API key required.
    Company name is matched against known CRM aliases directly, rather than
    guessing from capitalization (which false-positives on words like
    "Subject" or "Dear" in email headers/greetings).
    """
    lower = email_text.lower()

    angry_words = ['furious', 'unacceptable', 'terrible', 'angry', '!!!', 'asap now']
    urgent_words = ['down', 'urgent', 'critical', 'immediately', 'right now', "can't"]

    tone = "neutral"
    if any(w in lower for w in angry_words):
        tone = "angry"
    elif any(w in lower for w in urgent_words):
        tone = "urgent"

    urgency_signal = any(w in lower for w in ['down', 'critical', 'urgent', 'immediately'])

    symptom = "internet/network connectivity issue"
    if 'slow' in lower:
        symptom = "network performance degradation"
    elif 'down' in lower or "can't connect" in lower or "no internet" in lower:
        symptom = "network/connectivity outage"

    company_name = _match_known_company(email_text)

    return {
        "company_name": company_name,
        "tone": tone,
        "symptom": symptom,
        "urgency_signal": urgency_signal,
    }


def _match_known_company(email_text: str):
    """Search the email for any known CRM company name or alias directly."""
    try:
        from crm_lookup import _load_crm
        lower = email_text.lower()
        for record in _load_crm():
            candidates = [record['company_name']] + record.get('company_aliases', [])
            for c in candidates:
                if c.lower() in lower:
                    return record['company_name']
    except Exception:
        pass
    return None


def parse_email(email_text: str):
    if GEMINI_API_KEY:
        try:
            return _gemini_extract(email_text)
        except Exception as e:
            print(f"[email_parser] Gemini extraction failed ({e}), falling back to rule-based.")
    return _rule_based_extract(email_text)
