"""
Aiven AI Visibility Snapshot: answer collector.

Sends every prompt in prompts.csv to four AI assistants with live web search
turned on, and saves each answer plus the sources it cited.

Outputs
  data/raw/<engine>/<prompt_id>_r<run>.json   full API response (for auditing)
  data/answers.jsonl                          one clean record per answer (for scoring)

The script is resumable: an answer that already has a raw file is skipped, so
you can stop it, fix something and run it again without paying twice.

Usage
  python collect.py --dry-run                     # show what would run
  python collect.py --engines openai --only 1,2   # quick test on two prompts
  python collect.py                               # full run: 30 prompts x 4 engines x 3 runs
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

ROOT = Path(__file__).parent
DATA = ROOT / "data"
RAW = DATA / "raw"
ANSWERS = DATA / "answers.jsonl"

load_dotenv(ROOT / ".env")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def to_dict(obj):
    """Turn an SDK response object into plain JSON-friendly data."""
    if hasattr(obj, "model_dump"):
        return obj.model_dump(mode="json")
    if hasattr(obj, "to_json_dict"):
        return obj.to_json_dict()
    return json.loads(json.dumps(obj, default=str))


def domain(url: str | None) -> str | None:
    if not url:
        return None
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host or None


def dedupe(sources: list[dict]) -> list[dict]:
    seen, out = set(), []
    for s in sources:
        key = s.get("url") or s.get("title")
        if key and key not in seen:
            seen.add(key)
            out.append(s)
    return out


def env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        sys.exit(f"Missing {name} in .env (see .env.example)")
    return value


# ---------------------------------------------------------------------------
# Engines. Each returns (answer_text, cited_sources, raw_dict, model_name).
# cited_sources = list of {"url", "title", "domain"}
# ---------------------------------------------------------------------------

def ask_openai(prompt: str):
    from openai import OpenAI

    model = env("OPENAI_MODEL")
    client = OpenAI(api_key=env("OPENAI_API_KEY"))
    resp = client.responses.create(
        model=model,
        tools=[{"type": "web_search"}],
        input=prompt,
    )
    raw = to_dict(resp)

    texts, sources = [], []
    for item in raw.get("output", []):
        if item.get("type") != "message":
            continue
        for part in item.get("content", []):
            if part.get("type") == "output_text":
                texts.append(part.get("text", ""))
                for ann in part.get("annotations", []) or []:
                    if ann.get("type") == "url_citation":
                        sources.append({"url": ann.get("url"), "title": ann.get("title")})
    return "\n".join(texts), sources, raw, model


def ask_anthropic(prompt: str):
    import anthropic

    model = env("ANTHROPIC_MODEL")
    client = anthropic.Anthropic(api_key=env("ANTHROPIC_API_KEY"))
    resp = client.messages.create(
        model=model,
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
        tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 5}],
    )
    raw = to_dict(resp)

    texts, sources = [], []
    for block in raw.get("content", []):
        if block.get("type") == "text":
            texts.append(block.get("text", ""))
            for c in block.get("citations", []) or []:
                if c.get("url"):
                    sources.append({"url": c.get("url"), "title": c.get("title")})
    return "".join(texts), sources, raw, model


def ask_gemini(prompt: str):
    from google import genai
    from google.genai import types

    model = env("GEMINI_MODEL")
    client = genai.Client(api_key=env("GEMINI_API_KEY"))
    resp = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())]
        ),
    )
    raw = to_dict(resp)

    text = resp.text or ""
    sources = []
    for cand in raw.get("candidates", [])[:1]:
        meta = cand.get("grounding_metadata") or {}
        for chunk in meta.get("grounding_chunks", []) or []:
            web = chunk.get("web") or {}
            # Gemini returns a Google redirect URL; the title usually holds the real domain.
            sources.append({"url": web.get("uri"), "title": web.get("title"),
                            "domain": (web.get("title") or "").lower() or None})
    return text, sources, raw, model


def ask_perplexity(prompt: str):
    """Perplexity Agent API (replaced the Sonar API in 2026).

    Uses an effort level instead of a model name: "fast" is Perplexity's
    replacement for Sonar / Sonar Pro. Web search is switched on explicitly.
    """
    import httpx

    effort = os.getenv("PERPLEXITY_EFFORT", "fast")
    resp = httpx.post(
        "https://api.perplexity.ai/v1/agent",
        headers={"Authorization": f"Bearer {env('PERPLEXITY_API_KEY')}"},
        json={"input": prompt, "effort": effort, "tools": [{"type": "web_search"}]},
        timeout=180,
    )
    resp.raise_for_status()
    raw = resp.json()

    texts, results = [], {}
    for item in raw.get("output", []):
        if item.get("type") == "search_results":
            for r in item.get("results", []) or []:
                results[str(r.get("id"))] = {"url": r.get("url"), "title": r.get("title")}
        elif item.get("type") == "message":
            for part in item.get("content", []) or []:
                if part.get("type") == "output_text":
                    texts.append(part.get("text", ""))
    text = "\n".join(texts)

    # Citations are inline markers like [web:3] that point to search result ids.
    cited_ids = re.findall(r"\[web:(\d+)\]", text)
    sources = [results[i] for i in cited_ids if i in results]
    if not sources:  # no markers found: fall back to everything it retrieved
        sources = list(results.values())
    return text, sources, raw, raw.get("model") or f"effort:{effort}"


ENGINES = {
    "openai": ask_openai,
    "anthropic": ask_anthropic,
    "gemini": ask_gemini,
    "perplexity": ask_perplexity,
}


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def load_prompts(only: set[int] | None):
    with open(ROOT / "prompts.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["id"] = int(r["id"])
    return [r for r in rows if not only or r["id"] in only]


def call_with_retry(fn, prompt: str, attempts: int = 4):
    for i in range(attempts):
        try:
            return fn(prompt)
        except Exception as e:  # rate limits, timeouts, 5xx
            if i == attempts - 1:
                raise
            wait = 2 ** (i + 2)
            print(f"    retry {i + 1} in {wait}s: {type(e).__name__}: {str(e)[:120]}")
            time.sleep(wait)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--engines", default="openai,anthropic,gemini,perplexity")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", help="comma-separated prompt ids, e.g. 1,2,10")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between calls")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    engines = [e.strip() for e in args.engines.split(",") if e.strip()]
    unknown = [e for e in engines if e not in ENGINES]
    if unknown:
        sys.exit(f"Unknown engine(s): {unknown}. Choose from {list(ENGINES)}")

    only = {int(x) for x in args.only.split(",")} if args.only else None
    prompts = load_prompts(only)

    jobs = [(e, p, r) for e in engines for p in prompts for r in range(1, args.runs + 1)]
    todo = [j for j in jobs if not (RAW / j[0] / f"{j[1]['id']:02d}_r{j[2]}.json").exists()]
    print(f"{len(jobs)} answers planned, {len(jobs) - len(todo)} already collected, {len(todo)} to go.")
    if args.dry_run:
        for e, p, r in todo[:10]:
            print(f"  {e:<10} #{p['id']:<2} run {r}: {p['text']}")
        if len(todo) > 10:
            print(f"  ... and {len(todo) - 10} more")
        return

    DATA.mkdir(exist_ok=True)
    failures = 0
    for n, (engine, p, run) in enumerate(todo, 1):
        out = RAW / engine / f"{p['id']:02d}_r{run}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        print(f"[{n}/{len(todo)}] {engine} #{p['id']} run {run}")
        started = datetime.now(timezone.utc).isoformat()
        try:
            text, sources, raw, model = call_with_retry(ENGINES[engine], p["text"])
        except Exception as e:
            failures += 1
            print(f"    FAILED: {type(e).__name__}: {str(e)[:200]}")
            continue

        for s in sources:
            s["domain"] = s.get("domain") or domain(s.get("url"))
        sources = dedupe(sources)

        out.write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
        record = {
            "engine": engine,
            "model": model,
            "prompt_id": p["id"],
            "group": p["group"],
            "product": p["product"],
            "audience": p["audience"],
            "branded": p["branded"] == "yes",
            "run": run,
            "prompt": p["text"],
            "collected_at": started,
            "answer": text,
            "sources": sources,
        }
        with open(ANSWERS, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        time.sleep(args.delay)

    print(f"Done. {len(todo) - failures} collected, {failures} failed (re-run to retry).")


if __name__ == "__main__":
    main()
