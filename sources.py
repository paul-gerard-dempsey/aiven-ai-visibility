"""
Aiven AI Visibility Snapshot: cited-source analysis.

Reads data/answers.jsonl (unbranded prompts only) and writes:
  data/sources_classified.csv   one row per citation: owner type, page format, topic tags
  data/summary_source_types.csv share of citations by owner type, per prompt group
  data/summary_formats.csv      share of titled citations by page format, per owner type and group
  data/summary_topics.csv       share of titled citations carrying each topic tag, per group

Method
- Owner type comes from the domain, using the hand-checked list below (it covers the
  domains behind about 90% of citations). Small sites not on the list are "Other sites".
  Owner labels for small sites were judged from the domain and its page titles, not
  verified with each company.
- Page format and topics come from the page title, by keyword rules. Gemini returns no page
  titles (only the domain), so Gemini citations are excluded from format and topic counts.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from score import base_domain, group_of

ROOT = Path(__file__).parent
DATA = ROOT / "data"

OWNER = {}
def tag(kind, domains):
    for d in domains.split():
        OWNER[d] = kind

tag("Aiven", "aiven.io")
tag("Tracked competitors",
    "instaclustr.com netapp.com confluent.io amazon.com redpanda.com neon.com neon.tech "
    "supabase.com supabase.io crunchydata.com crunchybridge.com snowflake.com clickhouse.com altinity.com")
tag("Other vendors and consultancies",
    "acemq.com automq.com tinybird.co railway.com estuary.dev encore.dev prisma.io sliplane.io "
    "enterprisedb.com warpstream.com render.com digitalocean.com conduktor.io exoscale.com fly.io "
    "databaas.eu bytebase.com heroku.com upstash.com streamnative.io factorhouse.io elest.io "
    "stackable.tech hypequery.com double.cloud koyeb.com osstend.com controlplane.com raydb.io "
    "glassflow.ai northflank.com ovhcloud.com scaleway.com rafftechnologies.com percona.com "
    "sealos.io obsessiondb.com olake.io rivestack.io outplane.com wowsql.com axonops.com konghq.com "
    "nops.io perimattic.com chat2db.ai danubedata.ro acecloud.ai platformatory.io tacnode.io "
    "google.com microsoft.com oso.sh bigdataboutique.com inteca.com mimacom.com kafma.app "
    "deployable.sh c3x.dev makerkit.dev granite.so jetadmin.io activepieces.com pulse.support "
    "byoc.sh runsite.app agentdeals.dev")
tag("Third-party publishers",
    "dreamlit.ai nearbase.dev datastorage.com techplained.com selfhost.dev nodejs.tech cppcat.com "
    "hoststack.dev europeanstack.com europeanpurpose.com tech-insider.org swyftstack.com fastero.com "
    "softwr.com gregale.dev mykavo.app codewithsql.com queryplane.com hogonext.com itechguides.com "
    "benchant.com checkthat.ai nomadlab.cc cloudatler.com cloudcostroom.com devshot.co saptitan.com "
    "xplore-software.com gartsolutions.com 7wdata.be modelsagree.com codeables.dev compilenrun.com "
    "hosting-ranked.com cloudcostmatrix.com kuraberu.app bestusavps.com hostlater.com "
    "howtohosting.guide findstack.com wplegible.com kai-waehner.de scholarhat.com webcodingcenter.com "
    "datacamp.com solanica.io aiagencyplus.com getvoroa.com")
tag("Community and reference",
    "github.com dev.to medium.com substack.com reddit.com youtube.com stackoverflow.com daily.dev "
    "dzone.com postgresql.org apache.org wikipedia.org nestjs.com ycombinator.com")

FORMATS = [  # first match wins
    ("Comparison or best-of list", r"\b(best|top \d+|vs\.?|versus|alternatives?|compared|comparison|ranked|reviews?|reviewed|options|how to choose|choosing|which|\d+ (ways|providers|services|tools|picks))\b"),
    ("Tutorial or how-to", r"\b(how to|guide|tutorial|getting started|get started|quick ?start|walkthrough|step-by-step|implementation|deploy|set up|setup|introduction|what is|explained|connect)\b"),
    ("Documentation", r"\b(documentation|docs|reference|configs?|overview|faq)\b"),
]
TOPICS = {
    "Pricing and cost": r"pric|\bcost|cheap|\$\d|\btco\b|spend|bill",
    "Free tier": r"\bfree\b",
    "Own cloud (BYOC)": r"\bbyoc\b|your (own )?cloud|in your vpc|own account",
    "Multi-cloud and lock-in": r"multi-?cloud|lock-?in|portab|across (aws|clouds)",
    "EU, GDPR and sovereignty": r"\beu\b|europe|gdpr|sovereign",
    "AI, vectors and MCP": r"\bai\b|vector|pgvector|\bmcp\b|\bllm",
    "Self-hosting": r"self-?host|vps|hetzner",
    "Names Aiven": r"\baiven\b",
}


def page_format(title: str, owner: str) -> str:
    for name, pat in FORMATS:
        if re.search(pat, title, re.I):
            return name
    return "Product or pricing page" if owner in ("Aiven", "Tracked competitors", "Other vendors and consultancies") else "Other article"


def main():
    rows = [json.loads(l) for l in open(DATA / "answers.jsonl", encoding="utf-8")]
    cites = []
    for r in rows:
        if r["branded"]:
            continue
        for s in r["sources"]:
            d = base_domain(s.get("domain"))
            owner = OWNER.get(d, "Other sites")
            title = (s.get("title") or "").strip()
            has_title = r["engine"] != "gemini" and bool(title)
            cites.append({
                "engine": r["engine"], "prompt_id": r["prompt_id"], "group": group_of(r["prompt_id"]),
                "domain": d, "owner": owner, "title": title if has_title else "",
                "format": page_format(title, owner) if has_title else "",
                "topics": [t for t, p in TOPICS.items() if has_title and re.search(p, title, re.I)],
            })

    with open(DATA / "sources_classified.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["engine", "prompt_id", "group", "domain", "owner", "format", "topics", "title"])
        for c in cites:
            w.writerow([c["engine"], c["prompt_id"], c["group"], c["domain"], c["owner"], c["format"], "; ".join(c["topics"]), c["title"]])

    groups = ["All", "Kafka", "Postgres: developers", "Postgres: decision makers", "ClickHouse", "Platform"]
    owners = ["Aiven", "Tracked competitors", "Other vendors and consultancies", "Third-party publishers",
              "Community and reference", "Other sites"]
    formats = [f for f, _ in FORMATS] + ["Product or pricing page", "Other article"]

    with open(DATA / "summary_source_types.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["group", "owner", "citations", "pct"])
        for g in groups:
            sel = [c for c in cites if g == "All" or c["group"] == g]
            n = Counter(c["owner"] for c in sel)
            for o in owners:
                w.writerow([g, o, n[o], round(100 * n[o] / len(sel), 1)])

    with open(DATA / "summary_formats.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["slice", "format", "titled_citations", "pct"])
        slices = {f"group: {g}": [c for c in cites if c["format"] and (g == "All" or c["group"] == g)] for g in groups}
        slices.update({f"owner: {o}": [c for c in cites if c["format"] and c["owner"] == o] for o in owners})
        for name, sel in slices.items():
            n = Counter(c["format"] for c in sel)
            for fm in formats:
                w.writerow([name, fm, n[fm], round(100 * n[fm] / len(sel), 1) if sel else None])

    with open(DATA / "summary_topics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["group", "topic", "titled_citations", "pct"])
        for g in groups:
            sel = [c for c in cites if c["format"] and (g == "All" or c["group"] == g)]
            for t in TOPICS:
                k = sum(t in c["topics"] for c in sel)
                w.writerow([g, t, k, round(100 * k / len(sel), 1)])

    print(f"{len(cites)} citations classified; {sum(bool(c['format']) for c in cites)} with page titles.")


if __name__ == "__main__":
    main()
