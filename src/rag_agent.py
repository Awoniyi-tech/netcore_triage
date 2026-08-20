"""
RAG Troubleshooting Agent
==========================
Retrieval: TF-IDF cosine similarity over the real troubleshooting markdown
docs in knowledge_base/. This is a lightweight, dependency-free retrieval
layer — swappable later for FAISS/Chroma + real embeddings without changing
anything downstream, if you want to scale past a handful of documents.

Generation: Gemini synthesizes a short, specific recommendation using ONLY
the retrieved document content — this is what makes it RAG rather than the
model just guessing from general training knowledge, and why the answers
here are technically grounded rather than plausible-sounding guesses.
"""

import os
import glob
import requests
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", None)
KB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       'knowledge_base')


def _load_kb():
    docs = {}
    for path in glob.glob(os.path.join(KB_DIR, '*.md')):
        with open(path) as f:
            docs[os.path.basename(path)] = f.read()
    return docs


def retrieve(query: str, top_k: int = 1):
    """Return the top_k most relevant KB documents for this query."""
    docs = _load_kb()
    filenames = list(docs.keys())
    texts = list(docs.values())

    vectorizer = TfidfVectorizer(stop_words='english')
    tfidf = vectorizer.fit_transform(texts + [query])
    query_vec = tfidf[-1]
    doc_vecs = tfidf[:-1]

    sims = cosine_similarity(query_vec, doc_vecs)[0]
    ranked = sorted(zip(filenames, texts, sims), key=lambda x: -x[2])
    return ranked[:top_k]


def _gemini_synthesize(error_code: str, raw_message: str, retrieved_doc: str, router_model: str):
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
    )
    prompt = f"""You are a senior network triage engineer. A router alert fired:

Error code: {error_code}
Raw log message: {raw_message}
Router model: {router_model}

Here is the relevant internal troubleshooting documentation:
---
{retrieved_doc}
---

Using ONLY the documentation above, write a 3-sentence recommended action
for the on-call engineer: what the likely root cause is, the single most
useful diagnostic command to run first, and the safest immediate fix if
diagnosis confirms it. Be specific and concise, like a message going into
Slack, not an essay."""

    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    resp = requests.post(url, json=payload, timeout=15)
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()


def _fallback_synthesize(retrieved_doc: str):
    """No API key: return the 'Recommended immediate action' section directly from the doc."""
    if "## Recommended immediate action" in retrieved_doc:
        section = retrieved_doc.split("## Recommended immediate action")[1]
        section = section.split("##")[0].strip()
        return section
    return retrieved_doc[:400]


def get_recommended_fix(error_code: str, raw_message: str, router_model: str):
    query = f"{error_code} {raw_message}"
    top_matches = retrieve(query, top_k=1)
    if not top_matches:
        return {"source_doc": None, "recommendation": "No matching documentation found."}

    filename, doc_text, score = top_matches[0]

    if GEMINI_API_KEY:
        try:
            rec = _gemini_synthesize(error_code, raw_message, doc_text, router_model)
        except Exception as e:
            print(f"[rag_agent] Gemini synthesis failed ({e}), using doc excerpt directly.")
            rec = _fallback_synthesize(doc_text)
    else:
        rec = _fallback_synthesize(doc_text)

    return {"source_doc": filename, "match_score": round(float(score), 3), "recommendation": rec}
