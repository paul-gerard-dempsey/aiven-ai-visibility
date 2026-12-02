"""
Aiven AI Visibility Snapshot: scorer.

Reads data/answers.jsonl and writes:
  data/scored.csv                  one row per answer x brand (mentioned, position, top3)
  data/summary_visibility.csv      mention / lead / top-3 rates by engine and prompt group
  data/summary_search.csv          share of answers grounded in a live web search, by engine
  data/summary_sources.csv         cited domains: counts and share, by product
  data/summary_consistency.csv     how many of the 3 runs mention Aiven, per engine x prompt

Method
- Brands are matched with the aliases below, in the answer text only (never the prompt).
- Position = order of first mention among tracked brands; "lead" = mentioned first;
  "top 3" = among the first three tracked brands mentioned.
- Prompts that name Aiven (branded = yes) are excluded from visibility rates; they are
  checked separately for accuracy.
- An answer counts as "searched" when it cites at least one source. Checked against the raw
  responses on 1 Dec 2026: every answer with no sources made no search call.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"

# Tracked brands and the aliases that count as a mention (case-sensitive, word-bounded).
BRANDS = {
    "Aiven": [r"\bAiven\b"],
    "Confluent": [r"\bConfluent\b"],
    "Amazon MSK": [r"\bMSK\b", r"Managed Streaming for (?:Apache )?Kafka"],
    "Redpanda": [r"\bRedpanda\b"],
    "Instaclustr": [r"\bInstaclustr\b"],
    "Neon": [r"\bNeon\b"],
    "Supabase": [r"\bSupabase\b"],
    "AWS RDS/Aurora": [r"\bRDS\b", r"\bAurora\b"],
    "Crunchy/Snowflake Postgres": [r"\bCrunchy\b", r"Snowflake Postgres"],
    "ClickHouse Cloud": [r"ClickHouse Cloud"],
    "Altinity": [r"\bAltinity\b"],
}

# Prompt groups used in the summaries.
def group_of(pid: int) -> str:
    if pid <= 9:
        return "Kafka"
    if pid <= 14:
        return "Postgres: developers"
    if pid <= 18:
        return "Postgres: decision makers"
    if pid <= 22:
        return "ClickHouse"
    if pid <= 26:
        return "Platform"
    return "Branded"

PATTERNS = {b: re.compile("|".join(a)) for b, a in BRANDS.items()}

# Second-level domains that need three labels (e.g. co.uk).
TWO_PART_TLDS = {"co.uk", "com.au", "co.jp", "com.br", "co.in"}


def base_domain(d: str | None) -> str | None:
    if not d:
        return None
    d = d.lower().strip().split(":")[0].removeprefix("www.")
    parts = d.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in TWO_PART_TLDS:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else d


def score_answer(text: str) -> dict:
    first = {}
    for brand, pat in PATTERNS.items():
        m = pat.search(text)
        if m:
            first[brand] = m.start()
    order = sorted(first, key=first.get)
    out = {}
    for brand in BRANDS:
        pos = order.index(brand) + 1 if brand in order else None
        out[brand] = {"mentioned": pos is not None, "position": pos,
                      "lead": pos == 1, "top3": pos is not None and pos <= 3}
    return out


def pct(n, d):
    return round(100 * n / d, 1) if d else None


def main():
    rows = [json.loads(line) for line in open(DATA / "answers.jsonl", encoding="utf-8")]
    for r in rows:
        r["group2"] = group_of(r["prompt_id"])
        r["searched"] = bool(r["sources"])
        r["scores"] = score_answer(r["answer"])
        r["domains"] = sorted({base_domain(s.get("domain")) for s in r["sources"] if s.get("domain")} - {None})

    # 1. Per answer x brand
    with open(DATA / "scored.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["engine", "prompt_id", "group", "branded", "run", "searched", "brand",
                    "mentioned", "position", "lead", "top3"])
        for r in rows:
            for b, s in r["scores"].items():
                w.writerow([r["engine"], r["prompt_id"], r["group2"], r["branded"], r["run"],
                            r["searched"], b, s["mentioned"], s["position"], s["lead"], s["top3"]])

    unbranded = [r for r in rows if not r["branded"]]
    engines = sorted({r["engine"] for r in rows})
    groups = ["All unbranded", "Kafka", "Postgres: developers", "Postgres: decision makers",
              "ClickHouse", "Platform"]

    # 2. Visibility rates
    with open(DATA / "summary_visibility.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["engine", "group", "brand", "answers", "mention_pct", "lead_pct", "top3_pct"])
        for eng in engines + ["All engines"]:
            for g in groups:
                sel = [r for r in unbranded
                       if (eng == "All engines" or r["engine"] == eng)
                       and (g == "All unbranded" or r["group2"] == g)]
                for b in BRANDS:
                    n = len(sel)
                    w.writerow([eng, g, b, n,
                                pct(sum(r["scores"][b]["mentioned"] for r in sel), n),
                                pct(sum(r["scores"][b]["lead"] for r in sel), n),
                                pct(sum(r["scores"][b]["top3"] for r in sel), n)])

    # 3. Search use
    with open(DATA / "summary_search.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["engine", "answers", "searched_pct", "aiven_mention_pct_when_searched",
                    "aiven_mention_pct_when_not_searched"])
        for eng in engines:
            sel = [r for r in unbranded if r["engine"] == eng]
            s = [r for r in sel if r["searched"]]
            ns = [r for r in sel if not r["searched"]]
            w.writerow([eng, len(sel), pct(len(s), len(sel)),
                        pct(sum(r["scores"]["Aiven"]["mentioned"] for r in s), len(s)),
                        pct(sum(r["scores"]["Aiven"]["mentioned"] for r in ns), len(ns))])

    # 4. Cited domains (unbranded answers): share of answers citing each domain
    with open(DATA / "summary_sources.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["group", "domain", "answers_citing", "answers_with_sources", "pct_of_answers"])
        for g in groups:
            sel = [r for r in unbranded if r["searched"] and (g == "All unbranded" or r["group2"] == g)]
            c = Counter(d for r in sel for d in r["domains"])
            for d, n in c.most_common(40):
                w.writerow([g, d, n, len(sel), pct(n, len(sel))])

    # 5. Run-to-run consistency for Aiven
    with open(DATA / "summary_consistency.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["engine", "prompt_id", "group", "runs", "runs_mentioning_aiven"])
        by = defaultdict(list)
        for r in unbranded:
            by[(r["engine"], r["prompt_id"])].append(r)
        for (eng, pid), rs in sorted(by.items()):
            w.writerow([eng, pid, group_of(pid), len(rs),
                        sum(r["scores"]["Aiven"]["mentioned"] for r in rs)])

    print(f"Scored {len(rows)} answers ({len(unbranded)} unbranded). Summaries written to {DATA}.")


if __name__ == "__main__":
    main()
