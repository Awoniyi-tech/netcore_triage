"""
CRM & SLA Lookup
================
Stands in for a real Salesforce/CRM API call. The interface (function
signature, return shape) is written the way a real API wrapper would be, so
swapping this for a genuine Salesforce REST call later means changing only
this file — nothing downstream in the pipeline needs to change.

To go live: replace `_load_crm()` with an authenticated request to your CRM's
REST API, keep the same return shape.
"""

import json
import os
from datetime import datetime, timezone

CRM_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         'mock_data', 'crm.json')


def _load_crm():
    with open(CRM_PATH) as f:
        return json.load(f)


def find_client_by_name(extracted_company_name: str):
    """
    Fuzzy-match an extracted company name (from the email parser) against
    CRM records and their known aliases. Returns None if no confident match.
    """
    if not extracted_company_name:
        return None

    name_lower = extracted_company_name.strip().lower()
    for record in _load_crm():
        candidates = [record['company_name']] + record.get('company_aliases', [])
        for c in candidates:
            if c.lower() in name_lower or name_lower in c.lower():
                return record
    return None


def get_sla_status(client_record: dict, incident_opened_at: datetime = None):
    """
    Given a matched client record, return how many minutes remain before
    their SLA is breached for this incident.
    """
    if incident_opened_at is None:
        incident_opened_at = datetime.now(timezone.utc)

    sla_minutes = client_record['sla_minutes']
    elapsed = (datetime.now(timezone.utc) - incident_opened_at).total_seconds() / 60
    remaining = round(sla_minutes - elapsed, 1)

    return {
        "sla_minutes_total": sla_minutes,
        "minutes_elapsed": round(elapsed, 1),
        "minutes_remaining": remaining,
        "breached": remaining < 0,
        "is_vip": client_record['tier'] == 'VIP',
    }
