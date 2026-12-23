from fastapi.testclient import TestClient
import pytest

from app.agent import tools as agent_tools
from app.core.config import settings
from app.database.connection import get_db
from app.routes import internships as internships_route
from app.routes import profile as profile_route
import main
from tests.test_api import FakeCollection, _fake_embed


class AgentFakeDB:
    def __init__(self):
        self.users = FakeCollection(unique_fields=["email"])
        self.student_profiles = FakeCollection(unique_fields=["user_id"])
        self.internships = FakeCollection(unique_fields=[])
        self.applications = FakeCollection(unique_fields=[])
        self.agent_runs = FakeCollection(unique_fields=[])

    async def command(self, name: str):
        return {"ok": 1}


@pytest.fixture()
def agent_client(monkeypatch):
    fake_db = AgentFakeDB()

    async def fake_connect():
        return None

    async def fake_close():
        return None

    async def fake_aembed_text(text: str) -> list[float]:
        return _fake_embed(text)

    monkeypatch.setattr(settings, "SECRET_KEY", "test-secret-key-for-agent-pytest-32b")
    monkeypatch.setattr(settings, "LLM_PROVIDER", "none")
    monkeypatch.setattr(main, "connect_mongo", fake_connect)
    monkeypatch.setattr(main, "close_mongo", fake_close)
    monkeypatch.setattr(main, "get_db", lambda: fake_db)
    monkeypatch.setattr(profile_route, "aembed_text", fake_aembed_text)
    monkeypatch.setattr(internships_route, "aembed_text", fake_aembed_text)
    monkeypatch.setattr(agent_tools, "aembed_text", fake_aembed_text)

    main.app.dependency_overrides[get_db] = lambda: fake_db
    with TestClient(main.app) as tc:
        tc.fake_db = fake_db
        yield tc
    main.app.dependency_overrides.clear()


def _setup_users_and_data(client: TestClient):
    # Register student
    client.post(
        "/auth/register",
        json={"name": "Maya", "email": "maya@example.com", "password": "password123"},
    )
    stu_tok = client.post(
        "/auth/login",
        json={"email": "maya@example.com", "password": "password123"},
    ).json()["access_token"]
    stu_headers = {"Authorization": f"Bearer {stu_tok}"}

    # Register & promote admin
    client.post(
        "/auth/register",
        json={"name": "Admin", "email": "admin@example.com", "password": "password123"},
    )
    for u in client.fake_db.users.docs:
        if u["email"] == "admin@example.com":
            u["role"] = "admin"
    adm_tok = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "password123"},
    ).json()["access_token"]
    adm_headers = {"Authorization": f"Bearer {adm_tok}"}

    # Student profile: B.Tech CSE 2027, CGPA 7.8, Python/FastAPI/MongoDB (missing SQL)
    client.post(
        "/profile/create",
        headers=stu_headers,
        json={
            "full_name": "Maya Nair",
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
                    "description": "FastAPI backend with MongoDB.",
                    "technologies": ["FastAPI", "MongoDB"],
                }
            ],
            "certifications": [],
            "preferred_domains": ["Backend Development"],
            "experience_level": "Fresher",
        },
    )

    # Seed 3 internships:
    # 1) Remote backend but CGPA 8.5 (ineligible -> MUST be blocked by Auditor!)
    ineligible = client.post(
        "/internships",
        headers=adm_headers,
        json={
            "title": "Elite Remote Backend Intern",
            "company": "StrictCorp",
            "location": "Remote",
            "work_mode": "remote",
            "domain": "Backend Development",
            "description": "Remote Python FastAPI backend role.",
            "required_skills": ["Python", "FastAPI"],
            "eligibility": {
                "allowed_degrees": ["B.Tech"],
                "graduation_years": [2027],
                "min_cgpa": 8.5,
            },
        },
    ).json()

    # 2) Hybrid Bengaluru backend (eligible!)
    eligible = client.post(
        "/internships",
        headers=adm_headers,
        json={
            "title": "Python Backend Intern",
            "company": "FinStack",
            "location": "Bengaluru",
            "work_mode": "hybrid",
            "domain": "Backend Development",
            "description": "Build REST APIs with Python, FastAPI, and MongoDB.",
            "required_skills": ["Python", "FastAPI"],
            "preferred_skills": ["Docker"],
            "eligibility": {
                "allowed_degrees": ["B.Tech"],
                "allowed_departments": ["CSE"],
                "graduation_years": [2027],
                "min_cgpa": 7.0,
            },
        },
    ).json()

    # 3) Hybrid Hyderabad backend (almost eligible - missing SQL)
    almost = client.post(
        "/internships",
        headers=adm_headers,
        json={
            "title": "API Developer Intern",
            "company": "CloudCart",
            "location": "Hyderabad",
            "work_mode": "hybrid",
            "domain": "Backend Development",
            "description": "Python FastAPI backend APIs with SQL.",
            "required_skills": ["Python", "SQL"],
            "eligibility": {
                "allowed_degrees": ["B.Tech"],
                "graduation_years": [2027],
                "min_cgpa": 7.0,
            },
        },
    ).json()

    return stu_headers, ineligible, eligible, almost


