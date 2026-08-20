"""
NetCore Triage API
==================
Run with: python api.py
Test with: python test_pipeline.py

Endpoints:
  GET  /health           - health check
  POST /triage           - run the full triage pipeline on a raw client email
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from pipeline import run_triage
from datetime import datetime

app = Flask(__name__)
CORS(app)


@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok", "service": "netcore-triage-agent"})


@app.route('/triage', methods=['POST'])
def triage():
    data = request.get_json()
    if not data or 'email_text' not in data:
        return jsonify({"error": "Missing 'email_text' in request body"}), 400

    result = run_triage(
        email_text=data['email_text'],
        post_to_slack=data.get('post_to_slack', True),
    )
    return jsonify(result)


if __name__ == '__main__':
    print("=" * 60)
    print(" NetCore Triage Agent API")
    print(" POST raw client emails to /triage")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5001, debug=False)
