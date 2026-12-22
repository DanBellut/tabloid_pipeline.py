import json
import os
import re
import sqlite3

import feedparser
from openai import OpenAI

MODEL = "gpt-4o-mini"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "automated_news.db")
ENTRIES_PER_SOURCE = 5

# German domestic politics news sources (RSS feeds)
SOURCES_GERMANY = {
    "Tagesschau": "https://www.tagesschau.de/inland/index~rss2.xml",
    "WELT": "https://www.welt.de/feeds/section/politik/deutschland.rss",
    "Focus Online": "https://rss.focus.de/politik/deutschland/",
    "FAZ": "https://www.faz.net/rss/aktuell/politik/inland/",
    "ZEIT Online": "https://newsfeed.zeit.de/politik/deutschland/index",
}

SYSTEM_PROMPT = """
You are the editor-in-chief of a high-circulation tabloid newspaper (like the Daily Mail or The Sun).
Turn the news items sent by the user into one punchy tabloid article about German domestic politics.

Style rules:
1. THE HEADLINE: Loud and capitalized, starting with a trigger phrase (e.g., "TAX SHOCK!", "PENSION ALARM!", "BUREAUCRACY MADNESS!").
2. THE TONE: Short, punchy sentences. No complex sub-clauses.
3. THE ANGLE: Focus on what the news means for ordinary citizens, especially taxes, pensions, welfare, government performance and cultural debates.

Accuracy rules:
- Use only facts, names, numbers and quotes that appear in the news items. Never invent anything.
- Dramatize the wording, not the facts.

Respond only with a JSON object in this format:
{"title": "SENSATIONAL HEADLINE!", "body": "The punchy tabloid text..."}
""".strip()


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                country TEXT,
                title TEXT,
                content TEXT,
                sources TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def strip_html(text):
    return re.sub(r"<[^>]+>", "", text).strip()


def fetch_raw_news(sources):
    """Returns the latest entries of each feed. Unreachable feeds are skipped."""
    raw_articles = []
    for name, url in sources.items():
        feed = feedparser.parse(url)
        if not feed.entries:
            print(f"⚠️  No entries from {name} ({feed.get('bozo_exception', 'empty feed')})")
            continue
        for entry in feed.entries[:ENTRIES_PER_SOURCE]:
            raw_articles.append({
                "source": name,
                "title": entry.get("title", ""),
                "summary": strip_html(entry.get("summary", "")),
                "link": entry.get("link", ""),
            })
    return raw_articles


def generate_tabloid_news(client, raw_articles):
    """Has the LLM write one tabloid article from all news items."""
    news_items = [{k: a[k] for k in ("source", "title", "summary")} for a in raw_articles]
    response = client.chat.completions.create(
        model=MODEL,
        # The news items are sent as their own message, so they cannot override the instructions
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(news_items, ensure_ascii=False, indent=2)},
        ],
        response_format={"type": "json_object"},  # Enforces valid JSON
    )
    result = json.loads(response.choices[0].message.content)

    # Validate the response instead of trusting it blindly
    if not result.get("title") or not result.get("body"):
        raise ValueError("The model response is missing a title or body.")
    return {"title": str(result["title"]), "body": str(result["body"])}


def save_article(country, article, sources):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO articles (country, title, content, sources) VALUES (?, ?, ?, ?)",
            (country, article["title"], article["body"], json.dumps(sources, ensure_ascii=False)),
        )


def main():
    init_db()
    print("Fetching latest political news...")
    raw_news = fetch_raw_news(SOURCES_GERMANY)
    if not raw_news:
        print("No news found in the RSS feeds.")
        return

    print(f"Generating tabloid story from {len(raw_news)} news items...")
    # Reads the API key from the OPENAI_API_KEY environment variable
    article = generate_tabloid_news(OpenAI(), raw_news)

    sources = [{"source": a["source"], "title": a["title"], "link": a["link"]} for a in raw_news]
    save_article("Germany", article, sources)

    print("\n" + "=" * 40)
    print("SUCCESSFULLY SAVED!")
    print(f"Headline: {article['title']}")
    print(f"Text Preview: {article['body'][:150]}...")
    print("=" * 40)


if __name__ == "__main__":
    main()
