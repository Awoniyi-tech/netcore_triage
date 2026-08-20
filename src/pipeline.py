"""
Triage Pipeline — Orchestration
================================
Ties every stage together, in the order described in the original brief:

  1. Parse the incoming email (company, tone, symptom)
  2. Look up the client in CRM + check their SLA clock
  3. Correlate with recent monitoring alerts for their router
  4. Run the RAG troubleshooting agent against real documentation
  5. Post a ready-to-go summary to Slack for a human engineer to act on

Each stage is a separate module so any one piece (e.g. swapping the mock CRM
for a real Salesforce API) can change without touching the others.
"""

from datetime import datetime, timezone
from email_parser import parse_email
from crm_lookup import find_client_by_name, get_sla_status
from log_correlator import get_recent_alerts_for_router, summarize_root_cause
from rag_agent import get_recommended_fix
from slack_notifier import post_triage_summary, is_configured as slack_configured


def run_triage(email_text: str, incident_opened_at: datetime = None, post_to_slack: bool = True):
    result = {"stages_completed": []}

    # Stage 1: Parse email
    parsed = parse_email(email_text)
    result['parsed_email'] = parsed
    result['stages_completed'].append('email_parsed')

    # Stage 2: CRM + SLA lookup
    client = find_client_by_name(parsed.get('company_name'))
    if not client:
        result['error'] = f"No CRM match found for company: {parsed.get('company_name')}"
        result['client'] = None
        result['sla'] = None
        return result

    result['client'] = client
    result['stages_completed'].append('crm_matched')

    sla = get_sla_status(client, incident_opened_at)
    result['sla'] = sla
    result['stages_completed'].append('sla_checked')

    # Stage 3: Correlate monitoring alerts
    alerts = get_recent_alerts_for_router(client['router_id'])
    root_cause = summarize_root_cause(alerts)
    result['alerts'] = alerts
    result['root_cause'] = root_cause
    result['stages_completed'].append('alerts_correlated')

    if not root_cause:
        result['fix'] = None
        return result

    # Stage 4: RAG troubleshooting recommendation
    primary_alert = root_cause['primary']
    fix = get_recommended_fix(
        error_code=primary_alert['error_code'],
        raw_message=primary_alert['raw_message'],
        router_model=client['router_model'],
    )
    result['fix'] = fix
    result['stages_completed'].append('fix_recommended')

    # Stage 5: Human-in-the-loop notification
    if post_to_slack and slack_configured():
        sent = post_triage_summary(result)
        result['slack_notified'] = sent
        if sent:
            result['stages_completed'].append('slack_notified')
    else:
        result['slack_notified'] = False

    return result
