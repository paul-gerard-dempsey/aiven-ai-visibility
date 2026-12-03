"""Builds site/index.html from data.json (exported from the scored results)."""
import html
import json
import sys
from pathlib import Path

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2])
d = json.loads(SRC.read_text(encoding="utf-8"))

# Edit these before publishing.
AUTHOR = "Paul Dempsey"
LINKEDIN_URL = "https://www.linkedin.com/in/paul-dempsey-777487150/"
GITHUB_URL = "https://github.com/paul-gerard-dempsey/aiven-ai-visibility"

ENGINE = {"openai": "ChatGPT", "anthropic": "Claude", "gemini": "Gemini", "perplexity": "Perplexity"}
GROUP_LABEL = {
    "Kafka": "Kafka",
    "Postgres: developers": "Postgres, developer questions",
    "Postgres: decision makers": "Postgres, decision-maker questions",
    "ClickHouse": "ClickHouse",
    "Platform": "One platform, many clouds",
}
e = html.escape


def pct(v):
    return f"{v:.0f}%"


def tipattr(title, mean, do):
    """Tooltip: a title, what the mark means, and a suggested action."""
    return f'tabindex="0" data-tip="{e(title)}" data-m="{e(mean)}" data-a="{e(do)}"'


# ---------- Tooltip copy: what to do about each mark ----------
MOVE = {
    "Kafka": "This is move 3: fair comparison, cost and multi-cloud pages built to be cited.",
    "Postgres: developers": "This is move 1: developer Postgres pages that lead with the free tier.",
    "Postgres: decision makers": "Add or refresh a page that answers this decision-maker question directly.",
    "ClickHouse": "This is move 2: the Kafka-to-ClickHouse story on one platform.",
    "Platform": "Strengthen the 'one platform, many clouds' page and keep it current.",
}
AIVEN_DO = {
    "Kafka": "Named often but rarely first. Publish fair comparison, cost and multi-cloud Kafka pages built to be cited (move 3).",
    "Postgres: developers": "The biggest gap. Publish pages for pgvector side projects and framework hosting that lead with the free tier (move 1).",
    "Postgres: decision makers": "Strong presence, but AWS is named first more often. Keep multi-cloud, compliance and migration pages current, and track first mentions weekly.",
    "ClickHouse": "Never named first. Publish the Kafka-to-ClickHouse reference architecture so Aiven owns the integrated question (move 2).",
    "Platform": "Aiven's strongest ground. Protect it with a clear 'one platform, many clouds' page, and watch for competitors entering these answers.",
}
COMP_DO = {
    ("Kafka", "Confluent"): "Confluent is named first in most Kafka answers, multi-cloud ones included. Compare Aiven on the intents where it is stronger: upstream Apache Kafka, cost and bring-your-own-cloud.",
    ("Kafka", "Amazon MSK"): "MSK is the default for AWS-only teams. Show where Aiven fits for teams on more than one cloud, or who want less to operate.",
    ("Kafka", "Redpanda"): "Named as the Kafka-compatible alternative. Make the 'real Apache Kafka' difference clear on comparison pages.",
    ("Kafka", "Instaclustr"): "The closest like-for-like rival, and its 'Top N' lists are the most cited Kafka pages. Check how they describe Aiven and correct errors.",
    ("Postgres: developers", "Neon"): "Neon is in every developer Postgres answer, and neon.com is cited in 64% of them. Match its free-tier and pgvector content with Aiven's own.",
    ("Postgres: developers", "Supabase"): "Named for its app-backend features. Position Aiven for teams who want plain managed Postgres without lock-in.",
    ("Postgres: decision makers", "AWS RDS/Aurora"): "AWS leads first mentions with decision makers. Make the multi-cloud, no-lock-in case with specifics.",
    ("Postgres: decision makers", "Crunchy/Snowflake Postgres"): "Assistants still recommend Crunchy Bridge after Snowflake bought it. Out-of-date answers are an opening for accurate comparison content.",
    ("ClickHouse", "ClickHouse Cloud"): "The vendor's own service is the default answer. Lead with what Aiven adds: Kafka and ClickHouse together, on any cloud.",
    ("Platform", "Instaclustr"): "Aiven's like-for-like platform rival. Watch whether its share of these answers grows.",
}
CITE = {
    "instaclustr.com": ("79% of Instaclustr's cited pages are 'Top N' comparison lists.", "That format earns these citations. Publish fair Aiven comparisons, and check how Instaclustr's lists describe Aiven."),
    "confluent.io": ("Cited for its docs and product pages, not comparisons.", "Brand strength earns Confluent these citations. Aiven needs comparison content to compete for the same answers."),
    "acemq.com": ("A Kafka vendor's site; 88% of its cited pages are comparison lists.", "Ask to be included with accurate pricing and features, and check how it describes Aiven."),
    "redpanda.com": ("Redpanda's own site, cited for product and comparison pages.", "Make the upstream Apache Kafka difference clear where buyers compare the two."),
    "oso.sh": ("A Kafka consultancy's blog, cited for comparisons and guides.", "Brief independent Kafka experts like this with checkable benchmarks and pricing."),
    "amazon.com": ("AWS documentation for MSK.", "Answer the 'MSK or managed Kafka on any cloud?' question directly on aiven.io."),
    "aiven.io": ("Aiven's own site, cited for product pages and docs.", "Add comparison, cost and multi-cloud pages, with each section answering one question (move 3)."),
    "automq.com": ("Another Kafka vendor publishing comparison lists.", "Check how its lists describe Aiven, and ask for corrections where needed."),
}
ENGINE_TIP = {
    "openai": "ChatGPT reads Aiven's own pages most. Keep pricing, free-tier and docs pages accurate and current.",
    "anthropic": "Claude learns about Aiven from other sites. Make sure the comparison pages it cites describe Aiven accurately.",
    "gemini": "Much of Gemini's view of Aiven comes from training data, which shifts slowly. A steady presence in docs and developer communities matters.",
    "perplexity": "The lowest of the four, and never for ClickHouse. Target the sources Perplexity cites most for Kafka and ClickHouse questions.",
}
FORMAT_TIP = {
    "All cited pages": "Comparison lists are the format assistants cite most. Aiven needs citable comparisons of its own, and a place in other people's.",
    "acemq.com": "Ask to be included in lists like these, and correct how Aiven is described.",
    "instaclustr.com": "This is why instaclustr.com is cited more often than aiven.io. Publish fair comparisons that earn the same citations.",
    "neon.com": "A competitor that also publishes cited comparisons. Cover the same comparisons on aiven.io, with Aiven's strengths.",
    "clickhouse.com": "A competitor that also publishes cited comparisons, many about managed Postgres. Cover the same comparisons on aiven.io.",
    "confluent.io": "Established brands are cited without comparisons. Aiven currently isn't, so comparisons are its route in.",
    "amazon.com": "Established brands are cited without comparisons. Aiven currently isn't, so comparisons are its route in.",
    "aiven.io": "Publish comparison pages that answer the questions buyers ask (move 3).",
}
OWNER_TIP = {
    "Aiven": "Grow this with citable comparison, tutorial and free-tier pages.",
    "Tracked competitors": "Competitors' own content shapes nearly a third of citations. Track which pages, and answer the same questions.",
    "Other vendors and consultancies": "With Communications, shortlist these publishers, ask to be included and correct errors.",
    "Third-party publishers": "Brief these writers with checkable pricing, benchmarks and free-tier details.",
    "Community and reference": "Small in citations, but it shapes training data. Keep a steady DevRel presence on GitHub, dev.to and Reddit.",
    "Other sites": "A long tail of small sites. Monitor; none is worth targeting on its own.",
}


