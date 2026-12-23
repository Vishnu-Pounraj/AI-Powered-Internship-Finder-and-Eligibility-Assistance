<<<<<<< HEAD
# AI-Powered Internship Finder & Eligibility Assistance

Backend API built with **FastAPI**, **local MongoDB** (`AsyncMongoClient`), **SentenceTransformers** (`all-MiniLM-L6-v2`), **NumPy cosine similarity**, and a **deterministic eligibility rule engine**.

---

## Architecture (Hybrid AI)

1. **Auth & Profile (`auth`, `profile`)** — Argon2 password hashing, JWT Bearer tokens, and structured student profiles.
2. **Canonical Text & Fingerprint (`app/services/semantic_text.py`)** — Builds normalized `semantic_text` and SHA-256 `semantic_hash`. Hard numeric rules (`cgpa`, `graduation_year`) and personal contact info (`full_name`, `phone`) are excluded so editing a phone number never triggers unnecessary re-embedding.
3. **Local Embeddings (`app/services/embeddings.py`)** — Encodes text into 384-dim L2-normalized vectors stored directly inside MongoDB alongside each profile and internship.
4. **Vector Search (`app/services/vector_store.py`)** — Exact NumPy cosine similarity search with MongoDB pre-filters (`location`, `work_mode`, `domain`, `active_only`).
5. **Deterministic Eligibility Engine (`app/services/eligibility.py`)** — Strictly checks degree, department, graduation year, minimum CGPA, experience level, and required/preferred skill gaps. Returns `eligible`, `partially_eligible`, `needs_review`, or `not_eligible`.
6. **Grounded Explanation Assistant (`app/services/assistant.py`)** — Generates factual strengths, gaps, and an action plan strictly from the profile, internship, and rule-engine output (100% offline, zero hallucinations).

### Hybrid Ranking Formula

$$\text{final\_score} = 0.65 \cdot \text{semantic\_similarity} + 0.25 \cdot \text{skill\_overlap} + 0.10 \cdot \text{eligibility\_score}$$

---

## Setup

1. Make sure **local MongoDB** is running (default `mongodb://localhost:27017`).
2. Copy `.env.example` to `.env` (if not already present) and fill in your values.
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

The seed script is **idempotent** and skips re-embedding internships whose `semantic_hash` and `embedding_model` haven't changed.

---

## API Endpoints

| Group | Method | Path | Auth | Description |
| --- | --- | --- | --- | --- |
| System | `GET` | `/` | No | API status & configured embedding model |
| System | `GET` | `/health` | No | MongoDB connectivity ping |
| Auth | `POST` | `/auth/register` | No | Register student account |
| Auth | `POST` | `/auth/login` | No | Login and receive JWT Bearer token |
| Auth | `GET` | `/auth/me` | Bearer | Current user details |
| Profile | `POST` | `/profile/create` | Bearer | Create profile + `semantic_text`, `semantic_hash`, embedding |
| Profile | `GET` | `/profile/me` | Bearer | View profile (raw embedding hidden) |
| Profile | `PUT` | `/profile/update` | Bearer | Update profile (re-embeds only if `semantic_hash` changes) |
| Internships | `GET` | `/internships` | No | List/filter internships (location, work mode, domain, batch, CGPA) |
| Internships | `GET` | `/internships/{id}` | No | Get internship details |
| Internships | `POST` | `/internships` | Admin | Create internship + embedding |
| Internships | `PUT` | `/internships/{id}` | Admin | Update internship (re-embeds only if hash changes) |
| Internships | `DELETE` | `/internships/{id}` | Admin | Delete internship |
| Internships | `POST` | `/internships/reindex` | Admin | Batch regenerate missing or stale embeddings |
| Search | `POST` | `/search/semantic` | Bearer | Free-text semantic search + eligibility + hybrid ranking |
| Search | `POST` | `/search/recommend` | Bearer | Profile-based recommendations + eligibility + hybrid ranking |
| Eligibility | `GET` | `/eligibility/check/{id}` | Bearer | Deterministic rule checks + skill gap breakdown |
| Eligibility | `GET` | `/eligibility/explain/{id}` | Bearer | Grounded explanation, strengths, gaps, and action plan |
| Agent | `POST` | `/agent/assist` | Bearer | Stateful copilot (`Planner → Scout → Auditor → Coach → Action`) with self-correction, 14-day prep plan, and full tool trace |
| Agent | `GET` | `/agent/history` | Bearer | Past agent run summaries for the current student |
| Tracker | `GET` | `/applications` | Bearer | List shortlisted / tracked internships |
| Tracker | `POST` | `/applications` | Bearer | Save/shortlist an internship (idempotent) |
| Tracker | `PATCH` | `/applications/{internship_id}` | Bearer | Update application status or note |
| Tracker | `DELETE` | `/applications/{internship_id}` | Bearer | Remove tracked internship |

### Groq LLM Integration (Default Provider)

The backend uses **Groq** (`llama-3.3-70b-versatile`) via `httpx` (no extra SDK required) to polish both the **AI Copilot Coach summary** (`POST /agent/assist`) and **Eligibility explanations** (`GET /eligibility/explain/{id}`) — strictly grounded in verified Python tool outputs.

Add these lines to your `.env`:

```env
LLM_PROVIDER="groq"
GROQ_API_KEY="gsk_your_key_here"
GROQ_MODEL="llama-3.3-70b-versatile"
```

If `GROQ_API_KEY` is empty or unreachable, it falls back cleanly to offline `grounded-deterministic` mode so your demo never crashes. Check `GET /` to see `active_llm`.

Other supported values for `LLM_PROVIDER`: `"gemini"`, `"ollama"`, or `"none"`.

---

## Running Tests

```powershell
uv run pytest -v
```

---

## Frontend (React + Vite + Custom CSS)

A light-themed, animated frontend lives in `frontend/` (pure CSS animations, no Tailwind):

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` while FastAPI runs on `http://127.0.0.1:8000` (CORS is pre-configured in `main.py`).
=======
# AI-Powered-Internship-Finder-and-Eligibility-Assistance
>>>>>>> 9d26be30d675f901195deddec001bcd4cf368fed
