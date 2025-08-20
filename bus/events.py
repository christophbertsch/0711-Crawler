import json, os, pathlib, datetime
# Simple file-based bus for demo. Replace with Redis/Kafka in prod.

BUS_DIR = pathlib.Path(os.environ.get("BUS_DIR", "/srv/bus"))
BUS_DIR.mkdir(parents=True, exist_ok=True)

def emit(event_type: str, payload: dict):
    payload["type"] = event_type
    payload["ts"] = payload.get("ts") or datetime.datetime.utcnow().isoformat()+"Z"
    path = BUS_DIR / f"{payload['ts'].replace(':','-')}_{event_type}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(path)