# ---------- Chart 1: small multiples ----------
panels = []
table1 = []
for g in d["c1"]:
    rows = []
    for b in g["brands"]:
        is_a = b["brand"] == "Aiven"
        mean = f"Named in {pct(b['named'])} of the {g['n']} answers and named first in {pct(b['first'])}."
        do = AIVEN_DO[g["group"]] if is_a else COMP_DO.get((g["group"], b["brand"]), f"Find the pages assistants cite when they recommend {b['brand']} here, and answer the same questions on aiven.io.")
        rows.append(
            f'<div class="brow{" aiven" if is_a else ""}" {tipattr(b["brand"] + " · " + GROUP_LABEL[g["group"]], mean, do)}>'
            f'<span class="bname">{e(b["brand"])}</span>'
            f'<span class="track"><i class="named" style="width:{b["named"]}%"></i><i class="first" style="width:{b["first"]}%"></i></span>'
            f'<span class="bval">{pct(b["named"])}<small>{pct(b["first"])} first</small></span></div>'
        )
        table1.append(f"<tr><td>{e(GROUP_LABEL[g['group']])}</td><td>{e(b['brand'])}</td><td>{pct(b['named'])}</td><td>{pct(b['first'])}</td></tr>")
    panels.append(
        f'<section class="panel"><h3>{e(GROUP_LABEL[g["group"]])}</h3><p class="n">{g["n"]} answers</p>{"".join(rows)}</section>'
    )

# ---------- Chart 2: prompt x assistant grid ----------
engs = ["openai", "anthropic", "gemini", "perplexity"]
grid_rows = []
table2 = []
last_group = None
for p in d["c2"]:
    if p["group"] != last_group:
        grid_rows.append(f'<div class="ghead">{e(GROUP_LABEL[p["group"]])}</div>')
        last_group = p["group"]
    total = sum(p["cells"].values())
    def cell_do(en, k):
        if k == 3:
            return "Consistent. Keep the pages this assistant cites for this question accurate and current."
        if k == 2:
            return "Usually named. Check which provider replaces Aiven in the run that misses it."
        extra = " Perplexity never named Aiven for any ClickHouse question." if en == "perplexity" and p["group"] == "ClickHouse" else ""
        lead = "Rarely named." if k == 1 else "Missing."
        return f"{lead} Look at the pages {ENGINE[en]} cites for this question and publish or pitch one that answers it directly.{extra} {MOVE[p['group']]}"
    cell_html = []
    for en in engs:
        k = p["cells"][en]
        attrs = tipattr(f"{ENGINE[en]}: {p['text']}", f"Named Aiven in {k} of 3 runs.", cell_do(en, k))
        cell_html.append(f'<span class="cell v{k}" {attrs}></span>')
    cells = "".join(cell_html)
    weak = " weak" if total <= 6 else ""
    tot_do = ("One of the seven weakest questions, so a priority for new content. " + MOVE[p["group"]]) if total <= 6 else "Healthy. Keep monitoring it weekly."
    grid_rows.append(
        f'<div class="grow{weak}"><span class="ptext">{e(p["text"])}</span>{cells}<span class="tot" {tipattr(p["text"], f"{total} of 12 answers across the four assistants named Aiven.", tot_do)}>{total}<small>/12</small></span></div>'
    )
    table2.append("<tr><td>" + e(p["text"]) + "</td>" + "".join(f"<td>{p['cells'][en]}</td>" for en in engs) + f"<td>{total}/12</td></tr>")

