"""Quick diagnostic for the Perplexity Agent API. Prints timing and the start of each response.

Usage:  python test_perplexity.py
"""
import os
import time

import httpx
from dotenv import load_dotenv

load_dotenv()
KEY = os.getenv("PERPLEXITY_API_KEY")
if not KEY:
    raise SystemExit("PERPLEXITY_API_KEY not found in .env")

PROMPT = "Which managed Kafka service is easiest to get started with?"
TESTS = {
    "A: effort=fast + web_search": {"input": PROMPT, "effort": "fast", "tools": [{"type": "web_search"}]},
    "B: effort=fast only": {"input": PROMPT, "effort": "fast"},
}

for name, body in TESTS.items():
    print(f"\n=== {name} ===")
    start = time.time()
    try:
        r = httpx.post(
            "https://api.perplexity.ai/v1/agent",
            headers={"Authorization": f"Bearer {KEY}"},
            json=body,
            timeout=90,
        )
        print(f"HTTP {r.status_code} after {time.time() - start:.0f}s")
        data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        print("model:", data.get("model"), "| status:", data.get("status"))
        print("output item types:", [o.get("type") for o in data.get("output", [])])
        print("first 400 chars of body:", r.text[:400])
    except httpx.TimeoutException:
        print(f"TIMED OUT after {time.time() - start:.0f}s")
    except Exception as e:
        print(f"ERROR after {time.time() - start:.0f}s: {type(e).__name__}: {e}")
