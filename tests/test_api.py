import copy
import re

from fastapi.testclient import TestClient
from pymongo.errors import DuplicateKeyError
import pytest

from app.core.config import settings
from app.database.connection import get_db
from app.routes import internships as internships_route
from app.routes import profile as profile_route
from app.routes import search as search_route
import main


def _match_filter(doc: dict, flt: dict) -> bool:
    for key, expected in flt.items():
        if key == "$or":
            if not any(_match_filter(doc, sub) for sub in expected):
                return False
            continue
        if key == "$and":
            if not all(_match_filter(doc, sub) for sub in expected):
                return False
            continue

        # Dotted field lookup (e.g., "eligibility.min_cgpa")
        value = doc
        for part in key.split("."):
            value = value.get(part) if isinstance(value, dict) else None

        if isinstance(expected, dict):
            if "$regex" in expected:
                flags = re.IGNORECASE if "i" in expected.get("$options", "") else 0
                if not isinstance(value, str) or not re.search(expected["$regex"], value, flags):
                    return False
            elif "$size" in expected:
                if not isinstance(value, list) or len(value) != expected["$size"]:
                    return False
            elif "$lte" in expected:
                if value is None or value > expected["$lte"]:
                    return False
            else:
                raise NotImplementedError(f"Unsupported operator: {expected}")
        elif isinstance(value, list):
            if expected not in value:
                return False
        else:
            if value != expected:
                return False
    return True


class FakeCursor:
    def __init__(self, docs: list[dict]):
        self._docs = docs

    def sort(self, field: str, direction: int):
        self._docs.sort(key=lambda d: d.get(field) or "", reverse=(direction < 0))
        return self

    def skip(self, n: int):
        self._docs = self._docs[n:]
        return self

    def limit(self, n: int):
        self._docs = self._docs[:n]
        return self

    async def to_list(self, length: int | None = None):
        items = self._docs[:length] if length is not None else self._docs
        return [copy.deepcopy(d) for d in items]


class FakeUpdateResult:
    def __init__(self, matched_count: int):
        self.matched_count = matched_count


class FakeDeleteResult:
    def __init__(self, deleted_count: int):
        self.deleted_count = deleted_count


class FakeCollection:
    def __init__(self, unique_fields: list[str] | None = None):
        self.docs: list[dict] = []
        self.unique_fields = unique_fields or []

    async def create_index(self, *args, **kwargs):
        return None

    async def insert_one(self, doc: dict):
        for field in self.unique_fields:
            if any(d.get(field) == doc.get(field) for d in self.docs):
                raise DuplicateKeyError(f"Duplicate value for {field}")
        self.docs.append(copy.deepcopy(doc))

    async def find_one(self, flt: dict, projection: dict | None = None):
        for doc in self.docs:
            if _match_filter(doc, flt):
                result = copy.deepcopy(doc)
                if projection:
                    for k, v in projection.items():
                        if v == 0:
                            result.pop(k, None)
                return result
        return None

    async def update_one(self, flt: dict, update: dict):
        for doc in self.docs:
            if _match_filter(doc, flt):
                if "$set" in update:
                    doc.update(copy.deepcopy(update["$set"]))
                return FakeUpdateResult(1)
        return FakeUpdateResult(0)

    async def delete_one(self, flt: dict):
        for idx, doc in enumerate(self.docs):
            if _match_filter(doc, flt):
                self.docs.pop(idx)
                return FakeDeleteResult(1)
        return FakeDeleteResult(0)

    async def count_documents(self, flt: dict):
        return sum(1 for d in self.docs if _match_filter(d, flt))

    def find(self, flt: dict):
        matched = [copy.deepcopy(d) for d in self.docs if _match_filter(d, flt)]
        return FakeCursor(matched)


class FakeDB:
    def __init__(self):
        self.users = FakeCollection(unique_fields=["email"])
        self.student_profiles = FakeCollection(unique_fields=["user_id"])
        self.internships = FakeCollection(unique_fields=[])
        self.applications = FakeCollection(unique_fields=[])
        self.agent_runs = FakeCollection(unique_fields=[])

    async def command(self, name: str):
        return {"ok": 1}


def _fake_embed(text: str) -> list[float]:
    """Tiny deterministic 3-dim embedding for API tests: [backend, ml, frontend]."""
    t = text.lower()
    backend = sum(t.count(w) for w in ["python", "fastapi", "api", "backend", "sql", "mongodb"])
    ml = sum(t.count(w) for w in ["machine learning", "nlp", "pytorch", "cv", "vision"])
    frontend = sum(t.count(w) for w in ["react", "css", "html", "frontend", "next.js"])
    vec = [float(backend) + 0.1, float(ml) + 0.1, float(frontend) + 0.1]
    norm = sum(x * x for x in vec) ** 0.5
    return [x / norm for x in vec]


@pytest.fixture()
def client(monkeypatch):
    fake_db = FakeDB()

    async def fake_connect():
        return None

    async def fake_close():
        return None

    embed_calls = {"count": 0}

    async def fake_aembed_text(text: str) -> list[float]:
        embed_calls["count"] += 1
        return _fake_embed(text)

    async def fake_aembed_texts(texts):
        embed_calls["count"] += len(texts)
        return [_fake_embed(t) for t in texts]

    monkeypatch.setattr(settings, "SECRET_KEY", "test-secret-key-for-pytest-only-32bytes")
    monkeypatch.setattr(main, "connect_mongo", fake_connect)
    monkeypatch.setattr(main, "close_mongo", fake_close)
    monkeypatch.setattr(main, "get_db", lambda: fake_db)
    monkeypatch.setattr(profile_route, "aembed_text", fake_aembed_text)
    monkeypatch.setattr(internships_route, "aembed_text", fake_aembed_text)
    monkeypatch.setattr(internships_route, "aembed_texts", fake_aembed_texts)
    monkeypatch.setattr(search_route, "aembed_text", fake_aembed_text)

    main.app.dependency_overrides[get_db] = lambda: fake_db
    with TestClient(main.app) as tc:
        tc.fake_db = fake_db
        tc.embed_calls = embed_calls
        yield tc
    main.app.dependency_overrides.clear()


