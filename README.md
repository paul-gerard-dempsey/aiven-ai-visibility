# Aiven AI Visibility Snapshot

How often do ChatGPT, Claude, Gemini and Perplexity recommend and cite Aiven when developers and engineering leaders ask about managed Kafka, Postgres and ClickHouse, and how does that compare with its competitors?

This repo holds the collection pipeline: 30 prompts x 4 assistants x 3 runs = 360 answers, each with the sources the assistant cited.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # then add your API keys and model names
```

You need API keys from OpenAI, Anthropic, Google AI Studio (Gemini) and Perplexity. On Anthropic, web search must be enabled for your organisation in the Console.

## Run

```bash
python collect.py --dry-run                      # what would run
python collect.py --engines openai --only 1,2 --runs 1   # cheap test first
python collect.py                                # full run
```

The run is resumable: anything already in `data/raw/` is skipped, so re-running only fills gaps and retries failures.

## Output

- `data/answers.jsonl`: one record per answer (engine, model, prompt, run, answer text, cited sources with domains)
- `data/raw/<engine>/<id>_r<run>.json`: the full API response, kept for auditing

## Method notes and limitations

- Every assistant runs with live web search on, and no system prompt, to approximate a real user.
- API answers can differ from the consumer apps (different defaults, personalisation, location).
- Gemini returns Google redirect links for sources; the source's domain comes from the title field.
- Each prompt runs 3 times because answers vary between runs; report the spread, not just the average.
- Prompts 27-30 name Aiven. They are scored for accuracy against `aiven_facts.md`, not for visibility.
- This is a point-in-time snapshot, collected in December 2026.
