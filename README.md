# Jarvis — Personal Learning Assistant

Jarvis is a local-first learning assistant that turns RSS stories into structured briefings. It collects articles, stores them in SQLite, and uses a locally running Ollama model to summarize what happened, explain why it matters, connect foundational ideas, and create recall questions.

> **Project status:** Early personal prototype. Article analysis uses the RSS title and excerpt, which may be incomplete. Always check important claims against the linked source.

## What it does

- Collects stories from configurable RSS feeds.
- Deduplicates stories by URL and stores them in a local SQLite database.
- Analyzes article titles and RSS excerpts with your configured local Ollama model.
- Produces structured learning notes: a short summary, context, significance, subject tags, foundational connections, key concepts, and recall questions.
- Writes a dated Markdown briefing to `output/`.
- Provides a browser dashboard for browsing stories, reading the daily briefing, asking questions, and creating topic lessons.

## How it works

```text
RSS feeds ──> Python collector ──> SQLite database
                                      │
                                      ├──> Local Ollama model ──> structured analysis
                                      │                               │
                                      └──> Jarvis dashboard <────────┘
                                                                      │
                                                                      └──> Markdown briefing
```

The Python server serves the frontend and its API from the same local origin. Article analysis and assistant requests go through the backend to your configured Ollama service; the browser does not need direct access to Ollama.

## Requirements

- Windows, macOS, or Linux
- Python 3.10 or newer
- Ollama installed and running
- A model available in Ollama (the example configuration uses `qwen3`)

The dashboard uses only the Python dependencies listed in `requirements.txt`; the frontend is plain HTML, CSS, and JavaScript.

## Setup

From the project folder, create a virtual environment and install the dependencies.

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Make sure Ollama is running and that the model named in `.env` is installed. The default configuration is:

```dotenv
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3
MAX_ARTICLES_PER_RUN=10
REQUEST_TIMEOUT=120
```

If you use a different model tag, update `OLLAMA_MODEL` in your local `.env` to match it.

## Run Jarvis

### Browser dashboard

```bash
python serve_frontend.py
```

Then open **http://127.0.0.1:8000**. The server listens on your own computer only. Stop it with `Ctrl+C`.

From the dashboard you can collect RSS feeds, build a briefing, filter news, read analyzed stories, ask Jarvis questions, and create a learning session.

### Command line

```bash
python main.py check    # Check the configured Ollama model
python main.py collect  # Collect RSS stories without analysis
python main.py brief    # Analyze stored unanalyzed stories
python main.py run      # Collect stories and generate a briefing
```

## Configuration

- `feeds.json` contains feed names, URLs, and subject hints.
- `.env` sets the Ollama URL, model, article limit, and request timeout.
- `data/` stores the SQLite database created at runtime.
- `output/` stores generated Markdown briefings.

## Project layout

```text
.
├── frontend/                 # Jarvis browser interface
│   ├── index.html
│   ├── styles.css
│   └── app.js
├── polymath/                 # Python collector, database, model, and briefing logic
├── data/                     # Local SQLite database (created at runtime)
├── output/                   # Generated briefings (created at runtime)
├── feeds.json
├── main.py                   # Command-line entry point
├── serve_frontend.py         # Local dashboard and API server
├── requirements.txt
├── .env.example
└── README.md
```

## Privacy and limitations

- RSS collection requires an internet connection to contact the feeds you configure.
- Model requests are sent to the Ollama URL configured on your computer. With the default URL, Ollama runs locally.
- Jarvis analyzes RSS excerpts, not the full linked articles. Excerpts can be short, incomplete, or missing context.
- Model-generated explanations can be wrong. Check important claims against the original source.
- Feed availability and formats can change. Update `feeds.json` if a feed stops working.
- The project does not currently include browser scraping, a vector database, automatic scheduling, or a hosted service.

## Preparing a public GitHub repository

Keep your `.env`, virtual environment, local database, and generated briefings out of the repository. The included `.gitignore` excludes these local files. Review `feeds.json` and the rest of the repository for personal information before publishing.
