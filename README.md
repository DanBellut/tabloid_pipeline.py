# Tabloid Pipeline

An automated Python pipeline that collects the latest German domestic politics news from major outlets and uses OpenAI to rewrite them into a punchy, tabloid-style report, stored in a local database.

> **Status:** Early prototype.

## Features

- **Multi-source aggregation:** Fetches the latest politics headlines from Tagesschau, WELT, Focus Online, FAZ and ZEIT Online via RSS, and skips feeds that are unreachable.
- **Tabloid synthesis:** Uses `gpt-4o-mini` in JSON mode to combine the headlines into one report with a loud, capitalized headline and short, punchy sentences.
- **Citizen angle:** Focuses on what the news means for ordinary people, such as taxes, pensions, welfare, government performance and cultural debates.
- **Fact guardrail:** The model may only use facts, names, numbers and quotes from the source items, so the style is dramatized, not the facts.
- **Output validation:** Checks that the model returns both a headline and a body before saving.
- **Source tracking:** Saves each article with timestamp and the title and link of every source item in a local SQLite database (`automated_news.db`).

## Usage

```bash
pip install -r requirements.txt
export OPENAI_API_KEY="your-key"      # Windows PowerShell: $env:OPENAI_API_KEY="your-key"
python tabloid_pipeline.py
```

## Important note

The generated articles are AI rewrites of third-party journalism. They are meant for experimentation and should not be published without editorial review, clear AI labeling and respect for the original outlets' rights.

## Roadmap

Clustering of overlapping stories · scheduled runs · duplicate detection · more countries (US, EU, China, India, Russia)





























