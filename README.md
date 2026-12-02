# Aiven AI Visibility Snapshot

**Live report: [aiven-ai-visibility.netlify.app](https://aiven-ai-visibility.netlify.app/)**

How often do ChatGPT, Claude, Gemini and Perplexity recommend and cite Aiven when developers and engineering leaders ask about managed Kafka, Postgres and ClickHouse, and how does that compare with its competitors?

This repo holds the full pipeline: 30 prompts x 4 assistants x 3 runs = 360 answers, each with the sources the assistant cited, plus the scoring, the citation analysis and the page that presents the results. Collected 1 December 2026. Independent analysis, not affiliated with Aiven.

## Headline findings

- Aiven is named in 73% of answers to unbranded questions, more than any other provider, but named first in only 23%, level with Confluent.
- It leads multi-cloud and platform questions, and trails on developer Postgres (named in 40% of answers) and ClickHouse (never named first).
- 48% of cited pages are comparison or "best of" lists. 79% of Instaclustr's cited pages are such lists, and none of aiven.io's.

## Files

| File | What it does |
| --- | --- |
| `prompts.csv` | The 30 prompts: 26 unbranded (scored for visibility) and 4 naming Aiven (checked for accuracy) |
| `collect.py` | Sends every prompt to the four assistants with web search on and saves answers and cited sources |
| `score.py` | Matches brand mentions, order of first mention, search use and cited domains |
| `sources.py` | Classifies cited pages by owner, format (e.g. comparison list, docs) and topic |
| `aiven_facts.md` | Fact sheet used to check the branded answers |
| `site/` | The report page (`build_page.py` builds `index.html` from `data.json`) |
| `data/` | Raw API responses, the answers file and every summary table |

## Setup

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # then add your API keys and model names
```

You need API keys from OpenAI, Anthropic, Google AI Studio (Gemini) and Perplexity.

## Run

```bash
python collect.py --dry-run                              # what would run
python collect.py --engines openai --only 1,2 --runs 1   # cheap test first
python collect.py                                        # full run (resumable)
python score.py                                          # visibility and citation summaries
python sources.py                                        # cited-source classification
python site/build_page.py site/data.json site/index.html # rebuild the report page
```

## Method notes and limitations

- Every assistant runs with live web search available and no system prompt, to approximate a real user. Each model decides whether to search; the search rate is reported per assistant.
- API answers can differ from the consumer apps (different defaults, personalisation, location).
- Brands are matched by name in the answer text. A mention can be negative, so "named first" is the better measure of a recommendation.
- Gemini returns Google redirect links and no page titles, so cited domains come from its title field and Gemini is excluded from page-format figures.
- Perplexity's Agent API currently runs an OpenAI model on Perplexity's search; the model used is recorded per answer.
- Cited sites were classified by owner from the domain, hand-checked for the domains behind about 90% of citations.
- A point-in-time snapshot: visibility, not its effect on signups or revenue.