def test_agent_self_corrects_and_blocks_ineligible_roles(agent_client):
    stu_headers, ineligible, eligible, almost = _setup_users_and_data(agent_client)

    # Asking for remote backend -> only remote role is CGPA 8.5 (ineligible!),
    # so Scout must self-correct by relaxing work_mode='remote' and finding hybrid roles!
    res = agent_client.post(
        "/agent/assist",
        headers=stu_headers,
        json={
            "goal": "Find me remote backend Python internships in Bengaluru",
            "limit": 5,
            "only_eligible": False,
            "auto_shortlist": False,
        },
    )
    assert res.status_code == 200
    data = res.json()

    assert data["parsed_filters"]["work_mode"] == "remote"
    assert data["parsed_filters"]["location"] == "Bengaluru"
    assert data["parsed_filters"]["domain"] == "Backend"
    assert data["self_corrected"] is True
    assert data["search_attempts"] >= 2
    assert data["coach_mode"] == "grounded-deterministic"

    # Guardrail: ineligible CGPA 8.5 internship MUST NOT appear in recommendations
    recommended_ids = {
        c["internship_id"]
        for c in data["eligible_matches"] + data["almost_eligible_matches"]
    }
    assert ineligible["id"] not in recommended_ids
    assert data["blocked_ineligible_count"] >= 1
    assert eligible["id"] in {c["internship_id"] for c in data["eligible_matches"]}
    assert almost["id"] in {c["internship_id"] for c in data["almost_eligible_matches"]}

    # Grounded 14-day plan highlights missing skill SQL
    assert "SQL" in data["missing_skills_priority"]
    assert len(data["prep_plan_14_days"]) == 4

    # Full observable trace recorded
    nodes = [step["node"] for step in data["trace"]]
    assert nodes[0] == "planner"
    assert "scout" in nodes
    assert "auditor" in nodes
    assert "coach" in nodes
    assert nodes[-1] == "action"

    # Human-in-the-loop: auto_shortlist=False did NOT mutate /applications
    apps_before = agent_client.get("/applications", headers=stu_headers).json()
    assert apps_before["total"] == 0
    assert all(not s["saved"] for s in data["shortlist_suggestions"])

    # Run saved in history
    hist = agent_client.get("/agent/history", headers=stu_headers)
    assert hist.status_code == 200
    assert hist.json()["total"] == 1
    assert hist.json()["items"][0]["run_id"] == data["run_id"]


def test_agent_auto_shortlist_and_application_tracker_crud(agent_client):
    stu_headers, _, eligible, _ = _setup_users_and_data(agent_client)

    res = agent_client.post(
        "/agent/assist",
        headers=stu_headers,
        json={
            "goal": "Find backend internships in Bengaluru I am eligible for",
            "limit": 3,
            "only_eligible": True,
            "auto_shortlist": True,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["almost_eligible_matches"] == []
    assert any(s["saved"] and s["internship_id"] == eligible["id"] for s in data["shortlist_suggestions"])

    # Saved in tracker
    apps = agent_client.get("/applications", headers=stu_headers).json()
    assert apps["total"] == 1
    assert apps["items"][0]["internship_id"] == eligible["id"]
    assert apps["items"][0]["source"] == "agent"

    # Update status -> applied
    upd = agent_client.patch(
        f"/applications/{eligible['id']}",
        headers=stu_headers,
        json={"status": "applied", "note": "Submitted resume!"},
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "applied"
    assert upd.json()["note"] == "Submitted resume!"

    # Delete tracked application
    dele = agent_client.delete(f"/applications/{eligible['id']}", headers=stu_headers)
    assert dele.status_code == 204
    assert agent_client.get("/applications", headers=stu_headers).json()["total"] == 0