# ---------- Chart 3: citations ----------
cite_html = []
for c in d["c3a"]:
    about, todo = CITE.get(c["domain"], ("", "Check how this site describes Aiven, and ask for corrections where needed."))
    mean = f"Cited in {pct(c['pct'])} of {d['c3n']} Kafka answers with sources. {about}".strip()
    cls = " aiven" if c["domain"] == "aiven.io" else ""
    cite_html.append(
        f'<div class="brow{cls}" {tipattr(c["domain"], mean, todo)}>'
        f'<span class="bname">{e(c["domain"])}</span><span class="track"><i class="first" style="width:{c["pct"]}%"></i></span>'
        f'<span class="bval">{pct(c["pct"])}</span></div>'
    )
cite_rows = "".join(cite_html)
eng_html = []
for c in d["c3b"]:
    mean = f"Names Aiven in {pct(c['named_pct'])} of answers, and cites aiven.io in {c['cites']} of {c['n']} answers with sources ({pct(c['pct'])})."
    eng_html.append(
    f'<div class="pair" {tipattr(ENGINE[c["engine"]], mean, ENGINE_TIP[c["engine"]])}>'
    f'<span class="bname">{ENGINE[c["engine"]]}</span>'
    f'<span class="tracks"><span class="track"><i class="named solo" style="width:{c["named_pct"]}%"></i></span>'
    f'<span class="track"><i class="first" style="width:{c["pct"]}%"></i></span></span>'
    f'<span class="bval">{pct(c["named_pct"])}<small>{pct(c["pct"])} cite</small></span></div>'
    )
eng_rows = "".join(eng_html)
table3 = "".join(f"<tr><td>{e(c['domain'])}</td><td>{pct(c['pct'])}</td></tr>" for c in d["c3a"])
table3b = "".join(
    f"<tr><td>{ENGINE[c['engine']]}</td><td>{pct(c['named_pct'])}</td><td>{c['cites']}/{c['n']} ({pct(c['pct'])})</td></tr>" for c in d["c3b"]
)

def rowlist(items, tipfmt, dofmt):
    return "".join(
        f'<div class="brow{" aiven" if c["aiven"] else ""}" {tipattr(c["label"], tipfmt(c), dofmt(c))}>'
        f'<span class="bname">{e(c["label"])}</span><span class="track"><i class="first" style="width:{c["pct"]}%"></i></span>'
        f'<span class="bval">{pct(c["pct"])}</span></div>'
        for c in items
    )
fmt_rows = rowlist(d["c4a"], lambda c: f'{pct(c["pct"])} of {c["n"]} cited pages are comparison or best-of lists.', lambda c: FORMAT_TIP.get(c["label"], ""))
own_rows = rowlist(sorted(d["c4b"], key=lambda c: -c["pct"]), lambda c: f'{c["n"]:,} of {d["c4n_all"]:,} citations ({pct(c["pct"])}).', lambda c: OWNER_TIP.get(c["label"], ""))
table4 = "".join(f"<tr><td>{e(c['label'])}</td><td>{pct(c['pct'])}</td><td>{c['n']}</td></tr>" for c in d["c4a"])
table4b = "".join(f"<tr><td>{e(c['label'])}</td><td>{pct(c['pct'])}</td><td>{c['n']}</td></tr>" for c in d["c4b"])
tp = d["devpg_topics"]

t = d["tiles"]
links = " · ".join(
    x for x in [
        f'<a href="{e(LINKEDIN_URL)}">LinkedIn</a>' if LINKEDIN_URL else "",
        f'<a href="{e(GITHUB_URL)}">Code and data on GitHub</a>' if GITHUB_URL else "",
    ] if x
)

