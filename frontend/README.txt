Jarvis FRONTEND

Run the local Python server from the backend project folder:
  python serve_frontend.py

Then open http://127.0.0.1:8000. The server serves this frontend and provides same-origin API routes for the project's SQLite database and configured Ollama model. It reads the actual OLLAMA_MODEL and OLLAMA_BASE_URL from the backend configuration and does not use sample stories or call Ollama directly from the browser.

The server binds to 127.0.0.1 only. RSS collection and briefing generation use the existing main.py collect/run commands. Ollama must be running for Ask, Learning Studio, and briefing generation.
