"""Serve the Polymath frontend and a local API for its SQLite/Ollama backend."""
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import subprocess
import sys
import threading
from urllib.parse import unquote, urlparse

import requests

from polymath.config import DB_PATH, OLLAMA_BASE_URL, OLLAMA_MODEL, REQUEST_TIMEOUT, ROOT, load_feeds
from polymath.db import connect, initialize

FRONTEND = (ROOT / "frontend").resolve()
HOST, PORT = "127.0.0.1", 8000
task_lock = threading.Lock()
task_state = {"running": False, "kind": "", "message": "Ready"}


def category_name(value):
    names = {
        "science_technology": "Science & Technology",
        "geography_environment": "Geography & Environment",
        "history_civilization": "History & Civilization",
        "economics_finance": "Economics & Finance",
        "politics_geopolitics": "Politics & Geopolitics",
        "engineering_industry": "Engineering & Industry",
        "india_current_affairs": "India & Current Affairs",
    }
    return names.get(value, value.replace("_", " ").title() if value else "Unclassified")


def articles_data():
    with connect() as conn:
        rows = conn.execute("SELECT * FROM articles ORDER BY COALESCE(published, collected_at) DESC, id DESC").fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            analysis = json.loads(item.get("analysis_json") or "{}")
        except (ValueError, TypeError):
            analysis = {}
        cats = analysis.get("categories") or []
        category = category_name(cats[0] if cats else item.get("category_hint"))
        result.append({
            "id": item["id"], "title": item["title"], "source": item["source"],
            "category": category, "published": item.get("published") or item.get("collected_at"),
            "summary": analysis.get("headline_summary") or item.get("summary") or "",
            "url": item["url"], "analyzed": bool(item.get("analyzed_at")),
            "analysis_at": item.get("analyzed_at"),
            "analyzed_today": is_analyzed_today(item.get("analyzed_at")),
            "analysis": analysis,
        })
    return result


def is_analyzed_today(value):
    if not value:
        return False
    try:
        analyzed = datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        return analyzed.astimezone().date() == datetime.now().astimezone().date()
    except ValueError:
        return False


def run_task(kind):
    try:
        result = subprocess.run([sys.executable, "main.py", kind], cwd=ROOT,
                                capture_output=True, text=True, timeout=900)
        output = (result.stdout + "\n" + result.stderr).strip()
        task_state["message"] = (output[-500:] if output else "Completed successfully") if result.returncode == 0 else "Task failed: " + output[-450:]
    except Exception as exc:
        task_state["message"] = f"Task failed: {exc}"
    finally:
        task_state["running"] = False


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND), **kwargs)

    def log_message(self, *_):
        pass

    def send_json(self, body, status=200):
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/articles":
            return self.send_json({"articles": articles_data()})
        if path == "/api/stats":
            items = articles_data()
            return self.send_json({"articles": len(items), "sources": len({a["source"] for a in items}),
                                   "subjects": len({a["category"] for a in items}),
                                   "analyzed": sum(a["analyzed"] for a in items),
                                   "pending": sum(not a["analyzed"] for a in items)})
        if path == "/api/health":
            available = False
            model_available = False
            try:
                response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
                response.raise_for_status()
                available = True
                names = [model.get("name", "") for model in response.json().get("models", [])]
                model_available = any(name == OLLAMA_MODEL or name.startswith(OLLAMA_MODEL + ":") for name in names)
            except requests.RequestException:
                pass
            return self.send_json({"status": "ok", "model": OLLAMA_MODEL, "ollama": OLLAMA_BASE_URL,
                                   "ollama_available": available, "model_available": model_available,
                                   "database": str(DB_PATH), "feeds": len(load_feeds())})
        if path == "/api/status":
            return self.send_json(task_state)
        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self.send_json({"error": "Invalid JSON request"}, 400)

        if path == "/api/task":
            kind = body.get("kind")
            if kind not in ("collect", "run"):
                return self.send_json({"error": "Task must be collect or run"}, 400)
            with task_lock:
                if task_state["running"]:
                    return self.send_json({"error": "A task is already running"}, 409)
                task_state.update(running=True, kind=kind, message="Working…")
                threading.Thread(target=run_task, args=(kind,), daemon=True).start()
            return self.send_json({"started": True})

        if path in ("/api/ask", "/api/lesson"):
            items = articles_data()
            if path.endswith("/ask"):
                question = str(body.get("question", "")).strip()
                if not question:
                    return self.send_json({"error": "A question is required"}, 400)
                context = "\n".join(f"- {a['title']} | {a['source']} | {a['category']} | {a['summary']}" for a in items[:35])
                prompt = f"QUESTION:\n{question}\n\nRECENT NEWS FROM THE LOCAL KNOWLEDGE STORE:\n{context}"
                system = "You are Jarvis, a careful personal learning assistant. Use the supplied recent news as context. Separate facts from interpretation, do not invent citations, and explain useful foundations. State when context is insufficient."
            else:
                topic = str(body.get("topic", "")).strip()
                level = str(body.get("level", "Intermediate"))
                if not topic:
                    return self.send_json({"error": "A lesson topic is required"}, 400)
                article = next((a for a in items if a["title"] == topic), None)
                summary = article["summary"] if article else ""
                prompt = (f"Create a {level} 20-minute learning session about: {topic}. Context: {summary}. "
                          "Structure it as big idea, prerequisite concepts, step-by-step explanation, real-world example, "
                          "five-question quiz, then answer key. Distinguish verified facts from interpretation and state uncertainty.")
                system = "You are Jarvis, a careful tutor. Make the explanation clear, structured, and grounded in the context provided."
            try:
                response = requests.post(f"{OLLAMA_BASE_URL}/api/chat", json={
                    "model": OLLAMA_MODEL, "stream": False,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                    "options": {"temperature": 0.3},
                }, timeout=REQUEST_TIMEOUT)
                response.raise_for_status()
                answer = response.json().get("message", {}).get("content", "")
                return self.send_json({"answer": answer, "lesson": answer})
            except requests.RequestException as exc:
                return self.send_json({"error": f"Could not reach the configured Ollama model: {exc}"}, 502)
        return self.send_json({"error": "Not found"}, 404)


if __name__ == "__main__":
    if not FRONTEND.is_dir():
        raise SystemExit(f"Frontend folder not found: {FRONTEND}")
    initialize()
    print(f"Jarvis frontend: http://{HOST}:{PORT}")
    print(f"SQLite data: {DB_PATH}")
    print(f"Ollama model: {OLLAMA_MODEL} at {OLLAMA_BASE_URL}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
