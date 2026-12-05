# Jarvis Dashboard

The dashboard uses the standalone HTML/CSS/JavaScript frontend in `frontend` and reads articles from `data/polymath.db`. Feed names and URLs come from `feeds.json`; AI requests use the local Ollama URL and model configured in `.env`.

From this project folder, run:

```powershell
python serve_frontend.py
```

Open **http://127.0.0.1:8000**. Use **Collect RSS feeds** to collect stories, or **Build briefing** to collect and analyze new stories and write the daily Markdown briefing under `output/`. Stop the local server with `Ctrl+C`.

The server binds to `127.0.0.1`, so the interface and API are available only on this computer. No additional Python packages are required beyond `requirements.txt`.
