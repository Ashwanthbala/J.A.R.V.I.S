from datetime import datetime
from pathlib import Path
from .config import OUTPUT_DIR
from .db import get_unanalyzed, mark_analyzed
from .llm import analyze
import json


def bullet_list(items):
    return "\n".join(f"- {item}" for item in items) if items else "- Not available"


def generate():
    articles = get_unanalyzed(10)
    if not articles:
        print("No unanalyzed articles. Run the collector first, or all collected items are already processed.")
        return None

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    date_label = datetime.now().astimezone().strftime("%Y-%m-%d")
    sections = [f"# Jarvis Daily Briefing — {date_label}\n",
                "> Generated locally with Ollama + Qwen. Verify important claims against the original source.\n"]
    processed = 0
    for article in articles:
        try:
            analysis = analyze(article)
            mark_analyzed(article["id"], json.dumps(analysis, ensure_ascii=False))
            processed += 1
            sections.extend([
                f"## {processed}. {article['title']}\n",
                f"**Source:** {article['source']}  ",
                f"**Published:** {article['published'] or 'Not supplied'}  ",
                f"**Original:** {article['url']}\n",
                f"### In one minute\n{analysis['headline_summary']}\n",
                f"### What happened\n{analysis['what_happened']}\n",
                f"### Why it matters\n{analysis['why_it_matters']}\n",
                f"**Subjects:** {', '.join(analysis['categories'])}\n",
                f"### Connect to foundational knowledge\n{bullet_list(analysis['static_connections'])}\n",
                f"### Key concepts\n{bullet_list(analysis['key_concepts'])}\n",
                f"### Test yourself\n{bullet_list(analysis['questions'])}\n",
                f"> **Evidence note:** {analysis['confidence_note']}\n",
                "---\n"
            ])
        except Exception as exc:
            print(f"[ERROR] Article {article['id']} could not be analyzed: {exc}")

    if processed == 0:
        print("No articles were successfully analyzed. Check Ollama and the model, then retry.")
        return None
    path = OUTPUT_DIR / f"briefing-{date_label}.md"
    path.write_text("\n".join(sections), encoding="utf-8")
    print(f"\nCreated briefing: {path}")
    print(f"Articles analyzed: {processed}/{len(articles)}")
    return path
