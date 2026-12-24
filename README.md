
# AI-Powered Internship Finder & Eligibility Assistance

## Setup

1. Make sure **local MongoDB** is running (default `mongodb://localhost:27017`).
2..env` (if not already present) and fill in your values.
3. Install dependencies:
   ```powershell
   uv sync
   ```
   *(If adding optional/ML dependencies manually: `uv add numpy sentence-transformers` and `uv add --dev pytest httpx`.)*

4. Start the API server:
   ```powershell
   uv run uvicorn main:app --reload
   ```
   Open interactive docs at `http://127.0.0.1:8000/docs`.

---

## Seed Sample Internships (30 Roles)

```powershell
# Insert 30 internships and generate local embeddings
uv run python scripts/seed_internships.py

# Insert without generating embeddings yet
uv run python scripts/seed_internships.py --no-embed

# Promote an already-registered user to admin (for creating/editing internships)
uv run python scripts/seed_internships.py --promote-admin you@example.com
```

### Groq LLM Integration (Default Provider).

Add these lines to your `.env`:

```env
LLM_PROVIDER="groq"
GROQ_API_KEY="gsk_your_key_here"
GROQ_MODEL="llama-3.3-70b-versatile"
``

Other supported values for `LLM_PROVIDER`: `"gemini"`, `"ollama"`, or `"none"`.

---

## Running Tests

```powershell
uv run pytest -v
```



