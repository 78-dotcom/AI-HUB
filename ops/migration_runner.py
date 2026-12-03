"""One-shot AI HUB legacy database export runner.

Requires AI_HUB_MIGRATION_TOKEN in the job environment. Never logs the token
or source rows; only prints the migration result summary.
"""
import json
import os
import urllib.error
import urllib.request

TOKEN = os.environ["AI_HUB_MIGRATION_TOKEN"]
URL = "https://ai-hub-w6h6.onrender.com/api/internal/migration-export"

request = urllib.request.Request(
    URL,
    data=b"{}",
    headers={
        "Content-Type": "application/json",
        "X-AI-HUB-Migration-Token": TOKEN,
    },
    method="POST",
)
try:
    with urllib.request.urlopen(request, timeout=650) as response:
        payload = json.loads(response.read().decode("utf-8"))
        if response.status != 200 or payload.get("ok") is not True:
            raise RuntimeError("Migration endpoint did not confirm success")
        print(json.dumps({
            "ok": True,
            "migration_id": payload.get("migration_id"),
            "counts": payload.get("counts"),
        }))
except urllib.error.HTTPError as exc:
    body = exc.read(2048).decode("utf-8", errors="replace")
    raise RuntimeError(f"Migration endpoint returned HTTP {exc.code}: {body}") from exc
