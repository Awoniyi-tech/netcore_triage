"""
Log / Alert Correlator
======================
Stands in for querying a real monitoring platform (SolarWinds, NetPulse,
Zabbix, etc.). Given a router_id, finds any monitoring alerts fired for that
device within a recent window, and ranks them by severity so the most
critical underlying error is surfaced first — this matters because a single
root-cause fault (e.g. a bad cable) often triggers multiple alert types at
once (interface flap + OSPF down), and the triage agent should reason about
the root cause, not just the loudest alert.
"""

import json
import os
from datetime import datetime, timedelta, timezone

ALERTS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            'mock_data', 'monitoring_alerts.json')

SEVERITY_RANK = {"critical": 0, "warning": 1, "info": 2}


def _load_alerts():
    with open(ALERTS_PATH) as f:
        return json.load(f)


def get_recent_alerts_for_router(router_id: str, window_minutes: int = 10):
    """
    Return all monitoring alerts for this router within the recent window,
    sorted with the most severe first. In this mock dataset, alert
    timestamps are static, so the "window" check is illustrative — in a
    live system this would filter against real current time.
    """
    alerts = [a for a in _load_alerts() if a['router_id'] == router_id]
    alerts.sort(key=lambda a: SEVERITY_RANK.get(a['severity'], 9))
    return alerts


def summarize_root_cause(alerts: list):
    """
    Given a list of correlated alerts for one router, identify the most
    likely root-cause error code to hand to the RAG troubleshooting agent.
    Prefers a routing/control-plane symptom that co-occurs with a physical
    symptom, since the physical one is usually the true root cause.
    """
    if not alerts:
        return None

    codes = {a['error_code'] for a in alerts}

    # Known causal patterns: physical/link issues usually precede and cause
    # the routing-protocol symptom, so route the physical one to RAG first.
    if 'INTERFACE-FLAP' in codes and 'OSPF-NEIGHBOR-DOWN' in codes:
        primary = next(a for a in alerts if a['error_code'] == 'INTERFACE-FLAP')
        related = [a for a in alerts if a['error_code'] != primary['error_code']]
        return {"primary": primary, "related": related,
                "note": "Interface flap detected alongside OSPF drop — "
                        "treating physical layer as likely root cause."}

    return {"primary": alerts[0], "related": alerts[1:], "note": None}
