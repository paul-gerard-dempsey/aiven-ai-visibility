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


# ---------- Chart 1: small multiples ----------
panels = []
table1 = []
for g in d["c1"]:
    rows = []
    for b in g["brands"]:
        is_a = b["brand"] == "Aiven"
        tip = f"{b['brand']} · {GROUP_LABEL[g['group']]}: named in {pct(b['named'])} of {g['n']} answers, named first in {pct(b['first'])}"
        rows.append(
            f'<div class="brow{" aiven" if is_a else ""}" tabindex="0" data-tip="{e(tip)}">'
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
    cells = "".join(
        f'<span class="cell v{p["cells"][en]}" tabindex="0" data-tip="{e(ENGINE[en])}: Aiven named in {p["cells"][en]} of 3 runs"></span>'
        for en in engs
    )
    weak = " weak" if total <= 6 else ""
    grid_rows.append(
        f'<div class="grow{weak}"><span class="ptext">{e(p["text"])}</span>{cells}<span class="tot">{total}<small>/12</small></span></div>'
    )
    table2.append("<tr><td>" + e(p["text"]) + "</td>" + "".join(f"<td>{p['cells'][en]}</td>" for en in engs) + f"<td>{total}/12</td></tr>")

# ---------- Chart 3: citations ----------
cite_rows = "".join(
    f'<div class="brow{" aiven" if c["domain"] == "aiven.io" else ""}" tabindex="0" data-tip="{e(c["domain"])}: cited in {pct(c["pct"])} of {d["c3n"]} Kafka answers with sources">'
    f'<span class="bname">{e(c["domain"])}</span><span class="track"><i class="first" style="width:{c["pct"]}%"></i></span>'
    f'<span class="bval">{pct(c["pct"])}</span></div>'
    for c in d["c3a"]
)
eng_rows = "".join(
    f'<div class="pair" tabindex="0" data-tip="{ENGINE[c["engine"]]}: names Aiven in {pct(c["named_pct"])} of answers; cites aiven.io in {c["cites"]} of {c["n"]} answers with sources ({pct(c["pct"])})">'
    f'<span class="bname">{ENGINE[c["engine"]]}</span>'
    f'<span class="tracks"><span class="track"><i class="named solo" style="width:{c["named_pct"]}%"></i></span>'
    f'<span class="track"><i class="first" style="width:{c["pct"]}%"></i></span></span>'
    f'<span class="bval">{pct(c["named_pct"])}<small>{pct(c["pct"])} cite</small></span></div>'
    for c in d["c3b"]
)
table3 = "".join(f"<tr><td>{e(c['domain'])}</td><td>{pct(c['pct'])}</td></tr>" for c in d["c3a"])
table3b = "".join(
    f"<tr><td>{ENGINE[c['engine']]}</td><td>{pct(c['named_pct'])}</td><td>{c['cites']}/{c['n']} ({pct(c['pct'])})</td></tr>" for c in d["c3b"]
)

def rowlist(items, tipfmt):
    return "".join(
        f'<div class="brow{" aiven" if c["aiven"] else ""}" tabindex="0" data-tip="{e(tipfmt(c))}">'
        f'<span class="bname">{e(c["label"])}</span><span class="track"><i class="first" style="width:{c["pct"]}%"></i></span>'
        f'<span class="bval">{pct(c["pct"])}</span></div>'
        for c in items
    )
fmt_rows = rowlist(d["c4a"], lambda c: f'{c["label"]}: {pct(c["pct"])} of {c["n"]} cited pages are comparison or best-of lists')
own_rows = rowlist(sorted(d["c4b"], key=lambda c: -c["pct"]), lambda c: f'{c["label"]}: {c["n"]} of {d["c4n_all"]} citations ({pct(c["pct"])})')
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
<html lang="en"><head><meta charset="utf-8">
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
:root{{color-scheme:dark;--bg:#1a0f1f;--ink:#f6eef5;--sub:#bba9c3;--rule:#3a2b41;--panel:#21152a;--a1:#7e3756;--a2:#bd5677;--a3:#f6809c;--c1:#554463;--c2:#9a86b3;--zero:#2c2033}}
:root[data-theme=light],:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
html{{background:var(--bg)}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,-apple-system,"Segoe UI",sans-serif;overflow-x:clip}}
a{{color:var(--a3)}}
.band{{padding:clamp(28px,4vw,56px) max(5vw,16px)}}
.wrap{{max-width:1240px;margin:0 auto}}
h1{{font:300 clamp(32px,4.6vw,52px)/1.05 "Inter Tight",Inter,sans-serif;letter-spacing:-.02em;margin:0 0 14px;max-width:22ch;text-wrap:balance}}
h2{{font:400 clamp(24px,2.6vw,30px)/1.15 "Inter Tight",Inter,sans-serif;letter-spacing:-.01em;margin:0 0 8px;text-wrap:balance}}
h3{{font-size:16px;font-weight:600;margin:0}}
p{{margin:0 0 12px;max-width:68ch}}
.lead{{font-size:17px;color:var(--sub)}}
.by{{font-size:14px;color:var(--sub);margin-bottom:22px}}
.figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(13em,1fr));gap:1px;background:var(--rule);border:1px solid var(--rule);margin:26px 0 30px}}
.fig1{{background:var(--bg);padding:14px 16px}}
.fig1 b{{display:block;font:300 clamp(30px,3.2vw,42px)/1 "Inter Tight",Inter,sans-serif;margin-bottom:6px;white-space:nowrap}}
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
#tip{{position:fixed;pointer-events:none;background:#f6eef5;color:#1a0f1f;font-size:13px;line-height:1.35;padding:7px 9px;border-radius:4px;max-width:260px;opacity:0;transition:opacity .12s}}
@media(prefers-reduced-motion:reduce){{#tip{{transition:none}}}}
@media(max-width:600px){{.brow,.pair{{grid-template-columns:7rem minmax(0,1fr) 4.2rem;gap:8px}}.gcols,.grow{{grid-template-columns:minmax(0,1fr) repeat(4,1.9rem) 2.8rem}}.cell{{height:22px}}.gcols .lg{{display:none}}.gcols .sh{{display:block}}}}
</style></head><body>

<header class="band"><div class="wrap">
<div class="top"><div>
<h1>AI assistants name Aiven in {pct(t['named'])} of buying answers, but put it first in only {pct(t['first'])}</h1>
<p class="lead">I asked ChatGPT, Claude, Gemini and Perplexity 26 questions that developers and engineering leaders ask when choosing managed Kafka, Postgres and ClickHouse, three times each. Aiven is everywhere on multi-cloud and platform questions, and close to invisible when a developer picks Postgres or streams Kafka into ClickHouse.</p>
<p class="by">An independent snapshot by {e(AUTHOR)}, collected 1 December 2026. Not affiliated with Aiven.</p>
</div><div class="figs">
<div class="fig1"><b>{pct(t['named'])}</b><span>of 312 answers name Aiven, more than any other provider</span></div>
<div class="fig1"><b>{pct(t['first'])}</b><span>name Aiven first, the same share as Confluent</span></div>
<div class="fig1"><b>1 in 12</b><span>answers name Aiven for pgvector side projects, Django hosting, or Kafka into ClickHouse</span></div>
<div class="fig1"><b>{pct(t['insta_cited'])}</b><span>of answers with sources cite instaclustr.com, against {pct(t['aiven_cited'])} for aiven.io</span></div>
</div></div>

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

<section class="band alt"><div class="wrap">
<h2>Three moves, in order of payoff</h2>
<div class="recs">
<article class="rec"><h3>1. Own the developer Postgres questions</h3><p>Publish self-contained pages for pgvector side projects and framework hosting (Django, Rails, Next.js) that lead with the free tier, which needs no credit card and has no time limit.</p><p class="ev">Evidence: 1 of 12 answers name Aiven for these questions; 11 of 12 do once the free tier is in the question. neon.com is cited in 64% of these answers, and pricing and free tiers are the subject of {pct(tp['Pricing and cost'])} and {pct(tp['Free tier'])} of the pages cited. Owners: Docs, DevRel.</p></article>
<article class="rec"><h3>2. Tell the Kafka-to-ClickHouse story</h3><p>A reference architecture and tutorial for streaming Kafka into ClickHouse on one platform, written so each section answers one question on its own.</p><p class="ev">Evidence: 1 of 12 answers name Aiven, and ClickHouse Cloud is named first in 92% of ClickHouse answers. Owners: Product Marketing, DevRel.</p></article>
<article class="rec"><h3>3. Win the Kafka citations back</h3><p>Publish fair, well-sourced comparison pages (best managed Kafka for a use case, cost and multi-cloud comparisons) that assistants can cite, and reach the comparison sites they already cite. Answer the "Aiven alternatives" pages, and retire older pages that still describe a free MySQL plan.</p><p class="ev">Evidence: {pct(d['c4a'][0]['pct'])} of cited pages are comparison lists, including 79% of Instaclustr's and none of aiven.io's. instaclustr.com is cited in 55% of Kafka answers with sources, aiven.io in 30%. Owners: Content, Communications.</p></article>
</div>
<h2 style="margin-top:34px">What assistants already get right</h2>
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
const show=(el,x,y)=>{{tip.textContent=el.dataset.tip;tip.style.opacity=1;const r=tip.getBoundingClientRect();let L=x+14,T=y+14;if(L+r.width>innerWidth-8)L=x-r.width-14;if(T+r.height>innerHeight-8)T=y-r.height-14;tip.style.left=Math.max(8,L)+'px';tip.style.top=Math.max(8,T)+'px'}};
const hide=()=>{{tip.style.opacity=0}};
for(const el of document.querySelectorAll('[data-tip]')){{
el.addEventListener('mousemove',ev=>show(el,ev.clientX,ev.clientY));
el.addEventListener('mouseleave',hide);
el.addEventListener('focus',()=>{{const r=el.getBoundingClientRect();show(el,r.left+r.width/2,r.bottom)}});
el.addEventListener('blur',hide);
}}
}}
</script>
</body></html>
"""
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(page, encoding="utf-8")
print(f"Wrote {OUT} ({len(page):,} bytes)")
