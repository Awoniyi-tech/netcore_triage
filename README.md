# NetCore Triage: Autonomous AIOps Agent

NetCore Triage is a fully automated **AIOps (Artificial Intelligence for IT Operations)** agent built for enterprise network environments. 

It is designed to slash network downtime by completely automating the incident response pipeline. The system autonomously ingests alert emails, queries CRM databases to identify affected customers, correlates network logs in real-time, and utilizes a **RAG Agent** to fetch precise resolution steps from the engineering knowledge base.

## 🚀 System Design & Production Architecture
I build end-to-end systems, combining Data Science, Data Engineering, and robust Systems Design. NetCore Triage features:
- **Autonomous RAG Agent:** Dynamically queries Markdown knowledge bases (e.g., OSPF neighbor downs, WAN link flaps) to provide exact triage steps to engineers.
- **Automated Data Pipeline:** Parses raw emails, correlates high-velocity telemetry data, and pushes alerts directly to Slack without human intervention.
- **CRM Integration:** Programmatically looks up customer SLA tiers to prioritize network faults dynamically based on business impact.

## 🛠️ Tech Stack
- **AI/Agents:** Retrieval-Augmented Generation (RAG), Autonomous Workflows
- **Systems & Data Eng:** Slack API Integration, CRM Mock Databases, Real-time Data Parsing
- **Language:** Python
