"""
Slack Notifier — Human-in-the-Loop
====================================
Posts the triaged incident to an internal Slack channel via an Incoming
Webhook (free, ~2 minutes to set up, no bot/app review needed).

Setup:
  1. Go to https://api.slack.com/apps -> Create New App -> From scratch
  2. Enable "Incoming Webhooks", add a webhook to your #urgent-support channel
  3. Copy the webhook URL into your .env as SLACK_WEBHOOK_URL

This is deliberately NOT an auto-reply to the client — it hands a ready-to-go
triage summary to a human engineer, who decides what happens next. That's
the "human-in-the-loop" design: the system does the reasoning, a person
makes the call.
"""

import os
import requests

SLACK_WEBHOOK_URL = os.environ.get("SLACK_WEBHOOK_URL", None)


def is_configured():
    return bool(SLACK_WEBHOOK_URL)


def post_triage_summary(triage_result: dict):
    """
    Formats and posts a triage result to Slack. Returns True if sent.
    triage_result is the full dict produced by pipeline.run_triage().
    """
    if not is_configured():
        return False

    client = triage_result.get('client') or {}
    sla = triage_result.get('sla') or {}
    root_cause = triage_result.get('root_cause') or {}
    fix = triage_result.get('fix') or {}

    vip_tag = "🚨 VIP" if sla.get('is_vip') else "Standard"
    company = client.get('company_name', 'Unknown company')
    error_code = (root_cause.get('primary') or {}).get('error_code', 'unknown')
    sla_remaining = sla.get('minutes_remaining', 'N/A')

    text = (
        f"*{vip_tag} Client Alert: {company}*\n"
        f"Error: `{error_code}`  |  SLA remaining: *{sla_remaining} min*\n\n"
        f"*Suggested fix:*\n{fix.get('recommendation', 'No recommendation available.')}\n\n"
        f"_Source doc: {fix.get('source_doc', 'n/a')} (match {fix.get('match_score', 'n/a')})_"
    )

    payload = {"text": text}
    try:
        resp = requests.post(SLACK_WEBHOOK_URL, json=payload, timeout=10)
        resp.raise_for_status()
        return True
    except Exception as e:
        print(f"[Slack] Failed to post: {e}")
        return False
