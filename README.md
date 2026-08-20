# NetCore Triage Agent

An AI triage system for a managed IT/network provider. A panicked, messy
client email comes in — the system figures out who they are, checks their
SLA clock, correlates it against real monitoring alerts, retrieves the
correct troubleshooting procedure, and hands a ready-to-go summary to a
human engineer in Slack. What used to take 45 minutes of manual
cross-referencing happens in seconds.

> **What's mocked vs. real, stated upfront:** the CRM and monitoring-alert
> data are mock JSON files (standing in for Salesforce/SolarWinds), clearly
> labeled as such. The email parsing, RAG retrieval, fix synthesis, and
> Slack notification logic are all real, functioning code — not mocked —
> and would work unchanged against a real CRM/monitoring API.

---

## The pipeline

```
 Raw client email
      │
      ▼
 [ email_parser.py ]    Extracts company, tone, symptom (Gemini, with
      │                 rule-based fallback if no API key set)
      ▼
 [ crm_lookup.py ]      Matches company → account, checks VIP tier + SLA clock
      │                 (mocked CRM — same interface a real Salesforce
      │                  API wrapper would use)
      ▼
 [ log_correlator.py ]  Pulls recent monitoring alerts for that client's
      │                 router, reasons about which is the true root cause
      │                 vs. a downstream symptom
      ▼
 [ rag_agent.py ]       TF-IDF retrieval over real troubleshooting docs +
      │                 Gemini synthesis of a specific, grounded fix
      ▼
 [ slack_notifier.py ]  Posts a ready-to-go summary to #urgent-support for
                         a human engineer to act on (human-in-the-loop —
                         this never auto-replies to the client itself)
```

## Why the RAG documentation matters most

The knowledge_base/ docs are real, technically accurate network
troubleshooting procedures — OSPF neighbor-down diagnosis, high-CPU root
causing, WAN link-down triage, interface-flap correlation. This is the part
that actually requires real networking knowledge (HCIA/HCIP-level), not just
LLM fluency — an agent that retrieves and reasons over *correct* documentation
is doing something meaningfully different from one that just sounds
technical. Swapping these docs for your organization's real internal
runbooks is the entire "customization" story for a client pitch.

---

## Project structure

```
netcore_triage/
├── src/
│   ├── api.py               Flask API (port 5001)
│   ├── pipeline.py          Orchestrates all 5 stages
│   ├── email_parser.py      Stage 1 — Gemini extraction + rule-based fallback
│   ├── crm_lookup.py        Stage 2 — mock CRM + SLA clock logic
│   ├── log_correlator.py    Stage 3 — mock monitoring alert correlation
│   ├── rag_agent.py         Stage 4 — TF-IDF retrieval + Gemini synthesis
│   └── slack_notifier.py    Stage 5 — human-in-the-loop Slack webhook
├── mock_data/
│   ├── crm.json              4 mock client accounts (2 VIP, 2 Standard)
│   └── monitoring_alerts.json Mock alerts correlating to those accounts
├── knowledge_base/           Real troubleshooting documentation (RAG source)
│   ├── ospf_neighbor_down.md
│   ├── high_cpu.md
│   ├── wan_link_down.md
│   └── interface_flap.md
├── requirements.txt
└── .env.example
```

---

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Add GEMINI_API_KEY (free tier) and SLACK_WEBHOOK_URL (free, 2-min setup)
```

Both are optional — the pipeline runs and produces a correct result without
either key (rule-based email parsing, and the doc's own "Recommended
immediate action" section used directly instead of an LLM-synthesized one).
Adding the keys upgrades quality, it doesn't unlock functionality that was
previously broken.

### Run it

```bash
python src/api.py
# then POST to http://localhost:5001/triage:
# {"email_text": "...", "post_to_slack": true}
```

Or run the pipeline directly without the API:
```bash
cd src && python3 -c "
from pipeline import run_triage
print(run_triage('Hi, this is GTBank, our internet is down!!!'))
"
```

---

## Verified test scenarios

| Client | Tier | True root cause | Retrieved doc | Correct? |
|---|---|---|---|---|
| GTBank | VIP (15 min SLA) | Interface flap → OSPF drop | `interface_flap.md` | ✅ |
| Zenith Traders | Standard (120 min SLA) | WAN link down | `wan_link_down.md` | ✅ |

Both run end-to-end with no API keys configured, using the rule-based
fallback path — proving the system degrades gracefully rather than failing
outright when a key is missing.

---

## Honest limitations (same standard as the rest of this portfolio)

- Retrieval is TF-IDF, not embeddings — fine for 4 documents, would need
  FAISS/Chroma + real embeddings to scale to a real runbook library of
  hundreds of documents.
- CRM/monitoring data is mocked. A real deployment would replace
  `crm_lookup.py`'s `_load_crm()` and `log_correlator.py`'s `_load_alerts()`
  with authenticated API calls — the rest of the pipeline is unaffected.
- Company-name matching is substring/alias-based, not fuzzy/typo-tolerant.
  Good enough for a demo, would want proper fuzzy matching (e.g.
  `rapidfuzz`) in production.
