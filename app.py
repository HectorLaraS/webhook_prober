import json
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, request

app = Flask(__name__)

LOG_FILE = Path("received_events.jsonl")


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "service": "Webhook Probe Receiver",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "events": "/events",
            "last": "/events/last",
        },
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


@app.route("/events", methods=["POST"])
def receive_event():
    payload = request.get_json(silent=True)

    event_record = {
        "received_at": datetime.now(timezone.utc).isoformat(),
        "remote_addr": request.remote_addr,
        "method": request.method,
        "path": request.path,
        "headers": {
            key: value
            for key, value in request.headers.items()
        },
        "payload": payload,
        "raw_body": request.get_data(as_text=True),
    }

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event_record, ensure_ascii=False) + "\n")

    print("=" * 80)
    print("EVENT RECEIVED")
    print(json.dumps(event_record, indent=2, ensure_ascii=False))
    print("=" * 80)

    return jsonify({
        "success": True,
        "message": "Event received",
        "received_at": event_record["received_at"],
    }), 200


@app.route("/events/last", methods=["GET"])
def last_event():
    if not LOG_FILE.exists():
        return jsonify({
            "message": "No events received yet",
        }), 404

    lines = LOG_FILE.read_text(encoding="utf-8").splitlines()

    if not lines:
        return jsonify({
            "message": "No events received yet",
        }), 404

    return jsonify(json.loads(lines[-1]))


@app.route("/events", methods=["GET"])
def list_events():
    if not LOG_FILE.exists():
        return jsonify([])

    lines = LOG_FILE.read_text(encoding="utf-8").splitlines()
    events = [json.loads(line) for line in lines[-50:]]

    return jsonify(events)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=7070,
        debug=True,
    )