page = f"""<!DOCTYPE html>
<html lang="en" data-mode="light"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aiven AI Visibility Snapshot</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Inter+Tight:wght@300;400&display=swap" rel="stylesheet">
<style>
/* VOICE work: a graphics-desk briefing for a marketing and sales leadership team
   IDEA the first weekly AI-visibility report you would hand Aiven's leadership
   PICTURE small multiples of who AI assistants name, and name first, per question type
   COLOUR plum-black ground, white ink, rose for Aiven, dusk for every competitor
   TYPE Inter Tight 300 for the finding and figures, Inter for everything else
   LAYOUT finding, four figures, then the main chart across the full width; one column on a phone */
:root{{color-scheme:dark;--bg:#1a0f1f;--ink:#f6eef5;--sub:#bba9c3;--rule:#3a2b41;--panel:#241730;--a1:#7e3756;--a2:#bd5677;--a3:#f6809c;--hi:#f6809c;--c1:#554463;--c2:#9a86b3;--zero:#2c2033;--card:#f6809c;--tipbg:#f6eef5;--tipink:#1a0f1f;--tiplabel:#9c2f52;--tiprule:#d9c8d6}}
:root[data-mode=light]{{color-scheme:light;--bg:#ffffff;--ink:#1a0f1f;--sub:#5c4c66;--rule:#e6dce8;--panel:#f7f1f6;--a1:#ee95ab;--a2:#d4527a;--a3:#a1284e;--hi:#b92f59;--c1:#b7a8c4;--c2:#7a6396;--zero:#efe8f1;--card:#f6809c;--tipbg:#1a0f1f;--tipink:#f6eef5;--tiplabel:#f6809c;--tiprule:#3a2b41}}
*{{box-sizing:border-box;min-width:0}}
html{{background:var(--bg)}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;overflow-x:clip}}
a{{color:var(--hi)}}
.band{{padding:clamp(28px,4vw,56px) max(5vw,16px)}}
.wrap{{max-width:1240px;margin:0 auto}}
h1{{font:300 clamp(32px,4.6vw,52px)/1.05 "Inter Tight",Inter,sans-serif;letter-spacing:-.02em;margin:0 0 14px;max-width:22ch;text-wrap:balance}}
h2{{font:400 clamp(24px,2.6vw,30px)/1.15 "Inter Tight",Inter,sans-serif;letter-spacing:-.01em;margin:0 0 8px;text-wrap:balance}}
h3{{font-size:16px;font-weight:600;margin:0}}
p{{margin:0 0 12px;max-width:68ch}}
.lead{{font-size:17px;color:var(--sub)}}
.by{{font-size:14px;color:var(--sub);margin-bottom:22px}}
.figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(13em,1fr));gap:12px;margin:26px 0 30px}}
.fig1{{background:var(--panel);border-radius:16px;padding:18px 20px;cursor:help;outline-offset:3px}}
.fig1 b{{display:block;font:300 clamp(38px,4vw,54px)/1 "Inter Tight",Inter,sans-serif;margin-bottom:8px;white-space:nowrap;color:var(--hi)}}
.top{{display:grid;gap:8px 48px;align-items:end;margin-bottom:34px}}
.top .figs{{margin:0}}
@media(min-width:980px){{.top{{grid-template-columns:minmax(0,1.15fr) minmax(0,1fr)}}.top .figs{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
.fig1 span{{font-size:14px;color:var(--sub)}}
.legend{{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;color:var(--sub);margin:4px 0 14px}}
.sw{{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:6px;vertical-align:-1px}}
.multiples{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,21rem),1fr));gap:14px}}
.panel{{background:var(--panel);border:1px solid var(--rule);border-radius:6px;padding:14px 16px 8px}}
.panel .n{{font-size:13px;color:var(--sub);margin:0 0 8px}}
.multiples .brow{{grid-template-columns:minmax(0,1fr) auto;grid-template-areas:"n v" "t t";gap:3px 10px;padding:6px 0}}
.multiples .bname{{grid-area:n}}.multiples .bval{{grid-area:v}}.multiples .track{{grid-area:t}}
.multiples .bval small{{display:inline;margin-left:6px}}
.brow,.pair{{display:grid;grid-template-columns:9.5rem minmax(0,1fr) 4.6rem;align-items:center;gap:10px;padding:5px 0;outline-offset:2px;border-radius:3px}}
.bname{{font-size:14px;color:var(--sub);overflow-wrap:anywhere;line-height:1.25}}
.aiven .bname{{color:var(--ink);font-weight:600}}
.track{{position:relative;height:14px;border-left:1px solid var(--rule)}}
.track i{{position:absolute;left:0;top:0;height:14px;border-radius:0 4px 4px 0}}
.named{{background:var(--c1)}}.first{{background:var(--c2)}}
.aiven .named{{background:var(--a1)}}.aiven .first{{background:var(--a3)}}
.named.solo{{background:var(--c2)}}
.bval{{font-size:14px;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}
.bval small{{display:block;font-size:13px;color:var(--sub)}}
.tracks{{display:grid;gap:4px}}.tracks .track{{height:10px}}.tracks .track i{{height:10px}}
.pair .first{{background:var(--a3)}}
.cols{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,26rem),1fr));gap:28px 40px;align-items:start}}
.grid{{border-top:1px solid var(--rule)}}
@media(min-width:900px){{.sticky{{position:sticky;top:24px}}}}
.gcols,.grow{{display:grid;grid-template-columns:minmax(0,1fr) repeat(4,3.9rem) 3.4rem;gap:4px;align-items:center}}
.gcols{{font-size:13px;color:var(--sub);padding:8px 0 4px;position:sticky;top:0;background:var(--panel);z-index:1}}
.gcols span{{text-align:center}}
.gcols b{{font-weight:400}}.gcols .sh{{display:none}}
.gcols .lg{{display:block;font-size:12px;white-space:nowrap}}
.ghead{{font-size:13px;font-weight:600;color:var(--sub);padding:12px 0 4px;border-bottom:1px solid var(--rule)}}
.grow{{padding:3px 0}}
.ptext{{font-size:14px;line-height:1.3;color:var(--sub)}}
.grow.weak .ptext{{color:var(--ink);font-weight:500}}
.cell{{height:26px;border-radius:3px;background:var(--zero)}}
.cell.v1{{background:var(--a1)}}.cell.v2{{background:var(--a2)}}.cell.v3{{background:var(--a3)}}
.tot{{text-align:right;font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}}
.tot small{{color:var(--sub)}}
.recs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,20rem),1fr));gap:14px;counter-reset:r}}
.rec{{background:var(--panel);border:1px solid var(--rule);border-radius:6px;padding:16px}}
.rec h3{{font-size:17px;margin-bottom:8px}}
.rec p{{font-size:15px}}
p.rec{{max-width:none;margin:0}}
.rec .ev{{color:var(--sub);font-size:14px}}
.jump{{font-size:14px;color:var(--sub);margin:-6px 0 34px;max-width:none}}
.moves{{background:var(--bg)}}
.moves h2{{font-size:clamp(28px,3.4vw,40px);margin-bottom:6px}}
.mlead{{color:var(--sub);margin-bottom:24px}}
.mgrid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr));gap:26px 36px}}
.move{{background:var(--card);color:#1a0f1f;border-radius:20px;padding:24px 24px 22px}}
.move .num{{display:block;font:300 64px/1 "Inter Tight",Inter,sans-serif;margin-bottom:10px}}
.move h3{{font-size:21px;line-height:1.25;margin-bottom:10px}}
.move p{{font-size:16px}}
.move .ev{{font-size:14px;color:#4a1f33}}
.own{{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 0}}
.own span{{font-size:13px;font-weight:600;border:1.5px solid #1a0f1f;border-radius:999px;padding:3px 10px}}
ul,ol{{margin:0 0 12px;padding-left:1.2em;max-width:72ch}}
li{{margin-bottom:6px}}
details{{margin-top:12px;font-size:14px;color:var(--sub)}}
summary{{cursor:pointer;padding:6px 0;min-height:44px;display:flex;align-items:center}}
.scroll{{overflow-x:auto}}
table{{border-collapse:collapse;font-size:14px;color:var(--ink)}}
th,td{{text-align:left;padding:5px 12px 5px 0;border-bottom:1px solid var(--rule)}}
td:not(:first-child),th:not(:first-child){{text-align:right;font-variant-numeric:tabular-nums}}
.alt{{background:var(--panel);border-block:1px solid var(--rule)}}
footer{{font-size:14px;color:var(--sub)}}
[tabindex]:focus-visible{{outline:2px solid var(--a3)}}
#tip{{position:fixed;z-index:9;pointer-events:none;background:var(--tipbg);color:var(--tipink);font-size:13px;line-height:1.4;padding:10px 12px;border-radius:10px;width:max-content;max-width:300px;opacity:0;transition:opacity .12s;box-shadow:0 6px 24px rgba(0,0,0,.35)}}
#tip b{{display:block;font-size:13px;margin-bottom:4px}}
#tip p{{margin:0 0 6px;max-width:none}}
#tip .do{{margin:0;padding-top:6px;border-top:1px solid var(--tiprule)}}
#tip .do span{{display:block;font-size:12px;font-weight:600;color:var(--tiplabel);margin-bottom:2px}}
@media(prefers-reduced-motion:reduce){{#tip{{transition:none}}}}
.bar{{display:flex;justify-content:flex-end;margin:-8px 0 14px}}
#mode{{font:500 14px Inter,system-ui,sans-serif;color:var(--ink);background:var(--panel);border:1px solid var(--rule);border-radius:999px;min-height:44px;padding:0 18px;cursor:pointer;display:inline-flex;align-items:center;gap:8px}}
#mode:hover{{border-color:var(--sub)}}
#mode:focus-visible{{outline:2px solid var(--hi);outline-offset:2px}}
#mode i{{width:14px;height:14px;border-radius:50%;background:linear-gradient(90deg,#ffffff 50%,#1a0f1f 50%);border:1px solid var(--sub)}}
@media(max-width:600px){{.brow,.pair{{grid-template-columns:7rem minmax(0,1fr) 4.2rem;gap:8px}}.gcols,.grow{{grid-template-columns:minmax(0,1fr) repeat(4,1.9rem) 2.8rem}}.cell{{height:22px}}.gcols .lg{{display:none}}.gcols .sh{{display:block}}}}
</style>
<script>try{{if(localStorage.getItem('bg')==='dark')delete document.documentElement.dataset.mode}}catch(e){{}}</script>
</head><body>

<header class="band"><div class="wrap">
<div class="bar"><button id="mode" type="button" aria-pressed="false"><i></i><span>Light background</span></button></div>
<div class="top"><div>
<h1>AI assistants name Aiven in {pct(t['named'])} of buying answers, but put it first in only {pct(t['first'])}</h1>
<p class="lead">I asked ChatGPT, Claude, Gemini and Perplexity 26 questions that developers and engineering leaders ask when choosing managed Kafka, Postgres and ClickHouse, three times each. Aiven is everywhere on multi-cloud and platform questions, and close to invisible when a developer picks Postgres or streams Kafka into ClickHouse.</p>
<p class="by">An independent snapshot by {e(AUTHOR)}, collected 1 December 2026. Not affiliated with Aiven.</p>
</div><div class="figs">
<div class="fig1" {tipattr("Named in answers", f"Aiven is named in {pct(t['named'])} of 312 answers to questions that don't mention it, more than any other provider.", "Visibility isn't the problem; being the recommendation is. Focus on first mentions.")}><b>{pct(t['named'])}</b><span>of 312 answers name Aiven, more than any other provider</span></div>
<div class="fig1" {tipattr("Named first", f"Aiven is named first in {pct(t['first'])} of answers, level with Confluent.", "Win first mentions on the intents where Aiven is strongest: multi-cloud, cost, bring-your-own-cloud and the free tier.")}><b>{pct(t['first'])}</b><span>name Aiven first, the same share as Confluent</span></div>
<div class="fig1" {tipattr("The weakest questions", "Aiven is named in 1 of 12 answers for pgvector side projects, for Django hosting, and for streaming Kafka into ClickHouse.", "These are the content gaps behind moves 1 and 2.")}><b>1 in 12</b><span>answers name Aiven for pgvector side projects, Django hosting, or Kafka into ClickHouse</span></div>
<div class="fig1" {tipattr("Who gets cited", f"instaclustr.com is cited in {pct(t['insta_cited'])} of answers with sources, aiven.io in {pct(t['aiven_cited'])}.", "Instaclustr wins with 'Top N' comparison lists. Move 3 closes that gap.")}><b>{pct(t['insta_cited'])}</b><span>of answers with sources cite instaclustr.com, against {pct(t['aiven_cited'])} for aiven.io</span></div>
</div></div>
<p class="jump"><a href="#moves">Jump to the three recommended moves</a> · Hover or tap any figure, bar or square for what it means and what to do about it.</p>

<h2>Aiven leads the platform question and trails on developer Postgres and ClickHouse</h2>
<p>Share of answers that name each provider, and that name it first. Top five providers per question type.</p>
<div class="legend"><span><i class="sw" style="background:var(--a1)"></i>Aiven named</span><span><i class="sw" style="background:var(--a3)"></i>Aiven named first</span><span><i class="sw" style="background:var(--c1)"></i>Competitor named</span><span><i class="sw" style="background:var(--c2)"></i>Competitor named first</span></div>
<div class="multiples">{''.join(panels)}</div>
<details><summary>Show as a table</summary><div class="scroll"><table><thead><tr><th>Question type</th><th>Provider</th><th>Named</th><th>Named first</th></tr></thead><tbody>{''.join(table1)}</tbody></table></div></details>
</div></header>

<section class="band alt"><div class="wrap cols">
<div class="sticky">
<h2>Seven questions where Aiven is named in half the answers or fewer</h2>
<p>Each square is one assistant answering one question three times. The brighter the square, the more of those runs named Aiven.</p>
<p>They are the questions in white. Three are developer Postgres questions (pgvector side projects, Django hosting, a new SaaS app). Two are ClickHouse questions, including streaming Kafka into ClickHouse, which is Aiven's integrated pitch. The last two ask about cutting Kafka costs and avoiding vendor lock-in.</p>
<p>Perplexity never named Aiven for any ClickHouse question. Add a free tier to the developer Postgres question, and Aiven appears in 11 of 12 answers.</p>
<div class="legend"><span><i class="sw" style="background:var(--zero)"></i>0 of 3 runs</span><span><i class="sw" style="background:var(--a1)"></i>1</span><span><i class="sw" style="background:var(--a2)"></i>2</span><span><i class="sw" style="background:var(--a3)"></i>3 of 3</span></div>
</div>
<div>
<div class="grid"><div class="gcols"><span style="text-align:left">Question</span><span><b class="lg">ChatGPT</b><b class="sh">GPT</b></span><span><b class="lg">Claude</b><b class="sh">Cl</b></span><span><b class="lg">Gemini</b><b class="sh">Gem</b></span><span><b class="lg">Perplexity</b><b class="sh">Px</b></span><span style="text-align:right">Total</span></div>
{''.join(grid_rows)}</div>
<details><summary>Show as a table</summary><div class="scroll"><table><thead><tr><th>Question</th><th>ChatGPT</th><th>Claude</th><th>Gemini</th><th>Perplexity</th><th>Total</th></tr></thead><tbody>{''.join(table2)}</tbody></table></div></details>
</div>
</div></section>

<section class="band"><div class="wrap">
<h2>Competitors' content is winning the citations</h2>
<p>When assistants searched the web for Kafka questions, they cited Instaclustr, Confluent and independent comparison sites more often than aiven.io. Claude names Aiven more often than any other assistant does, but rarely cites Aiven's own site.</p>
<div class="cols" style="margin-top:18px">
<section class="panel"><h3>Sites cited in Kafka answers</h3><p class="n">Share of {d['c3n']} Kafka answers with sources</p>{cite_rows}
<details><summary>Show as a table</summary><div class="scroll"><table><thead><tr><th>Domain</th><th>Cited in</th></tr></thead><tbody>{table3}</tbody></table></div></details></section>
<section class="panel"><h3>Naming Aiven vs citing aiven.io</h3><p class="n">All unbranded questions, by assistant</p>
<div class="legend"><span><i class="sw" style="background:var(--c2)"></i>Names Aiven</span><span><i class="sw" style="background:var(--a3)"></i>Cites aiven.io (answers with sources)</span></div>{eng_rows}
<details><summary>Show as a table</summary><div class="scroll"><table><thead><tr><th>Assistant</th><th>Names Aiven</th><th>Cites aiven.io</th></tr></thead><tbody>{table3b}</tbody></table></div></details></section>
</div>
<p style="margin-top:18px">Gemini searched the web in only 55% of answers, but named Aiven about as often without searching as with it (77% vs 79%). Aiven's presence is largely in the models' training data, so pages published today reach answers mainly through search.</p>
<h2 style="margin-top:38px">Comparison lists earn the citations, and Aiven publishes none that get cited</h2>
<p>Nearly half the cited pages are comparison or "best of" lists. Instaclustr publishes them and is cited for them; aiven.io is cited only for product pages and docs. Most cited pages come from other vendors and competitors, not neutral reviewers.</p>
<div class="cols" style="margin-top:18px">
<section class="panel"><h3>Share of cited pages that are comparison or best-of lists</h3><p class="n">Classified from page titles, {d['c4a'][0]['n']:,} citations from ChatGPT, Claude and Perplexity</p>{fmt_rows}
<details><summary>Show as a table</summary><div class="scroll"><table><thead><tr><th>Source</th><th>Comparison lists</th><th>Cited pages</th></tr></thead><tbody>{table4}</tbody></table></div></details></section>
<section class="panel"><h3>Who published the cited pages</h3><p class="n">Share of all {d['c4n_all']:,} citations, by the site's owner</p>{own_rows}
<details><summary>Show as a table</summary><div class="scroll"><table><thead><tr><th>Owner</th><th>Share</th><th>Citations</th></tr></thead><tbody>{table4b}</tbody></table></div></details></section>
</div>
<p style="margin-top:18px">Some cited pages argue against Aiven: 18 citations went to "Aiven alternatives" pages on GitHub, Substack and two competitors' sites.</p>
</div></section>

<section class="band moves" id="moves"><div class="wrap">
<h2>Three moves, in order of payoff</h2>
<p class="mlead">Each one answers a gap in the data above, and each can be measured in the next run.</p>
<div class="mgrid">
<article class="move"><span class="num">1</span><h3>Own the developer Postgres questions</h3><p>Publish self-contained pages for pgvector side projects and framework hosting (Django, Rails, Next.js) that lead with the free tier, which needs no credit card and has no time limit.</p><p class="ev"><b>Why:</b> 1 of 12 answers name Aiven for these questions; 11 of 12 do once the free tier is in the question. neon.com is cited in 64% of these answers, and pricing and free tiers are the subject of {pct(tp['Pricing and cost'])} and {pct(tp['Free tier'])} of the pages cited.</p><p class="own"><span>Docs</span><span>DevRel</span></p></article>
<article class="move"><span class="num">2</span><h3>Tell the Kafka-to-ClickHouse story</h3><p>A reference architecture and tutorial for streaming Kafka into ClickHouse on one platform, written so each section answers one question on its own.</p><p class="ev"><b>Why:</b> 1 of 12 answers name Aiven for this question, and ClickHouse Cloud is named first in 92% of ClickHouse answers.</p><p class="own"><span>Product Marketing</span><span>DevRel</span></p></article>
<article class="move"><span class="num">3</span><h3>Win the Kafka citations back</h3><p>Publish fair, well-sourced comparison pages (best managed Kafka for a use case, cost and multi-cloud comparisons) that assistants can cite, and reach the comparison sites they already cite. Answer the "Aiven alternatives" pages, and retire older pages that still describe a free MySQL plan.</p><p class="ev"><b>Why:</b> {pct(d['c4a'][0]['pct'])} of cited pages are comparison lists, including 79% of Instaclustr's and none of aiven.io's. instaclustr.com is cited in 55% of Kafka answers with sources, aiven.io in 30%.</p><p class="own"><span>Content</span><span>Communications</span></p></article>
</div>
</div></section>

<section class="band alt"><div class="wrap">
<h2>What assistants already get right</h2>
<div class="recs"><p class="rec">All 12 answers on creating a Kafka topic with Terraform used the correct <code>aiven_kafka_topic</code> resource from the <code>aiven/aiven</code> provider.</p>
<p class="rec">All 12 free-tier answers said correctly that it needs no credit card and has no time limit. ChatGPT also reported the MySQL free tier's retirement; one Gemini answer still listed MySQL as free.</p></div>
</div></section>

<section class="band"><div class="wrap cols">
<div>
<h2>What I would do in the first 90 days</h2>
<ol>
<li>Weeks 1 to 2: set a baseline by tracking a prompt set like this one in Peec, across both audiences.</li>
<li>Weeks 2 to 4: brief Communications, DevRel and community leads on which sources the assistants cite for each question type (the comparison lists, publishers, analysts and developer communities that matter), so briefings, outreach and community time go where they move answers.</li>
<li>Weeks 3 to 4: start a weekly report to marketing and sales leadership that ties visibility to signups and trials in Omni and Salesforce, with attribution caveats stated plainly.</li>
<li>Month 2: ship the content moves with Docs, DevRel and Product Marketing. With Communications, agree a short list of comparison publishers and analysts to brief and correct; with DevRel, plan a steady presence in the communities behind developer Postgres questions.</li>
<li>Month 2 to 3: build the technical SEO roadmap for aiven.io (crawlability, rendering, structured data on docs) and test where agents fail between recommendation and first task.</li>
<li>Month 3: re-run and compare against the baseline, including whether the outreach and community work moved citations. Roll out what worked, and add analysis of how each answer describes Aiven.</li>
</ol>
</div>
<div>
<h2>Method and limits</h2>
<p>26 unbranded questions plus 4 that name Aiven, each asked 3 times of ChatGPT (chat-latest), Claude (Sonnet 5.5), Gemini (3.5 Flash) and Perplexity (Agent API, fast) with web search available: 360 answers. Providers were matched by name in the answer text; "named first" is the order of first mention among 11 tracked providers.</p>
<ul>
<li>A single collection date, through the APIs; consumer apps can answer differently.</li>
<li>A mention can be negative, so "named first" is the better measure of a recommendation.</li>
<li>Perplexity's API currently runs an OpenAI model on Perplexity's search.</li>
<li>Cited sites were classified by owner from the domain, hand-checked for the domains behind about 90% of citations; page format comes from the title. Gemini returns no page titles, so format figures use the other three assistants.</li>
<li>This shows visibility, not its effect on signups or revenue.</li>
</ul>
</div>
</div></section>

<footer class="band alt"><div class="wrap"><p>{e(AUTHOR)}, December 2026. {links}</p></div></footer>

<div id="tip" role="tooltip"></div>
<script>
{{
const tip=document.getElementById('tip');
let pinned=null;
const fill=el=>{{tip.replaceChildren();const t=document.createElement('b');t.textContent=el.dataset.tip;tip.append(t);if(el.dataset.m){{const m=document.createElement('p');m.textContent=el.dataset.m;tip.append(m)}}if(el.dataset.a){{const a=document.createElement('p');a.className='do';const l=document.createElement('span');l.textContent='What to do';a.append(l,document.createTextNode(el.dataset.a));tip.append(a)}}}};
const place=(x,y)=>{{const r=tip.getBoundingClientRect();let L=x+14,T=y+14;if(L+r.width>innerWidth-8)L=x-r.width-14;if(T+r.height>innerHeight-8)T=y-r.height-14;tip.style.left=Math.max(8,L)+'px';tip.style.top=Math.max(8,T)+'px'}};
const show=(el,x,y)=>{{fill(el);tip.style.opacity=1;place(x,y)}};
const hide=()=>{{tip.style.opacity=0;pinned=null}};
const atEl=el=>{{const r=el.getBoundingClientRect();return [r.left+Math.min(r.width/2,40),r.bottom]}};
for(const el of document.querySelectorAll('[data-tip]')){{
el.addEventListener('mousemove',ev=>{{if(!pinned)show(el,ev.clientX,ev.clientY)}});
el.addEventListener('mouseleave',()=>{{if(!pinned)hide()}});
el.addEventListener('focus',()=>show(el,...atEl(el)));
el.addEventListener('blur',()=>{{if(pinned!==el)hide()}});
el.addEventListener('click',ev=>{{ev.stopPropagation();if(pinned===el){{hide();return}}pinned=el;show(el,...atEl(el))}});
}}
document.addEventListener('click',hide);
addEventListener('scroll',()=>{{if(pinned)hide()}},{{passive:true}});
addEventListener('keydown',ev=>{{if(ev.key==='Escape')hide()}});
const mb=document.getElementById('mode');
const setMode=m=>{{const light=m==='light';if(light)document.documentElement.dataset.mode='light';else delete document.documentElement.dataset.mode;mb.setAttribute('aria-pressed',String(light));mb.querySelector('span').textContent=light?'Dark background':'Light background'}};
setMode(document.documentElement.dataset.mode==='light'?'light':'dark');
mb.addEventListener('click',ev=>{{ev.stopPropagation();const m=document.documentElement.dataset.mode==='light'?'dark':'light';setMode(m);try{{localStorage.setItem('bg',m)}}catch(e){{}}}});
}}
</script>
</body></html>
"""
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(page, encoding="utf-8")
print(f"Wrote {OUT} ({len(page):,} bytes)")