def test_full_backend_end_to_end_flow(client):
    # Health
    assert client.get("/health").status_code == 200

    # Register & login student
    reg = client.post(
        "/auth/register",
        json={"name": "Maya", "email": "maya@example.com", "password": "password123"},
    )
    assert reg.status_code == 201
    dup = client.post(
        "/auth/register",
        json={"name": "Maya", "email": "maya@example.com", "password": "password123"},
    )
    assert dup.status_code == 409

    login = client.post(
        "/auth/login",
        json={"email": "maya@example.com", "password": "password123"},
    )
    assert login.status_code == 200
    student_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Student cannot create internship (admin only)
    forbidden = client.post(
        "/internships",
        headers=student_headers,
        json={
            "title": "Should Fail",
            "company": "Nope",
            "location": "Remote",
            "work_mode": "remote",
            "domain": "Backend",
            "description": "Student should not be able to create internships.",
        },
    )
    assert forbidden.status_code == 403

    # Register & promote admin
    client.post(
        "/auth/register",
        json={"name": "Admin", "email": "admin@example.com", "password": "password123"},
    )
    for u in client.fake_db.users.docs:
        if u["email"] == "admin@example.com":
            u["role"] = "admin"
    admin_login = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "password123"},
    )
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    # Create two internships (Backend & Frontend)
    backend_res = client.post(
        "/internships",
        headers=admin_headers,
        json={
            "title": "Backend Python API Intern",
            "company": "FinStack",
            "location": "Bengaluru",
            "work_mode": "hybrid",
            "domain": "Backend Development",
            "description": "Build REST APIs with Python, FastAPI, SQL, and MongoDB.",
            "required_skills": ["Python", "FastAPI", "SQL"],
            "preferred_skills": ["MongoDB", "Docker"],
            "eligibility": {
                "allowed_degrees": ["B.Tech"],
                "allowed_departments": ["CSE", "IT"],
                "graduation_years": [2027],
                "min_cgpa": 7.0,
            },
        },
    )
    assert backend_res.status_code == 201
    backend_id = backend_res.json()["id"]

    fe_res = client.post(
        "/internships",
        headers=admin_headers,
        json={
            "title": "Frontend React Intern",
            "company": "PixelUI",
            "location": "Remote",
            "work_mode": "remote",
            "domain": "Frontend Development",
            "description": "Build React, HTML, and CSS web interfaces.",
            "required_skills": ["React", "HTML", "CSS"],
            "eligibility": {
                "allowed_degrees": ["B.Tech"],
                "graduation_years": [2026],
                "min_cgpa": 8.0,
            },
        },
    )
    assert fe_res.status_code == 201

    # Create student profile
    base_profile = {
        "full_name": "Maya Nair",
        "phone": "9999999999",
        "location": "Bengaluru",
        "education": {
            "college_name": "ABC College",
            "degree": "B.Tech",
            "department": "CSE",
            "graduation_year": 2027,
            "cgpa": 7.8,
        },
        "skills": ["Python", "FastAPI", "MongoDB"],
        "projects": [
            {
                "title": "Movie API",
                "description": "Python FastAPI backend project.",
                "technologies": ["FastAPI", "MongoDB"],
            }
        ],
        "certifications": [],
        "preferred_domains": ["Backend Development"],
        "experience_level": "Fresher",
    }
    created = client.post("/profile/create", headers=student_headers, json=base_profile)
    assert created.status_code == 201
    assert created.json()["embedded"] is True
    first_hash = created.json()["semantic_hash"]

    # Updating only phone skips re-embedding!
    calls_before = client.embed_calls["count"]
    phone_update = {**base_profile, "phone": "8888888888"}
    updated = client.put("/profile/update", headers=student_headers, json=phone_update)
    assert updated.status_code == 200
    assert updated.json()["semantic_hash"] == first_hash
    assert client.embed_calls["count"] == calls_before

    # Raw embedding is hidden from GET /profile/me
    me = client.get("/profile/me", headers=student_headers)
    assert me.status_code == 200
    assert "embedding" not in me.json()
    assert me.json()["has_embedding"] is True

    # Semantic search ranks Backend first
    search_res = client.post(
        "/search/semantic",
        headers=student_headers,
        json={"query": "python fastapi backend api", "limit": 5},
    )
    assert search_res.status_code == 200
    items = search_res.json()["results"]
    assert items[0]["internship"]["id"] == backend_id
    assert items[0]["eligibility"]["status"] == "partially_eligible"
    assert items[0]["eligibility"]["skill_gap"]["missing_required"] == ["SQL"]

    # Recommend by profile also ranks Backend first
    rec_res = client.post(
        "/search/recommend",
        headers=student_headers,
        json={"limit": 5, "filters": {"only_eligible": False}},
    )
    assert rec_res.status_code == 200
    assert rec_res.json()["results"][0]["internship"]["id"] == backend_id

    # Eligibility check & explanation
    chk = client.get(f"/eligibility/check/{backend_id}", headers=student_headers)
    assert chk.status_code == 200
    assert chk.json()["eligibility"]["status"] == "partially_eligible"

    exp = client.get(f"/eligibility/explain/{backend_id}", headers=student_headers)
    assert exp.status_code == 200
    assert any("SQL" in g for g in exp.json()["gaps"])
    assert exp.json()["semantic_score"] is not None
